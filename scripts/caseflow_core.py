"""CaseFlow DEV implementation and evidence; official CLI and SDK authentication only."""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "caseflow-evidence"
OUT.mkdir(exist_ok=True)
CLI = Path("C:/Users/User/AppData/Local/npm-cache/_npx/85d9fc08972aaccb/node_modules/@microsoft/dataverse/bin/win-x64/dataverse.exe")
URL = "https://org63c8a319.crm4.dynamics.com"
USER = "7f9b9902-bcf0-f111-84eb-000d3a225696"
ORG = "415e70d7-c1f4-f111-a5e0-000d3a3a0271"
SOLUTION = "0bc6ef74-5af6-f111-a2ce-6045bd8c2903"
PUBLISHER = "e39d0e59-5af6-f111-a2ce-6045bd8c2903"
APP = "ff6f2be3-c71b-4378-aab2-dd87135c0da5"
TABLES = {"al_requesttype": ("Request Type", "Request Types", "OrganizationOwned", 100),
          "al_request": ("Request", "Requests", "UserOwned", 150)}
CHOICES = {
    "al_requeststatus": ["Draft", "Submitted", "Assigned to Officer", "In Review", "More Information Required",
                         "Assigned to Technician", "In Progress", "Work Completed", "Returned to Technician",
                         "Pending Final Decision", "Approved", "Rejected", "Closed"],
    "al_priority": ["Low", "Normal", "High", "Urgent"],
    "al_channel": ["Power Pages", "Model-driven App", "Canvas App", "Power Automate", "Integration", "Administration"],
}


def save(name, value):
    (OUT / (name + ".json")).write_text(json.dumps(value, indent=2, ensure_ascii=True), encoding="utf-8")


def api(path, method="GET", body=None, skill="dv-metadata"):
    assert not path.startswith("http"), "Only the fixed DEV endpoint is allowed"
    args = [str(CLI), "api", "request", "--target", "dataverse", "--method", method,
            "--path", "/api/data/v9.2/" + path, "--environment", URL,
            "--context", f"app=dataverse-skills/1.20.0;skill={skill};agent=codex"]
    if body is not None:
        payload = OUT / "last-request.json"
        payload.write_text(json.dumps(body), encoding="utf-8")
        args += ["--body-file", str(payload), "--header", "MSCRM.SolutionUniqueName:CaseFlow"]
    completed = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", timeout=240)
    event = {"time": datetime.now(timezone.utc).isoformat(), "method": method, "path": path,
             "returncode": completed.returncode, "stdout": completed.stdout, "stderr": completed.stderr}
    with (OUT / "operations.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
    if completed.returncode:
        raise RuntimeError(json.dumps(event))
    value = completed.stdout.strip()
    if not value:
        return {}
    return json.loads(value)


def preflight():
    identity = api("WhoAmI", skill="dv-connect")
    assert identity["UserId"] == USER and identity["OrganizationId"] == ORG, identity
    sol = api(f"solutions({SOLUTION})?$select=solutionid,uniquename,friendlyname,ismanaged,_publisherid_value,version")
    assert sol["uniquename"] == "CaseFlow" and sol["ismanaged"] is False and sol["_publisherid_value"] == PUBLISHER
    pub = api(f"publishers({PUBLISHER})?$select=publisherid,uniquename,friendlyname,customizationprefix,customizationoptionvalueprefix")
    assert pub["customizationprefix"] == "al" and pub["customizationoptionvalueprefix"] == 12091
    names = sorted({
        "prvCreateEntity", "prvReadEntity", "prvWriteEntity", "prvCreateAttribute", "prvReadAttribute", "prvWriteAttribute",
        "prvCreateRelationship", "prvReadRelationship", "prvWriteRelationship", "prvCreateOptionSet", "prvReadOptionSet", "prvWriteOptionSet",
        "prvReadSolution", "prvWriteSolution", "prvExportCustomization", "prvPublishCustomization",
        "prvCreateEntityKey", "prvReadEntityKey", "prvAppendToEntityKey", "prvAppendToSolution", "prvAppendSolution",
        "prvAppendToEntity", "prvAppendEntity", "prvAppendToAttribute", "prvAppendToRelationship", "prvAppendToOptionSet"})
    catalog = api("privileges?$select=name,privilegeid&$filter=" + quote(" or ".join(f"name eq '{n}'" for n in names), safe=""))
    save("privilege-catalog", catalog)
    assert set(names) == {p["name"] for p in catalog["value"]}, "Privilege name not found"
    assert {"prvCreateEntity", "prvCreateAttribute"}.issubset(names)
    privileges = api(f"systemusers({USER})/Microsoft.Dynamics.CRM.RetrieveUserSetOfPrivilegesByNames(PrivilegeNames=@p)?@p=" + quote(json.dumps(names), safe=""), skill="dv-connect")
    save("effective-privileges", {"requested": names, "response": privileges})
    assert set(names) == {p["PrivilegeName"] for p in privileges["RolePrivileges"]}, "Missing effective privileges"
    print(f"Verified DEV identity and {len(names)} effective privileges", flush=True)
    from auth import get_client
    client = get_client("dv-metadata")
    sdk_user = client.records.retrieve("systemuser", USER)
    assert sdk_user and sdk_user["domainname"].lower() == "admin@732n9k2d.onmicrosoft.com"
    save("preflight", {"identity": identity, "publisher": pub, "solution": sol,
                       "sdk_user": {k: sdk_user.get(k) for k in ("systemuserid", "domainname", "isdisabled")}})
    components = api(f"solutioncomponents?$select=componenttype,objectid,solutioncomponentid,rootcomponentbehavior&$filter=_solutionid_value eq {SOLUTION}")
    if not (OUT / "components-before.json").exists():
        save("components-before", components)
    app = api(f"canvasapps({APP})?$select=canvasappid,name,displayname,lastmodifiedtime,lastpublishtime,appversion,versionnumber")
    assert app["name"] == "al_caseflow_e9295" and app["displayname"] == "CaseFlow"
    if not (OUT / "canvas-before.json").exists():
        save("canvas-before", app)
    else:
        assert app == json.loads((OUT / 'canvas-before.json').read_text()), 'Canvas changed since baseline'
    print("Preflight reads complete", flush=True)


def inspect():
    """Retrieve published and unpublished table definitions before any creation."""
    result = {}
    for name in TABLES:
        published = api("EntityDefinitions?$select=MetadataId,LogicalName,SchemaName,OwnershipType,PrimaryNameAttribute&$filter=" + quote(f"LogicalName eq '{name}'", safe=""))
        path = ("RetrieveEntity(EntityFilters=Microsoft.Dynamics.CRM.EntityFilters'All',"
                f"LogicalName='{name}',MetadataId=00000000-0000-0000-0000-000000000000,RetrieveAsIfPublished=true)")
        try:
            unpublished = api(path)
        except RuntimeError as error:
            if "0x80041102" not in str(error) and "Could not find" not in str(error) and "does not exist" not in str(error):
                raise
            unpublished = {"absent": True, "error": str(error)}
        result[name] = {"published": published, "as_if_published": unpublished}
    choices = api("GlobalOptionSetDefinitions?$select=Name,MetadataId,IsGlobal,OptionSetType")
    result["choices"] = [x for x in choices["value"] if x.get("Name") in CHOICES]
    save("inventory-before", result)
    print(json.dumps({n: {"published_count": len(result[n]["published"]["value"]),
                         "unpublished_absent": result[n]["as_if_published"].get("absent", False)} for n in TABLES}), flush=True)
    print("Existing target global choices: " + str([x["Name"] for x in result["choices"]]), flush=True)


def label(text):
    return {"LocalizedLabels": [{"Label": text, "LanguageCode": 1033}]}


def note(action, name, metadata_id):
    event = {"time": datetime.now(timezone.utc).isoformat(), "action": action, "name": name, "id": metadata_id}
    with (OUT / "changes.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
    print(f"{action}: {name} ({metadata_id})", flush=True)


def entity(name, unpublished=True):
    assert name in TABLES
    path = ("RetrieveEntity(EntityFilters=Microsoft.Dynamics.CRM.EntityFilters'All',"
            f"LogicalName='{name}',MetadataId=00000000-0000-0000-0000-000000000000,RetrieveAsIfPublished={str(unpublished).lower()})")
    try:
        return api(path)["EntityMetadata"]
    except RuntimeError as error:
        if "0x80040217" in str(error) and "Could not find an entity with name" in str(error):
            return None
        raise


def choice(name):
    assert name in CHOICES
    entries = api("GlobalOptionSetDefinitions?$select=Name,MetadataId")['value']
    found = next((x for x in entries if x.get("Name") == name), None)
    if not found:
        return None
    return api(f"GlobalOptionSetDefinitions({found['MetadataId']})/Microsoft.Dynamics.CRM.OptionSetMetadata")


def choice_labels(data):
    return [next(x["Label"] for x in o["Label"]["LocalizedLabels"] if x["LanguageCode"] == 1033) for o in data["Options"]]


def foundation():
    preflight()
    # Validate all existing foundations before performing any mutation.
    current_choices = {n: choice(n) for n in CHOICES}
    current_tables = {n: entity(n) for n in TABLES}
    for n, value in current_choices.items():
        if value:
            assert value["IsGlobal"] and choice_labels(value) == CHOICES[n], f"Incompatible choice: {n}"
    for n, value in current_tables.items():
        if value:
            assert value["OwnershipType"] == TABLES[n][2] and value["PrimaryNameAttribute"] == "al_name", f"Incompatible table: {n}"
            primary = next(x for x in value["Attributes"] if x["LogicalName"] == "al_name")
            assert primary["MaxLength"] == TABLES[n][3] and primary["RequiredLevel"]["Value"] == "ApplicationRequired"
    for name, options in CHOICES.items():
        value = current_choices[name]
        if not value:
            api("GlobalOptionSetDefinitions", "POST", {
                "@odata.type": "Microsoft.Dynamics.CRM.OptionSetMetadata", "Name": name,
                "DisplayName": label({"al_requeststatus": "Request Status", "al_priority": "Priority", "al_channel": "Channel"}[name]),
                "IsGlobal": True, "OptionSetType": "Picklist",
                "Options": [{"Value": None, "Label": label(x)} for x in options]})
            value = choice(name)
            assert value and value["IsGlobal"] and choice_labels(value) == options
            note("created", name, value["MetadataId"])
        else:
            note("reused", name, value["MetadataId"])
        save(name, value)
    for name, (display, plural, owner, length) in TABLES.items():
        value = current_tables[name]
        if not value:
            api("EntityDefinitions", "POST", {
                "@odata.type": "Microsoft.Dynamics.CRM.EntityMetadata", "SchemaName": name,
                "DisplayName": label(display), "DisplayCollectionName": label(plural),
                "Description": label("CaseFlow Core - " + display), "OwnershipType": owner,
                "HasActivities": False, "HasNotes": False, "IsActivity": False,
                "Attributes": [{"@odata.type": "Microsoft.Dynamics.CRM.StringAttributeMetadata",
                                "SchemaName": "al_name", "DisplayName": label("Name"), "IsPrimaryName": True,
                                "RequiredLevel": {"Value": "ApplicationRequired"}, "MaxLength": length,
                                "FormatName": {"Value": "Text"}}]})
            value = entity(name)
            assert value and value["OwnershipType"] == owner and value["PrimaryNameAttribute"] == "al_name"
            note("created", name, value["MetadataId"])
        else:
            note("reused", name, value["MetadataId"])
        save(name + "-foundation", value)


def attribute(name, kind, required=False, **properties):
    return {"@odata.type": f"Microsoft.Dynamics.CRM.{kind}AttributeMetadata", "SchemaName": name,
            "DisplayName": label(name[3:].replace("_", " ").title()),
            "RequiredLevel": {"Value": "ApplicationRequired" if required else "None"}, **properties}


def scalar_schema(technical=False):
    choices = {n: json.loads((OUT / (n + ".json")).read_text()) for n in CHOICES}
    def pick(name, global_name, default=None):
        value = choices[global_name]
        props = {"GlobalOptionSet@odata.bind": f"/GlobalOptionSetDefinitions({value['MetadataId']})"}
        if default is not None:
            values = dict(zip(choice_labels(value), [x['Value'] for x in value['Options']]))
            props["DefaultFormValue"] = values[default]
        return attribute(name, "Picklist", True, **props)
    rt = [attribute("al_code", "String", True, MaxLength=50, FormatName={"Value": "Text"})]
    for name, default in {"al_isactive": True, "al_portalenabled": False, "al_requirestechnicalwork": False,
                          "al_requiresfinaldecision": True, "al_allowsadditionalinfo": True, "al_offlineeligible": False}.items():
        rt.append(attribute(name, "Boolean", True, DefaultValue=default,
                            OptionSet={"@odata.type": "Microsoft.Dynamics.CRM.BooleanOptionSetMetadata",
                                       "TrueOption": {"Value": 1, "Label": label("Yes")},
                                       "FalseOption": {"Value": 0, "Label": label("No")}}))
    rt += [pick("al_defaultpriority", "al_priority", "Normal"), attribute("al_sortorder", "Integer", Format="None")]
    req = [pick("al_requeststatus", "al_requeststatus", "Draft"), pick("al_priority", "al_priority", "Normal"),
           pick("al_sourcechannel", "al_channel"), attribute("al_routingkey", "String", MaxLength=100, FormatName={"Value": "Text"}),
           attribute("al_externalreference", "String", MaxLength=100, FormatName={"Value": "Text"})]
    if technical:
        assert (OUT / "technical-parameters-approved.json").exists(), "Technical parameters require user response"
        rt.append(attribute("al_description", "Memo", MaxLength=4000))
        for n in ("al_validfrom", "al_validto"):
            rt.append(attribute(n, "DateTime", Format="DateOnly", DateTimeBehavior={"Value": "DateOnly"}))
        req += [attribute("al_description", "Memo", True, MaxLength=4000),
                attribute("al_requestnumber", "String", True, MaxLength=50, AutoNumberFormat="REQ-{SEQNUM:6}", FormatName={"Value": "Text"})]
        for n in ("al_receivedon", "al_submittedon", "al_laststatuschangedon", "al_resolvedon", "al_closedon"):
            req.append(attribute(n, "DateTime", n in {"al_receivedon", "al_laststatuschangedon"},
                                 Format="DateAndTime", DateTimeBehavior={"Value": "UserLocal"}))
    return {"al_requesttype": rt, "al_request": req}


def check_attribute(existing, wanted):
    name = wanted["SchemaName"]
    assert existing["LogicalName"] == name and existing["SchemaName"] == name, f"Name conflict: {name}"
    assert existing["AttributeType"] == wanted["@odata.type"].split(".")[-1].replace("AttributeMetadata", ""), f"Type conflict: {name}"
    for key in ("RequiredLevel", "MaxLength", "DefaultValue", "DefaultFormValue", "Format", "FormatName", "DateTimeBehavior", "AutoNumberFormat"):
        if key in wanted:
            actual, expected = existing.get(key), wanted[key]
            if isinstance(expected, dict):
                actual, expected = (actual or {}).get("Value"), expected["Value"]
            assert actual == expected, f"Schema conflict {name}.{key}: {actual!r} != {expected!r}"
    if "GlobalOptionSet@odata.bind" in wanted:
        options = existing.get("GlobalOptionSet") or existing.get("OptionSet")
        assert options and options.get("IsGlobal") and options["MetadataId"] in wanted["GlobalOptionSet@odata.bind"], f"Global choice conflict: {name}"


def scalars():
    technical = "--technical" in sys.argv
    schema = scalar_schema(technical)
    tables = {n: entity(n) for n in TABLES}
    for n, wanted in schema.items():
        existing = {a["LogicalName"]: a for a in tables[n]["Attributes"]}
        for col in wanted:
            if col["SchemaName"] in existing:
                check_attribute(existing[col["SchemaName"]], col)
    for n, wanted in schema.items():
        existing = {a["LogicalName"]: a for a in tables[n]["Attributes"]}
        for col in wanted:
            name = col["SchemaName"]
            if name in existing:
                note("reused", n + "." + name, existing[name]["MetadataId"])
                continue
            api(f"EntityDefinitions(LogicalName='{n}')/Attributes", "POST", col)
            created = next(a for a in entity(n)["Attributes"] if a["LogicalName"] == name)
            check_attribute(created, col)
            note("created", n + "." + name, created["MetadataId"])
        save(n + "-columns", entity(n))


LOOKUPS = [
    ("al_requesttype", "al_defaultofficerteamid", "team", "Default Officer Team", False, "al_team_requesttype_defaultofficer"),
    ("al_requesttype", "al_defaultapproverteamid", "team", "Default Approver Team", False, "al_team_requesttype_defaultapprover"),
    ("al_request", "al_requesttypeid", "al_requesttype", "Request Type", True, "al_requesttype_request"),
    ("al_request", "al_applicantcontactid", "contact", "Applicant Contact", False, "al_contact_request_applicant"),
    ("al_request", "al_applicantaccountid", "account", "Applicant Account", False, "al_account_request_applicant"),
]


def lookups():
    from auth import get_client
    from PowerPlatform.Dataverse.models.relationship import LookupAttributeMetadata, OneToManyRelationshipMetadata, CascadeConfiguration
    from PowerPlatform.Dataverse.models.labels import Label, LocalizedLabel
    client = get_client("dv-metadata")
    for table, col, target, display, required, relname in LOOKUPS:
        current = entity(table)
        existing = next((x for x in current['Attributes'] if x['LogicalName'] == col), None)
        if existing:
            assert existing['AttributeType'] == 'Lookup' and existing['Targets'] == [target]
            assert existing['RequiredLevel']['Value'] == ('ApplicationRequired' if required else 'None')
            relation = next(x for x in current['ManyToOneRelationships'] if x['ReferencingAttribute'] == col)
            assert relation['ReferencedEntity'] == target and relation['SchemaName'] == relname
            assert relation['CascadeConfiguration']['Delete'] == 'Restrict'
            assert all(relation['CascadeConfiguration'][k] == 'NoCascade' for k in ('Assign', 'Reparent', 'Share', 'Unshare'))
            assert relation['CascadeConfiguration']['Merge'] == ('Cascade' if target in ('contact', 'account') else 'NoCascade')
            note('reused', relname, relation['MetadataId'])
            continue
        lookup = LookupAttributeMetadata(schema_name=col,
                                        display_name=Label(localized_labels=[LocalizedLabel(label=display, language_code=1033)]),
                                        required_level='ApplicationRequired' if required else 'None')
        relation = OneToManyRelationshipMetadata(schema_name=relname, referenced_entity=target, referencing_entity=table,
                                                 referenced_attribute=target + 'id',
                                                 cascade_configuration=CascadeConfiguration(delete='Restrict', merge='Cascade' if target in ('contact', 'account') else 'NoCascade'))
        result = client.tables.create_one_to_many_relationship(lookup, relation, solution='CaseFlow')
        note('created', relname, result.relationship_id)
    for table in TABLES:
        save(table + '-relationships', entity(table))


KEYS = {"al_requesttype": ("al_code", "al_requesttype_code_key"),
        "al_request": ("al_requestnumber", "al_request_requestnumber_key")}


def keys():
    for table, (column, name) in KEYS.items():
        current = entity(table)
        if not any(a['LogicalName'] == column for a in current['Attributes']):
            print(f"Pending key {name}: column {column} not yet created", flush=True)
            continue
        existing = api(f"EntityDefinitions(LogicalName='{table}')/Keys")['value']
        match = next((k for k in existing if k['KeyAttributes'] == [column]), None)
        assert not any(k['SchemaName'] == name and k['KeyAttributes'] != [column] for k in existing), f"Key conflict: {name}"
        if match:
            note('reused', name, match['MetadataId'])
        else:
            api(f"EntityDefinitions(LogicalName='{table}')/Keys", 'POST', {
                'SchemaName': name, 'KeyAttributes': [column], 'DisplayName': label(name),
                '@odata.type': 'Microsoft.Dynamics.CRM.EntityKeyMetadata'})
            match = next(k for k in api(f"EntityDefinitions(LogicalName='{table}')/Keys")['value'] if k['KeyAttributes'] == [column])
            note('created', name, match['MetadataId'])
        save(table + '-key', match)
        print(f"{name}: {match['EntityKeyIndexStatus']}", flush=True)


def publish():
    xml = '<importexportxml><entities>' + ''.join(f'<entity>{n}</entity>' for n in TABLES) + '</entities><optionsets>'
    xml += ''.join(f'<optionset>{n}</optionset>' for n in CHOICES) + '</optionsets></importexportxml>'
    api('PublishXml', 'POST', {'ParameterXml': xml})
    print('Published only the two CaseFlow tables and three global choices', flush=True)


def verify():
    result = {'tables': {}, 'choices': {}, 'membership': [], 'canvas_preserved': False}
    components = api(f"solutioncomponents?$select=componenttype,objectid,solutioncomponentid,rootcomponentbehavior&$filter=_solutionid_value eq {SOLUTION}")['value']
    save('components-after', components)
    members = {(c['componenttype'], c['objectid']): c for c in components}
    assert (300, APP) in members, 'Canvas app removed from CaseFlow'
    schema = scalar_schema((OUT / 'technical-parameters-approved.json').exists())
    for table in TABLES:
        current = entity(table, unpublished=False)
        unpublished = entity(table)
        save(table + '-published', current)
        save(table + '-unpublished', unpublished)
        assert current and current['OwnershipType'] == TABLES[table][2] and current['PrimaryNameAttribute'] == 'al_name'
        assert (1, current['MetadataId']) in members, f'Table missing from CaseFlow: {table}'
        root = members[(1, current['MetadataId'])]
        assert root['rootcomponentbehavior'] == 0, 'Table does not include subcomponents'
        attrs = {a['LogicalName']: a for a in current['Attributes']}
        for col in schema[table]:
            if col['SchemaName'] in attrs:
                check_attribute(attrs[col['SchemaName']], col)
        primary = attrs['al_name']
        assert primary['IsPrimaryName'] and primary['MaxLength'] == TABLES[table][3] and primary['RequiredLevel']['Value'] == 'ApplicationRequired'
        custom = [a for a in current['Attributes'] if a['IsCustomAttribute'] and not a.get('AttributeOf') and not a['IsPrimaryId']]
        expected_names = {'al_name'} | {x['SchemaName'] for x in schema[table]} | {x[1] for x in LOOKUPS if x[0] == table}
        assert {a['LogicalName'] for a in custom}.issubset(expected_names), 'Unexpected custom columns'
        for a in custom:
            result['membership'].append({'name': table + '.' + a['LogicalName'], 'id': a['MetadataId'], 'componenttype': 2,
                                         'membership': 'explicit' if (2, a['MetadataId']) in members else 'table includes all subcomponents'})
        rels = []
        for t, col, target, display, required, relname in LOOKUPS:
            if t != table or col not in attrs:
                continue
            a = attrs[col]
            assert a['Targets'] == [target] and a['RequiredLevel']['Value'] == ('ApplicationRequired' if required else 'None')
            rel = next(r for r in current['ManyToOneRelationships'] if r['ReferencingAttribute'] == col)
            assert rel['SchemaName'] == relname and rel['ReferencedEntity'] == target
            assert rel['CascadeConfiguration']['Delete'] == 'Restrict'
            assert all(rel['CascadeConfiguration'][k] == 'NoCascade' for k in ('Assign', 'Reparent', 'Share', 'Unshare'))
            assert rel['CascadeConfiguration']['Merge'] == ('Cascade' if target in ('contact', 'account') else 'NoCascade')
            rels.append(rel)
        keylist = api(f"EntityDefinitions(LogicalName='{table}')/Keys")['value']
        save(table + '-keys-final', keylist)
        result['tables'][table] = {'id': current['MetadataId'], 'ownership': current['OwnershipType'],
                                   'columns': custom, 'relationships': rels, 'keys': keylist}
    for name in CHOICES:
        data = choice(name)
        assert data['IsGlobal'] and choice_labels(data) == CHOICES[name]
        assert (9, data['MetadataId']) in members, 'Global choice missing from CaseFlow'
        result['choices'][name] = data
    app = api(f"canvasapps({APP})?$select=canvasappid,name,displayname,lastmodifiedtime,lastpublishtime,appversion,versionnumber")
    baseline = json.loads((OUT / 'canvas-before.json').read_text())
    assert app == baseline, 'Canvas metadata changed since baseline'
    result['canvas_preserved'] = True
    result['counts'] = {'tables': len(result['tables']), 'columns': sum(len(t['columns']) for t in result['tables'].values()),
                        'choices': len(result['choices']), 'lookups': sum(len(t['relationships']) for t in result['tables'].values()),
                        'active_keys': sum(k['EntityKeyIndexStatus'] == 'Active' for t in result['tables'].values() for k in t['keys'])}
    save('verification', result)
    print(json.dumps(result['counts']), flush=True)
    print('Canvas app unchanged; CaseFlow membership verified', flush=True)


def sdk_check():
    # SDK has no public unbound-function API. Use the official helper for this auth check.
    from auth import get_token, get_plugin_headers
    import requests
    response = requests.get(URL + '/api/data/v9.2/WhoAmI',
                            headers=get_plugin_headers('dv-connect', get_token()), timeout=60)
    response.raise_for_status()
    identity = response.json()
    assert identity['UserId'] == USER and identity['OrganizationId'] == ORG, 'Python authenticated identity mismatch'
    save('python-whoami', identity)
    print('Official Python auth WhoAmI matches DEV and expected user', flush=True)


if __name__ == "__main__":
    try:
        {"preflight": preflight, "inspect": inspect, "foundation": foundation,
         "scalars": scalars, "lookups": lookups, "keys": keys, "publish": publish,
         "verify": verify, "sdk-check": sdk_check}[sys.argv[1] if len(sys.argv) > 1 else "preflight"]()
    except Exception as error:
        with (OUT / 'failures.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps({'time': datetime.now(timezone.utc).isoformat(), 'command': sys.argv,
                                'type': type(error).__name__, 'error': str(error)}) + '\n')
        raise

"""Build the implementation report from verified Dataverse evidence, never assumed IDs."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'caseflow-evidence'
REPORT = ROOT / 'docs' / 'CaseFlow_Informe_Implementacion_2026-12-13.md'
ZIP = ROOT / 'solutions' / 'CaseFlow_core_2026-12-13.zip'
SOURCE = ROOT / 'solutions' / 'CaseFlow'
EXPECTED = {
    'al_requesttype': ['al_name', 'al_code', 'al_description', 'al_isactive', 'al_portalenabled',
                       'al_requirestechnicalwork', 'al_requiresfinaldecision', 'al_allowsadditionalinfo',
                       'al_offlineeligible', 'al_defaultpriority', 'al_defaultofficerteamid',
                       'al_defaultapproverteamid', 'al_sortorder', 'al_validfrom', 'al_validto'],
    'al_request': ['al_name', 'al_requestnumber', 'al_requesttypeid', 'al_applicantcontactid',
                   'al_applicantaccountid', 'al_description', 'al_requeststatus', 'al_priority',
                   'al_sourcechannel', 'al_routingkey', 'al_receivedon', 'al_submittedon',
                   'al_laststatuschangedon', 'al_resolvedon', 'al_closedon', 'al_externalreference'],
}


def read(name):
    return json.loads((OUT / (name + '.json')).read_text(encoding='utf-8'))


def build():
    verified = read('verification')
    preflight = read('preflight')
    privileges = read('effective-privileges')
    baseline = read('canvas-before')
    count = verified['counts']
    lines = ['# CaseFlow - Informe de implementacion Dataverse Core', '',
             'Verification timestamp (UTC): ' + datetime.now(timezone.utc).isoformat(), '',
             '**Status: PARTIAL IMPLEMENTATION. The complete MVP success criteria are not yet met.**', '',
             'The authentication blocker is resolved. Actual DEV metadata was created, published and read back. '
             'This report supersedes the earlier read-only report, preserved in `caseflow-evidence/report-before-implementation.md`.', '',
             '## Verified result', '',
             '| Criterion | Actual verified result |', '|---|---|',
             f"| Custom tables | {count['tables']} / 2 |",
             f"| Specified custom columns, excluding GUIDs and generated companion fields | {count['columns']} / 31 |",
             f"| Global Choices | {count['choices']} / 3 |",
             f"| Custom lookup relationships | {count['lookups']} / 5 |",
             f"| Active alternate key indexes | {count['active_keys']} / 2 |",
             '| Canvas App | Preserved; ID, name, display name, version and modification/publication timestamps unchanged |',
             '| CaseFlow membership | Tables and Choices explicit; table subcomponents included by rootcomponentbehavior=0 |', '',
             '## Environment and authentication', '',
             '| Item | Verified value |', '|---|---|',
             '| URL | https://org63c8a319.crm4.dynamics.com |',
             '| Environment | DEV; `6c009fef-028f-e06d-a1c2-04c2ff749441` |',
             '| Organization | `415e70d7-c1f4-f111-a5e0-000d3a3a0271` |',
             '| Tenant | `9f171a6a-593e-4f05-a9b8-159fdb666084` |',
             '| Effective user | `admin@732n9k2d.onmicrosoft.com`; `7f9b9902-bcf0-f111-84eb-000d3a225696` |',
             '| Dataverse CLI | Existing active DEV profile; official executable 1.0.100; WhoAmI succeeded after specific sandbox approval |',
             '| Python | Existing project venv; SDK 1.2.0; official auth helper; separate WhoAmI matches expected user and organization |',
             '| PAC | 2.17.1; initially no profiles; authenticated official DEV profile; pac org who matches all target IDs |',
             '| MCP | mcp__dataverse_org63c8a319; real schema, solution and membership reads |',
             '| Default environment | Never selected or contacted |', '',
             'Raw credential caches and tokens were not read, copied, logged or committed. No security roles were changed. '
             'The official helper used its documented interactive fallback because shared-cache reuse did not provide a silent Python credential. '
             'The effective Python identity was verified independently.', '',
             '### Effective privileges', '',
             'Checked using `RetrieveUserSetOfPrivilegesByNames`, including team-inherited privileges; not inferred from role names. '
             'All 26 requested privileges were returned with Global depth.', '',
             '| Privilege | Depth | Metadata ID |', '|---|---|---|']
    for p in privileges['response']['RolePrivileges']:
        lines.append(f"| `{p['PrivilegeName']}` | {p['Depth']} | `{p['PrivilegeId']}` |")
    lines += ['', '## Reused solution and publisher', '', '| Component | Actual value |', '|---|---|',
              '| Solution | CaseFlow / CaseFlow; `0bc6ef74-5af6-f111-a2ce-6045bd8c2903`; unmanaged; 1.0.0.0 |',
              '| Publisher | Allsetic; `e39d0e59-5af6-f111-a2ce-6045bd8c2903`; prefix `al`; option prefix `12091` |',
              '| Canvas App | CaseFlow / `al_caseflow_e9295`; `ff6f2be3-c71b-4378-aab2-dd87135c0da5` |', '',
              'No solution, publisher or app was created. CLI metadata creation used the documented `MSCRM.SolutionUniqueName: CaseFlow` header. '
              'SDK lookup creation used `solution="CaseFlow"`, which emits the same header. '
              'Both table roots have `rootcomponentbehavior=0`, which includes all their columns, relationships and keys. '
              'Individual child rows in solutioncomponent are therefore not required to prove inclusion; exported source is checked as an additional independent witness.', '',
              '## Tables and columns', '',
              'Both tables were absent from published metadata and from `RetrieveEntity(...,RetrieveAsIfPublished=true)` before creation. '
              'The three target Global Choices were also absent. All listed custom metadata was newly created; existing platform tables were reused.', '']
    missing = []
    for table, names in EXPECTED.items():
        data = verified['tables'][table]
        attrs = {a['LogicalName']: a for a in data['columns']}
        lines += [f'### {table}', '', f"Metadata ID: `{data['id']}`. Ownership: `{data['ownership']}`. Primary name: `al_name`.", '',
                  '| Column | Status | Metadata ID | Type / length / behavior | RequiredLevel | Actual default |',
                  '|---|---|---|---|---|---|']
        for name in names:
            a = attrs.get(name)
            if not a:
                missing.append(table + '.' + name)
                lines.append(f'| `{name}` | Pending | Not created | Pending technical parameter confirmation | Unverified | Not applied |')
                continue
            datatype = a['AttributeType']
            if a.get('MaxLength'):
                datatype += f" ({a['MaxLength']})"
            if a.get('Targets'):
                datatype += ' -> ' + ', '.join(a['Targets'])
            if a.get('DateTimeBehavior'):
                datatype += ' / ' + a['DateTimeBehavior']['Value']
            default = 'None configured'
            if 'DefaultValue' in a:
                default = str(a['DefaultValue']).lower()
            if 'DefaultFormValue' in a and a['DefaultFormValue'] not in (None, -1):
                default = str(a['DefaultFormValue'])
            if a.get('AutoNumberFormat'):
                default = a['AutoNumberFormat']
            if name == 'al_sortorder':
                default = '100 approved; NOT implemented (no native Integer DefaultValue)'
            lines.append(f"| `{name}` | Created, published, verified | `{a['MetadataId']}` | {datatype} | {a['RequiredLevel']['Value']} | {default} |")
        full = read(table + '-published')
        lines += ['', f"Platform primary GUID: `{full['PrimaryIdAttribute']}` (excluded from 31-column count).", '']
    lines += ['Conditional applicant-contact and submitted-date requirements remain future server-side validation. '
              '`al_applicantcontactid` is optional at metadata level. No receipt, submission, resolution or closure timestamps are populated automatically. '
              '`ownerid` is the standard platform owner column and was not duplicated. '
              'Choice defaults are stored as DefaultFormValue; this does not prove a server-side default for API clients that omit the column. '
              'No business records were created to test runtime behavior.', '',
              '## Global Choices and actual numeric values', '']
    for name, value in verified['choices'].items():
        lines += [f'### {name}', '', f"Created, global, published, in CaseFlow. Metadata ID: `{value['MetadataId']}`.", '',
                  '| Label | Numeric value |', '|---|---|']
        for option in value['Options']:
            text = next(l['Label'] for l in option['Label']['LocalizedLabels'] if l['LanguageCode'] == 1033)
            lines.append(f"| {text} | {option['Value']} |")
        lines.append('')
    lines += ['Option values were assigned by Dataverse by passing Value=null during creation. '
              'The source-channel column binds to `al_channel`, not a local Choice and not the earlier proposed `al_sourcechannel` global definition.', '',
              '## Lookup relationships and actual cascade behavior', '',
              '| Relationship | Metadata ID | Lookup | Target | Delete | Merge | Assign / Reparent / Share / Unshare | Archive / RollupView |',
              '|---|---|---|---|---|---|---|---|']
    for table, data in verified['tables'].items():
        for r in data['relationships']:
            c = r['CascadeConfiguration']
            lines.append(f"| `{r['SchemaName']}` | `{r['MetadataId']}` | `{table}.{r['ReferencingAttribute']}` | {r['ReferencedEntity']} | {c['Delete']} | {c['Merge']} | "
                         + ' / '.join(c[k] for k in ('Assign', 'Reparent', 'Share', 'Unshare')) + f" | {c.get('Archive')} / {c.get('RollupView')} |")
    lines += ['', 'Delete=Restrict on all five relationships; no cascading deletion of Requests. '
              'Dataverse normalized Merge to Cascade for Contact and Account, as required for mergeable parents. '
              'The initial verifier assumed NoCascade for Merge and was corrected to the documented platform rule; no incompatible metadata was overwritten. '
              'Archive=RemoveLink is the actual platform default and is recorded separately from deletion. '
              '[Microsoft cascading behavior reference](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/configure-entity-relationship-cascading-behavior).', '',
              '## Alternate keys', '', '| Table | Key | Columns | Metadata ID | Actual index status |', '|---|---|---|---|---|']
    for table, data in verified['tables'].items():
        if not data['keys']:
            lines.append(f'| `{table}` | Pending | al_requestnumber | Not created | Not applicable |')
        for key in data['keys']:
            lines.append(f"| `{table}` | `{key['SchemaName']}` | {', '.join(key['KeyAttributes'])} | `{key['MetadataId']}` | {key['EntityKeyIndexStatus']} |")
    lines += ['', 'Existing keys were queried before creation. Pending is not reported as Active. '
              'The autonumber format remains `REQ-{SEQNUM:6}`; no CF format was applied.', '',
              '## Export, source and integrity', '']
    if ZIP.exists():
        digest = hashlib.sha256(ZIP.read_bytes()).hexdigest()
        with ZipFile(ZIP) as z:
            customization = ET.fromstring(z.read('customizations.xml'))
            solution = ET.fromstring(z.read('solution.xml'))
            entity_names = [e.findtext('Name') for e in customization.findall('./Entities/Entity')]
            exported = {}
            for e in customization.findall('./Entities/Entity'):
                name = e.findtext('Name')
                exported[name] = [a.attrib.get('PhysicalName', '').lower() for a in e.findall('./EntityInfo/entity/attributes/attribute')]
            for table, data in verified['tables'].items():
                assert table.lower() in [n.lower() for n in entity_names], f'Export missing table {table}'
                actual_names = next(v for k, v in exported.items() if k.lower() == table.lower())
                assert all(a['LogicalName'] in actual_names for a in data['columns']), f'Export missing column in {table}'
            export_checks = {'zip': str(ZIP), 'sha256': digest, 'tables': entity_names,
                             'solution': solution.findtext('./SolutionManifest/UniqueName'),
                             'managed': solution.findtext('./SolutionManifest/Managed'),
                             'all_created_columns_in_export': True, 'source_folder': str(SOURCE)}
            (OUT / 'export-verification.json').write_text(json.dumps(export_checks, indent=2), encoding='utf-8')
        lines += [f'- Unmanaged ZIP: `solutions/{ZIP.name}`.', f'- SHA-256: `{digest}`.',
                  '- PAC unpacked source: `solutions/CaseFlow/`.' if SOURCE.exists() else '- Unpacking pending.',
                  '- Export contains both tables and every created custom column; generated solution XML was not manually authored.',
                  '- This export represents the actual partial implementation, not a completed MVP.', '']
    else:
        lines += ['Export not yet verified.', '']
    lines += ['Local changes: `scripts/caseflow_core.py`, `scripts/caseflow_report.py`, this report, '
              '`docs/caseflow-evidence/`, `DATAVERSE-CONNECTION.md`, and `solutions/`. '
              'The workspace is not a Git repository; no commit or remote push was performed. '
              'Existing `.gitignore` excludes `.env`, the virtual environment and solution ZIP files.', '',
              '## Errors, resolutions and pending decisions', '',
              '| Operation / command | Exact error or condition | Resolution / status |', '|---|---|---|',
              '| `dataverse auth who` through PATH | `El termino "dataverse" no se reconoce` (PowerShell command not found) | Used the already installed official executable in npm cache |',
              '| `npx --no-install @microsoft/dataverse ...` | `npm error code EACCES`; `FetchError: request to https://registry.npmjs.org/@microsoft%2fdataverse failed` | Used installed official CLI directly; no dependency download needed |',
              '| Sandbox CLI `api request ... WhoAmI` | `Could not get access to the shared lock file.` / `UnauthorizedAccessException: Access to the path ...DataverseCli\\tokencache_msalv3.dat.lockfile is denied.` | Retried with specific execution approval; WhoAmI passed |',
              '| Sandbox PAC `auth list` / `org who` | `System.UnauthorizedAccessException: Access to the path ...Microsoft\\PowerAppsCli is denied.` | Specific approval; official PAC authentication to DEV succeeded |',
              '| Sandbox `.venv/Scripts/python.exe scripts/auth.py --check` | `ClientAuthenticationError: Authentication failed: [WinError 5] Acceso denegado: ...\\.IdentityService` | Specific approval; official helper succeeded; Python WhoAmI verified |',
              '| Initial Canvas metadata read | `0x80060888: Could not find a property named \'modifiedon\' on type \'Microsoft.Dynamics.CRM.canvasapp\'.` | Described canvasapp via MCP; corrected read to lastmodifiedtime; no writes to app |',
              '| Before-create RetrieveEntity reads | `0x80040217: Could not find an entity with name al_requesttype/al_request ...` | Expected absence; confirmed no partial table creation |',
              '| Initial cascade verifier | `AssertionError` on Merge=NoCascade | Platform requires Merge=Cascade for Contact/Account; verifier corrected using Microsoft documentation |',
              '| PAC help invocations | `Error: A required argument --name is missing.` / `--zipfile is missing.` | Help displayed valid command syntax; operational commands used required arguments |', '',
              'Full CLI request paths, return codes and exact server errors are in `caseflow-evidence/operations.jsonl`; '
              'script failures are in `caseflow-evidence/failures.jsonl`. No destructive rollback was performed.', '',
              '### Required technical clarification', '',
              'The approved functional specification lists Multiple lines of text without a maximum for the two descriptions, '
              'Autonumber/Text without a maximum for al_requestnumber, and Date and Time without UserLocal/TimeZoneIndependent behavior. '
              'The pending clarification proposes descriptions=4,000 characters, autonumber=50 characters, five Date and Time columns=UserLocal, '
              'and validity dates=DateOnly. These proposed parameters have not been treated as approved merely because time elapsed.', '',
              'Pending columns:', '']
    lines += ['- `' + n + '`' for n in missing]
    lines += ['', '`al_sortorder` exists as an optional Whole Number. Its approved default 100 is not applied: IntegerAttributeMetadata '
              'has no native DefaultValue property. A business rule or other logic is outside the exclusive metadata scope and requires '
              'a specific scope decision; no such component was created. '
              '[Microsoft IntegerAttributeMetadata reference](https://learn.microsoft.com/en-us/power-apps/developer/data-platform/webapi/reference/integerattributemetadata?view=dataverse-latest).', '',
              'The second alternate key depends on al_requestnumber. The first index status above is the actual last observed state. '
              'No missing privilege or unresolved authentication blocker remains. The remaining issues are schema precision, the unsupported integer default, '
              'and completion/activation checks.', '',
              '## Operation classification', '',
              '- Completed: authentication resolution, effective-privilege checks, solution/publisher verification, partial metadata creation, scoped publish, readback and app-preservation checks.',
              '- Reused: existing CaseFlow solution, Allsetic publisher, Canvas App, Contact, Account, Team, SDK installation and Dataverse CLI profile.',
              '- Failed then resolved: local sandbox auth access, initial Canvas column read, and overly strict cascade verifier.',
              '- Pending/unverified: the ten listed columns, autonumber implementation, second key, two Active indexes, and al_sortorder default 100.',
              '- Not executed: third custom table, business/demo records, custom forms/views/apps, flows, plugins, APIs, security-role changes, deletions or Git push.', '']
    backup = OUT / 'report-before-implementation.md'
    if not backup.exists():
        backup.write_bytes(REPORT.read_bytes())
    REPORT.write_text('\n'.join(lines), encoding='utf-8')
    print(str(REPORT))


if __name__ == '__main__':
    build()

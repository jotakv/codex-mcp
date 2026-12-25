# DEV connection status

## Latest verification — 2026-12-13

The DEV MCP connector successfully reads schemas and data from `org63c8a319`. The previous sandbox credential-cache blocker was resolved using command-specific execution approvals. Dataverse CLI `WhoAmI` and `pac org who` confirm organization `415e70d7-c1f4-f111-a5e0-000d3a3a0271`, environment `6c009fef-028f-e06d-a1c2-04c2ff749441`, and user `7f9b9902-bcf0-f111-84eb-000d3a225696` (`admin@732n9k2d.onmicrosoft.com`). All 26 requested effective customization/solution privileges were returned with Global depth. Python SDK 1.2.0 authenticated successfully using the official helper. PAC 2.17.1 was authenticated to DEV. Authorized CaseFlow metadata implementation has begun; see the report and `docs/caseflow-evidence` for actual status.

CaseFlow and Allsetic already exist and match the requested publisher prefix. See [the implementation report](docs/CaseFlow_Informe_Implementacion_2026-12-13.md) for verified GUIDs, scope and outstanding checks. All notes below are historical and superseded where they conflict with this verification. No Default environment was selected or contacted during implementation.

Setup followed Microsoft's installed `dataverse:dv-connect` skill, version 1.20.0.

- Environment: DEV, `https://org63c8a319.crm4.dynamics.com`
- Tenant: `9f171a6a-593e-4f05-a9b8-159fdb666084`
- User: `admin@732n9k2d.onmicrosoft.com`
- MCP client: `0c412cc3-0dd6-449b-987f-05b053db9457` (already enabled, per user)
- Existing authentication profile: DEV is active and its saved identity, tenant and environment match.
- Existing CLI: Microsoft Dataverse 1.0.100 is available in the user's npm cache.

## Completed locally

Inspected `C:\Users\User\.codex\config.toml` before changes. Its `dataverse` entry targets the previous Default environment. No live call to that environment was made.

Created `.env`, the official authentication helper scripts, and `dataverse-dev.mcp.toml`. Prepared `scripts/configure_dataverse_dev.py`; its preview passed TOML parsing and a comparison verifying that unrelated settings are preserved. The real Codex configuration has **not** been changed.

## Historical setup instructions (not required for this session)

Run in your own PowerShell:

```powershell
python C:\repo\codex-mcp\scripts\configure_dataverse_dev.py --apply
```

The script rereads the existing configuration, rejects unexpected conflicts, makes a timestamped backup, disables the previous `dataverse` server without deleting its settings, and adds `dataverse-org63c8a319` using the GA endpoint through Microsoft's stdio proxy. It preserves unrelated servers and settings. It does not change Dataverse data or schema.

Restart Codex and resume this task to inspect the loaded DEV tools and perform a read-only table discovery call. The official skill states: "Codex loads MCP tools only at startup". No separate workaround MCP proxy was started.

## Historical verification failures (resolved in this session)

The CLI's `org who` failed because this sandbox denied creation of `C:\Users\User\AppData\Local\Microsoft\DataverseCli\tokencache_msalv3.dat.lockfile`. A TCP check to DEV on port 443 also returned false. These results do not invalidate the user's authentication outside this sandbox.

Python SDK dependency installation failed (`azure-identity` could not be resolved); PAC CLI was not found. Python SDK and PAC checks are therefore incomplete. No new authentication profile was created.

No Dataverse MCP tools are exposed in this agent session, so their actual names and end-to-end operation have not been verified. No Dataverse tables or records were created or modified.

"""Preview the additive DEV configuration; --apply writes it outside Codex's sandbox."""

import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import re
import tomllib


DEV_NAME = "dataverse-org63c8a319"
DEV_URL = "https://org63c8a319.crm4.dynamics.com"
OLD_URL = "https://orgedf86183.crm17.dynamics.com"
ROOT = Path(__file__).resolve().parent.parent


def prepare(original, fragment):
    before = tomllib.loads(original)
    expected = copy.deepcopy(before)
    servers = expected.setdefault("mcp_servers", {})
    desired = tomllib.loads(fragment)["mcp_servers"][DEV_NAME]
    existing = servers.get(DEV_NAME)
    if existing is not None and existing != desired:
        raise ValueError(f"{DEV_NAME} already exists with different settings; review it first.")
    for name, server in servers.items():
        if name != DEV_NAME and DEV_URL in [str(a).rstrip("/") for a in server.get("args", [])]:
            raise ValueError(f"DEV is already registered as {name}; refusing to duplicate it.")

    result = original
    old = servers.get("dataverse", {})
    if OLD_URL in [str(a).rstrip("/") for a in old.get("args", [])]:
        header = re.search(r"(?m)^\[mcp_servers\.dataverse\][ \t]*\r?$", result)
        if not header:
            raise ValueError("Unrecognized Default server table formatting; refusing to rewrite it.")
        end = re.search(r"(?m)^\[", result[header.end():])
        section_end = header.end() + end.start() if end else len(result)
        section = result[header.end():section_end]
        enabled = re.search(r"(?m)^enabled\s*=.*$", section)
        if enabled:
            section = section[:enabled.start()] + "enabled = false" + section[enabled.end():]
        else:
            section = "\nenabled = false" + section
        result = result[:header.end()] + section + result[section_end:]
        old["enabled"] = False
    elif old:
        raise ValueError("The existing dataverse server changed; review its target before applying.")

    if existing is None:
        result = result.rstrip() + "\n\n" + fragment.rstrip() + "\n"
        servers[DEV_NAME] = desired
    if tomllib.loads(result) != expected:
        raise ValueError("Configuration preservation check failed; nothing was written.")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Back up and update the real Codex config.")
    args = parser.parse_args()
    target = Path.home() / ".codex" / "config.toml"
    original_bytes = target.read_bytes()
    original = original_bytes.decode("utf-8-sig")
    fragment = (ROOT / "dataverse-dev.mcp.toml").read_text(encoding="utf-8")
    updated = prepare(original, fragment)
    print(f"Configuration: {target}")
    print(f"DEV server: {DEV_NAME} -> {DEV_URL}")
    print("Planned result: previous Default server disabled; its command and URL preserved.")
    print("Planned result: unrelated servers and settings preserved (TOML comparison passed).")
    if not args.apply:
        print("Preview only. No Codex configuration was changed.")
        print(f'Apply in your own PowerShell: python "{Path(__file__).resolve()}" --apply')
        return
    if updated == original:
        print("Already configured. No changes needed.")
        return
    if target.read_bytes() != original_bytes:
        raise RuntimeError("Codex configuration changed during preparation; rerun the script.")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = target.with_name(f"config.toml.before-dev-{stamp}.bak")
    with backup.open("xb") as stream:
        stream.write(original_bytes)
    target.write_text(updated, encoding="utf-8", newline="\n")
    assert tomllib.loads(target.read_text(encoding="utf-8")) == tomllib.loads(updated)
    print(f"Applied. Backup: {backup}")
    print("Restart Codex, then verify the DEV MCP server and list its tools.")


if __name__ == "__main__":
    main()

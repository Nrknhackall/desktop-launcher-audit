"""Audit basic Freedesktop Desktop Entry files without executing launchers."""
from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from pathlib import Path

BOOLEAN_KEYS = {"Terminal", "Hidden", "NoDisplay", "DBusActivatable", "StartupNotify", "PrefersNonDefaultGPU"}
ACTION_GROUP_PREFIX = "Desktop Action "


def audit(text: str) -> list[str]:
    issues: list[str] = []
    groups: dict[str, dict[str, tuple[str, int]]] = {}
    current: str | None = None
    # The desktop-entry format uses physical newline characters as line
    # separators. Unicode separators can occur in UTF-8 values and are not
    # file line boundaries.
    raw_lines = re.split(r"\r\n|\n|\r", text) if text else []
    if text.endswith(("\r", "\n")):
        raw_lines.pop()
    for number, raw in enumerate(raw_lines, 1):
        line = raw.strip(" \t")
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            if not current:
                issues.append(f"line {number}: empty group name")
            elif current in groups:
                issues.append(f"line {number}: duplicate group {current!r}")
            else:
                groups[current] = {}
            continue
        if current is None:
            issues.append(f"line {number}: key appears before a group")
            continue
        if "=" not in raw:
            issues.append(f"line {number}: expected key=value")
            continue
        key, value = raw.split("=", 1)
        key, value = key.strip(" \t"), value.strip(" \t")
        if not key:
            issues.append(f"line {number}: key name is empty")
            continue
        if key in groups[current]:
            issues.append(f"line {number}: duplicate key {key!r} in [{current}]")
        else:
            groups[current][key] = (value, number)
    entry = groups.get("Desktop Entry")
    if entry is None:
        issues.append("file: missing [Desktop Entry] group")
        return issues
    for key in BOOLEAN_KEYS:
        if key in entry and entry[key][0].lower() not in {"true", "false"}:
            issues.append(f"line {entry[key][1]}: {key} must be true or false")
    for required in ("Type", "Name"):
        if required not in entry or not entry[required][0]:
            issues.append(f"[Desktop Entry]: missing non-empty {required}")
    kind = entry.get("Type", ("", 0))[0]
    dbus = entry.get("DBusActivatable", ("false", 0))[0].lower() == "true"
    if kind == "Application":
        if "Exec" not in entry and not dbus:
            issues.append("[Desktop Entry]: Application requires Exec unless DBusActivatable=true")
        if "Exec" in entry:
            command, line_number = entry["Exec"]
            try:
                if not shlex.split(command, posix=True):
                    issues.append(f"line {line_number}: Exec command is empty")
            except ValueError as exc:
                issues.append(f"line {line_number}: invalid Exec quoting ({exc})")
    elif kind == "Link":
        if "URL" not in entry or not entry["URL"][0]:
            issues.append("[Desktop Entry]: Link requires a non-empty URL")
    elif kind not in {"", "Directory"}:
        if "Type" in entry:
            issues.append(f"line {entry['Type'][1]}: unsupported Type {kind!r}")
    action_ids: list[str] = []
    if "Actions" in entry:
        actions_value, actions_line = entry["Actions"]
        if kind != "Application":
            issues.append(f"line {actions_line}: Actions is only valid for Type=Application")
        if actions_value:
            action_ids = actions_value.split(";")
            if action_ids[-1] == "":
                action_ids.pop()
            if any(not action_id for action_id in action_ids):
                issues.append(f"line {actions_line}: Actions contains an empty action identifier")
            if len(set(action_ids)) != len(action_ids):
                issues.append(f"line {actions_line}: Actions contains duplicate action identifiers")
            for action_id in action_ids:
                if action_id and f"{ACTION_GROUP_PREFIX}{action_id}" not in groups:
                    issues.append(f"line {actions_line}: Actions references missing action group '{ACTION_GROUP_PREFIX}{action_id}'")
    if "Categories" in entry and entry["Categories"][0] and not entry["Categories"][0].endswith(";"):
        issues.append(f"line {entry['Categories'][1]}: Categories must end with ';'")
    for group_name, values in groups.items():
        if group_name.startswith(ACTION_GROUP_PREFIX):
            if group_name[len(ACTION_GROUP_PREFIX):] not in action_ids:
                issues.append(f"[{group_name}]: action group '{group_name}' is not listed in Actions")
            if "Name" not in values or not values["Name"][0]:
                issues.append(f"[{group_name}]: action requires a non-empty Name")
            if "Exec" not in values:
                if not dbus:
                    issues.append(f"[{group_name}]: action requires Exec unless DBusActivatable=true")
            elif not values["Exec"][0]:
                issues.append(f"line {values['Exec'][1]}: Desktop Action Exec command is empty")
            else:
                try:
                    shlex.split(values["Exec"][0], posix=True)
                except ValueError as exc:
                    issues.append(f"line {values['Exec'][1]}: invalid Exec quoting ({exc})")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a Freedesktop .desktop file without running it")
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        text = args.file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    issues = audit(text)
    print(json.dumps({"issues": issues}, ensure_ascii=False, indent=2))
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())

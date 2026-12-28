# Desktop Launcher Audit

Check a Freedesktop `.desktop` launcher for its main group, required `Type`/`Name`, Type-specific `Exec` or `URL`, boolean values, category terminators, duplicate keys, and basic `Exec` quoting. Application commands are tokenized for syntax only and never executed.

```powershell
python desktop_launcher_audit.py example.desktop
```

Supports `Application`, `Link`, and `Directory` entries plus `Desktop Action` groups. Action identifiers are checked against the main `Actions` list; action `Exec` is required unless the main entry is `DBusActivatable=true`. Physical LF, CRLF, and CR line endings are recognized; Unicode separators inside UTF-8 values remain part of those values. Requires Python 3.10+ and the standard library only. Exit status is 0 when no issues are found, 1 when findings exist, and 2 when the file cannot be read.

Run tests with `python -m unittest discover -s tests -v`.

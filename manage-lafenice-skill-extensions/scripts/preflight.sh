#!/bin/sh
for exe in python3 python; do
    if command -v "$exe" >/dev/null 2>&1 &&
        "$exe" -I -B -X utf8 -c 'import sys,json; sys.exit(1) if sys.version_info < (3,10) else print(json.dumps({"status":"ok","executable":sys.executable,"version":sys.version.split()[0]}))' 2>/dev/null
    then
        exit 0
    fi
done
printf '%s\n' '{"status":"error","code":"PYTHON_UNAVAILABLE","fix":"Use the native file workflow in SKILL.md. No installation needed."}'
exit 1

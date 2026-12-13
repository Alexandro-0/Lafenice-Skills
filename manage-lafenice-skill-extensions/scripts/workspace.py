"""Local workspace discovery. No platform access or plugin execution."""
import json
import os
from pathlib import Path
import tempfile
import uuid

OFFICIAL = Path(__file__).resolve().parents[2]
DIRS = "personal plugins packages teams settings private registry history backups exports staging".split()


class Problem(Exception):
    def __init__(self, code, detail):
        self.code = code
        super().__init__(str(detail))


def require(ok, code, detail):
    if not ok:
        raise Problem(code, detail)


def read(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(data, dict), "FORMAT", path)
    return data


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
    try:
        name.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        require(read(name) == data, "VERIFY", path)
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


def checked(path):
    require(path.resolve() == path, "LINK", path)
    return path


def identity(data):
    require(data.get("schema_version") == 1, "FORMAT", "schema_version")
    value = data.get("workspace_id")
    require(isinstance(value, str) and str(uuid.UUID(value)) == value, "FORMAT", "workspace_id")
    return value


def locate(args):
    marker = checked(Path.home().resolve() / ".lafenice" / "skills-location.json")
    old = read(marker) if marker.exists() else None
    if old is not None:
        identity(old)
        require(isinstance(old.get("root"), str) and Path(old["root"]).is_absolute(),
                "FORMAT", marker)
    if args.home is not None:
        source, raw = "explicit", args.home
    elif "LAFENICE_HOME" in os.environ:
        source, raw = "environment", os.environ["LAFENICE_HOME"]
    elif old:
        source, raw = "location", old["root"]
    else:
        source, raw = "default", str(Path.home() / "LaFenice")
    require(Path(raw).is_absolute(), "ROOT", raw)
    root = Path(raw).resolve()
    base = checked(root / "skills")
    require(not (root / "workspace.json").exists() and
            not (base == OFFICIAL or OFFICIAL in base.parents or base in OFFICIAL.parents),
            "ROOT", root)
    desc = base / "workspace.json"
    previous = Path(old["root"]) / "skills" if old else None
    if args.action == "bind":
        require(source == "explicit", "ROOT", "bind requires --home")
    elif previous and previous != base and source != "explicit":
        raise Problem("CONFLICT", f"{previous} vs {base}")
    checked(desc)
    if not desc.exists():
        require(not old, "MISSING", f"{desc} (known: {previous})")
        require(args.action in ("init", "begin"), "MISSING", desc)
        require(not base.exists() or not any(base.iterdir()), "UNRECOGNIZED", base)
        # Exclusive creation prevents two first starts assigning different IDs.
        base.mkdir(parents=True, exist_ok=True)
        for folder in DIRS:
            (base / folder).mkdir()
        save(base / "settings" / "selection.json", {"disabled": [], "packages": {}})
        (base / "README.md").write_text(
            "LaFenice Skills\nBack up this directory. To reconnect, pass its parent "
            "to extensions.py bind --home with the UUID in workspace.json.\n", encoding="utf-8")
        save(desc, {"schema_version": 1, "workspace_id": str(uuid.uuid4()), "owner": "personal"})
    uid = identity(read(desc))
    for folder in DIRS:
        checked(base / folder)
    if args.action == "bind":
        require(uid == args.confirm_id, "CONFLICT", uid)
    elif old:
        require(old["workspace_id"] == uid and previous == base, "CONFLICT",
                f"expected {previous} {old['workspace_id']}, found {base} {uid}")
    if args.action == "bind" or (not old and source != "explicit" and args.action in ("init", "begin")):
        save(marker, {"schema_version": 1, "workspace_id": uid, "root": str(root)})
    return base, {"workspace_id": uid, "path": str(base), "source": source}

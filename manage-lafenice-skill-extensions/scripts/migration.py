"""Verified workspace copies. Never replace an existing destination."""
import os
from pathlib import Path
import tempfile
import uuid

from bundles import fingerprint, materialize, pack, tree, unpack, validate, sha
from catalog import scan
from learning import ledger, folder, verify, now
from workspace import DIRS, OFFICIAL, checked, identity, read, require, save

OMIT = {"registry", "exports", "backups", "staging", "history/writer.lock"}


def snapshot(base):
    files = tree(base, OMIT)
    validate(files)
    require("workspace.json" in files and "settings/selection.json" in files, "FORMAT", base)
    return files


def inspect_copy(path, files, reset=False):
    materialize(path, files)
    for directory in DIRS:
        (path / directory).mkdir(exist_ok=True)
    uid = identity(read(path / "workspace.json"))
    data = ledger(path)
    for rev, record in data["versions"].items():
        verify(folder(path, rev, record["name"]), record["hashes"])
    selection = path / "settings/selection.json"
    if reset:
        settings = read(selection)
        for config in settings["packages"].values():
            config["trusted"] = False
        save(selection, settings)
    index = scan(path)
    require(not index["errors"], "INVALID_WORKSPACE", index["errors"])
    return {"workspace_id": uid, "files": len(files), "sha256": fingerprint(files),
            "entries": sorted(index["entries"]), "revisions": len(data["versions"])}


def backup(base, args):
    files = snapshot(base)
    with tempfile.TemporaryDirectory(dir=base / "staging") as tmp:
        report = inspect_copy(Path(tmp), files)
    target = Path(args.destination) if args.destination else base / "backups"
    require(target.is_absolute(), "ROOT", target)
    target = target.resolve()
    require(target != OFFICIAL and OFFICIAL not in target.parents
            and (target == base / "backups" or (target != base and base not in target.parents)),
            "ROOT", target)
    report.update(pack(target / f"skills-{uuid.uuid4().hex}.zip", files, "backup"))
    archive = Path(report["archive"])
    kind = "local" if target == base / "backups" else "external"
    save(checked(base / "backups" / (kind + ".json")),
         {"archive": str(archive), "verified_at": now(), "size": archive.stat().st_size,
          "archive_sha256": sha(archive.read_bytes())})
    return report


def migrate(args, base=None):
    moving = args.action == "relocate"
    files = snapshot(base) if moving else unpack(args.input, "backup")
    require(not any(p.split("/")[0] in OMIT or p in OMIT for p in files), "FORMAT", "backup")
    if args.action == "verify":
        with tempfile.TemporaryDirectory() as tmp:
            return inspect_copy(Path(tmp), files)
    require(args.destination and Path(args.destination).is_absolute(), "ROOT", "destination")
    root = Path(args.destination).resolve()
    dest = checked(root / "skills")
    require(not dest.exists() and not (root / "workspace.json").exists(), "EXISTS", dest)
    require(OFFICIAL not in dest.parents and dest not in OFFICIAL.parents and dest != OFFICIAL
            and (not base or base not in dest.parents), "ROOT", dest)
    if "LAFENICE_HOME" in os.environ:
        configured = Path(os.environ["LAFENICE_HOME"])
        require(configured.is_absolute() and configured.resolve() == root, "ENV_CONFLICT", root)
    marker = checked(Path.home().resolve() / ".lafenice" / "skills-location.json")
    if not moving:
        require(args.trust == fingerprint(files), "TRUST_REQUIRED", "Verify personal backup digest")
        require(not marker.exists() or args.confirm_id == identity(read(marker)), "CONFLICT", marker)
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        candidate = Path(tmp) / "skills"
        report = inspect_copy(candidate, files, reset=not moving)
        require(not dest.exists(), "EXISTS", dest)
        candidate.rename(dest)
    reopened = scan(dest)
    require(sorted(reopened["entries"]) == report["entries"], "VERIFY", dest)
    save(dest / "registry/index.json", reopened)
    save(marker, {"root": str(root), "workspace_id": report["workspace_id"], "schema_version": 1})
    return dict(report, path=str(dest), trust_reset=not moving)

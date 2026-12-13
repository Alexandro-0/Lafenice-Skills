"""Read-only diagnostics, including the last index baseline and backup receipt."""
import os
from pathlib import Path
import sys

from bundles import sha
from sharing import problem
from workspace import OFFICIAL, checked, read, Problem

FIXES = {
    "MISSING": "Check the path or install the missing parent.",
    "MISSING_OFFICIAL": "Restore the listed official sibling skills.",
    "VERSION": "Select a parent within the declared bounds.",
    "VERSION_UNKNOWN": "Do not set package version bounds on an unversioned official skill.",
    "CYCLE": "Remove a circular extends edge.",
    "OUT_OF_SCOPE": "Confirm the Plugin name or alias and local binding.",
    "NO_TRIGGER": "Check --tag and --entry against the manifest.",
    "TRUST_CHANGED": "Inspect the changed package. Do not reuse its previous trust.",
    "UNTRUSTED_OR_INACTIVE": "Inspect the version before explicitly enabling it.",
    "DISABLED": "Check settings/selection.json.",
    "DUPLICATE": "Give each owned package a unique ID.",
    "CORRUPT": "Restore a verified earlier revision.",
    "CONFLICT": "Compare UUIDs and paths before using bind --home with --confirm-id.",
    "SETTINGS": "Restore settings/selection.json from a verified backup.",
    "ROOT": "Specify an absolute parent directory outside official skills.",
    "IO": "Check permissions, mounted drives and free space.",
}


def explain(reason):
    return FIXES.get(reason.partition(":")[0], "Check doctor, manifest and local settings.")


def baseline(base, index):
    cache = checked(base / "registry" / "index.json")
    old = {}
    state = "missing"
    if cache.exists():
        try:
            old = read(cache)
            state = "current" if old == index else "stale"
        except (OSError, ValueError, Problem):
            state = "invalid"
    before = old.get("official_hashes")
    after = index["official_hashes"]
    changes = {}
    if isinstance(before, dict):
        changes = {k: "removed" if k not in after else "added" if k not in before else "changed"
                   for k in sorted(set(before) | set(after)) if before.get(k) != after.get(k)}
    return {"index_state": state, "official_changes": changes}


def receipt(base, kind):
    path = checked(base / "backups" / (kind + ".json"))
    if not path.exists():
        return {"state": "not_recorded"}
    try:
        record = read(path)
        archive = Path(record["archive"])
        if not archive.is_file():
            state = "missing"
        elif archive.stat().st_size != record["size"] or archive.stat().st_size > 256 * 1024 * 1024:
            state = "changed"
        else:
            state = "verified" if sha(archive.read_bytes()) == record["archive_sha256"] else "changed"
        return dict(record, state=state)
    except (Problem, OSError, KeyError, TypeError, ValueError):
        return {"state": "unreadable"}


def diagnose(base, index, data):
    entries = index["entries"]
    issues = {name: reason for name in entries if (reason := problem(index, name))}
    issues.update(index["excluded"])
    settings = read(base / "settings" / "selection.json")
    for name, config in settings["packages"].items():
        if isinstance(config, dict) and config.get("trusted") is True and name not in entries:
            issues.setdefault(name + "@" + str(config.get("version")), "MISSING")
    latest = max((v["time"] for v in data["versions"].values()), default=None)
    backups = {k: receipt(base, k) for k in ("local", "external")}
    return {
        "schema_version": read(base / "workspace.json")["schema_version"],
        "python": sys.version.split()[0], "official_path": str(OFFICIAL),
        "access": {"read": os.access(base, os.R_OK),
                   "write": all(os.access(base / k, os.W_OK) for k in ("history", "registry", "staging"))},
        "counts": {s: sum(m["source"] == s for m in entries.values())
                   for s in ("personal", "plugins", "packages")},
        "versions": {n: m["version"] for n, m in entries.items() if n not in issues},
        "issues": {k: {"reason": v, "fix": explain(v)} for k, v in issues.items()},
        "latest_revision_at": latest, "backups": backups,
        "external_backup_verified": backups["external"]["state"] == "verified",
    }

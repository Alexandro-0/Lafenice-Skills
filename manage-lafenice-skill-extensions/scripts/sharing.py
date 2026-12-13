"""Public packages and local, user-confirmed activation."""
from pathlib import Path
import json
import re
import tempfile

from bundles import fingerprint, materialize, pack, safe, tree, unpack, validate
from catalog import manifest, resolve, scan, valid_id, version
from workspace import checked, read, require, save

META = {"schema_version", "id", "version", "scope", "author", "license", "triggers",
        "extends", "requires_official", "share_files"}


def metadata(files):
    require("manifest.json" in files and "SKILL.md" in files, "FORMAT", "package")
    m = json.loads(files["manifest.json"])
    require(isinstance(m, dict) and set(m) <= META and valid_id(m.get("id")), "FORMAT", "metadata")
    safe(m["id"])
    version(m.get("version"))
    for field in ("author", "license"):
        require(isinstance(m.get(field), str) and m[field].strip(), "ATTRIBUTION", field)
    names = m.get("share_files")
    require(isinstance(names, list) and len(names) == len(files) - 1
            and set(names) == set(files) - {"manifest.json"}, "ALLOWLIST", m["id"])
    text = files["SKILL.md"].decode("utf-8-sig").replace("\r\n", "\n")
    require(text.startswith("---\n") and "\n---\n" in text, "FORMAT", "SKILL.md")
    for ref in re.findall(r"\]\(([^)]+)\)", text):
        if not ref.startswith(("https://", "http://", "#")):
            require(ref.split("#")[0] in files, "MISSING_REFERENCE", ref)
    return m


def export(base, index, args):
    item = index["entries"].get(args.package)
    require(item and item["source"] != "packages" and args.package not in index["excluded"],
            "NOT_OWNED", args.package)
    src = Path(item["path"]).parent
    raw = read(src / "manifest.json")
    meta = {k: v for k, v in raw.items() if k in META}
    if args.author:
        meta["author"] = args.author
    if args.license:
        meta["license"] = args.license
    if args.share_file:
        if not args.package.startswith("learned."):
            require(set(args.share_file) <= set(meta.get("share_files", [])), "ALLOWLIST", "files")
        meta["share_files"] = args.share_file
    if args.public_id:
        require(valid_id(args.public_id), "FORMAT", "public ID")
        meta["id"] = args.public_id
    files = {}
    for name in meta.get("share_files", []):
        path = checked(src / safe(name))
        require(path.is_file() and name != "manifest.json"
                and (name in {"SKILL.md", "README.md", "LICENSE"} or
                     name.startswith(("templates/", "scripts/", "examples/", "references/", "tests/"))),
                "ALLOWLIST", name)
        files[name] = path.read_bytes()
    if args.package.startswith("learned."):
        require(args.public_id and "SKILL.md" in files, "PUBLIC_ID", "Choose a public ID")
        files["SKILL.md"] = files["SKILL.md"].replace(args.package.encode(), args.public_id.encode()).replace(
            args.package.replace(".", "-").encode(), args.public_id.replace(".", "-").encode())
    files["manifest.json"] = json.dumps(meta, ensure_ascii=False, indent=2).encode()
    metadata(files)
    require(meta["id"] not in index["official"] and not meta["id"].startswith("official."),
            "PROTECTED", meta["id"])
    dest = base / "exports" / f"{meta['id']}-{meta['version']}.zip"
    return pack(dest, files, "skill")


def inspect_archive(args):
    files = unpack(args.input, "skill")
    m = metadata(files)
    return files, {"manifest": m, "sha256": fingerprint(files), "files": sorted(files),
                   "scripts": [p for p in files if p.startswith(("scripts/", "tests/"))]}


def install(base, index, args):
    files, report = inspect_archive(args)
    m = report["manifest"]
    name = m["id"]
    dest = checked(base / "packages" / name / m["version"])
    require(name not in index["entries"] or index["entries"][name]["source"] == "packages",
            "DUPLICATE", name)
    with tempfile.TemporaryDirectory(dir=base / "staging") as tmp:
        folder = Path(tmp) / name / m["version"]
        materialize(folder, files)
        manifest(folder, index["official"], "packages", None)
        if dest.exists():
            require(tree(dest) == files, "VERSION_COLLISION", dest)
        else:
            dest.parent.mkdir(exist_ok=True)
            folder.rename(dest)
    return dict(report, installed=str(dest))


def problem(index, name):
    item = index["entries"].get(name)
    if not item:
        return "MISSING"
    result = resolve(index, None, [], None, target=name, bound_key=item["key"])
    return result["excluded"].get(name)


def select(base, index, args):
    name = args.package
    require(valid_id(name), "FORMAT", "package")
    settings_path = base / "settings" / "selection.json"
    settings = read(settings_path)
    packages = settings["packages"]
    if args.action == "disable":
        require(name in packages, "MISSING", name)
        packages[name]["trusted"] = False
    else:
        version(args.version)
        path = checked(base / "packages" / safe(name) / args.version)
        require(path.is_dir(), "MISSING", path)
        files = tree(path)
        validate(files, public=True)
        m = metadata(files)
        require(m["id"] == name and m["version"] == args.version, "LAYOUT", name)
        require(args.trust == fingerprint(files), "TRUST_REQUIRED", name)
        key = None
        if m["scope"] == "plugin":
            key = resolve(index, args.plugin, [], None)["plugin_key"]
            require(key, "PLUGIN_REQUIRED", name)
        packages[name] = {"trusted": True, "sha256": args.trust, "version": args.version,
                          "plugin_key": key}
    proposed = scan(base, settings=settings)
    if args.action == "enable":
        issue = problem(proposed, name)
        require(not issue, "DEPENDENCY", issue)
    affected = {name}
    while True:
        children = {n for n, item in index["entries"].items()
                    if any(dep["id"] in affected for dep in item.get("extends", []))}
        if children <= affected:
            break
        affected.update(children)
    affected.remove(name)
    broken = {n: issue for n in affected if not problem(index, n)
              and (issue := problem(proposed, n))}
    require(not broken, "DEPENDENTS", broken)
    if not args.dry_run:
        save(settings_path, settings)
    return {"package": name, "selection": packages[name], "affected": sorted(affected),
            "dry_run": args.dry_run}

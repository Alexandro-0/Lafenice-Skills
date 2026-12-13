"""Scan metadata only. A cached index never grants permission to load a skill."""
import re
from bundles import fingerprint, tree, sha
from learning import ledger, folder as revision_folder, verify
from workspace import OFFICIAL, Problem, checked, read, require

ID = r"[a-z0-9]+(?:[.-][a-z0-9]+)*"


def version(s):
    require(isinstance(s, str) and re.fullmatch(r"\d+\.\d+\.\d+", s, re.ASCII), "VERSION", s)
    return tuple(map(int, s.split(".")))


def valid_id(s):
    return isinstance(s, str) and re.fullmatch(ID, s)


def manifest(folder, official, source, key):
    m = read(checked(folder / "manifest.json"))
    name = m.get("id")
    require(m.get("schema_version") == 1 and valid_id(name) and name not in official
            and not name.startswith("official."), "FORMAT", folder)
    version(m.get("version"))
    expected = folder.parent.name if source == "packages" else folder.name
    require(name == expected and (source != "packages" or folder.name == m["version"]),
            "LAYOUT", folder)
    scope = m.get("scope")
    require(scope in ("personal", "plugin") and (source == "packages" or
            scope == ("plugin" if key else "personal")), "SCOPE", name)
    for field in ("triggers", "requires_official"):
        values = m.get(field, [])
        require(isinstance(values, list) and all(valid_id(x) for x in values), "FORMAT", field)
    edges = m.get("extends", [])
    require(isinstance(edges, list), "FORMAT", name)
    for edge in edges:
        require(isinstance(edge, dict) and valid_id(edge.get("id"))
                and set(edge) <= {"id", "min", "before"}, "FORMAT", name)
        for bound in ("min", "before"):
            if bound in edge:
                version(edge[bound])
    path = checked(folder / "SKILL.md")
    require(path.is_file(), "MISSING", path)
    fields = ("id", "version", "scope", "triggers", "extends", "requires_official")
    return dict({k: m[k] for k in fields if k in m}, source=source, key=key, path=str(path))


def scan(base, data=None, settings=None):
    if data is None:
        data = ledger(base)
    expected = read(OFFICIAL / "manage-lafenice-skill-extensions/references/official.json")["skills"]
    hashes = {name: sha((OFFICIAL / name / "SKILL.md").read_bytes())
              for name in expected if (OFFICIAL / name / "SKILL.md").is_file()}
    official = set(hashes)
    selection = checked(base / "settings" / "selection.json")
    require(selection.is_file(), "SETTINGS", selection)
    if settings is None:
        settings = read(selection)
    disabled, installed = settings.get("disabled"), settings.get("packages")
    require(isinstance(disabled, list) and all(valid_id(x) for x in disabled)
            and isinstance(installed, dict), "SETTINGS", "selection.json")
    plugins, entries, excluded, errors = {}, {}, {}, []
    for folder in sorted((base / "plugins").iterdir()):
        if not folder.is_dir():
            continue
        p = read(checked(folder / "plugin.json"))
        require(isinstance(p.get("name"), str) and p["name"].strip()
                and isinstance(p.get("alias", ""), str), "PLUGIN_FORMAT", folder)
        plugins[folder.name] = {"name": p["name"], "alias": p.get("alias", "")}
    for key, info in data["plugins"].items():
        require(key not in plugins or plugins[key] == info, "PLUGIN_CONFLICT", key)
        plugins[key] = info
    for name, revision in data["heads"].items():
        record = data["versions"][revision]
        path = revision_folder(base, revision, name)
        try:
            verify(path, record["hashes"])
        except Problem as exc:
            if exc.code != "CORRUPT":
                raise
            errors.append({"id": name, "code": "CORRUPT", "revision": revision})
            excluded[name] = "CORRUPT"
            continue
        key = record["key"]
        entries[name] = manifest(path, official, "plugins" if key else "personal", key)
        if name in disabled:
            excluded[name] = "DISABLED"
    patterns = {"personal": "*", "plugins": "*/skills/*", "packages": "*/*"}
    for source, pattern in patterns.items():
        for folder in sorted((base / source).glob(pattern)):
            if not folder.is_dir():
                continue
            key = folder.parent.parent.name if source == "plugins" else None
            try:
                m = manifest(folder, official, source, key)
            except (Problem, ValueError, OSError) as e:
                errors.append({"folder": str(folder), "code": getattr(e, "code", "FORMAT"),
                               "detail": str(e)})
                continue
            name = m["id"]
            if source == "packages":
                cfg = installed.get(name, {})
                require(isinstance(cfg, dict), "SETTINGS", name)
                if cfg.get("version") != m["version"] or cfg.get("trusted") is not True:
                    excluded[name + "@" + m["version"]] = "UNTRUSTED_OR_INACTIVE"
                    continue
                if cfg.get("sha256") != fingerprint(tree(folder)):
                    excluded[name + "@" + m["version"]] = "TRUST_CHANGED"
                    continue
                if m["scope"] == "plugin":
                    m["key"] = cfg.get("plugin_key")
            if name in entries or excluded.get(name) == "CORRUPT":
                excluded[name] = "DUPLICATE"
            entries[name] = m
            if name in disabled:
                excluded[name] = "DISABLED"
    return {"official": sorted(official), "official_hashes": hashes,
            "missing_official": sorted(set(expected) - official), "plugins": plugins, "entries": entries,
            "excluded": excluded, "errors": errors}


def resolve(index, plugin, tags, entry, *, target=None, bound_key=None):
    plugins, items = index["plugins"], index["entries"]
    matches = [k for k, p in plugins.items() if plugin and plugin in (p["name"], p.get("alias"))]
    require(len(matches) <= 1, "AMBIGUOUS_PLUGIN", matches)
    key = bound_key if target else (matches[0] if matches else None)
    blocked = index["excluded"].copy()
    official = index["official"]
    require(not entry or entry in official, "UNKNOWN_ENTRY", entry)
    for name, m in items.items():
        if m["scope"] == "plugin" and (not key or key != m["key"]):
            blocked[name] = "OUT_OF_SCOPE"
    selected, reasons = {}, blocked.copy()

    def visit(edge, stack, pending, reason):
        name = edge["id"]
        chain = stack + [name]
        if name in stack:
            raise Problem("CYCLE", chain)
        if name in official:
            require(len(edge) == 1, "VERSION_UNKNOWN", chain)
            return
        require(name not in blocked, blocked.get(name), chain)
        require(name in items, "MISSING", chain)
        m = items[name]
        current = version(m["version"])
        require(("min" not in edge or current >= version(edge["min"])) and
                ("before" not in edge or current < version(edge["before"])), "VERSION", chain)
        if name in selected or name in pending:
            return
        for dep in m.get("requires_official", []):
            require(dep in official, "MISSING_OFFICIAL", chain + [dep])
        for parent in sorted(m.get("extends", []), key=lambda x: x["id"]):
            visit(parent, chain, pending, "parent of " + name)
        pending[name] = {"id": name, "version": m["version"], "path": m["path"], "reason": reason}

    for name, m in sorted(items.items()):
        if name in blocked:
            continue
        hits = sorted(set(tags).intersection(m.get("triggers", [])))
        if target:
            if name != target:
                continue
            reason = "dependency check"
        elif hits:
            reason = "tags: " + ", ".join(hits)
        elif not m.get("triggers") and entry and any(e["id"] == entry for e in m.get("extends", [])):
            reason = "extends " + entry
        else:
            reasons[name] = "NO_TRIGGER"
            continue
        pending = {}
        try:
            visit({"id": name}, [], pending, reason)
        except Problem as e:
            reasons[name] = f"{e.code}: {e}"
        else:
            selected.update(pending)
    return {"plugin": plugin, "plugin_key": key, "selected": list(selected.values()),
            "excluded": {k: v for k, v in reasons.items() if k not in selected},
            "errors": index["errors"]}

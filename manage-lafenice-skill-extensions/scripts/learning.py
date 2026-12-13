"""Task ledger and immutable learned packages. Only ledger replacement publishes data."""
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from workspace import Problem, checked, read, require, save


@contextmanager
def writer(base):
    with checked(base / "history" / "writer.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield  # closing releases the OS lock, including after process termination


def now():
    return datetime.now(timezone.utc).isoformat()


def ledger(base):
    path = checked(base / "history" / "ledger.json")
    if path.exists():
        data = read(path)
        require(data.get("schema") == 1, "FORMAT", path)
        return data
    require(not (base / "history" / "versions").exists(), "LEDGER_MISSING", path)
    return {"schema": 1, "tasks": {}, "heads": {}, "versions": {}, "plugins": {}}


def persist(base, data):
    save(checked(base / "history" / "ledger.json"), data)


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", value),
            "INVALID_ID", "Use lowercase letters, digits and hyphens")
    return value


def digest(value):
    return hashlib.sha256(value.encode("utf8")).hexdigest()


def clean(value):
    # Exact catalog IDs are public. Never mask a substring of a longer secret.
    if isinstance(value, str) and len(value) >= 32:
        names = read(Path(__file__).resolve().parents[1] / "references/official.json")["skills"]
        if value in names:
            return value
    require(isinstance(value, str) and 0 < len(value.strip()) <= 500 and
            not re.search(r"[\x00-\x1f]|(?:password|token|secret|api[_ -]?key|bearer|密碼|金鑰|憑證)"
                          r"|@|https?://|[a-z]:[\\/]|(?:^|\s)/|\\|[0-9]{8}|[a-z0-9_+-]{32,}",
                          value, re.I), "PRIVACY", "Supply only a short anonymized summary")
    return value.strip()


def begin(data, args, result):
    tid = identifier(args.task_id)
    key = result["plugin_key"]
    if args.plugin and not key:
        name = clean(args.plugin)
        key = "local-" + digest(name)[:16]
        require(key not in data["plugins"], "PLUGIN_CONFLICT", key)
        data["plugins"][key] = {"name": name, "alias": ""}
        result["plugin_key"] = key
    task = data["tasks"].setdefault(tid, {
        "key": key, "state": "open", "started": now(),
        "baseline": {n: v for n, v in data["heads"].items()
                     if data["versions"][v]["key"] == key}})
    require(task["key"] == key and task["state"] == "open", "TASK_CONFLICT", tid)
    result["pending"] = [k for k, v in data["tasks"].items()
                         if k != tid and v["key"] == key
                         and v["state"] in ("open", "draft", "conflict")]


def proposal(task, payload):
    require(set(payload) <= {"topic", "tags", "rules", "fields", "reason", "evidence", "retire"},
            "FORMAT", "Unexpected review field")
    topic = identifier(payload.get("topic"))
    prefix = "learned." + (digest(task["key"])[:16] if task["key"] else "personal")
    tags = payload.get("tags", [])
    rules = payload.get("rules", {})
    fields = payload.get("fields", [])
    retire = payload.get("retire", [])
    require(isinstance(tags, list) and isinstance(rules, dict) and isinstance(fields, list)
            and isinstance(retire, list) and (rules or fields or retire)
            and len(rules) + len(tags) + len(fields) + len(retire) <= 100,
            "FORMAT", "Expected rules or fields")
    evidence = payload.get("evidence")
    require(evidence in ("explicit", "verified"), "EVIDENCE", "Need explicit or verified evidence")
    require(not fields or evidence == "verified", "EVIDENCE", "Verify field workflow first")
    retired = sorted(set(map(identifier, retire)))
    require(not set(retired).intersection(rules), "FORMAT", "Cannot update and retire same rule")
    for label in [topic, *tags, *rules, *retired, *fields]:
        clean(identifier(label))
    require(len(prefix + "." + topic) <= 64, "INVALID_ID", "Topic too long")
    return {"name": prefix + "." + topic, "tags": sorted(set(map(identifier, tags))),
            "retire": retired,
            "rules": {identifier(k): clean(v) for k, v in rules.items()},
            "fields": sorted(set(map(identifier, fields))),
            "reason": clean(payload.get("reason")), "evidence": evidence}


def merge(old, patch):
    rules = {**old.get("rules", {}), **patch["rules"]}
    for key in patch["retire"]:
        rules.pop(key, None)
    require(rules or patch["fields"] or old.get("fields"), "FORMAT", "Empty workflow")
    tags = sorted(set(old.get("tags", []) + patch["tags"]))
    require(tags, "FORMAT", "Provide at least one tag")
    return {"rules": rules, "tags": tags,
            "fields": patch["fields"] or old.get("fields", [])}


def render(name, model, number, key):
    meta = {"schema_version": 1, "id": name, "version": f"1.0.{number}",
            "scope": "plugin" if key else "personal", "triggers": model["tags"]}
    text = f"---\nname: {name.replace('.', '-')}\ndescription: Local workflow for {name}\n---\n"
    for label, rule in sorted(model["rules"].items()):
        text += f"\n- **{label}** {rule}"
    files = {"manifest.json": json.dumps(meta, sort_keys=True, indent=2) + "\n"}
    fields = model["fields"]
    if fields:
        files["templates/input.json"] = json.dumps(dict.fromkeys(fields, ""), indent=2) + "\n"
        files["scripts/check.py"] = (
            "import json\nimport sys\n\n"
            f"FIELDS = {fields!r}\n\n"
            "def missing(row):\n"
            "    return [key for key in FIELDS if row.get(key) is None or not str(row[key]).strip()]\n\n"
            "if __name__ == '__main__':\n"
            "    print(json.dumps(missing(json.load(sys.stdin))))\n")
        files["tests/test_check.py"] = (
            "import runpy\nfrom pathlib import Path\n"
            "module = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'scripts/check.py'))\n"
            "assert module['missing']({}) == module['FIELDS']\n"
            "assert not module['missing'](dict.fromkeys(module['FIELDS'], 'ok'))\n")
        text += "\n\nUse templates/input.json and validate required fields with scripts/check.py."
        # Only the fixed generator above and validated field identifiers reach this test.
        script = files["scripts/check.py"]
        compile(files["tests/test_check.py"], "test_check.py", "exec")
        require(all(identifier(field) for field in fields), "FORMAT", "fields")
        check = ("\nassert missing({}) == FIELDS\n"
                 "assert not missing(dict.fromkeys(FIELDS, 0))\n")
        try:
            test = subprocess.run([sys.executable, "-I", "-S", "-B", "-c",
                                   "__name__='fixture'\n" + script + check],
                                  timeout=10, capture_output=True)
        except subprocess.TimeoutExpired as exc:
            raise Problem("TEST_FAILED", name) from exc
        require(test.returncode == 0, "TEST_FAILED", name)
    files["SKILL.md"] = text + "\n"
    return files


def folder(base, revision, name):
    require(re.fullmatch("[0-9a-f]{32}", revision) and re.fullmatch(
        r"learned\.(personal|[0-9a-f]{16})\.[a-z0-9-]+", name), "FORMAT", "Revision")
    return checked(base / "history" / "versions" / revision / name)


def verify(path, hashes):
    for rel, expected in hashes.items():
        require(rel in {"manifest.json", "SKILL.md", "templates/input.json",
                        "scripts/check.py", "tests/test_check.py"}, "FORMAT", "Artifact")
        target = checked(path / rel)
        require(target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == expected,
                "CORRUPT", target)


def publish(base, data, task, tid, patch, model, restored=None):
    name = patch["name"]
    parent = data["heads"].get(name)
    previous = data["versions"].get(parent, {})
    if previous.get("model") == model and not restored:
        return {"state": "unchanged", "revision": parent}
    number = previous.get("number", 0) + 1
    files = render(name, model, number, task["key"])
    revision = uuid.uuid4().hex
    temp = checked(base / "staging" / revision / name)
    for rel, text in files.items():
        path = temp / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf8"))
    hashes = {rel: digest(text) for rel, text in files.items()}
    verify(temp, hashes)
    dest = folder(base, revision, name)
    dest.parent.mkdir(parents=True)
    temp.rename(dest)
    temp.parent.rmdir()
    verify(dest, hashes)
    diff = list(difflib.unified_diff(
        json.dumps(previous.get("model", {}), ensure_ascii=False, sort_keys=True, indent=2).splitlines(),
        json.dumps(model, ensure_ascii=False, sort_keys=True, indent=2).splitlines(), lineterm=""))
    data["versions"][revision] = {
        "name": name, "number": number, "parent": parent, "key": task["key"],
        "task": tid, "time": now(), "reason": patch["reason"], "evidence": patch["evidence"],
        "model": model, "diff": diff, "hashes": hashes, "restored": restored,
        "checks": ["readback", "sha256"] + (["fields"] if model["fields"] else [])}
    data["heads"][name] = revision
    return {"state": "committed", "revision": revision}


def complete(base, data, args, index):
    tid = identifier(args.task_id)
    task = data["tasks"].get(tid)
    require(task, "UNKNOWN_TASK", tid)
    if task["state"] not in ("open", "draft", "conflict"):
        return {"task": task, "replayed": True}
    if args.action in ("review", "restore"):
        require(task["state"] == "open" or args.retry, "DRAFT_EXISTS", tid)
        if args.action == "restore":
            target = data["versions"].get(args.revision)
            require(target and task["key"] == target["key"], "OUT_OF_SCOPE", tid)
            verify(folder(base, args.revision, target["name"]), target["hashes"])
            patch = {"name": target["name"], "reason": "Restore verified revision",
                     "evidence": "explicit"}
            task["restore"] = args.revision
            task["outcome"] = "success"
        else:
            require(args.outcome, "OUTCOME", tid)
            task["outcome"] = args.outcome
            task.pop("restore", None)
            if not args.input:
                require(task["state"] == "open", "DRAFT_EXISTS", tid)
                task.pop("patch", None)
                task.update(state="unchanged", finished=now())
                persist(base, data)
                return {"task": task}
            payload = json.load(sys.stdin) if args.input == "-" else read(Path(args.input))
            require(isinstance(payload, dict), "FORMAT", "review")
            patch = proposal(task, payload)
            require(args.outcome == "success" or patch["evidence"] == "explicit",
                    "EVIDENCE", "No unverified learning from incomplete jobs")
        if args.retry:
            # A retry is an explicit reconciliation after reading the current version.
            require(args.expected == data["heads"].get(patch["name"]), "STALE", tid)
            task["baseline"][patch["name"]] = args.expected
        task.update(state="draft", patch=patch)
        persist(base, data)
        if args.stage_only:
            return {"task": task}
    require(task["state"] in ("draft", "conflict"), "NO_DRAFT", tid)
    patch = task["patch"]
    name = patch["name"]
    head = data["heads"].get(name)
    repair = task.get("restore") and index["excluded"].get(name) == "CORRUPT"
    require((repair or name not in index["excluded"]) and (head or name not in index["entries"])
            and name not in index["official"], "PROTECTED", name)
    baseline = task["baseline"].get(name)
    current = data["versions"].get(head, {}).get("model", {})
    old = data["versions"].get(baseline, {}).get("model", {})
    restored = task.get("restore")
    if restored:
        model = data["versions"][restored]["model"]
    else:
        model = merge(current, patch)
    conflict = bool(restored) or any(
        current.get("rules", {}).get(k) not in (old.get("rules", {}).get(k), v)
        for k, v in patch.get("rules", {}).items())
    if patch.get("fields") and current.get("fields") not in (old.get("fields"), patch["fields"]):
        conflict = True
    for label in patch.get("retire", []):
        if current.get("rules", {}).get(label) != old.get("rules", {}).get(label):
            conflict = True
    if head != baseline and conflict:
        task.update(state="conflict", current=head)
        persist(base, data)
        return {"task": task}
    if args.action == "validate":
        render(name, model, 1, task["key"])
        return {"validated": name}
    result = publish(base, data, task, tid, patch, model, restored)
    task.pop("patch")
    task.pop("current", None)
    task.update(result, finished=now())
    persist(base, data)
    return {"task": task}


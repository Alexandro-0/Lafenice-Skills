"""Local extensions CLI. Run with python -B -X utf8."""
import argparse
import json
import sys
import uuid
import zlib
from migration import backup, migrate
from sharing import export, inspect_archive, install, select
from contextlib import nullcontext
from health import baseline, diagnose, explain
from learning import begin, complete, ledger, persist, writer
from catalog import resolve, scan
from workspace import Problem, checked, locate, require, save


def run(args):
    if args.action in ("verify", "recover"):
        return migrate(args)
    if args.action == "inspect":
        return inspect_archive(args)[1]
    base, result = locate(args)
    if args.action in ("init", "bind", "locate"):
        return result
    writing = args.action in ("begin", "reindex", "review", "commit", "restore",
                              "export", "import", "enable", "disable", "backup", "relocate")
    with writer(base) if writing else nullcontext():
        if args.action == "backup":
            return backup(base, args)
        if args.action == "relocate":
            return migrate(args, base)
        data = ledger(base)
        if args.action == "history":
            if args.task_id:
                task = data["tasks"].get(args.task_id)
                require(task, "UNKNOWN_TASK", args.task_id)
                key = task["key"]
                data["tasks"] = {k: t for k, t in data["tasks"].items() if t["key"] == key}
                data["versions"] = {k: v for k, v in data["versions"].items() if v["key"] == key}
                data["heads"] = {n: v for n, v in data["heads"].items() if v in data["versions"]}
                data["plugins"] = {k: v for k, v in data["plugins"].items() if k == key}
            result.update(data)
            return result
        index = scan(base, data)
        if args.action in ("begin", "doctor", "resolve", "reindex"):
            status = baseline(base, index)
            result["official_changes"] = status["official_changes"]
            result["missing_official"] = index["missing_official"]
            if args.action == "doctor":
                result.update(status, **diagnose(base, index, data))
        if args.action == "export":
            result.update(export(base, index, args))
        elif args.action == "import":
            result.update(install(base, index, args))
        elif args.action in ("enable", "disable"):
            result.update(select(base, index, args))
        elif args.action in ("begin", "resolve"):
            result.update(resolve(index, args.plugin, args.tag, args.entry))
            if args.package:
                match = next((m for m in result["selected"] if m["id"] == args.package), None)
                reason = result["excluded"].get(args.package, "MISSING")
                result["explanation"] = match or {"reason": reason, "fix": explain(reason)}
            if args.action == "begin" and args.task_id:
                begin(data, args, result)
                persist(base, data)
        elif args.action in ("reindex", "doctor"):
            result.update(index)
            result["pending"] = {tid: t["state"] for tid, t in data["tasks"].items()
                                 if t["state"] in ("open", "draft", "conflict")}
        else:
            result.update(complete(base, data, args, index))
        if writing:
            try:
                save(checked(base / "registry" / "index.json"), scan(base, data))
            except (Problem, OSError, ValueError):
                result["warning"] = "INDEX_STALE"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("locate init bind doctor reindex begin resolve "
                                         "review validate commit history restore export inspect "
                                         "import enable disable backup verify recover relocate").split())
    parser.add_argument("--package")
    parser.add_argument("--version")
    parser.add_argument("--author")
    parser.add_argument("--license")
    parser.add_argument("--public-id")
    parser.add_argument("--share-file", action="append")
    parser.add_argument("--trust")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--destination")
    parser.add_argument("--outcome", choices=["success", "failed", "cancelled"])
    parser.add_argument("--input")
    parser.add_argument("--stage-only", action="store_true")
    parser.add_argument("--revision")
    parser.add_argument("--retry", action="store_true")
    parser.add_argument("--expected")
    parser.add_argument("--home")
    parser.add_argument("--confirm-id")
    parser.add_argument("--entry")
    parser.add_argument("--plugin")
    parser.add_argument("--tag", action="append", default=[])
    parser.add_argument("--task-id")
    args = parser.parse_args()
    if args.action == "begin" and args.task_id == "auto":
        args.task_id = str(uuid.uuid4())
    output = {"task_id": args.task_id, "action": args.action}
    try:
        require(not args.dry_run or args.action in ("enable", "disable"), "FORMAT", "dry-run")
        require(args.plugin is None or args.plugin.strip(), "PLUGIN_FORMAT", "empty name")
        output.update(run(args), status="ok")
    except (Problem, OSError, ValueError, RecursionError, KeyError, TypeError, zlib.error) as e:
        output.update(status="error", code=getattr(e, "code", "IO" if isinstance(e, OSError)
                      else "FORMAT"), detail=str(e))
        output["fix"] = explain(output["code"])
    print(json.dumps(output, ensure_ascii=False))
    return int(output["status"] != "ok")


if __name__ == "__main__":
    sys.exit(main())

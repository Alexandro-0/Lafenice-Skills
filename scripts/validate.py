"""Run offline checks from any working directory."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote

import yaml

ROOT = Path(__file__).resolve().parents[1]


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def main():
    skills = sorted(p for p in ROOT.iterdir() if p.is_dir()
                    and not p.name.startswith(".") and p.name not in {"scripts", "node_modules"})
    if not skills:
        raise ValueError("No skills found")
    validator = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / (
        "skills/.system/skill-creator/scripts/quick_validate.py")
    for folder in skills:
        path = folder / "SKILL.md"
        match = re.match(r"^---\n(.*?)\n---\n", path.read_text("utf8"), re.S)
        if not match:
            raise ValueError(f"{path}: missing YAML frontmatter")
        meta = yaml.safe_load(match[1])
        if not isinstance(meta, dict) or meta.get("name") != folder.name or not re.fullmatch(
                r"[a-z0-9]+(?:-[a-z0-9]+)*", folder.name) or len(folder.name) > 64:
            raise ValueError(f"{path}: invalid skill name")
        description = meta.get("description")
        if not isinstance(description, str) or not 1 <= len(description.strip()) <= 1024:
            raise ValueError(f"{path}: invalid description")
        if validator.is_file():
            run(sys.executable, "-B", "-X", "utf8", validator, folder)
    if not validator.is_file():
        print("Codex quick_validate.py unavailable. Used built-in metadata checks.")
    paths = list(ROOT.glob("*.md"))
    for folder in [*skills, ROOT / "scripts"]:
        paths.extend(p for p in folder.rglob("*") if p.is_file() and "node_modules" not in p.parts)
    for path in paths:
        try:
            if path.suffix == ".md":
                for url in re.findall(r"\]\(([^)]+)\)", path.read_text("utf8")):
                    target = re.split(r"[?#]", url)[0]
                    if target and not re.match(r"^[a-zA-Z][\w+.-]*:", target):
                        if not (path.parent / unquote(target)).exists():
                            raise ValueError(f"broken link {url}")
            elif path.suffix in {".yaml", ".yml"}:
                yaml.safe_load(path.read_bytes())
            elif path.suffix == ".json":
                json.loads(path.read_bytes())
            elif path.suffix == ".py":
                compile(path.read_bytes(), str(path), "exec")
            elif path.suffix == ".mjs":
                run("node", "--check", path)
        except Exception as exc:
            raise ValueError(f"{path}: {exc}") from exc
    tests = sorted(p for p in paths if p.name.endswith(".test.mjs"))
    if not tests:
        raise ValueError("Missing Node tests")
    for folder in [ROOT / "scripts", *(p / "scripts" for p in skills)]:
        if any(folder.glob("test_*.py")):
            run(sys.executable, "-B", "-X", "utf8", "-m", "unittest", "discover", "-s", folder)
    run("node", "--test", *tests)
    print(f"PASS: {len(skills)} skills, local links, file formats, examples and tests")


if __name__ == "__main__":
    main()

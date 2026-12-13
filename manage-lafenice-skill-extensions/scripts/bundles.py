"""Bounded UTF-8 bundles. No archive member names are used before validation."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import unicodedata
import zipfile

from workspace import Problem, checked, require

LIMIT = 128 * 1024 * 1024
MAX_FILES = 4096
CONTROL = "integrity.json"
PUBLIC = {"references", "templates", "examples", "tests", "scripts"}
SECRET = re.compile(
    r"-----BEGIN [\w ]*PRIVATE KEY|(?:password|passwd|api[_-]?key|access[_-]?token|secret|token|密碼)"
    r"""["']?\s*[:=]\s*["']?[^\s"'{}]{4,}|bearer\s+[\w.-]{8,}|sk-[\w-]{20,}""", re.I)


def safe(name):
    require(isinstance(name, str) and 0 < len(name) < 512, "UNSAFE_PATH", "member")
    for part in name.split("/"):
        require(part and not part.endswith((".", " ")) and not part.startswith(".")
                and not re.search(r'[<>:"\\|?*\x00-\x1f]', part)
                and not re.fullmatch(r'con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]',
                                     part.split(".")[0].rstrip(), re.I), "UNSAFE_PATH", name)
    return name


def validate(files, public=False):
    require(0 < len(files) <= MAX_FILES and sum(map(len, files.values())) <= LIMIT,
            "LIMIT", "bundle")
    seen = {}
    for name, content in files.items():
        safe(name)
        for path in [Path(name), *Path(name).parents]:
            label = unicodedata.normalize("NFC", path.as_posix()).casefold()
            original = (path.as_posix(), path == Path(name))
            require(seen.setdefault(label, original) == original, "COLLISION", name)
        require(name.casefold() != CONTROL and len(content) <= LIMIT // 4, "LIMIT", name)
        require(Path(name).suffix.lower() not in {".key", ".pem", ".pfx", ".p12", ".env"}
                and Path(name).stem.lower() not in {"credentials", "secrets"}, "PRIVATE", name)
        # Phase 3 accepts inspectable text assets only.
        text = content.decode("utf-8-sig")
        require("\0" not in text and not SECRET.search(text), "PRIVATE", name)
        if public:
            require(name in {"SKILL.md", "README.md", "manifest.json", "LICENSE"}
                    or ("/" in name and name.split("/")[0] in PUBLIC), "NOT_PUBLIC", name)
            require(not re.search(r"(?i)[a-z]:[\\/](?!/)|/(?:home|Users)/|[\w.+-]+@[\w.-]+\.\w+", text),
                    "PRIVATE", name)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(files):
    return sha(json.dumps({n: sha(b) for n, b in files.items()}, sort_keys=True).encode())


def tree(root, omit=()):
    files = {}
    total = 0

    def walk(path):
        nonlocal total
        for item in path.iterdir():
            rel = item.relative_to(root).as_posix()
            if rel in omit:
                continue
            checked(item)
            require(not item.is_symlink(), "LINK", rel)
            if item.is_dir():
                walk(item)
            else:
                require(item.is_file(), "UNSAFE_PATH", rel)
                size = item.stat().st_size
                total += size
                require(size <= LIMIT // 4 and total <= LIMIT and len(files) < MAX_FILES,
                        "LIMIT", rel)
                files[rel] = item.read_bytes()
    walk(checked(root))
    return files


def unpack(path, kind):
    require(path and Path(path).is_file(), "MISSING", "archive")
    path = Path(path)
    require(path.stat().st_size <= LIMIT * 2, "LIMIT", "archive")
    try:
        with zipfile.ZipFile(path) as archive:
            members = archive.infolist()
            require(len(members) <= MAX_FILES + 1 and
                    sum(m.file_size for m in members) <= LIMIT + 1024 * 1024, "LIMIT", "archive")
            files = {}
            for m in members:
                name = safe(m.orig_filename)
                require(name == m.filename and name not in files and not m.is_dir()
                        and stat.S_IFMT(m.external_attr >> 16) in (0, stat.S_IFREG)
                        and not m.flag_bits & 1 and m.compress_type in (0, 8),
                        "UNSAFE_MEMBER", name)
                require(m.file_size <= LIMIT // 4, "LIMIT", name)
                files[name] = archive.read(m)
        info = json.loads(files.pop(CONTROL, b"{}"))
        validate(files, kind == "skill")
        require(info == {"kind": kind, "format": 1, "sha256": fingerprint(files)},
                "INTEGRITY", "bundle")
        return files
    except (zipfile.BadZipFile, EOFError, RuntimeError, ValueError) as exc:
        raise Problem("ARCHIVE", "Invalid ZIP or metadata") from exc


def pack(path, files, kind):
    validate(files, kind == "skill")
    path.parent.mkdir(parents=True, exist_ok=True)
    require(not path.exists(), "EXISTS", path)
    info = {"kind": kind, "format": 1, "sha256": fingerprint(files)}
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / "bundle.zip"
        with zipfile.ZipFile(candidate, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name in sorted(files):
                archive.writestr(name, files[name])
            archive.writestr(CONTROL, json.dumps(info))
        require(unpack(candidate, kind) == files, "VERIFY", path)
        try:
            os.link(candidate, path)
        except FileExistsError:
            raise Problem("EXISTS", path)
        except OSError:
            # Removable drives may lack hard links. Never truncate an existing file.
            with candidate.open("rb") as source, path.open("xb") as output:
                shutil.copyfileobj(source, output)
            require(unpack(path, kind) == files, "VERIFY", path)
    return {"archive": str(path), **info}


def materialize(dest, files):
    for name, content in files.items():
        path = dest / safe(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(content)
    require(tree(dest) == files, "VERIFY", dest)

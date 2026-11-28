"""Rebuild MANIFEST.sha256, the SHA-256 inventory of every distributed file.

Run after any authorized edit of the release. Everything under the repository
root is listed - code, data, results, figures, notebooks and documentation -
except version-control metadata, caches and the manifest itself.

Text files are hashed after normalising line endings to LF, so that a Windows
checkout (CRLF) and the copy served by GitHub (LF) give the same digest.
Binary files are hashed byte for byte.

The raw experimental measurements (``data/*/raw/``) are listed so that the
full snapshot can be checked, but they are not part of the public GitHub copy
(see docs/DATA_AVAILABILITY.md); ``check_manifest.py`` reports them as
restricted when they are absent instead of failing.
"""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE_DIRS = {".git", "__pycache__", "node_modules", ".ipynb_checkpoints", ".venv", "venv",
                "dist", "build"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}
TEXT_SUFFIXES = {".py", ".md", ".txt", ".csv", ".json", ".jsonl", ".ipynb", ".toml", ".cff", ".yml",
                 ".yaml", ".cfg", ".ini", ".tex", ".bib", ".sh", ".js", ".html", ".css", ".svg", ""}
RESTRICTED_PREFIX = "data/"
RESTRICTED_PART = "raw"


def is_text(path: Path) -> bool:
    if path.suffix.lower() not in TEXT_SUFFIXES:
        return False
    return b"\0" not in path.read_bytes()[:8192]


def digest(path: Path) -> str:
    data = path.read_bytes()
    if is_text(path):
        data = data.replace(b"\r\n", b"\n")
    return sha256(data).hexdigest()


def is_restricted(relative: str) -> bool:
    parts = relative.split("/")
    return relative.startswith(RESTRICTED_PREFIX) and RESTRICTED_PART in parts[1:-1]


def distributed_files():
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or path.name == "MANIFEST.sha256":
            continue
        if any(part in EXCLUDE_DIRS or part.endswith(".egg-info") for part in rel.parts[:-1]) \
                or path.suffix in EXCLUDE_SUFFIXES:
            continue
        yield path


def main() -> None:
    lines = [f"{digest(p)}  {p.relative_to(ROOT).as_posix()}" for p in distributed_files()]
    (ROOT / "MANIFEST.sha256").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print(f"manifest files={len(lines)}")


if __name__ == "__main__":
    main()

"""Rebuild MANIFEST.sha256, the SHA-256 inventory of every distributed file.

Run after any authorized edit of the release. Everything under the repository
root is listed - code, data, results, figures, notebooks and documentation -
except version-control metadata, caches and the manifest itself.
"""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDE_DIRS = {".git", "__pycache__", "node_modules", ".ipynb_checkpoints", ".venv", "venv",
                "dist", "build"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".egg-info"}


def distributed_files():
    for path in sorted(ROOT.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or path.name == "MANIFEST.sha256":
            continue
        if any(part in EXCLUDE_DIRS for part in rel.parts) or path.suffix in EXCLUDE_SUFFIXES:
            continue
        yield path


def main() -> None:
    lines = [f"{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}"
             for p in distributed_files()]
    (ROOT / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"manifest files={len(lines)}")


if __name__ == "__main__":
    main()

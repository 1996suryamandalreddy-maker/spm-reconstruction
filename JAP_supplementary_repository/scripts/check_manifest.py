"""Verify the downloaded repository against MANIFEST.sha256.

Fails on a missing or altered file. Files present in the tree but absent from
the manifest (for example outputs of a rerun) are reported as a note, not a
failure. Raw experimental measurements under ``data/*/raw/`` are not part of
the public copy (docs/DATA_AVAILABILITY.md): when they are absent they are
reported as restricted; when present they are verified like every other file.
Text files are compared after normalising line endings (see rebuild_manifest.py).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from rebuild_manifest import digest, distributed_files, is_restricted  # noqa: E402


def main() -> None:
    failures, restricted = [], []
    listed = set()
    checked = 0
    for line in (ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split("  ", 1)
        listed.add(relative)
        path = ROOT / relative
        if not path.is_file():
            (restricted if is_restricted(relative) else failures).append(relative)
            continue
        if digest(path) != expected:
            failures.append(f"modified: {relative}")
        checked += 1
    unlisted = sorted(p.relative_to(ROOT).as_posix() for p in distributed_files()
                      if p.relative_to(ROOT).as_posix() not in listed)
    if failures:
        raise SystemExit("manifest check failed\n" + "\n".join(
            f if f.startswith("modified") else f"missing: {f}" for f in failures))
    print(f"manifest=PASS files={checked}")
    if restricted:
        print(f"note: {len(restricted)} restricted raw-data file(s) not present "
              "(available on request; see docs/DATA_AVAILABILITY.md)")
    if unlisted:
        print(f"note: {len(unlisted)} file(s) not in the manifest (new outputs?):")
        for rel in unlisted[:20]:
            print("  ", rel)
        if len(unlisted) > 20:
            print("   ...")


if __name__ == "__main__":
    main()

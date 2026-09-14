"""Verify the downloaded repository against MANIFEST.sha256.

Fails on a missing or altered file. Files present in the tree but absent from
the manifest (for example outputs of a rerun) are reported as a note, not a
failure.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from rebuild_manifest import distributed_files  # noqa: E402


def main() -> None:
    failures = []
    listed = set()
    checked = 0
    for line in (ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, relative = line.split("  ", 1)
        listed.add(relative)
        path = ROOT / relative
        if not path.is_file():
            failures.append(f"missing: {relative}")
            continue
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            failures.append(f"modified: {relative}")
        checked += 1
    unlisted = sorted(p.relative_to(ROOT).as_posix() for p in distributed_files()
                      if p.relative_to(ROOT).as_posix() not in listed)
    if failures:
        raise SystemExit("manifest check failed\n" + "\n".join(failures))
    print(f"manifest=PASS files={checked}")
    if unlisted:
        print(f"note: {len(unlisted)} file(s) not in the manifest (new outputs?):")
        for rel in unlisted[:20]:
            print("  ", rel)
        if len(unlisted) > 20:
            print("   ...")


if __name__ == "__main__":
    main()

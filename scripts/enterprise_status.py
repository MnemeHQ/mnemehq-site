#!/usr/bin/env python3
"""Keep the Enterprise status phrase the same everywhere it is stated.

The phrase and the files that must state it live in scripts/enterprise_status.json.

Usage:
  python scripts/enterprise_status.py                      # check; exit 1 on a mismatch
  python scripts/enterprise_status.py --set "new phrase"   # replace it everywhere, retire the old one

--set only swaps the phrase, so it must still fit after "Enterprise is ...". Read the changed
sentences afterwards: a change such as going on sale needs the text around it rewritten too.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CONFIG = "scripts/enterprise_status.json"


def read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")  # bytes keep each file's own newlines


def problems(root: Path, config: dict) -> list[str]:
    found = [f"{f}: does not say \"{config['status']}\"" for f in config["files"]
             if config["status"] not in read(root / f)]
    site = root / "site"
    for path in sorted([*site.rglob("*.html"), *site.glob("*.txt")]):
        text = read(path)
        found += [f"{path.relative_to(root).as_posix()}: still says \"{old}\""
                  for old in config["retired"] if old in text]
    return found


def set_status(root: Path, new: str) -> list[str]:
    config = json.loads(read(root / CONFIG))
    old = config["status"]
    if not new.strip() or any(c in new for c in '<>&"\n') or new == old:
        raise ValueError("the new phrase must be non-empty, different and free of markup or quotes")
    changed = []
    for f in config["files"]:
        text = read(root / f)
        if old in text:
            (root / f).write_bytes(text.replace(old, new).encode("utf-8"))
            changed.append(f)
    config["retired"] = [r for r in config["retired"] if r not in new]
    if old not in new:
        config["retired"].append(old)
    config["status"] = new
    (root / CONFIG).write_bytes((json.dumps(config, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    return changed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--set", metavar="PHRASE")
    args = parser.parse_args()
    if args.set is not None:
        try:
            changed = set_status(REPO_ROOT, args.set)
        except ValueError as error:
            print(f"enterprise_status: {error}")
            return 1
        print("\n".join(f"updated {f}" for f in changed))
    found = problems(REPO_ROOT, json.loads(read(REPO_ROOT / CONFIG)))
    for item in found:
        print(f"enterprise_status: FAIL {item}")
    if not found:
        print("enterprise_status: OK")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())

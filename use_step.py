"""Puts finished code of the course into your folder, if yours does not work or if you want to compare.

    python use_step.py              which steps are there?
    python use_step.py 4            the files of steps 2 to 4, over yours
    python use_step.py 4 --diff     only show what is different

Your own files with the same names are kept next to them with .mine at the end of the name.
"""

import difflib
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEPS = sorted(path for path in (HERE / "steps").iterdir() if path.is_dir())


def files_until(name):
    """The newest version of every file up to a step."""
    names = [path.name.split("-")[0] for path in STEPS]
    if name not in names:
        raise SystemExit(f"There is no step {name}. The steps are: {', '.join(names)}")
    found = {}
    for step in STEPS[:names.index(name) + 1]:
        found |= {path.relative_to(step): path for path in sorted(step.rglob("*")) if path.is_file() and "__pycache__" not in path.parts}
    return found


def text(path):
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def main(words):
    if not words:
        for step in STEPS:
            print(step.name)
        return
    for name, source in files_until(words[0]).items():
        target = HERE / name
        if text(target) == text(source):
            continue
        if "--diff" in words:
            print("\n".join(difflib.unified_diff(text(target), text(source), f"yours: {name.as_posix()}", f"step: {name.as_posix()}", lineterm="")))
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            shutil.copyfile(target, target.with_name(target.name + ".mine"))
        shutil.copyfile(source, target)
        print("written:", name.as_posix())


if __name__ == "__main__":
    main(sys.argv[1:])

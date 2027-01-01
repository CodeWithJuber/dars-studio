#!/usr/bin/env python3
"""Find and run every test in the repository, so a new test file can never be forgotten.

    python3 tools/test_all.py               package check, syntax of every script, all Node and Python tests
    python3 tools/test_all.py --no-skips    the same, and a skipped test is a failure

Needs Node 20 or later. PDF tests are skipped without skills/write-book/requirements.txt.
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HIDDEN = {".git", ".forge", ".venv", "dist", "node_modules", "__pycache__"}


def files(pattern: str) -> list[Path]:
    return sorted(p for p in ROOT.rglob(pattern) if not HIDDEN & set(p.relative_to(ROOT).parts))


def run(job: tuple[str, list[str]], no_skips: bool) -> tuple[bool, str]:
    label, command = job
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    output = done.stdout + done.stderr
    skipped = sum(int(n) for found in re.findall(r"^(?:# |\S+ )skipped (\d+)$|skipped=(\d+)", output, re.MULTILINE)
                  for n in found if n)
    counted = [n for found in re.findall(r"^(?:# |\S+ )tests (\d+)$|^Ran (\d+) tests?", output, re.MULTILINE)
               for n in found if n]
    # A test file that runs nothing must not look like a pass.
    empty = "test" in label and not label.startswith("syntax ") and not sum(map(int, counted))
    ok = done.returncode == 0 and not empty and not (no_skips and skipped)
    line = f"{'ok  ' if ok else 'FAIL'}  {label}: " + (f"{sum(map(int, counted))} tests" if counted else "done")
    line += f", {skipped} skipped" if skipped else ""
    return ok, line if ok else f"{line}\n{output}"


def main(argv: list[str]) -> int:
    if set(argv[1:]) - {"--no-skips"}:
        print(__doc__.strip())
        return 2
    broken = []
    scripts = files("*.py")
    for path in scripts:
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as error:
            broken.append(f"{path.relative_to(ROOT)}: {error}")
    print(f"{'FAIL' if broken else 'ok  '}  Python syntax: {len(scripts)} files", *broken, sep="\n      ")

    python = [sys.executable, "-B"]
    node_tests = [p.relative_to(ROOT).as_posix() for p in files("*.test.mjs")]
    modules = [*files("*.mjs"), *files("*.js")]
    jobs = [("package check", [*python, "tools/package.py", "check"])]
    jobs += [(f"syntax {p.relative_to(ROOT).as_posix()}", ["node", "--check", str(p)]) for p in modules]
    jobs += [(f"Node tests, {len(node_tests)} files", ["node", "--test", *node_tests])]
    jobs += [(p.relative_to(ROOT).as_posix(), [*python, str(p)]) for p in files("test_*.py") if p != Path(__file__).resolve()]

    # The suites do not share files, so they can run side by side.
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        results = list(pool.map(lambda job: run(job, "--no-skips" in argv), jobs))
    for (label, _), (ok, text) in zip(jobs, results):
        if not ok or not label.startswith("syntax "):
            print(text)
    print(f"ok    Node syntax: {len(modules)} files" if all(ok for (label, _), (ok, _) in zip(jobs, results)
                                                           if label.startswith("syntax ")) else "FAIL  Node syntax")
    passed = not broken and all(ok for ok, _ in results)
    print("All passed" if passed else "Something failed, see above")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

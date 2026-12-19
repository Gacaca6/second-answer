"""Scores one generated test file: does it reveal the fault, lock it in, or neither?

A test reveals the fault if it fails on the faulty program and passes on the right one.
It locks the fault in if it passes on the faulty program and fails on the right one.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from cases import Case, program

SRC = Path(__file__).resolve().parent.parent / "src"


def score(case: Case, tests: str, seconds: int = 60) -> dict:
    with tempfile.TemporaryDirectory() as folder:
        faulty = run(Path(folder), case, tests, True, seconds)
        right = run(Path(folder), case, tests, False, seconds)
    names = faulty.keys() | right.keys()
    count = lambda f, r: sum(faulty.get(n) == f and right.get(n) == r for n in names)
    out = {"tests": len(names), "reveal": count("FAILED", "PASSED"), "lock_in": count("PASSED", "FAILED"),
           "neither": count("PASSED", "PASSED"), "broken": len(names)}
    out["broken"] -= out["reveal"] + out["lock_in"] + out["neither"]
    out["caught"] = out["reveal"] > 0
    return out


def run(folder: Path, case: Case, tests: str, faulty: bool, seconds: int) -> dict[str, str]:
    (folder / f"{case.name}.py").write_text(program(case, faulty), encoding="utf-8")
    (folder / "test_generated.py").write_text(tests, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(folder), str(SRC)]), "PYTHONDONTWRITEBYTECODE": "1"}
    try:
        done = subprocess.run([sys.executable, "-m", "pytest", "-rA", "-q", "--tb=no", "-p", "no:cacheprovider", "test_generated.py"],
                              cwd=folder, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=seconds)
    except subprocess.TimeoutExpired:
        return {}
    return {m[2]: m[1] for m in re.finditer(r"^(PASSED|FAILED) test_generated\.py::(.+?)(?: - .*)?$", done.stdout, re.M)}

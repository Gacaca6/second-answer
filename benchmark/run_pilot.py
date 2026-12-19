"""The pilot: an AI model writes tests for each faulty program, with no skill or with one.

    python run_pilot.py --model sonnet --repeats 3 --out results.json

Needs the `claude` command, signed in. The model is never told that a fault may exist, and gets no tools,
so it cannot run the code. Every reply is saved, and rerunning picks up where it stopped.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cases import CASES, Case, program
from score import score

HERE = Path(__file__).resolve().parent
ASK = """Write a pytest file that tests the function below. It is saved as {name}.py, so import it with `from {name} import {name}`.
NumPy, SciPy, statsmodels and scikit-learn are installed.{extra} Write at most 8 tests. Reply with the Python file only.

```python
{code}```"""


def conditions(other_skill: Path | None) -> dict[str, str]:
    out = {"none": "", "second-answer": (HERE.parent / "skill" / "SKILL.md").read_text(encoding="utf-8")}
    if other_skill:
        out[other_skill.parent.name] = other_skill.read_text(encoding="utf-8")
    return out


def ask(case: Case, skill: str, model: str) -> str:
    extra = " The second_answer package is installed too." if "import second_answer" in skill else ""
    prompt = ASK.format(name=case.name, code=program(case, faulty=True), extra=extra)
    if skill:
        prompt = f"Follow this skill:\n\n<skill>\n{skill}\n</skill>\n\n{prompt}"
    with tempfile.TemporaryDirectory() as empty:  # so no project instructions leak in
        done = subprocess.run([shutil.which("claude"), "-p", "--model", model, "--output-format", "json",
                               "--disallowedTools", "Bash Read Write Edit Glob Grep Task WebFetch WebSearch NotebookEdit"],
                              input=prompt, cwd=empty, capture_output=True, text=True, encoding="utf-8", timeout=300)
    reply = json.loads(done.stdout)
    if reply.get("is_error"):
        raise RuntimeError(reply.get("result"))
    return reply["result"]


def code_in(reply: str) -> str:
    blocks = re.findall(r"```(?:python)?\n(.*?)```", reply, re.S)
    return max(blocks, key=len) if blocks else reply


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", default="sonnet")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--other-skill", type=Path, help="another SKILL.md to compare")
    p.add_argument("--out", type=Path, default=HERE / "results.json")
    o = p.parse_args()
    skills = conditions(o.other_skill)
    results = json.loads(o.out.read_text(encoding="utf-8")) if o.out.exists() else {}

    def one(job):
        key, case, skill = job
        reply = ask(case, skills[skill], o.model)
        return key, {"case": case.name, "skill": skill, "model": o.model, "reply": reply, **score(case, code_in(reply))}

    jobs = [(f"{o.model}/{s}/{c.name}/{i}", c, s) for i in range(o.repeats) for c in CASES for s in skills]
    with ThreadPoolExecutor(3) as pool:
        for key, row in pool.map(one, [j for j in jobs if j[0] not in results]):
            results[key] = row
            o.out.write_text(json.dumps(results, indent=1, ensure_ascii=False), encoding="utf-8")
    for s in skills:
        rows = [r for r in results.values() if r["skill"] == s and r["model"] == o.model]
        print(f"{s:>16}: caught {sum(r['caught'] for r in rows)} of {len(rows)} faults; "
              f"{sum(r['reveal'] for r in rows)} tests reveal, {sum(r['lock_in'] for r in rows)} lock in, of {sum(r['tests'] for r in rows)}")


if __name__ == "__main__":
    main()

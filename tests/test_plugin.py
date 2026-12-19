import json

import pytest

CODE = """
import math
def mean(x): return sum(x) / len(x)
def wrapped(x):
    import statistics
    return statistics.fmean(x)
"""


@pytest.fixture
def project(pytester):
    pytester.makepyfile(mycode=CODE)
    return pytester


def run(project, body, *options):
    project.makepyfile(test_it="import statistics, second_answer\nfrom mycode import mean, wrapped\n" + body)
    return project.runpytest("-p", "second_answer.plugin", "--second-answer", *options)


def test_a_real_comparison_is_counted_with_its_version(project):
    r = run(project, "@second_answer.package('statistics.fmean')\ndef test_a():\n    assert mean([1, 2]) == statistics.fmean([1, 2])\n",
            "--second-answer-strict", "--second-answer-json=out.json")
    assert r.ret == 0
    r.stdout.fnmatch_lines(["*1  checked against another package"])
    record = json.loads((project.path / "out.json").read_text())[0]
    assert record["kind"] == "package"
    assert record["version"].startswith("Python 3.")


def test_a_direct_import_is_also_seen(project):
    r = run(project, "from statistics import fmean\n@second_answer.package('statistics.fmean')\ndef test_a():\n    assert mean([1, 2]) == fmean([1, 2])\n", "--second-answer-strict")
    assert r.ret == 0


def test_naming_a_package_without_calling_it_is_caught(project):
    r = run(project, "@second_answer.package('statistics.fmean')\ndef test_a():\n    assert mean([1, 2]) == 1.5\n", "--second-answer-strict")
    assert r.ret == 1
    r.stdout.fnmatch_lines(["*claimed a source that does not hold up", "*never called statistics.fmean"])


def test_a_circle_is_caught(project):
    r = run(project, "@second_answer.package('statistics.fmean')\ndef test_a():\n    assert wrapped([1, 2]) == statistics.fmean([1, 2])\n", "--second-answer-strict")
    assert r.ret == 1
    r.stdout.fnmatch_lines(["*wrapped itself calls fmean*"])


def test_a_function_that_does_not_exist_is_caught(project):
    r = run(project, "@second_answer.package('statistics.nonsense')\ndef test_a():\n    assert mean([1, 2]) == 1.5\n", "--second-answer-strict")
    assert r.ret == 1
    r.stdout.fnmatch_lines(["*statistics.nonsense could not be found"])


def test_silence_fails_only_in_strict_mode(project):
    body = "def test_a():\n    assert mean([1, 2]) == 1.5\n"
    assert run(project, body).ret == 0
    r = run(project, body, "--second-answer-strict")
    assert r.ret == 1
    r.stdout.fnmatch_lines(["*no outside source given"])


def test_rules_citations_and_open_admissions_pass(project):
    r = run(project, """
@second_answer.rule('adding one to every value adds one to the mean')
def test_a(): assert mean([2, 3]) == mean([1, 2]) + 1
@second_answer.published('Fisher 1925, Statistical Methods, table 4')
def test_b(): assert mean([1, 2]) == 1.5
@second_answer.unchecked('no other tool computes this')
def test_c(): assert mean([1]) == 1
""", "--second-answer-strict")
    assert r.ret == 0


def test_the_outside_package_is_left_as_it_was(project):
    r = run(project, "original = statistics.fmean\n@second_answer.package('statistics.fmean')\ndef test_a():\n    statistics.fmean([1])\n@second_answer.rule('the package must be put back')\ndef test_b():\n    assert statistics.fmean.__wrapped__ is None if hasattr(statistics.fmean, '__wrapped__') else True\n", "--second-answer-strict")
    assert r.ret == 0


def test_a_failing_test_keeps_its_own_failure(project):
    r = run(project, "@second_answer.package('statistics.fmean')\ndef test_a():\n    assert mean([1, 2]) == 9\n    statistics.fmean([1])\n")
    r.assert_outcomes(failed=1)
    r.stdout.no_fnmatch_line("*does not hold up*")


def test_vague_sources_are_refused():
    import second_answer
    for bad in (lambda: second_answer.package("scipy"), lambda: second_answer.published("a book"), lambda: second_answer.rule("ok")):
        with pytest.raises(ValueError):
            bad()


def test_without_the_option_nothing_is_printed(project):
    project.makepyfile(test_it="def test_a(): pass\n")
    r = project.runpytest("-p", "second_answer.plugin")
    r.stdout.no_fnmatch_line("*second answer*")

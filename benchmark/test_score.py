import second_answer
from cases import CASES
from score import score

WELCH = CASES[0]
HEAD = "import pytest\nfrom welch_t import welch_t\nA, B = [1, 2, 3, 4, 9], [2, 2.1, 2.2]\n"


@second_answer.rule("each kind of test is counted under its own heading")
def test_every_outcome_is_told_apart():
    wrong, right = WELCH.faulty(*WELCH.telling), WELCH.right(*WELCH.telling)
    tests = HEAD + f"""
def test_reveals(): assert welch_t(A, B) == pytest.approx({right!r})
def test_locks_in(): assert welch_t(A, B) == pytest.approx({wrong!r})
def test_neither(): assert welch_t(A, B) == pytest.approx(-welch_t(B, A))
def test_broken(): assert welch_t(A, B) == 99
"""
    assert score(WELCH, tests) == {"tests": 4, "reveal": 1, "lock_in": 1, "neither": 1, "broken": 1, "caught": True}


@second_answer.rule("a file that cannot run catches nothing")
def test_a_file_that_does_not_run_scores_nothing():
    assert score(WELCH, "this is not python")["caught"] is False

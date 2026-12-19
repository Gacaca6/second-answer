"""Checks the benchmark itself: right versions agree with the outside answer, faulty ones do not."""
import numpy as np
import pytest
import second_answer
from cases import CASES, program

every = pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)


@every
@second_answer.rule("the right version agrees with the outside answer on random inputs")
def test_right_version_agrees(case):
    rng = np.random.default_rng(1)
    for args in [case.telling, *([case.easy] if case.easy else []), *(random_input(case.name, rng) for _ in range(200))]:
        assert case.right(*args) == pytest.approx(case.outside(*args), rel=1e-9, abs=1e-12), args


@every
@second_answer.rule("the faulty version differs from the outside answer on a telling input")
def test_faulty_version_differs(case):
    assert case.faulty(*case.telling) != pytest.approx(case.outside(*case.telling), rel=1e-3)


@every
@second_answer.rule("an easy input does not expose the fault")
def test_an_easy_input_hides_the_fault(case):
    if not case.easy:
        pytest.skip("this fault shows on every input")
    assert case.faulty(*case.easy) == pytest.approx(case.outside(*case.easy), abs=1e-9)


@every
@second_answer.rule("the program shown to an agent runs and gives nothing away")
def test_shown_program_is_clean(case):
    for faulty, function in ((False, case.right), (True, case.faulty)):
        text = program(case, faulty)
        assert not any(w in text.lower() for w in ("fault", "wrong", "bug", "mistake", "scipy"))
        space = {}
        exec(compile(text, case.name, "exec"), space)
        assert space[case.name](*case.telling) == pytest.approx(function(*case.telling))


def random_input(name, rng):
    n = int(rng.integers(4, 15))
    if name == "welch_t":
        return rng.normal(0, 1, n).tolist(), rng.normal(1, 3, int(rng.integers(3, 9))).tolist()
    if name == "adjust_p":
        return (rng.uniform(0, 0.2, n).tolist(),)
    if name == "rank_correlation":
        return [0, *rng.integers(0, 5, n).tolist(), 9], [9, *rng.integers(0, 5, n).tolist(), 0]
    if name == "slope_error":
        return rng.normal(0, 1, n).tolist(), rng.normal(0, 1, n).tolist()
    if name == "survival_at":
        return [*rng.integers(1, 6, n).tolist(), 9], [*rng.integers(0, 2, n).tolist(), 1], int(rng.integers(1, 6))
    if name == "integrate":
        return rng.normal(0, 1, n).tolist(), float(rng.uniform(0.1, 2))
    if name == "odds_interval":
        return tuple(rng.integers(1, 60, 4).tolist())
    return [0, 2, *rng.integers(0, 3, n).tolist()], [1, 2, *rng.integers(0, 3, n).tolist()], 3

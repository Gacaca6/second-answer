import pytest
import scipy.stats
import second_answer
from welch import welch_t

A, B = [1, 2, 3, 4, 9], [2, 2.1, 2.2]


def test_copied_from_the_code():
    # The expected value is simply what welch_t returned, so the mistake is now protected.
    assert welch_t(A, B) == pytest.approx(0.9152, abs=1e-4)


@second_answer.rule("swapping the two groups flips the sign")
def test_swapping_the_groups():
    assert welch_t(A, B) == pytest.approx(-welch_t(B, A))


@second_answer.package("scipy.stats.ttest_ind")
def test_matches_scipy():
    assert welch_t(A, B) == pytest.approx(scipy.stats.ttest_ind(A, B, equal_var=False).statistic)

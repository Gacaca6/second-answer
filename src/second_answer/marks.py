"""The four things a test can say about its expected answer."""
import pytest


def package(call: str):
    """The expected value is computed, while the test runs, by another package.

    Name the function in full, for example ``package("scipy.stats.ttest_ind")``.
    The plugin watches that the test really calls it.
    """
    if "." not in call:
        raise ValueError(f"Name the function in full, such as 'scipy.stats.ttest_ind', not {call!r}.")
    return pytest.mark.second_answer(kind="package", source=call)


def published(citation: str):
    """The expected value was printed somewhere. Say where, down to the table or page."""
    if len(citation.split()) < 3:
        raise ValueError("Give enough of a citation for a reader to find the number.")
    return pytest.mark.second_answer(kind="published", source=citation)


def rule(statement: str):
    """The test checks a rule that must hold, such as 'doubling every weight leaves the mean alone'."""
    if len(statement.split()) < 3:
        raise ValueError("State the rule as a sentence.")
    return pytest.mark.second_answer(kind="rule", source=statement)


def unchecked(why: str):
    """There is no outside answer, and the test says so openly."""
    return pytest.mark.second_answer(kind="unchecked", source=why)

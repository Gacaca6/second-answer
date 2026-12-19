---
name: second-answer
description: Use when writing or changing tests for scientific, statistical or numerical code. Makes every expected value come from outside the code being tested.
---

# Second answer

A test written from the code can only confirm the code, mistakes included. Get each expected value from somewhere else.

## Before you write a test

1. Read what the code is **meant** to compute: its documentation, the method's name, the paper it follows. Write that down in one sentence. Do not work it out from the code.
2. Find an outside answer. Take the first of these that exists:
   - **Another package** that computes the same thing. Call it inside the test. Check its options first (degrees of freedom, corrections, how it treats ties or empty groups), because defaults differ.
   - **A published figure**: a worked example or table. Copy the inputs and the answer, and cite the page or table. Never quote a number from memory.
   - **A rule that must hold** whatever the right answer is. Doubling every weight must not move a weighted mean. Swapping two groups must flip the sign.
3. If none exists, mark the test as unchecked and say why. Do not invent a number.

Never run the code to learn what it returns and then assert that.

## Choose inputs that can expose a mistake

Easy inputs hide errors. Include cases where right and wrong methods part ways: unequal group sizes, unequal spread, ties, an empty cell, one observation, very small samples, an odd and an even count.

## Say where the answer came from

```python
import scipy.stats
import second_answer

@second_answer.package("scipy.stats.ttest_ind")
def test_welch_matches_scipy_when_groups_differ_in_size_and_spread():
    a, b = [1, 2, 3, 4, 9], [2, 2.1, 2.2]
    assert welch_t(a, b) == pytest.approx(scipy.stats.ttest_ind(a, b, equal_var=False).statistic)
```

Use `second_answer.published("...")`, `second_answer.rule("...")` or `second_answer.unchecked("...")` for the others.

## When the two answers differ

Do not change the expected value or loosen the tolerance to make the test pass. Find out why. Either the code is wrong, the outside package uses another definition, or the outside source is wrong. Report which, with the evidence, and leave the test failing if you cannot tell.

Then run `pytest --second-answer-strict`.

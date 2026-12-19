# Second Answer

When an AI model writes both a program and its tests, the tests can share the program's mistakes. Second Answer shows **where each test's expected value came from**, and catches tests whose claimed source does not hold up.

This is an early prototype. It has not yet been tried by outside users.

## See the problem

`examples/welch.py` contains a mistake: it computes Student's t statistic where Welch's is wanted. One test asserts what the code returned, so it passes and protects the mistake. The test that asks SciPy fails, as it should.

```
$ cd examples && pytest --second-answer
...
================ second answer ================
   1  checked against another package
   1  checked against a rule that must hold
   1  no outside source given
        test_welch.py::test_copied_from_the_code
FAILED test_welch.py::test_matches_scipy
```

## Use it

```
pip install -e .
```

Mark each test with the source of its answer:

```python
@second_answer.package("scipy.stats.ttest_ind")     # computed by another package, inside the test
@second_answer.published("Fisher 1925, table 4")    # printed somewhere a reader can look up
@second_answer.rule("swapping groups flips the sign")
@second_answer.unchecked("no other tool computes this")
```

- `pytest --second-answer` prints the report.
- `--second-answer-strict` also fails the run if a test gives no source, or gives one that does not hold up.
- `--second-answer-json report.json` saves it for a reviewer or a bot.

For `package`, the plugin watches the test run. It reports a test that never calls the function it names, and a circle where the code under test calls that same function itself.

**What it cannot do:** it does not confirm that a citation is real or that a rule is relevant, and it finds only direct circles. A person still has to judge those.

## The skill

`skill/SKILL.md` tells a coding agent how to find an outside answer before it writes a test.

## The benchmark

`benchmark/cases.py` holds eight small programs from different fields. Each has a right version, a version with a realistic mistake, and an outside answer. `test_cases.py` confirms that the right versions match the outside answers on 200 random inputs each, and that the faulty ones do not.

`run_pilot.py` asks an AI model to write tests for the faulty versions, with and without a skill, and counts how many mistakes they catch.

```
cd benchmark && python run_pilot.py --model sonnet --repeats 3
```

It has not been run on a model yet, so there are no results to report. `power.py` shows how large the full study needs to be.

It runs tests written by a model on your computer, so use a machine where that is acceptable.

## Related work

[rseng-agent-skills](https://github.com/fdiblen/rseng-agent-skills) is a broad set of research software skills. Its testing skill already asks agents to keep reference values and their source in the test. Second Answer checks that this was done.

MIT licence. Written with the help of an AI coding agent.

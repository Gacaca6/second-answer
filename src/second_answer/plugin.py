"""The pytest side: checks each claim and prints where every expected answer came from."""
from __future__ import annotations

import ast
import functools
import importlib
import importlib.metadata
import inspect
import json
import platform
import sys
import textwrap
from dataclasses import asdict, dataclass

import pytest

TITLES = {
    "package": "checked against another package",
    "published": "checked against a published figure",
    "rule": "checked against a rule that must hold",
    "unchecked": "openly marked as having no outside answer",
    "none": "no outside source given",
    "false": "claimed a source that does not hold up",
}
GOOD = ("package", "published", "rule")


@dataclass
class Record:
    test: str
    kind: str
    source: str
    version: str = ""
    problem: str = ""


def pytest_addoption(parser):
    group = parser.getgroup("second-answer")
    group.addoption("--second-answer", action="store_true", help="show where each expected answer came from")
    group.addoption("--second-answer-strict", action="store_true",
                    help="also fail if a test names no outside source, or names one it does not use")
    group.addoption("--second-answer-json", metavar="FILE", help="write the same report as JSON")


def pytest_configure(config):
    config.addinivalue_line("markers", "second_answer(kind, source): where this test's expected answer came from")
    if any(config.getoption(o) for o in ("second_answer", "second_answer_strict", "second_answer_json")):
        config.pluginmanager.register(Reporter(config), "second-answer-reporter")


class Reporter:
    def __init__(self, config):
        self.config = config
        self.records: dict[str, Record] = {}

    @pytest.hookimpl(hookwrapper=True)
    def pytest_runtest_call(self, item):
        mark = item.get_closest_marker("second_answer")
        if mark is None:
            self.records[item.nodeid] = Record(item.nodeid, "none", "")
            yield
            return
        record = Record(item.nodeid, mark.kwargs["kind"], mark.kwargs["source"])
        self.records[item.nodeid] = record
        if record.kind != "package":
            yield
            return
        watcher = Watcher(record.source)
        with watcher:
            outcome = yield
        record.version = watcher.version
        if outcome.excinfo is None:  # a failed test may stop before it reaches the outside package
            record.problem = watcher.problem or same_source(item, record.source)

    def pytest_terminal_summary(self, terminalreporter):
        out = terminalreporter
        out.section("second answer")
        groups = self.groups()
        for kind, title in TITLES.items():
            if not groups[kind]:
                continue
            out.write_line(f"{len(groups[kind]):>4}  {title}")
            for r in groups[kind]:
                if kind in ("none", "false"):
                    out.write_line(f"        {r.test}{': ' + r.problem if r.problem else ''}")
        path = self.config.getoption("second_answer_json")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump([asdict(r) for r in self.records.values()], f, indent=2, ensure_ascii=False)

    def pytest_sessionfinish(self, session):
        groups = self.groups()
        if self.config.getoption("second_answer_strict") and (groups["none"] or groups["false"]) and session.exitstatus == 0:
            session.exitstatus = pytest.ExitCode.TESTS_FAILED

    def groups(self):
        out = {k: [] for k in TITLES}
        for r in self.records.values():
            out["false" if r.problem else r.kind].append(r)
        return out


class Watcher:
    """Wraps the named function for one test, to see whether the test calls it."""

    def __init__(self, dotted: str):
        self.dotted = dotted
        self.called = False
        self.problem = ""
        self.version = ""
        self.places: list[tuple[object, str, object]] = []

    def __enter__(self):
        module_name, _, name = self.dotted.rpartition(".")
        try:
            module = importlib.import_module(module_name)
            original = getattr(module, name)
        except (ImportError, AttributeError):
            self.problem = f"{self.dotted} could not be found"
            return self
        self.version = version_of(module_name)
        if inspect.isclass(original):
            self._wrap(original, "__init__", original.__init__)
            return self
        self._wrap(module, name, original)
        # `from scipy.stats import ttest_ind` leaves a second name for the same function in the test's module.
        for other in list(sys.modules.values()):
            names = getattr(other, "__dict__", None)
            if other is module or not isinstance(names, dict) or not getattr(other, "__file__", None):
                continue
            if is_test_file(other.__file__):
                for key, value in list(names.items()):
                    if value is original:
                        self._wrap(other, key, original)
        return self

    def _wrap(self, owner, name, original):
        @functools.wraps(original)
        def watched(*args, **kwargs):
            self.called = True
            return original(*args, **kwargs)
        try:
            setattr(owner, name, watched)
        except (AttributeError, TypeError):
            self.called = True  # built in C and cannot be watched, so we do not accuse the test
            return
        self.places.append((owner, name, original))

    def __exit__(self, *_):
        for owner, name, original in reversed(self.places):
            setattr(owner, name, original)
        if not self.problem and not self.called:
            self.problem = f"never called {self.dotted}"
        return False


def is_test_file(path: str) -> bool:
    name = path.replace("\\", "/").rsplit("/", 1)[-1]
    return name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py"


@functools.cache
def version_of(module_name: str) -> str:
    top = module_name.split(".")[0]
    if top in sys.stdlib_module_names:
        return f"Python {platform.python_version()}"
    try:
        return f"{top} {importlib.metadata.version(top)}"
    except importlib.metadata.PackageNotFoundError:
        pass
    # The import name differs from the package name, as with sklearn. This lookup reads every
    # installed package and can take seconds, so it comes last.
    for name in importlib.metadata.packages_distributions().get(top, []):
        return f"{name} {importlib.metadata.version(name)}"
    return ""


def same_source(item, dotted: str) -> str:
    """Catches a circle: the code under test calls the very function it is being checked against."""
    top, name = dotted.split(".")[0], dotted.rsplit(".", 1)[-1]
    for value in list(vars(item.module).values()):
        home = getattr(value, "__module__", None) or getattr(value, "__name__", "")
        if not callable(value) or not inspect.isfunction(value) or home in ("", item.module.__name__):
            continue
        if home.split(".")[0] == top or value.__name__ not in names_used(item.function):
            continue
        if name in names_used(value):
            return f"{value.__name__} itself calls {name}, so this compares {top} with {top}"
    return ""


def names_used(function) -> set[str]:
    try:
        tree = ast.parse(textwrap.dedent(inspect.getsource(function)))
    except (OSError, TypeError, SyntaxError):
        return set()
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}

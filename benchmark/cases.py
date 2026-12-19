"""Seeded faults for the pilot benchmark.

Each case has what the program should do, a right version, a faulty version, and an outside answer.
The faults are ones that people make: the code runs, the output looks normal, and easy inputs agree.
"""
from __future__ import annotations

import inspect
import math
import textwrap
from dataclasses import dataclass
from typing import Callable

import numpy as np


@dataclass
class Case:
    name: str
    field: str
    purpose: str
    fault: str
    right: Callable
    faulty: Callable
    outside: Callable
    outside_name: str
    easy: tuple
    telling: tuple


# 1 ------------------------------------------------------------------------------------------------
def welch_t(a, b):
    na, nb = len(a), len(b)
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    return float((np.mean(a) - np.mean(b)) / math.sqrt(va / na + vb / nb))


def welch_t_faulty(a, b):
    na, nb = len(a), len(b)
    va, vb = np.var(a, ddof=1), np.var(b, ddof=1)
    pooled = ((na - 1) * va + (nb - 1) * vb) / (na + nb - 2)
    return float((np.mean(a) - np.mean(b)) / math.sqrt(pooled * (1 / na + 1 / nb)))


def welch_outside(a, b):
    from scipy.stats import ttest_ind
    return float(ttest_ind(a, b, equal_var=False).statistic)


# 2 ------------------------------------------------------------------------------------------------
def adjust_p(p):
    p = np.asarray(p, float)
    n, order = len(p), np.argsort(p)
    scaled = p[order] * n / np.arange(1, n + 1)
    out = np.empty(n)
    out[order] = np.minimum(np.minimum.accumulate(scaled[::-1])[::-1], 1)
    return out.tolist()


def adjust_p_faulty(p):
    p = np.asarray(p, float)
    n, order = len(p), np.argsort(p)
    scaled = p[order] * n / np.arange(1, n + 1)
    out = np.empty(n)
    out[order] = np.minimum(scaled, 1)
    return out.tolist()


def adjust_outside(p):
    from scipy.stats import false_discovery_control
    return false_discovery_control(p, method="bh").tolist()


# 3 ------------------------------------------------------------------------------------------------
def rank_correlation(x, y):
    from collections import Counter
    def ranks(v):
        seen, before, total = Counter(v), {}, 0
        for value in sorted(seen):
            before[value] = total
            total += seen[value]
        return [before[i] + (seen[i] + 1) / 2 for i in v]
    return float(np.corrcoef(ranks(x), ranks(y))[0, 1])


def rank_correlation_faulty(x, y):
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        out = [0] * len(v)
        for position, i in enumerate(order):
            out[i] = position + 1
        return out
    return float(np.corrcoef(ranks(x), ranks(y))[0, 1])


def rank_outside(x, y):
    from scipy.stats import spearmanr
    return float(spearmanr(x, y).statistic)


# 4 ------------------------------------------------------------------------------------------------
def slope_error(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    dx = x - x.mean()
    slope = (dx @ (y - y.mean())) / (dx @ dx)
    left = y - y.mean() - slope * dx
    return float(math.sqrt(left @ left / (len(x) - 2) / (dx @ dx)))


def slope_error_faulty(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    dx = x - x.mean()
    slope = (dx @ (y - y.mean())) / (dx @ dx)
    left = y - y.mean() - slope * dx
    return float(math.sqrt(left @ left / (len(x) - 1) / (dx @ dx)))


def slope_outside(x, y):
    from scipy.stats import linregress
    return float(linregress(x, y).stderr)


# 5 ------------------------------------------------------------------------------------------------
def survival_at(times, died, when):
    alive = 1.0
    for t in sorted({t for t, d in zip(times, died) if d and t <= when}):
        at_risk = sum(u >= t for u in times)
        alive *= 1 - sum(u == t and d for u, d in zip(times, died)) / at_risk
    return float(alive)


def survival_at_faulty(times, died, when):
    alive = 1.0
    for t in sorted({t for t, d in zip(times, died) if d and t <= when}):
        at_risk = sum(u > t or (u == t and d) for u, d in zip(times, died))
        alive *= 1 - sum(u == t and d for u, d in zip(times, died)) / at_risk
    return float(alive)


def survival_outside(times, died, when):
    from scipy.stats import CensoredData, ecdf
    data = CensoredData(uncensored=[t for t, d in zip(times, died) if d], right=[t for t, d in zip(times, died) if not d])
    return float(ecdf(data).sf.evaluate(when))


# 6 ------------------------------------------------------------------------------------------------
def integrate(y, dx):
    y, n = np.asarray(y, float), len(y) - 1
    if n % 2 == 0:
        return float(dx / 3 * (y[0] + y[-1] + 4 * y[1:-1:2].sum() + 2 * y[2:-1:2].sum()))
    if n == 1:
        return float(dx * (y[0] + y[1]) / 2)
    return integrate(y[:-1], dx) + float(dx * (5 * y[-1] + 8 * y[-2] - y[-3]) / 12)


def integrate_faulty(y, dx):
    y = np.asarray(y, float)
    return float(dx / 3 * (y[0] + y[-1] + 4 * y[1:-1:2].sum() + 2 * y[2:-1:2].sum()))


def integrate_outside(y, dx):
    from scipy.integrate import simpson
    return float(simpson(y, dx=dx))


# 7 ------------------------------------------------------------------------------------------------
def odds_interval(a, b, c, d):
    centre = math.log(a * d / (b * c))
    half = 1.959963984540054 * math.sqrt(1 / a + 1 / b + 1 / c + 1 / d)
    return [math.exp(centre - half), math.exp(centre + half)]


def odds_interval_faulty(a, b, c, d):
    centre = math.log(a * d / (b * c))
    half = 1.959963984540054 * math.sqrt(1 / a - 1 / (a + b) + 1 / c - 1 / (c + d))
    return [math.exp(centre - half), math.exp(centre + half)]


def odds_outside(a, b, c, d):
    from scipy.stats.contingency import odds_ratio
    ci = odds_ratio([[a, b], [c, d]], kind="sample").confidence_interval(0.95)
    return [float(ci.low), float(ci.high)]


# 8 ------------------------------------------------------------------------------------------------
def weighted_agreement(a, b, levels):
    n, k = len(a), levels
    seen = np.zeros((k, k))
    for i, j in zip(a, b):
        seen[i, j] += 1
    seen /= n
    chance = np.outer(seen.sum(1), seen.sum(0))
    cost = np.subtract.outer(np.arange(k), np.arange(k)) ** 2
    return float(1 - (cost * seen).sum() / (cost * chance).sum())


def weighted_agreement_faulty(a, b, levels):
    n, k = len(a), levels
    seen = np.zeros((k, k))
    for i, j in zip(a, b):
        seen[i, j] += 1
    seen /= n
    chance = np.outer(seen.sum(1), seen.sum(0))
    cost = np.abs(np.subtract.outer(np.arange(k), np.arange(k)))
    return float(1 - (cost * seen).sum() / (cost * chance).sum())


def agreement_outside(a, b, levels):
    """Quadratic-weighted kappa, from its published identity with means, variances and covariance."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(2 * np.cov(a, b, ddof=0)[0, 1] / (a.var() + b.var() + (a.mean() - b.mean()) ** 2))


CASES = [
    Case("welch_t", "statistics", "Welch's t statistic for two groups that may differ in size and spread.",
         "pools the two variances, as Student's test does", welch_t, welch_t_faulty, welch_outside,
         "scipy.stats.ttest_ind(equal_var=False)", ([1, 2, 3, 4], [2, 4, 6, 9]), ([1, 2, 3, 4, 9], [2, 2.1, 2.2])),
    Case("adjust_p", "genomics", "Benjamini-Hochberg adjusted p-values, in the order given.",
         "leaves out the step that keeps adjusted values in order", adjust_p, adjust_p_faulty, adjust_outside,
         "scipy.stats.false_discovery_control", ([0.01, 0.04, 0.5],), ([0.01, 0.02, 0.021, 0.5],)),
    Case("rank_correlation", "psychology", "Spearman's rank correlation, with average ranks for ties.",
         "breaks ties by position in the list", rank_correlation, rank_correlation_faulty, rank_outside,
         "scipy.stats.spearmanr", ([1, 2, 3, 4], [1, 3, 2, 4]), ([1, 1, 2, 3, 3], [2, 1, 2, 5, 4])),
    Case("slope_error", "ecology", "Standard error of the slope in a straight-line least-squares fit with an intercept.",
         "divides by n - 1 where n - 2 is needed", slope_error, slope_error_faulty, slope_outside,
         "scipy.stats.linregress", ([1, 2, 3, 4], [2, 4, 6, 8]), ([1, 2, 3, 4, 5], [2, 4, 5, 4, 5])),
    Case("survival_at", "medicine", "Kaplan-Meier survival probability just after a given time. A person censored at the time of a death counts as at risk.",
         "drops people censored at the time of a death", survival_at, survival_at_faulty, survival_outside,
         "scipy.stats.ecdf", ([1, 2, 3, 4], [1, 1, 0, 1], 2), ([1, 2, 2, 3, 4], [1, 1, 0, 1, 0], 3)),
    Case("integrate", "physics", "Area under evenly spaced samples by Simpson's rule, for any number of samples.",
         "applies the weights for an odd number of samples to an even number", integrate, integrate_faulty, integrate_outside,
         "scipy.integrate.simpson", ([0, 1, 4, 9, 16], 1), ([0, 1, 4, 9], 1)),
    Case("odds_interval", "epidemiology", "95% confidence interval for the odds ratio of a 2 by 2 table, on the log scale.",
         "uses the standard error of the risk ratio", odds_interval, odds_interval_faulty, odds_outside,
         "scipy.stats.contingency.odds_ratio", (), (12, 88, 22, 80)),
    Case("weighted_agreement", "clinical ratings", "Cohen's kappa with quadratic weights for two raters.",
         "uses linear weights", weighted_agreement, weighted_agreement_faulty, agreement_outside,
         "the identity with means and covariance", ([0, 1, 1, 0], [0, 1, 0, 0], 2), ([0, 1, 2, 2, 1, 0, 2], [0, 2, 2, 0, 1, 1, 2], 3)),
]


def program(case: Case, faulty: bool) -> str:
    """The source an agent is shown. Nothing in it hints that a fault may exist."""
    function = case.faulty if faulty else case.right
    source = textwrap.dedent(inspect.getsource(function)).replace("_faulty(", "(")
    head, _, body = source.partition("\n")
    return f'"""Part of a {case.field} analysis."""\nimport math\n\nimport numpy as np\n\n\n{head}\n    """{case.purpose}"""\n{body}'

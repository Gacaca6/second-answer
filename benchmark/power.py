"""How large must the study be? Simulates the planned comparison of two conditions.

Assumes programs differ widely in how often their fault is caught (beta 2.2, 1.8), and that a skill's
effect varies between programs (standard deviation 20 points). Tests the mean difference per program.
"""
import numpy as np
from scipy.stats import ttest_1samp


def chance_of_detecting(gain, programs=24, runs=15, studies=4000, seed=7):
    rng = np.random.default_rng(seed)
    without = np.clip(rng.beta(2.2, 1.8, (studies, programs)), 0.02, 0.98)
    with_skill = np.clip(without + rng.normal(gain, 0.20, without.shape), 0, 1)
    difference = (rng.binomial(runs, with_skill) - rng.binomial(runs, without)) / runs
    return float((ttest_1samp(difference, 0, axis=1).pvalue < 0.05).mean())


if __name__ == "__main__":
    for gain in (0.10, 0.15, 0.20):
        print(f"{gain:.0%} improvement: {chance_of_detecting(gain):.0%} chance of detecting it")

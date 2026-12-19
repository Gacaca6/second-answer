"""Welch's t statistic, with a mistake: it pools the two variances, as Student's test does."""


def welch_t(a, b):
    na, nb = len(a), len(b)
    ma, mb = sum(a) / na, sum(b) / nb
    va = sum((x - ma) ** 2 for x in a) / (na - 1)
    vb = sum((x - mb) ** 2 for x in b) / (nb - 1)
    pooled = ((na - 1) * va + (nb - 1) * vb) / (na + nb - 2)
    return (ma - mb) / (pooled * (1 / na + 1 / nb)) ** 0.5

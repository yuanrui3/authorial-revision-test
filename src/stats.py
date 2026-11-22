"""Small statistics shared by the baselines and the scoring: means, bootstrap
intervals, and an L2-regularized logistic regression for pairs.

Standard library only. Every random draw takes a seed derived from a label, so
the same inputs always give the same numbers.
"""

import math
import random

BOOTSTRAP = 2000


def mean(values):
    values = list(values)
    return sum(values) / float(len(values)) if values else float("nan")


def bootstrap_ci(values, label, draws=BOOTSTRAP, level=0.95):
    """Percentile interval for the mean, resampling the values (one per pair)."""
    values = list(values)
    if not values:
        return float("nan"), float("nan")
    rng = random.Random("bootstrap:" + label)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / float(n) for _ in range(draws))
    lo = means[int(math.floor((1 - level) / 2 * draws))]
    hi = means[min(draws - 1, int(math.ceil((1 + level) / 2 * draws)) - 1)]
    return lo, hi


def _sigmoid(z):
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def dot(w, x):
    return sum(w.get(k, 0.0) * v for k, v in x.items())


def fit_pairs(vectors, lam=0.01, iterations=300, rate=1.0):
    """Weights w such that w . x > 0 for the vectors x = f(later) - f(earlier).

    The model has no intercept, so it is antisymmetric: swapping the two
    versions negates the score, and the prediction does not depend on which
    version is shown first. Training on x with label "later" and on -x with
    label "earlier" gives the same loss as training on x alone, which is what
    this does: mean logistic loss of the margin w . x, plus lam/2 |w|^2, by
    full-batch gradient descent. Vectors are dicts of feature to value."""
    w = {}
    n = float(len(vectors))
    if not vectors:
        return w
    for _ in range(iterations):
        grad = {}
        for x in vectors:
            g = _sigmoid(-dot(w, x)) / n
            for k, v in x.items():
                grad[k] = grad.get(k, 0.0) - g * v
        for k in set(grad) | set(w):
            w[k] = w.get(k, 0.0) - rate * (grad.get(k, 0.0) + lam * w.get(k, 0.0))
    return w


def pair_score(score):
    """1 if the model's score points to the later version, 0 if to the earlier,
    one half for a tie (a coin flip)."""
    return 1.0 if score > 0 else 0.0 if score < 0 else 0.5

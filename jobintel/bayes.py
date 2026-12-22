"""Small Bayesian utilities used by the JobIntel pilot.

Two deliberately modest, auditable uses:

1. Beta-Binomial: uncertainty for a share in a tiny, non-probability sample.
   P(θ | k,n) = Beta(α+k, β+n-k) with a Jeffreys prior by default.

2. Empirical-Bayes log-salary shrinkage across cities:
   y_i = log(salary_mid_k); y_i ~ Normal(θ_city, σ²);
   θ_city ~ Normal(μ, τ²).
   Cities with fewer observations shrink towards the grand mean; we report
   the shrinkage weight and an approximate 95% interval so the audience can
   see how much the tiny sample is being trusted.

These are *uncertainty and shrinkage* tools for the sample, NOT causal
estimates or population inference. The sample is search-snippet based and
not a probability sample. The design note explains the relation to the
larger Bayesian evidence kernel.
"""
from __future__ import annotations

import math
from typing import Any, Iterable

from scipy.stats import beta as beta_dist


def beta_binomial(k: int, n: int, alpha: float = 0.5, beta: float = 0.5) -> dict[str, Any]:
    """Posterior for a binary share with a Beta prior.

    Args:
        k: successes in sample.
        n: trials in sample.
        alpha, beta: prior parameters (default Jeffreys Beta(.5,.5)).
    """
    if n < 0 or k < 0 or k > n:
        raise ValueError("need 0 <= k <= n")
    a, b = float(alpha) + k, float(beta) + (n - k)
    mean = a / (a + b)
    lo, hi = (float(x) for x in beta_dist.ppf([0.025, 0.975], a, b))
    return {
        "k": int(k), "n": int(n), "alpha_prior": alpha, "beta_prior": beta,
        "alpha_post": a, "beta_post": b,
        "posterior_mean": round(mean, 4),
        "ci95": [round(lo, 4), round(hi, 4)],
        "prob_gt_0_5": round(float(beta_dist.sf(0.5, a, b)), 4),
        "proper_prior": "Jeffreys Beta(.5,.5)",
    }


def empirical_bayes_log_salary(groups: dict[str, list[float]]) -> dict[str, Any]:
    """Normal-normal empirical Bayes shrinkage of log monthly salary by city.

    Missing / empty groups are ignored. The variance components are method-of-
    moments estimates; this is a descriptive shrinkage model and does not
    assume the city samples are representative of the population.
    """
    ys: dict[str, list[float]] = {}
    for city, values in groups.items():
        vals = [math.log(float(v)) for v in values if v is not None and float(v) > 0]
        if vals:
            ys[city] = vals
    if not ys:
        raise ValueError("no positive salary values")
    all_y = [v for vals in ys.values() for v in vals]
    grand = sum(all_y) / len(all_y)
    df_within = sum(max(0, len(v) - 1) for v in ys.values())
    if df_within:
        ss = sum(sum((y - sum(v) / len(v)) ** 2 for y in v) for v in ys.values())
        sigma2 = max(ss / df_within, 1e-6)
    else:
        sigma2 = max(sum((y - grand) ** 2 for y in all_y) / max(1, len(all_y) - 1), 1e-6)
    means = {c: sum(v) / len(v) for c, v in ys.items()}
    if len(means) > 1:
        mean_of_means = sum(means.values()) / len(means)
        observed_between = sum((m - mean_of_means) ** 2 for m in means.values()) / (len(means) - 1)
        sampling_var = sum(sigma2 / len(ys[c]) for c in ys) / len(ys)
        tau2 = max(0.0, observed_between - sampling_var)
    else:
        tau2 = 0.0
    if tau2 <= 0:
        # No detectable between-city variance: stay close to the grand mean.
        tau2 = max(sigma2 * 0.05, 1e-4)

    rows = []
    for city, vals in ys.items():
        n = len(vals)
        raw_mean = means[city]
        w = tau2 / (tau2 + sigma2 / n)
        theta = grand + w * (raw_mean - grand)
        post_sd = math.sqrt(1 / (1 / tau2 + n / sigma2))
        rows.append({
            "city": city, "n": n,
            "raw_geometric_mean_k": round(math.exp(raw_mean), 2),
            "shrunk_geometric_mean_k": round(math.exp(theta), 2),
            "shrink_weight": round(w, 3),
            "posterior_sd_log": round(post_sd, 4),
            "ci95_k": [round(math.exp(theta - 1.96 * post_sd), 2),
                       round(math.exp(theta + 1.96 * post_sd), 2)],
        })
    rows.sort(key=lambda r: (-r["shrunk_geometric_mean_k"], r["city"]))
    return {
        "model": "normal-normal empirical Bayes on log(salary_mid_k)",
        "grand_geometric_mean_k": round(math.exp(grand), 2),
        "sigma2_within_log": round(sigma2, 4),
        "tau2_between_log": round(tau2, 4),
        "cities": rows,
        "caveat": "Shrinkage only describes this exploratory snippet sample; it is not a population estimate.",
    }

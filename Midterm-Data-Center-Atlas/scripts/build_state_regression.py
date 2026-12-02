"""Negative binomial regression of each state's local-restriction count on
log2(1 + operating data centers) and log2(1 + proposed projects), by state.

Each coefficient is reported as a rate ratio per doubling: exp(b) is how many times
more restrictions a state is expected to have when its count of operating sites
(or proposals) doubles, holding the other one fixed. 95% Wald intervals come from
the observed information matrix. Models are refit without Virginia and Texas, and
with each predictor alone, as robustness checks.

Uses only numpy and pandas (NB2 model fit by maximum likelihood), so the weekly
rebuild needs no extra packages. Results match statsmodels' NegativeBinomial.

Input : site/data/state_counts.csv (build_state_counts.py)
Output: site/data/state_regression.csv, site/data/state_regression_fitted.csv
Run from the Midterm folder: python3 site/scripts/build_state_regression.py"""
from math import erfc, lgamma, sqrt
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "site" / "data"
LGAMMA = np.frompyfunc(lgamma, 1, 1)
Z = 1.959964


def loglik(theta, X, y):
    beta, alpha = theta[:-1], np.exp(theta[-1])
    mu = np.exp(X @ beta)
    r = 1 / alpha
    return float(np.sum(LGAMMA(y + r).astype(float) - lgamma(r) - LGAMMA(y + 1).astype(float)
                        + r * np.log(r / (r + mu)) + y * np.log(mu / (r + mu))))


def fit_nb2(X, y, iters=200):
    """Alternate IRLS for beta (alpha fixed) with a 1-D golden-section search for log alpha."""
    beta = np.linalg.lstsq(X, np.log(y + 0.5), rcond=None)[0]
    la = 0.0
    for _ in range(iters):
        alpha = np.exp(la)
        for _ in range(50):                       # IRLS for the NB2 GLM with log link
            mu = np.exp(X @ beta)
            w = mu / (1 + alpha * mu)
            z = X @ beta + (y - mu) / mu
            new = np.linalg.solve(X.T @ (X * w[:, None]), X.T @ (w * z))
            done = np.max(np.abs(new - beta)) < 1e-10
            beta = new
            if done:
                break
        f = lambda v: -loglik(np.r_[beta, v], X, y)
        lo, hi = -12.0, 5.0                       # golden section on log alpha
        g = (np.sqrt(5) - 1) / 2
        c, d = hi - g * (hi - lo), lo + g * (hi - lo)
        for _ in range(120):
            if f(c) < f(d):
                hi = d
            else:
                lo = c
            c, d = hi - g * (hi - lo), lo + g * (hi - lo)
        new_la = (lo + hi) / 2
        if abs(new_la - la) < 1e-9:
            la = new_la
            break
        la = new_la
    theta = np.r_[beta, la]
    # observed information by central differences on the full log-likelihood
    k, h = len(theta), 1e-4
    H = np.zeros((k, k))
    for i in range(k):
        for j in range(k):
            e_i, e_j = np.eye(k)[i] * h, np.eye(k)[j] * h
            H[i, j] = (loglik(theta + e_i + e_j, X, y) - loglik(theta + e_i - e_j, X, y)
                       - loglik(theta - e_i + e_j, X, y) + loglik(theta - e_i - e_j, X, y)) / (4 * h * h)
    cov = np.linalg.inv(-H)
    return theta, cov


sc = pd.read_csv(DATA / "state_counts.csv")
sc["x_ops"] = np.log2(1 + sc["Operating sites"])
sc["x_props"] = np.log2(1 + sc["Proposals"])
y_all = sc["Local restrictions"].to_numpy(float)

SPECS = [("Both predictors", ["x_ops", "x_props"]), ("Operating alone", ["x_ops"]), ("Proposals alone", ["x_props"])]
SAMPLES = [("All states and D.C.", sc.index), ("Without Virginia and Texas", sc.index[~sc.State.isin(["Virginia", "Texas"])])]
LABEL = {"x_ops": "Operating data centers", "x_props": "Proposed projects"}

rows = []
for spec, cols in SPECS:
    for sample, idx in SAMPLES:
        d = sc.loc[idx]
        X = np.column_stack([np.ones(len(d))] + [d[c].to_numpy(float) for c in cols])
        y = d["Local restrictions"].to_numpy(float)
        theta, cov = fit_nb2(X, y)
        for j, c in enumerate(cols, start=1):
            b, se = theta[j], np.sqrt(cov[j, j])
            zval = b / se
            p = erfc(abs(zval) / sqrt(2))                 # two-sided normal p-value
            rows.append({"model": spec, "sample": sample, "n_states": len(d), "predictor": LABEL[c],
                         "coef_log": round(b, 4), "se": round(se, 4),
                         "rate_ratio_per_doubling": round(np.exp(b), 3),
                         "ci_low": round(np.exp(b - Z * se), 3), "ci_high": round(np.exp(b + Z * se), 3),
                         "pct_change_per_doubling": round(100 * (np.exp(b) - 1), 1),
                         "p_value": round(p, 4), "alpha": round(float(np.exp(theta[-1])), 3),
                         "loglik": round(loglik(theta, X, y), 3)})

# fitted values and Pearson residuals from the main model (both predictors, all states)
X = np.column_stack([np.ones(len(sc)), sc["x_ops"], sc["x_props"]])
theta, _ = fit_nb2(X, y_all)
mu = np.exp(X @ theta[:-1])
fit = sc[["State", "Operating sites", "Proposals", "Local restrictions"]].copy()
fit["expected"] = mu.round(1)
fit["pearson_resid"] = ((y_all - mu) / np.sqrt(mu + np.exp(theta[-1]) * mu ** 2)).round(2)
fit.sort_values("pearson_resid", key=abs, ascending=False).to_csv(DATA / "state_regression_fitted.csv", index=False)

out = pd.DataFrame(rows)
out.to_csv(DATA / "state_regression.csv", index=False)
r = np.corrcoef(sc["x_ops"], sc["x_props"])[0, 1]
print(f"Wrote site/data/state_regression.csv ({len(out)} rows); correlation of the two log2 predictors: {r:.2f}")
print(out[["model", "sample", "predictor", "rate_ratio_per_doubling", "ci_low", "ci_high", "p_value", "alpha"]].to_string(index=False))

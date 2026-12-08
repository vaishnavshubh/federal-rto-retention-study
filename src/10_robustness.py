"""Robustness checks for the main difference-in-differences (spec A, agency telework drop).

1. Wild cluster bootstrap p-values (Rademacher weights, null imposed, 9,999 draws). Clustered
   standard errors can be too small with 38 clusters of very different size.
2. Placebo: pretend the mandate happened in February 2024, using only pre-mandate data
   (Jan 2023 - Jan 2025). A real design should find nothing.
3. Leave one out: re-estimate dropping each of the 10 largest telework-report units (e.g. Defense,
   VA, Treasury) in turn, to show no single agency drives the result.
"""
import numpy as np
import pandas as pd
from config import PROCESSED, OUT_TAB

OUTCOMES = ["quit_rate", "drp_rate", "vol_rate", "rif_rate", "probation_rate"]
RNG = np.random.default_rng(20250120)
B = 9999


def demean(v, ent, tim, w, tol=1e-10, max_iter=500):
    """Weighted two-way fixed-effects demeaning by alternating projections."""
    v = v.astype(float).copy()
    for _ in range(max_iter):
        old = v.copy()
        for g in (ent, tim):
            m = pd.Series(v * w).groupby(g).transform("sum") / pd.Series(w).groupby(g).transform("sum")
            v = v - m.to_numpy()
        if np.max(np.abs(v - old)) < tol:
            break
    return v


def fit(y, x, w, cl):
    """Weighted OLS of demeaned y on demeaned x with CR1 cluster-robust t-stat."""
    sw = np.sqrt(w)
    yw, xw = y * sw, x * sw
    b = (xw @ yw) / (xw @ xw)
    e = yw - b * xw
    s = pd.Series(xw * e).groupby(cl).sum().to_numpy()
    G, n = len(s), len(y)
    var = (G / (G - 1)) * ((n - 1) / (n - 2)) * (s @ s) / (xw @ xw) ** 2
    return b, b / np.sqrt(var), np.sqrt(var)


def estimate(d, outcome, post_col="post", bootstrap=False):
    d = d.dropna(subset=["dose_pp", outcome])
    w = d.start_headcount.to_numpy(float)
    dose = (d.dose_pp - d.dose_pp.mean()) / d.dose_pp.std()
    x = demean((dose * d[post_col]).to_numpy(), d.sub_code.to_numpy(), d.month.to_numpy(), w)
    y = demean(d[outcome].to_numpy(), d.sub_code.to_numpy(), d.month.to_numpy(), w)
    cl = d.cluster.to_numpy()
    b, t, se = fit(y, x, w, cl)
    res = {"outcome": outcome, "coef_per_sd": b, "se_cr1": se, "t": t,
           "n_clusters": len(np.unique(cl)), "n_obs": len(d)}
    if bootstrap:
        groups, idx = np.unique(cl, return_inverse=True)
        ts = np.empty(B)
        for i in range(B):           # null imposed: y has no x effect, so y itself is the residual
            v = RNG.choice([-1.0, 1.0], size=len(groups))[idx]
            ts[i] = fit(y * v, x, w, cl)[1]
        res["p_wild_bootstrap"] = (np.sum(np.abs(ts) >= abs(t)) + 1) / (B + 1)
    return res


def main():
    p = pd.read_csv(PROCESSED / "panel_with_dose.csv")
    p = p[p.dose_pp.notna()].copy()
    p["post"] = (p.month >= "2025-02").astype(float)

    main_rows = [estimate(p, o, bootstrap=True) | {"check": "main, wild bootstrap"} for o in OUTCOMES]

    pre = p[p.month <= "2025-01"].copy()
    pre["fake_post"] = (pre.month >= "2024-02").astype(float)
    placebo = [estimate(pre, o, "fake_post", bootstrap=True) | {"check": "placebo: fake mandate Feb 2024"}
               for o in ["quit_rate", "vol_rate", "rif_rate", "probation_rate"]]

    big = (p.drop_duplicates("sub_code").groupby("dose_unit").start_headcount.sum()
             .sort_values(ascending=False).head(10).index)
    loo = []
    for u in big:
        for o in ["quit_rate", "drp_rate", "vol_rate"]:
            loo.append(estimate(p[p.dose_unit != u], o) | {"check": f"drop {u}"})

    out = pd.DataFrame(main_rows + placebo + loo)
    out.to_csv(OUT_TAB / "robustness.csv", index=False)
    pd.set_option("display.width", 200)
    print(out.round(3).to_string())


if __name__ == "__main__":
    main()

"""FEVS 2023-2024: (a) pre-mandate telework exposure by sub-agency, (b) driver model of intent to leave.

Q91 telework schedule: 1 frequent/remote, 2 infrequent, 3 does not telework (on-site
required / not approved), 4 chooses not to. DLEAVING: A no, B yes other (incl. retiring),
C yes another federal job, D yes job outside government.
Survey weights (POSTWT) are used for all shares and in the model.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from config import RAW, INTERIM, OUT_TAB

EEI = {
    "leaders": ["Q57", "Q58", "Q59", "Q61", "Q62"],
    "supervisors": ["Q48", "Q50", "Q51", "Q52", "Q54"],
    "intrinsic": ["Q2", "Q3", "Q4", "Q6", "Q7"],
}
EXTRA = {"workload_ok": "Q5", "recognition": "Q69", "pay_sat": "Q71",
         "involvement": "Q67", "info_from_mgmt": "Q68"}
FILES = {2023: RAW / "fevs_2023/2023/2023_OPM_FEVS_PRDF_Redacted.csv",
         2024: RAW / "fevs_2024/2024/2024_OPM_FEVS_PRDF_rv20261007.csv"}


def load(year):
    items = sorted({q for v in EEI.values() for q in v} | set(EXTRA.values()) | {"Q91"})
    cols = ["POSTWT", "agency", "DAGEGRP", "DSUPER", "DFEDTEN", "DLEAVING"] + items
    if year == 2024:
        cols.append("level1")
    df = pd.read_csv(FILES[year], usecols=cols, dtype=str, low_memory=False)
    for q in items:
        df[q] = pd.to_numeric(df[q], errors="coerce")   # 'X' (do not know) -> NaN
    df["POSTWT"] = df.POSTWT.astype(float)
    df["year"] = year
    return df


def features(df):
    out = pd.DataFrame(index=df.index)
    for k, qs in EEI.items():        # percent of items answered positively (4-5)
        out[k] = (df[qs] >= 4).where(df[qs].notna()).mean(axis=1)
    for k, q in EXTRA.items():
        out[k] = (df[q] >= 4).astype(float).where(df[q].notna())
    out["tw_frequent"] = (df.Q91 == 1).astype(float).where(df.Q91.notna())
    out["tw_any"] = df.Q91.isin([1, 2]).astype(float).where(df.Q91.notna())
    out["tw_none_required"] = (df.Q91 == 3).astype(float).where(df.Q91.notna())
    out["under40"] = (df.DAGEGRP == "A").astype(float).where(df.DAGEGRP.notna())
    out["supervisor"] = (df.DSUPER == "B").astype(float).where(df.DSUPER.notna())
    out["tenure_11_20"] = (df.DFEDTEN == "B").astype(float).where(df.DFEDTEN.notna())
    out["tenure_20plus"] = (df.DFEDTEN == "C").astype(float).where(df.DFEDTEN.notna())
    out["leave_for_job"] = df.DLEAVING.isin(["C", "D"]).astype(float).where(df.DLEAVING.notna())
    out["leave_any"] = df.DLEAVING.isin(["B", "C", "D"]).astype(float).where(df.DLEAVING.notna())
    return out


def exposure(df24):
    """Weighted pre-mandate telework mix by FEVS sub-agency (level1), 2024."""
    f = features(df24).join(df24[["POSTWT", "agency", "level1"]])
    f = f.dropna(subset=["tw_frequent"])
    f["eei"] = f[list(EEI)].mean(axis=1)
    g = f.groupby(["agency", "level1"])
    res = pd.DataFrame({
        "fevs_n": g.size(),
        "fevs_tw_frequent_share": g.apply(lambda x: np.average(x.tw_frequent, weights=x.POSTWT)),
        "fevs_tw_any_share": g.apply(lambda x: np.average(x.tw_any, weights=x.POSTWT)),
        "fevs_leave_for_job_2024": g.apply(lambda x: np.average(x.leave_for_job.fillna(0), weights=x.POSTWT)),
        "fevs_eei_2024": g.apply(lambda x: np.average(x.eei.fillna(x.eei.mean()), weights=x.POSTWT)),
    }).reset_index()
    res.to_csv(INTERIM / "fevs2024_subagency_exposure.csv", index=False)
    return res


def driver_model(df, label):
    f = features(df).join(df[["POSTWT", "agency"]])
    X_cols = list(EEI) + list(EXTRA) + ["tw_frequent", "tw_none_required", "under40",
                                         "supervisor", "tenure_11_20", "tenure_20plus"]
    d = f.dropna(subset=X_cols + ["leave_for_job"])
    X = pd.get_dummies(d[X_cols].join(d.agency), columns=["agency"], drop_first=True, dtype=float)
    X = sm.add_constant(X).astype(float)
    # weights normalised to sample size so standard errors stay on the right scale
    w = d.POSTWT * len(d) / d.POSTWT.sum()
    m = sm.GLM(d.leave_for_job, X, family=sm.families.Binomial(), var_weights=w).fit(
        cov_type="cluster", cov_kwds={"groups": d.agency.astype("category").cat.codes})
    # average marginal effects: change in probability for a 0 -> 1 move in each feature
    p = m.predict(X)
    rows = []
    for c in X_cols:
        X1, X0 = X.copy(), X.copy()
        X1[c], X0[c] = 1, 0
        ame = np.average(m.predict(X1) - m.predict(X0), weights=w)
        rows.append({"model": label, "feature": c, "coef": m.params[c], "se": m.bse[c],
                     "p_value": m.pvalues[c], "ame_pp": 100 * ame})
    out = pd.DataFrame(rows)
    out["n"] = len(d)
    out["base_rate"] = np.average(d.leave_for_job, weights=d.POSTWT)
    return out


def main():
    d24, d23 = load(2024), load(2023)
    exp = exposure(d24)
    print(exp.sort_values("fevs_n", ascending=False).head(15).to_string())
    res = pd.concat([driver_model(d24, "fevs2024"), driver_model(d23, "fevs2023")])
    res.to_csv(OUT_TAB / "fevs_intent_to_leave_drivers.csv", index=False)
    print(res.round(3).to_string())


if __name__ == "__main__":
    main()

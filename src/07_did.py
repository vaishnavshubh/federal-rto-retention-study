"""Difference-in-differences and event study: did quits rise more where telework fell more?

Outcome: monthly rates per 1,000 employees by sub-agency (03_build_panel.py).
Treatment intensity ("dose"):
  A) agency-level drop in the share of employees teleworking, FY2024 -> Sept 2025
     (OPM telework reports to Congress; 05_telework_dose.py)
  B) sub-agency share of employees teleworking frequently in FEVS 2024 (pre-mandate exposure;
     06_fevs.py), as a robustness check at a finer grain.
Model: rate_it = a_i + g_t + b * dose_i * post_t + e_it, weighted by headcount,
       standard errors clustered by agency (the level where dose A is measured).
Event study: dose_i x quarter dummies, 2024Q4 omitted, to check pre-trends.
"""
import re
import numpy as np
import pandas as pd
import duckdb
from linearmodels.panel import PanelOLS
from config import RAW, INTERIM, PROCESSED, OUT_TAB, OUT_TABLEAU

OUTCOMES = ["quit_rate", "drp_rate", "vol_rate", "retire_rate", "rif_rate", "probation_rate"]


def norm(s):
    s = s.lower().replace("&", "and")
    s = re.sub(r"\bdept\b|\bdepartment of the\b|\bdepartment of\b", "department of", s)
    return re.sub(r"[^a-z]", "", s)


def agency_names():
    """OPM codes with department and agency names, from the separations files."""
    return duckdb.sql(f"""
        SELECT DISTINCT department_code, department, agency_code, agency, agency_subelement_code
        FROM read_parquet('{RAW}/opm_separations/*.parquet', union_by_name=true)
    """).df()


def _clean(s):
    s = s.lower().replace("u.s.", "us").replace("&", "and")
    s = re.sub(r"\b(the|of|and|us|united states|office|bureau|service|administration)\b", " ", s)
    return re.sub(r"[^a-z]", "", s)


def fevs_crosswalk(panel):
    """FEVS 2024 level1 codes differ from OPM sub-agency codes: match by name within agency.

    Only confident matches are kept (similarity >= 0.8); 'All Other' groups are dropped.
    The crosswalk is saved for review.
    """
    from difflib import SequenceMatcher
    names = pd.read_excel(RAW / "fevs_2024/2024/2024_OPM_FEVS_PRDF_Codebook.xlsx",
                          sheet_name="LEVEL1 Variable").rename(columns={"CODE": "level1", "NAME": "fevs_name"})
    fe = pd.read_csv(INTERIM / "fevs2024_subagency_exposure.csv").merge(names, on="level1")
    fe = fe[~fe.level1.str.endswith("ZZ")]
    subs = panel.drop_duplicates("sub_code")[["sub_code", "sub_name"]]
    rows = []
    for _, r in fe.iterrows():
        cand = subs[subs.sub_code.str[:2] == r.level1[:2]]
        best, score = None, 0.0
        for _, c in cand.iterrows():
            sc = SequenceMatcher(None, _clean(r.fevs_name), _clean(c.sub_name)).ratio()
            if sc > score:
                best, score = c.sub_code, sc
        rows.append({"level1": r.level1, "fevs_name": r.fevs_name, "sub_code_match": best,
                     "match_score": round(score, 3)})
    cw = pd.DataFrame(rows)
    cw.to_csv(INTERIM / "fevs_level1_to_opm_crosswalk.csv", index=False)
    cw = cw[cw.match_score >= 0.8]
    fe = fe.merge(cw[["level1", "sub_code_match"]], on="level1")
    fe["level1"] = fe.sub_code_match          # join key below is the OPM code
    return fe


def attach_dose(panel):
    dose = pd.read_csv(INTERIM / "telework_dose_by_report_agency.csv")
    dose = dose[dose._merge == "both"].dropna(subset=["dose_pp"])
    dose["k"] = dose.agency_report.map(norm)
    names = agency_names().drop_duplicates("agency_subelement_code")
    names["k_dept"] = names.department.fillna("").map(norm)
    names["k_agy"] = names.agency.fillna("").map(norm)
    # Departments match on department name; independent agencies on agency name.
    m = names.merge(dose[["k", "dose_pp", "tw_share_pre", "tw_share_post"]],
                    left_on="k_dept", right_on="k", how="left")
    m2 = names.merge(dose[["k", "dose_pp", "tw_share_pre", "tw_share_post"]],
                     left_on="k_agy", right_on="k", how="left")
    for c in ["dose_pp", "tw_share_pre", "tw_share_post"]:
        m[c] = m[c].fillna(m2[c])
    m["dose_unit"] = np.where(m.k_dept.isin(dose.k), m.department, m.agency)
    panel = panel.merge(m[["agency_subelement_code", "dose_unit", "dose_pp", "tw_share_pre",
                           "tw_share_post"]],
                        left_on="sub_code", right_on="agency_subelement_code", how="left")
    fe = fevs_crosswalk(panel)
    panel = panel.merge(fe[["level1", "fevs_n", "fevs_tw_frequent_share", "fevs_eei_2024",
                            "fevs_leave_for_job_2024"]],
                        left_on="sub_code", right_on="level1", how="left")
    return panel


def prep(panel):
    p = panel.copy()
    p["vol_rate"] = 1000 * (p.quits + p.drp + p.retirements) / p.start_headcount
    p["retire_rate"] = 1000 * p.retirements / p.start_headcount
    p["date"] = pd.to_datetime(p.month + "-01")
    p["post"] = (p.date >= "2025-02-01").astype(float)   # memo 2025-01-20; first full month Feb
    p["q"] = p.date.dt.to_period("Q").astype(str)
    return p


def did(p, dose_col, outcome, label):
    d = p.dropna(subset=[dose_col, outcome]).copy()
    d["dose_std"] = (d[dose_col] - d[dose_col].mean()) / d[dose_col].std()
    d["treat"] = d.dose_std * d.post
    d = d.set_index(["sub_code", "date"])
    mod = PanelOLS(d[outcome], d[["treat"]], entity_effects=True, time_effects=True,
                   weights=d.start_headcount)
    r = mod.fit(cov_type="clustered", clusters=d[["cluster"]])
    return {"spec": label, "outcome": outcome, "dose": dose_col, "coef_per_sd": r.params["treat"],
            "se": r.std_errors["treat"], "p_value": r.pvalues["treat"],
            "pre_mean": d.loc[d.post == 0, outcome].mean(),
            "n_subagencies": d.index.get_level_values(0).nunique(),
            "n_clusters": d.cluster.nunique(), "n_obs": len(d)}


def event_study(p, dose_col, outcome, base="2024Q4"):
    d = p.dropna(subset=[dose_col, outcome]).copy()
    d["dose_std"] = (d[dose_col] - d[dose_col].mean()) / d[dose_col].std()
    qs = sorted(q for q in d.q.unique() if q != base)
    for q in qs:
        d[f"x_{q}"] = d.dose_std * (d.q == q)
    d = d.set_index(["sub_code", "date"])
    cols = [f"x_{q}" for q in qs]
    r = PanelOLS(d[outcome], d[cols], entity_effects=True, time_effects=True,
                 weights=d.start_headcount).fit(cov_type="clustered", clusters=d[["cluster"]])
    out = pd.DataFrame({"quarter": qs, "coef": r.params[cols].values,
                        "se": r.std_errors[cols].values})
    out = pd.concat([out, pd.DataFrame({"quarter": [base], "coef": [0.0], "se": [0.0]})])
    out["outcome"], out["dose"] = outcome, dose_col
    return out.sort_values("quarter")


def main():
    panel = prep(attach_dose(pd.read_csv(PROCESSED / "subagency_month_panel.csv")))
    panel["cluster"] = panel.dose_unit.fillna(panel.agency_code).astype("category").cat.codes
    panel.to_csv(PROCESSED / "panel_with_dose.csv", index=False)
    cov = panel.drop_duplicates("sub_code")
    print("sub-agencies:", len(cov), "| with agency dose:", cov.dose_pp.notna().sum(),
          "| with FEVS exposure:", cov.fevs_tw_frequent_share.notna().sum())
    rows, es = [], []
    for o in OUTCOMES:
        rows.append(did(panel, "dose_pp", o, "A: agency telework drop"))
        rows.append(did(panel, "fevs_tw_frequent_share", o, "B: FEVS 2024 frequent telework share"))
        es.append(event_study(panel, "dose_pp", o))
    res = pd.DataFrame(rows)
    res.to_csv(OUT_TAB / "did_results.csv", index=False)
    pd.concat(es).to_csv(OUT_TAB / "event_study.csv", index=False)
    print(res.round(3).to_string())
    print(pd.concat(es).query("outcome=='quit_rate'").round(3).to_string())


if __name__ == "__main__":
    main()

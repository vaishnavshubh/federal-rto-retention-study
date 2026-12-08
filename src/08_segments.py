"""Segment cuts (H3): who left more in hard-hit agencies?

Annual exit rates by segment, for a baseline year (Feb 2024-Jan 2025) and the mandate year
(Feb 2025-Jan 2026). Denominators: headcount at the end of the month before each year
(Jan 2024 and Jan 2025 employment snapshots). Agencies are split at the headcount-weighted
median telework drop (dose_pp) into high- and low-dose groups.
diff-in-diff per segment = (high post - high pre) - (low post - low pre), per 100 employees.
"""
import requests
import duckdb
import numpy as np
import pandas as pd
from config import weighted_median, OPM_API, RAW, INTERIM, PROCESSED, OUT_TAB, OUT_TABLEAU, HTTP_HEADERS

SNAPS = {"pre": (2024, 1), "post": (2025, 1)}
WINDOWS = {"pre": ("202402", "202501"), "post": ("202502", "202601")}

SEG_SQL = """
  CASE WHEN age_bracket IN ('LESS THAN 20','20-24','25-29','30-34') OR age_bracket LIKE '%<%' THEN 'Under 35'
       WHEN age_bracket IN ('35-39','40-44','45-49') THEN '35-49'
       WHEN age_bracket IN ('50-54','55-59') THEN '50-59'
       WHEN age_bracket IN ('60-64','65 OR MORE') THEN '60+'
       ELSE 'Unknown' END AS age_group,
  CASE WHEN TRY_CAST(length_of_service_years AS DOUBLE) < 5 THEN 'Under 5 yrs'
       WHEN TRY_CAST(length_of_service_years AS DOUBLE) < 15 THEN '5-14 yrs'
       WHEN TRY_CAST(length_of_service_years AS DOUBLE) < 25 THEN '15-24 yrs'
       ELSE '25+ yrs' END AS service_group,
  CASE WHEN supervisory_status_code IN ('2','4','5') THEN 'Supervisor/manager' ELSE 'Non-supervisor' END AS supervisory,
  coalesce(occupational_category, 'UNKNOWN') AS occupation_category
"""
SEGS = ["age_group", "service_group", "supervisory", "occupation_category"]


def snapshot(tag, y, m):
    out = INTERIM / f"seg_headcount_{tag}.parquet"
    if out.exists():
        return out
    files = requests.get(f"{OPM_API}/employment", params={"current": "true", "year": y, "month": m},
                         headers=HTTP_HEADERS, timeout=60).json()
    v = files[0]["version"]
    tmp = RAW / f"employment_{y}{m:02d}_seg.parquet"
    tmp.write_bytes(requests.get(f"{OPM_API}/employment/{y}/{m:02d}/{v}/download",
                                 headers=HTTP_HEADERS, timeout=600).content)
    duckdb.sql(f"""COPY (SELECT agency_subelement_code AS sub_code, {SEG_SQL},
                        SUM(CAST("count" AS INTEGER)) AS headcount
                 FROM read_parquet('{tmp}') GROUP BY ALL) TO '{out}' (FORMAT parquet)""")
    tmp.unlink()
    return out


def seg_regressions(t, dose):
    """Per segment: change in annual voluntary exit rate (post - pre) per sub-agency, regressed on
    the standardised telework drop. Weighted by baseline headcount; clustered by telework-report unit."""
    import statsmodels.api as sm
    units = pd.read_csv(PROCESSED / "panel_with_dose.csv").drop_duplicates("sub_code")[["sub_code", "dose_unit"]]
    w = t.pivot_table(index=["dimension", "segment", "sub_code"], columns="period",
                      values=["voluntary", "drp", "quits", "headcount"], aggfunc="sum").dropna()
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    w = w[(w.headcount_pre >= 50) & (w.headcount_post >= 50)]
    rows = []
    for (dim, seg), g in w.groupby(level=[0, 1]):
        g = g.reset_index().merge(dose[["sub_code", "dose_pp"]], on="sub_code").merge(units, on="sub_code")
        if g.dose_unit.nunique() < 10:
            continue
        x = sm.add_constant((g.dose_pp - dose.dose_pp.mean()) / dose.dose_pp.std())
        for v in ["voluntary", "drp", "quits"]:
            dy = 100 * (g[f"{v}_post"] / g.headcount_post - g[f"{v}_pre"] / g.headcount_pre)
            m = sm.WLS(dy, x, weights=g.headcount_pre).fit(
                cov_type="cluster", cov_kwds={"groups": g.dose_unit.astype("category").cat.codes})
            rows.append({"dimension": dim, "segment": seg, "outcome": v,
                         "coef_per_sd_per_100": m.params.iloc[1], "se": m.bse.iloc[1],
                         "p_value": m.pvalues.iloc[1], "n_subagencies": len(g),
                         "n_clusters": g.dose_unit.nunique()})
    out = pd.DataFrame(rows)
    out.to_csv(OUT_TAB / "segment_regressions.csv", index=False)
    print(out[out.outcome == "voluntary"].round(3).to_string())


def main():
    dose = (pd.read_csv(PROCESSED / "panel_with_dose.csv")
              .drop_duplicates("sub_code")[["sub_code", "dose_pp", "start_headcount"]]
              .dropna())
    cut = weighted_median(dose.dose_pp, dose.start_headcount)
    dose["dose_group"] = np.where(dose.dose_pp > cut, "High telework drop", "Low telework drop")
    con = duckdb.connect()
    con.register("dose", dose)
    rows = []
    for period, (y, m) in SNAPS.items():
        hc = snapshot(period, y, m)
        lo, hi = WINDOWS[period]
        for seg in SEGS:
            df = con.sql(f"""
            WITH s AS (
              SELECT agency_subelement_code AS sub_code, {SEG_SQL},
                     CAST("count" AS INTEGER) AS n, separation_category_code AS code, drp_indicator
              FROM read_parquet('{RAW}/opm_separations/*.parquet', union_by_name=true)
              WHERE personnel_action_effective_date_yyyymm BETWEEN '{lo}' AND '{hi}'
            ), sx AS (
              SELECT d.dose_group, sub_code, {seg} AS segment,
                     SUM(n) FILTER (WHERE code = 'SC' AND drp_indicator <> 'Y') AS quits,
                     SUM(n) FILTER (WHERE drp_indicator = 'Y') AS drp,
                     SUM(n) FILTER (WHERE code IN ('SC','SD','SE','SG') OR drp_indicator = 'Y') AS voluntary
              FROM s JOIN dose d USING (sub_code) GROUP BY ALL
            ), hx AS (
              SELECT d.dose_group, sub_code, {seg} AS segment, SUM(headcount) AS headcount
              FROM read_parquet('{hc}') h JOIN dose d USING (sub_code) GROUP BY ALL
            )
            SELECT '{period}' AS period, '{seg}' AS dimension, hx.*, coalesce(quits,0) quits,
                   coalesce(drp,0) drp, coalesce(voluntary,0) voluntary
            FROM hx LEFT JOIN sx USING (dose_group, sub_code, segment)
            """).df()
            rows.append(df)
    t_sub = pd.concat(rows)
    seg_regressions(t_sub, dose)
    t = (t_sub.groupby(["period", "dimension", "dose_group", "segment"], as_index=False)
              [["headcount", "quits", "drp", "voluntary"]].sum())
    for c in ["quits", "drp", "voluntary"]:
        t[f"{c}_per_100"] = 100 * t[c] / t.headcount
    t.to_csv(OUT_TABLEAU / "segment_exit_rates.csv", index=False)
    w = t.pivot_table(index=["dimension", "segment"], columns=["dose_group", "period"],
                      values=["voluntary_per_100", "quits_per_100", "drp_per_100"])
    out = []
    for v in ["voluntary_per_100", "quits_per_100", "drp_per_100"]:
        h, l = w[(v, "High telework drop")], w[(v, "Low telework drop")]
        out.append(((h["post"] - h["pre"]) - (l["post"] - l["pre"])).rename(f"did_{v}"))
    did = pd.concat(out, axis=1).reset_index()
    did.to_csv(OUT_TAB / "segment_did.csv", index=False)
    print("dose cut (pp):", round(cut, 1))
    print(did.round(2).to_string())


if __name__ == "__main__":
    main()

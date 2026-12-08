"""Tableau-ready extracts (one row per grain) and the core figures."""
import duckdb
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import weighted_median, RAW, INTERIM, PROCESSED, OUT_TAB, OUT_TABLEAU, OUT_FIG


def main():
    p = pd.read_csv(PROCESSED / "panel_with_dose.csv")
    names = duckdb.sql(f"""SELECT DISTINCT agency_subelement_code AS sub_code, department, agency
        FROM read_parquet('{RAW}/opm_separations/*.parquet', union_by_name=true)""").df() \
        .drop_duplicates("sub_code")
    p = p.merge(names, on="sub_code", how="left")
    first = p.drop_duplicates("sub_code")   # first month = Jan 2023 headcount, as in 08_segments.py
    med = weighted_median(first.dose_pp, first.start_headcount)
    p["dose_group"] = np.where(p.dose_pp.isna(), "No telework data",
                               np.where(p.dose_pp > med, "High telework drop", "Low telework drop"))
    cols = ["month", "department", "agency", "sub_code", "sub_name", "dose_unit", "dose_group",
            "tw_share_pre", "tw_share_post", "dose_pp", "start_headcount", "quits", "drp",
            "retirements", "rif", "terminations_other", "transfers_out", "probation_proxy", "all_seps",
            "quit_rate", "drp_rate", "vol_rate", "rif_rate", "probation_rate", "post"]
    p[cols].rename(columns={"sub_code": "subagency_code", "sub_name": "subagency",
                            "dose_unit": "telework_report_unit"}) \
        .to_csv(OUT_TABLEAU / "subagency_month_panel.csv", index=False)

    # Group trend: headcount-weighted monthly rates by dose group
    g = p[p.dose_group != "No telework data"].groupby(["month", "dose_group"]).agg(
        headcount=("start_headcount", "sum"), quits=("quits", "sum"), drp=("drp", "sum"),
        retirements=("retirements", "sum")).reset_index()
    for c in ["quits", "drp", "retirements"]:
        g[f"{c}_per_1000"] = 1000 * g[c] / g.headcount
    g["voluntary_per_1000"] = g[["quits_per_1000", "drp_per_1000", "retirements_per_1000"]].sum(axis=1)
    g.to_csv(OUT_TABLEAU / "dose_group_month_trend.csv", index=False)

    dose = pd.read_csv(INTERIM / "telework_dose_by_report_agency.csv")
    dose[dose._merge == "both"][["agency_report", "emp_fy2024", "tw_fy2024", "tw_share_pre",
                                  "emp_fy2025", "tw_fy2025", "tw_share_post", "dose_pp"]] \
        .to_csv(OUT_TABLEAU / "agency_telework_dose.csv", index=False)

    # One row per telework-report agency: dose vs exits in the mandate year (scatter view, no joins needed)
    w = p[(p.month >= "2025-02") & (p.month <= "2026-01") & p.dose_pp.notna()]
    a = w.groupby("dose_unit").agg(dose_pp=("dose_pp", "first"), tw_share_pre=("tw_share_pre", "first"),
                                   tw_share_post=("tw_share_post", "first"), headcount=("start_headcount", "mean"),
                                   person_months=("start_headcount", "sum"), quits=("quits", "sum"),
                                   drp=("drp", "sum"), retirements=("retirements", "sum")).reset_index()
    for c in ["quits", "drp", "retirements"]:
        a[f"{c}_per_1000_month"] = 1000 * a[c] / a.person_months
    a["voluntary_per_1000_month"] = a[["quits_per_1000_month", "drp_per_1000_month", "retirements_per_1000_month"]].sum(axis=1)
    a.rename(columns={"dose_unit": "agency"}).to_csv(OUT_TABLEAU / "agency_mandate_year_exits.csv", index=False)

    j = pd.read_csv(RAW / "jolts_quits.csv")
    j[j.date >= "2023-01-01"].to_csv(OUT_TABLEAU / "jolts_quit_benchmark.csv", index=False)

    for f in ["event_study.csv", "did_results.csv", "fevs_intent_to_leave_drivers.csv", "segment_did.csv",
              "robustness.csv", "segment_regressions.csv"]:
        pd.read_csv(OUT_TAB / f).to_csv(OUT_TABLEAU / f, index=False)

    # Figures
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for grp, c in [("High telework drop", "#c2410c"), ("Low telework drop", "#2563eb")]:
        s = g[g.dose_group == grp]
        ax.plot(pd.to_datetime(s.month), s.voluntary_per_1000, color=c, label=grp)
    ax.axvline(pd.Timestamp("2025-01-20"), color="grey", ls="--", lw=1)
    ax.set_title("Voluntary exits per 1,000 employees (quits + deferred resignations + retirements)")
    ax.legend(frameon=False); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(OUT_FIG / "voluntary_exits_by_dose_group.png", dpi=150)

    es = pd.read_csv(OUT_TAB / "event_study.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharex=True)
    for ax, o, t in [(axes[0], "quit_rate", "Ordinary quits"), (axes[1], "drp_rate", "Deferred resignations")]:
        s = es[es.outcome == o].sort_values("quarter")
        x = range(len(s))
        ax.errorbar(x, s.coef, yerr=1.96 * s.se, fmt="o", color="#111827", ms=4, capsize=2)
        ax.axhline(0, color="grey", lw=0.8)
        ax.axvline(list(s.quarter).index("2024Q4") + 0.5, color="grey", ls="--", lw=1)
        ax.set_xticks(list(x)); ax.set_xticklabels(s.quarter, rotation=90, fontsize=7)
        ax.set_title(f"{t}: effect per 1 SD telework drop"); ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("per 1,000 employees per month")
    fig.tight_layout(); fig.savefig(OUT_FIG / "event_study.png", dpi=150)
    # The GitHub Pages site is served from docs/, so it needs its own copy of the figures.
    import shutil
    assets = OUT_FIG.parents[1] / "docs" / "assets"
    assets.mkdir(exist_ok=True)
    for f in OUT_FIG.glob("*.png"):
        shutil.copy(f, assets / f.name)
    print("extracts:", sorted(x.name for x in OUT_TABLEAU.glob("*.csv")))
    print("weighted median dose (pp):", round(med, 1))


if __name__ == "__main__":
    main()

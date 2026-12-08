"""Telework 'dose' by agency: share of all employees teleworking before vs after the mandate.

Source: OPM Status of Telework reports to Congress, Appendix 1 (agency table).
- 2025 report = FY2024 data (pre-mandate)
- 2026 report = FY2025 data (two-week snapshot, Sept 7-20, 2025: post-mandate)
dose = pre share - post share (percentage points). Larger = harder hit by the mandate.
"""
import re
import requests
import pdfplumber
import pandas as pd
from config import RAW, INTERIM

BASE = "https://www.opm.gov/telework/history-legislation-reports/"
REPORTS = {
    "fy2024": "status-of-telework-in-the-federal-government-2025.pdf",
    "fy2025": "status-of-telework-in-the-federal-government-2026-pdf-file.pdf",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (research; federal-rto-retention-study)"}
OUT = RAW / "telework_reports"
OUT.mkdir(parents=True, exist_ok=True)


def fetch():
    for fy, name in REPORTS.items():
        p = OUT / f"telework_report_{fy}.pdf"
        if not p.exists():
            r = requests.get(BASE + name, headers=HEADERS, timeout=300)
            r.raise_for_status()
            p.write_bytes(r.content)


def dump_appendix_pages(fy):
    """Print pages that look like the agency appendix (used to write the parser)."""
    with pdfplumber.open(OUT / f"telework_report_{fy}.pdf") as pdf:
        print(fy, len(pdf.pages), "pages")
        for i, pg in enumerate(pdf.pages):
            t = pg.extract_text() or ""
            if re.search(r"Appendix\s*1|Eligible.*Teleworking", t, re.I):
                print(f"--- page {i+1}\n{t[:1500]}")


if __name__ == "__main__":
    fetch()
    import sys
    if "--inspect" in sys.argv:
        for fy in REPORTS:
            dump_appendix_pages(fy)


def _num(s):
    s = (s or "").replace(",", "").replace("%", "").strip()
    return float(s) if re.fullmatch(r"\d+(\.\d+)?", s) else None


def parse(fy):
    """Appendix 1 rows -> agency, employees, eligible, teleworking (counts only)."""
    rows = []
    with pdfplumber.open(OUT / f"telework_report_{fy}.pdf") as pdf:
        in_app1 = False
        for pg in pdf.pages:
            text = pg.extract_text() or ""
            if re.search(r"Appendix 1\.", text):
                in_app1 = True
            if re.search(r"Appendix 2\.", text):
                # Appendix 2 starts on this page; stop after taking tables above it
                in_app1 = in_app1 and "Appendix 1" in text
                if not in_app1:
                    break
            if not in_app1:
                continue
            for t in pg.extract_tables():
                for r in t:
                    name = re.sub(r"\s+", " ", (r[0] or "")).strip()
                    vals = [v for v in r[1:] if v not in (None, "")]
                    if not name or name == "Agency" or len(vals) < 3:
                        continue
                    emp, elig, tw = (_num(v) for v in vals[:3])
                    rows.append({"agency_report": name, f"emp_{fy}": emp,
                                 f"elig_{fy}": elig, f"tw_{fy}": tw})
    df = pd.DataFrame(rows).drop_duplicates("agency_report")
    return df


def build():
    a, b = parse("fy2024"), parse("fy2025")
    alias = {"departmentofwar": "departmentofdefense",  # renamed in 2025
             "occupationalsafetyandhealth": "occupationalsafetyandhealthreviewcommission",
             "permittingcouncil": "federalpermittingimprovementsteeringcouncil"}
    key = lambda s: (lambda k: alias.get(k, k))(
        re.sub(r"eop$", "", re.sub(r"[^a-z]", "", s.lower().replace("&", "and"))))
    a["k"], b["k"] = a.agency_report.map(key), b.agency_report.map(key)
    d = a.merge(b.drop(columns="agency_report"), on="k", how="outer", indicator=True)
    d["tw_share_pre"] = d.tw_fy2024 / d.emp_fy2024
    d["tw_share_post"] = d.tw_fy2025 / d.emp_fy2025
    d["dose_pp"] = 100 * (d.tw_share_pre.clip(upper=1) - d.tw_share_post.clip(upper=1))
    d.to_csv(INTERIM / "telework_dose_by_report_agency.csv", index=False)
    return d


if __name__ == "__main__" and "--build" in __import__("sys").argv:
    d = build()
    print(d._merge.value_counts())
    print(d.sort_values("emp_fy2024", ascending=False)
           [["agency_report", "emp_fy2024", "tw_share_pre", "tw_share_post", "dose_pp", "_merge"]]
           .head(40).to_string())
    print(d[d._merge != "both"][["agency_report", "k"]].to_string())

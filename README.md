# Did the federal return-to-office mandate push people out?

**Business question:** when an organization ends most remote work, does it lose more people, who leaves, and through which door? This project answers it with real data from the 2025 federal return-to-office mandate. It compares agencies where telework collapsed with agencies where it barely changed.

**Short answer:** yes, but not the way most people expect. Agencies with bigger telework drops lost more people. Almost all of the extra exits came through the one-time Deferred Resignation Program, not ordinary resignations. Ordinary quit rates moved the same way everywhere. After the wave, exits in hard-hit agencies fell slightly below trend, which points to departures being pulled forward. The extra exits were concentrated among employees aged 50+ with long service. The pattern survives a placebo test and leave-one-agency-out checks. With only 38 agencies, the evidence is suggestive rather than conclusive (wild-bootstrap p = 0.08).

| Mandate year (Feb 2025 to Jan 2026), per 1,000 employees per month | High telework drop | Low telework drop |
|---|---|---|
| Deferred resignations | 10.2 | 3.9 |
| Ordinary quits (baseline Jan 2023 to Jan 2025) | 3.7 (3.3) | 3.5 (3.1) |
| Retirements outside the program (baseline) | 4.0 (2.4) | 2.6 (2.2) |

Source: `outputs/tableau/dose_group_month_trend.csv`. The regression estimates, event study and robustness checks are in [the case study](https://vaishnavshubh.github.io/federal-rto-retention-study/) ([source](docs/index.md)).

![Voluntary exits by group](outputs/figures/voluntary_exits_by_dose_group.png)

## What's inside
- [Case study](docs/index.md): question, answer, evidence, recommendation, monitoring plan
- [Methodology](docs/methodology.md): data, the difference-in-differences design, assumptions and checks
- [Measurement framework](docs/measurement-framework.md): a reusable one-pager for evaluating any workforce policy
- [Interactive Tableau dashboard](https://public.tableau.com/app/profile/shubh.vaishnav/viz/Return-to-officeandRetentionthe2025FederalMandate/Dashboard) on Tableau Public
- [Dashboard spec](docs/dashboard-spec.md) and [Tableau extracts](outputs/tableau/) with a [data dictionary](outputs/tableau/data_dictionary.md)

## Data
All public: OPM Federal Workforce Data (monthly separations and headcount, January 2023 to October 2026), OPM telework reports to Congress (FY2024 and FY2025), OPM FEVS 2023 and 2024 respondent files, and BLS JOLTS quit rates via FRED. See [data/SOURCES.md](data/SOURCES.md).

## Known limitation
OPM cancelled the 2025 Federal Employee Viewpoint Survey and ended the government-wide survey in 2026. There is no post-mandate engagement survey, so this study measures what people did (departures), not what they said. Survey data from 2023 and 2024 is used only for pre-mandate drivers of intent to leave.

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pre-commit install            # blocks commits containing secrets or large files
cd src
python 01_download_opm.py       # about 2.5 GB of downloads, reduced to small files as it goes
python 02_download_benchmarks.py
python 03_build_panel.py
python 04_download_fevs.py
python 05_telework_dose.py --build
python 06_fevs.py
python 07_did.py
python 08_segments.py
python 10_robustness.py        # about 1 minute (wild bootstrap)
python 09_extracts.py
```

# Did Ending Remote Work Push Federal Employees Out?

**📄 Case study: https://vaishnavshubh.github.io/federal-rto-retention-study/** · **📊 [Live dashboard (Tableau Public)](https://public.tableau.com/app/profile/shubh.vaishnav/viz/Return-to-officeandRetentionthe2025FederalMandate/Dashboard)**

A people-analytics study of the January 2025 federal return-to-office memo. It compares 253 federal sub-agencies where telework collapsed with ones where it barely changed, splits every departure by type, and stress-tests the result. An HR or workforce-planning team can use it to see **who a return-to-office policy really costs, and through which door they leave**.

Built entirely on **real public data** from the Office of Personnel Management (OPM) and the Bureau of Labor Statistics, January 2023 to October 2026.

**Shubh Vaishnav** · [LinkedIn](https://www.linkedin.com/in/shubh-vaishnav/) · [Portfolio](https://vaishnavshubh.github.io/) · shubh.vaishnav.sv@gmail.com

---

## Results at a glance

| | Result |
|---|---|
| **Did hard-hit agencies lose more people?** | Yes. Voluntary exits rose by **1.2 per 1,000 employees a month** for each standard deviation of telework drop (wild-bootstrap p = **0.08**: suggestive, not conclusive) |
| **Through which door?** | The one-time deferred resignation offer, not ordinary quits. In the mandate year it ran at **10.2 vs 3.9** per 1,000 a month in hard-hit vs lightly hit agencies (**2.6×**). Ordinary quits did not rise (**−0.2**) |
| **Who left?** | Older, long-serving staff: **+5.7** exits per 100 a year per SD for employees 60 and over, and **+4.8** for those with 25+ years of service |
| **What drives intent to leave?** | In 1.1 million survey answers, meaningful work (**−15.7 points**), pay (**−8.6**) and trust in leaders (**−7.2**) matter far more than telework schedule |

## The problem in one paragraph

Every large employer is deciding how much remote work to allow, and the usual fear is that ending it will drive good people out. Most companies can't test this, because their policies change gradually and their HR data is private. The US federal government is the exception: one memo on January 20, 2025 ordered everyone back to the office, its personnel records are public, and agencies were hit very unevenly (some had most staff teleworking, others almost none). The same year also brought a buyout offer, layoffs, probationary firings and a hiring freeze, so a simple before-and-after comparison would blame the mandate for all of it. I measured how much telework each agency actually lost, then compared how departures changed in hard-hit agencies versus lightly hit ones, separately for each type of exit.

## Who this README is for

- **Business and non-technical readers:** the [case study](https://vaishnavshubh.github.io/federal-rto-retention-study/) tells the story in two minutes, and the [dashboard](https://public.tableau.com/app/profile/shubh.vaishnav/viz/Return-to-officeandRetentionthe2025FederalMandate/Dashboard) lets you explore it. The [measurement framework](docs/measurement-framework.md) is a one-page method any HR team can reuse for its own policy.
- **Technical reviewers:** start with the [methodology](docs/methodology.md) (design, formulas, assumptions and checks), then the [code guide](#code-guide) below.

## Tech stack

| Layer | Tools |
|---|---|
| Data sources | OPM Federal Workforce Data API (monthly separations and headcount), OPM telework reports to Congress (PDF), OPM Federal Employee Viewpoint Survey (FEVS) files, BLS JOLTS via FRED |
| Ingestion | **Python** (requests, pdfplumber): scripted, re-runnable downloads; PDF tables parsed into data |
| Transformation | **SQL** on **DuckDB**: queries run straight on folders of parquet files, no database server |
| Analysis | **Python** (pandas, linearmodels, statsmodels, NumPy): difference-in-differences, event study, wild cluster bootstrap, weighted logistic regression |
| Dashboard | **Tableau Public**, built from tidy extracts with a data dictionary |
| Automation | GitHub Actions builds and publishes the case study on every push; pre-commit hooks block secrets and large files |

## Approach

1. **Frame the business question:** when telework ends, do more people leave, who, and through which door? Three hypotheses fixed in advance: ordinary quits, total voluntary exits, and differences by segment
2. **Source the data:** monthly separations and headcount for every federal sub-agency, two telework reports to Congress, two years of survey files and a national quit-rate benchmark, all public
3. **Build the panel:** 253 sub-agencies × 46 months, every exit sorted into quits, deferred resignations, retirements, layoffs and probationary firings, as rates per 1,000 employees
4. **Measure the shock:** each agency's drop in the share of staff teleworking, from FY2024 to September 2025, parsed from the PDF reports. A continuous "dose", because every agency got the same memo
5. **Estimate the effect:** difference-in-differences with sub-agency and month fixed effects, weighted by headcount, errors clustered by agency, plus an event study to check the pre-mandate trends
6. **Stress-test:** a wild cluster bootstrap (only 38 agencies), a placebo with a fake 2024 mandate date, leave-one-agency-out, and "should show nothing" outcomes (layoffs and firings)
7. **Explain the why:** a weighted logistic regression on 1.1 million FEVS answers, reported as percentage-point effects on intent to leave
8. **Deliver:** a Tableau dashboard, a case study site and a reusable measurement framework

<p align="center">
  <img src="outputs/figures/voluntary_exits_by_dose_group.png" width="48%" alt="Voluntary exits per 1,000 employees in high vs low telework-drop agencies">
  <img src="outputs/figures/event_study.png" width="48%" alt="Event study: effect per standard deviation of telework drop, by quarter">
</p>

## Key findings

- **The mandate pulled exits forward through the buyout.** Hard-hit agencies lost more people, but almost all of the extra came through the Deferred Resignation Program, landing in late 2025 when takers came off paid leave. Afterwards, exits in hard-hit agencies dipped slightly below trend, which points to departures being brought forward rather than created.
- **It cost experience, not juniors.** The effect is concentrated among employees aged 60+ and those with 25+ years of service, many of them near retirement anyway. Under-35s show no clear effect.
- **The design holds up.** Before 2025, hard-hit and lightly hit agencies moved in parallel. A fake 2024 mandate date shows nothing. Dropping any one of the ten largest agencies keeps the estimate positive. Layoffs and probationary firings show no link to the telework drop.
- **Telework schedule is a weak lever on its own.** In the survey, staff required to be on site were 3.1 points *less* likely to plan to leave, and frequent teleworkers no more or less likely. How people feel about their work, pay and leaders matters several times more.

## Caveats

- **Confounders in the same year:** the buyout, layoffs, probationary firings and a hiring freeze all happened in 2025. Month fixed effects remove anything that hit every agency at once, but not agency-specific differences in how hard these were pushed.
- **Few clusters:** the telework drop is measured for 38 agencies, with Defense alone about a third of employees. The bootstrap p-values (0.08 for voluntary exits, 0.15 for deferred resignations) are the honest ones.
- **No post-mandate survey:** OPM cancelled the 2025 FEVS and ended the government-wide survey in 2026, so this study measures what people did, not what they said. Survey data covers 2023 and 2024 only.
- **Approximations:** probationary firings are approximated as terminations of staff with under a year of service, and the "after" telework figure is a two-week snapshot from September 2025.

---

## Code guide

The pipeline runs top to bottom. Each file has a header explaining what it does and why.

### Python and SQL pipeline: [`src/`](src/)
| File | What it does |
|---|---|
| [`config.py`](src/config.py) | Shared settings: study window, paths, the 500-employee minimum (no secrets) |
| [`01_download_opm.py`](src/01_download_opm.py) | Downloads monthly separations from the OPM API and reduces the large employment files to headcount by sub-agency |
| [`02_download_benchmarks.py`](src/02_download_benchmarks.py) | Downloads BLS JOLTS quit rates (private and government) from FRED |
| [`03_build_panel.py`](src/03_build_panel.py) | DuckDB SQL: the sub-agency × month panel, with every exit type as a rate per 1,000 employees |
| [`04_download_fevs.py`](src/04_download_fevs.py) | Downloads the FEVS 2023 and 2024 respondent-level files |
| [`05_telework_dose.py`](src/05_telework_dose.py) | Parses the telework reports' agency tables from PDF and computes each agency's telework drop |
| [`06_fevs.py`](src/06_fevs.py) | Survey telework mix by sub-agency, and the weighted logistic model of intent to leave |
| [`07_did.py`](src/07_did.py) | Matches the telework drop to sub-agencies, then runs the difference-in-differences and event study |
| [`08_segments.py`](src/08_segments.py) | Exit rates and regressions by age, years of service, supervisory status and occupation |
| [`10_robustness.py`](src/10_robustness.py) | Wild cluster bootstrap, placebo test and leave-one-agency-out |
| [`09_extracts.py`](src/09_extracts.py) | Tableau extracts and figures (run last: it reads the robustness and segment tables) |

### Outputs, docs and site
| File | What it does |
|---|---|
| [`outputs/tableau/`](outputs/tableau/) | Dashboard-ready CSVs, one row per grain, with a [data dictionary](outputs/tableau/data_dictionary.md) |
| [`outputs/tables/`](outputs/tables/) · [`outputs/figures/`](outputs/figures/) | Model results and charts |
| [`data/processed/`](data/processed/) | The analysis panel, with and without the telework drop attached |
| [`docs/`](docs/) | [Case study source](docs/index.md), [methodology](docs/methodology.md), [measurement framework](docs/measurement-framework.md), [dashboard spec](docs/dashboard-spec.md) |
| [`data/SOURCES.md`](data/SOURCES.md) | Source URLs and download dates (raw data is downloaded, never committed) |
| [`.github/workflows/pages.yml`](.github/workflows/pages.yml) · [`site/build_page.py`](site/build_page.py) | Builds the case study from the committed outputs and publishes it to GitHub Pages |

## Run it

**On a laptop (about 2.5 GB of downloads, reduced to small files as it goes):**
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pre-commit install            # blocks commits containing secrets or large files
cd src
python 01_download_opm.py && python 02_download_benchmarks.py && python 03_build_panel.py
python 04_download_fevs.py && python 05_telework_dose.py --build && python 06_fevs.py
python 07_did.py && python 08_segments.py
python 10_robustness.py       # about 1 minute (wild bootstrap, 9,999 draws)
python 09_extracts.py
```
Everything runs on free tools. No cloud account or API key is needed.

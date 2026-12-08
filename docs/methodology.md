# Methodology

## Data and grain
- **Outcome panel:** sub-agency by month, January 2023 to October 2026 (`src/03_build_panel.py`). Separations come from OPM's EHRI Dynamics files. The denominator is the prior month-end headcount from EHRI Status files. Sub-agencies averaging under 500 employees before the mandate are dropped as too noisy. That leaves 263 sub-agencies, 253 of which have a telework measure.
- **Exit types** (`separation_category_code`, `drp_indicator`):
  - *Quits:* SC, excluding deferred resignations
  - *Deferred resignations:* any separation with `drp_indicator = Y`
  - *Retirements:* SD, SE and SG, excluding deferred resignations
  - *Reductions in force:* SH
  - *Probationary firings (approximation):* terminations (SJ, SL) of employees with under 1 year of service, excluding deferred resignations. OPM does not flag probationary terminations, so this proxy also catches other early-tenure terminations.
  - *Voluntary:* quits + deferred resignations + retirements
- **Treatment intensity ("dose"):** the drop in the share of all employees teleworking, from FY2024 to the September 2025 snapshot, from OPM's telework reports to Congress (`src/05_telework_dose.py`). It is measured for 38 agencies or departments and assigned to each of their sub-agencies. The median is 33 points and the standard deviation 17 points.
- **Robustness dose:** the share of each sub-agency's 2024 FEVS respondents who teleworked frequently (Q91 = 1). FEVS sub-agency codes differ from OPM codes, so they are matched by name within agency, keeping matches with a similarity of 0.8 or more. That gives 78 sub-agencies in 11 agencies. The crosswalk is saved for review.

## Design
Difference-in-differences with a continuous dose:

rate_it = a_i + g_t + b × dose_i × post_t + e_it

- a_i: sub-agency fixed effects (permanent differences between units)
- g_t: month fixed effects (anything that hit everyone at once, such as the hiring freeze, the labor market and the government-wide deferred resignation offer)
- post_t: February 2025 onward, the first full month after the January 20 memo
- b: extra exits per 1,000 employees per month for each standard deviation of dose
- Weighted by headcount. Standard errors are clustered by the unit where dose is measured (38 clusters).

**Event study:** dose × quarter dummies, with 2024Q4 as the reference, to check that hard-hit and lightly hit agencies were on parallel paths before the mandate (`outputs/tables/event_study.csv`). Pre-period quit coefficients are small (−0.06 to 0.23) and not significant.

**Segments:** annual exit rates by age, length of service, supervisory status and occupation category. The baseline year is February 2024 to January 2025 and the mandate year February 2025 to January 2026. Denominators are the January 2024 and January 2025 headcounts. Agencies are split at the headcount-weighted median dose (33.1 points; the Department of Defense sits at the median and falls in the low group). Each segment's result is (high post − high pre) − (low post − low pre), per 100 employees (`src/08_segments.py`).

**Segment regressions:** for each segment, each sub-agency's change in annual exit rate (mandate year minus baseline year, per 100 employees) is regressed on the standardised telework drop. Weighted by baseline headcount, clustered by telework-report unit. Sub-agencies with fewer than 50 employees in a segment are dropped (`outputs/tables/segment_regressions.csv`).

**Robustness** (`src/10_robustness.py`, `outputs/tables/robustness.csv`):
- *Wild cluster bootstrap:* Rademacher weights, null imposed, 9,999 draws, on the two-way demeaned data. This is more reliable than standard clustered errors with 38 clusters of very uneven size (Defense alone is a third of employees).
- *Placebo:* the same model on pre-mandate data only (January 2023 to January 2025), with a fake mandate in February 2024.
- *Leave one out:* re-estimated dropping each of the ten largest agencies in turn.

**Survey driver model:** weighted logistic regression of "considering leaving for another job" (DLEAVING C or D) on the three engagement subindices (leaders, supervisors, intrinsic work experience: the share of items answered positively), workload, recognition, pay, involvement, telework schedule, age, supervisory status and tenure, with agency fixed effects. It is fitted separately on FEVS 2024 and 2023. Results are reported as average marginal effects in percentage points (`src/06_fevs.py`).

## Assumptions and threats
- **Parallel trends:** without the mandate, high- and low-dose agencies would have moved together. Supported by the flat pre-period in the event study.
- **No other shock lined up with dose:** the main threat. Agencies with bigger telework drops may also have been targets for cuts. Month fixed effects absorb government-wide shocks, but not agency-specific targeting. Layoffs are tracked separately and excluded from the quit and voluntary measures.
- **Dose measurement:** the FY2024 count includes anyone who teleworked during the year, while the FY2025 figure is a two-week snapshot. Levels are not comparable, so the analysis relies on ranking agencies, which is consistent with the FEVS-based measure.
- **Few clusters in the robustness check:** 11 agencies, so its p-values are indicative only.
- **Data gaps:** OPM notes missing records in some 2026 files (June, July and September Dynamics for parts of Defense; September and October Status). These months are kept, but late-2026 estimates are less reliable.

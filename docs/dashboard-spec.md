# Dashboard spec (Tableau)

**Audience:** an HR or business leader deciding on an in-office policy. **Story:** did people leave → who → why → what to do.

## View 1: The headline trend
- **Question:** did hard-hit agencies lose more people after the mandate?
- **Chart:** line chart, `dose_group_month_trend.csv`, x = month, y = `voluntary_per_1000`, color = dose_group. Reference line at 2025-01 (memo).
- **Toggle (parameter):** measure = voluntary / quits / deferred resignations / retirements.
- **KPI tiles (mandate year, Feb 2025 to Jan 2026):** deferred resignations per 1,000 per month by group = SUM(drp) / SUM(headcount) × 1000, filtered to that window. Same formula for quits.

## View 2: Is it causal? (event study)
- **Question:** were the groups on the same path before, and when did the gap open?
- **Chart:** dot-and-whisker, `event_study.csv`, x = quarter, y = coef, error bars = coef ± 1.96 × se. Filter: outcome (quit_rate, drp_rate, vol_rate).
- **Annotation:** "Gap opens Q3 2025 when deferred resignations took effect; reverses slightly in 2026."

## View 2b: How sure are we?
- **Chart:** dot-and-whisker, `robustness.csv`, filter outcome = drp_rate or vol_rate. One row per check ("drop <agency>"), x = coef_per_sd ± 1.96 × se_cr1, reference line at the main estimate. Text tile showing the wild-bootstrap p-values and the placebo result.

## View 3: Where it hit
- **Question:** which agencies had the biggest telework drop and the most exits?
- **Chart:** scatter, `agency_telework_dose.csv` joined to agency totals from `subagency_month_panel.csv` (post window). x = dose_pp, y = voluntary exits per 1,000 per month after the mandate, size = headcount, tooltip = agency.
- **Filter:** department.

## View 4: Who left
- **Question:** which groups drove the extra exits?
- **Chart:** dot-and-whisker, `segment_regressions.csv` (outcome = voluntary), coef_per_sd_per_100 ± 1.96 × se, one row per segment. Secondary: diverging bar from `segment_did.csv`, one bar per segment, value = `did_voluntary_per_100`, with a dimension selector (age, service, supervisory, occupation). Stacked detail toggle: quits vs deferred resignations.

## View 5: What drives intent to leave
- **Question:** before the mandate, what predicted plans to leave?
- **Chart:** horizontal bar, `fevs_intent_to_leave_drivers.csv`, filter model = fevs2024, value = `ame_pp`, sorted. Highlight the telework features.

## View 6: Recommendation and monitoring
Text panel with the four recommendations and the monitoring table from the case study. Small multiples of JOLTS private vs government quit rates (`jolts_quit_benchmark.csv`) as outside context.

## Global
- Filters: department (Views 1, 3), date range.
- Colors: high drop = orange, low drop = blue, consistently across views.
- Footnote on every page: "No post-mandate engagement survey exists (FEVS cancelled 2025). Source: OPM, BLS."

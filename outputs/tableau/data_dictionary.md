# Tableau extracts: data dictionary

All rates are per 1,000 employees per month unless the name says `_per_100` (per 100 employees per year).

## subagency_month_panel.csv (grain: sub-agency × month, Feb 2023 to Oct 2026)
| Column | Meaning |
|---|---|
| month | YYYY-MM, month the separation took effect |
| department, agency, subagency_code, subagency | OPM organization names and codes |
| telework_report_unit | Agency or department whose telework report supplies the dose |
| dose_group | High / Low telework drop (split at headcount-weighted median, 33.1 points) or No telework data |
| tw_share_pre / tw_share_post | Share of all employees teleworking, FY2024 / Sept 2025 snapshot |
| dose_pp | Drop in telework share, percentage points |
| start_headcount | Employees on board at the start of the month (prior month-end) |
| quits, drp, retirements, rif, terminations_other, transfers_out, all_seps | Separation counts by type (deferred resignations removed from the other types) |
| probation_proxy | Approximate probationary firings: terminations (SJ/SL) with under 1 year of service |
| quit_rate, drp_rate, vol_rate, rif_rate, probation_rate | Count ÷ start_headcount × 1,000. vol = quits + drp + retirements |
| post | 1 from February 2025 (first full month after the January 20, 2025 memo) |

## dose_group_month_trend.csv (grain: dose group × month)
Headcount-weighted totals and rates (`quits_per_1000`, `drp_per_1000`, `retirements_per_1000`, `voluntary_per_1000`) for the high and low telework-drop groups.

## agency_telework_dose.csv (grain: reporting agency)
`emp_fy2024`, `tw_fy2024`: employees and teleworkers in FY2024. `emp_fy2025`, `tw_fy2025`: the same for the Sept 2025 snapshot. `tw_share_pre`, `tw_share_post`, `dose_pp` as above.

## did_results.csv (grain: specification × outcome)
`coef_per_sd`: extra exits per 1,000 per month for a 1 standard deviation higher dose, after the mandate. `se`, `p_value`, `pre_mean` (average pre-mandate rate), `n_subagencies`, `n_clusters`, `n_obs`. Spec A = agency telework drop; Spec B = FEVS 2024 frequent-telework share (robustness).

## event_study.csv (grain: outcome × quarter)
`coef`, `se`: difference per 1 SD dose relative to 2024Q4 (set to 0). Plot coef ± 1.96 × se.

## segment_exit_rates.csv (grain: period × dimension × dose group × segment)
`period`: pre (Feb 2024 to Jan 2025) or post (Feb 2025 to Jan 2026). `dimension`: age_group, service_group, supervisory, occupation_category. Counts plus `quits_per_100`, `drp_per_100`, `voluntary_per_100` (annual).

## segment_did.csv (grain: dimension × segment)
`did_*_per_100`: (high post − high pre) − (low post − low pre), annual exits per 100 employees.

## fevs_intent_to_leave_drivers.csv (grain: survey year × feature)
`ame_pp`: change in the probability (percentage points) of "considering leaving for another job" when the feature goes from 0 to 1, holding the others fixed. `coef`, `se`, `p_value` from the weighted logit; `n`; `base_rate`.

## jolts_quit_benchmark.csv (grain: sector × month)
BLS JOLTS quit rate (% of employment, seasonally adjusted) for private and government sectors.

## robustness.csv (grain: check × outcome)
`check`: main with wild bootstrap, placebo (fake mandate Feb 2024), or "drop <agency>". `coef_per_sd`, `se_cr1` (clustered SE), `t`, `p_wild_bootstrap` (main and placebo only), `n_clusters`, `n_obs`.

## segment_regressions.csv (grain: dimension × segment × outcome)
`coef_per_sd_per_100`: extra annual exits per 100 employees in that segment for a 1 SD larger telework drop (mandate year vs baseline year). `se`, `p_value`, `n_subagencies`, `n_clusters`. Outcomes: voluntary, drp, quits.

## agency_mandate_year_exits.csv (grain: telework-report agency)
Mandate year (Feb 2025 to Jan 2026) totals per agency: `dose_pp`, `tw_share_pre`, `tw_share_post`, average `headcount`, `person_months` (sum of monthly headcounts), counts of `quits`, `drp`, `retirements`, and each as `_per_1000_month` (count ÷ person_months × 1,000), plus `voluntary_per_1000_month`.

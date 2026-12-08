# Did ending remote work push federal employees out?

## The question
A leader is weighing a full return to the office. The worry is losing good people. The 2025 federal return-to-office mandate is the largest real test of that worry: one memo (January 20, 2025) ended most telework across agencies that had very different amounts of it. Some agencies barely changed. Others went from most staff teleworking to almost none.

**Question:** did agencies where telework fell more lose more people afterward, who were they, and through which kind of exit?

## Hypotheses (stated before the analysis)
- **H1:** Agencies with bigger telework drops would see more departures after the mandate than agencies with small drops.
- **H2:** The extra departures would show up as ordinary resignations (quits), beyond the general federal and private quit trend.
- **H3:** Effects would be larger for groups with more outside options: younger, shorter-tenure, professional staff.

## The answer
1. **H1 holds, with moderate confidence.** For each standard-deviation increase in an agency's telework drop (about 17 percentage points), voluntary exits rose by **1.2 per 1,000 employees per month** after the mandate (253 sub-agencies, 38 agency clusters). The standard clustered p-value is 0.03. The stricter wild-bootstrap p-value, which suits a small number of clusters of very different sizes, is 0.08. The direction holds when any one of the ten largest agencies is dropped.
2. **H2 does not hold.** The extra exits came almost entirely through the **Deferred Resignation Program** (+1.5 per 1,000 per month per SD). Ordinary quits did **not** rise more in hard-hit agencies (−0.2 per SD, wild-bootstrap p = 0.14). In the mandate year, quits rose by about 0.4 per 1,000 per month in both groups.
3. **The exits were pulled forward, not added on.** The event study shows the gap opening in Q3 and Q4 2025, when deferred resignations took effect. In 2026, hard-hit agencies had slightly *fewer* exits than trend.
4. **H3, partly: it was the long-tenured, not the young.** Within each segment, a bigger telework drop meant more voluntary exits for employees aged 60+ (+5.7 per 100 per year per SD, p < 0.001) and 50 to 59 (+3.3), and for those with 25+ years of service (+4.8). The effect for under-35s and those with under 5 years was smaller and not statistically reliable. Professional (+2.6) and administrative (+1.9) staff moved; clerical staff did not. Source: `outputs/tables/segment_regressions.csv`.
5. **Layoffs and firings did not follow the telework drop.** Reduction-in-force rates and an approximate measure of probationary firings show no link to the size of the telework drop. That makes it less likely that the result simply reflects hard-hit agencies being singled out for cuts.

![Voluntary exits](assets/voluntary_exits_by_dose_group.png)
![Event study](assets/event_study.png)

### How sure are we?
| Check | Result |
|---|---|
| Fake mandate date (February 2024, pre-mandate data only) | No effect on quits (p = 0.47) or voluntary exits (p = 0.78) |
| Pre-mandate trends (event study) | Flat before 2025 |
| Drop each of the ten largest agencies in turn | Deferred resignation effect stays positive (1.0 to 2.0 per SD). It is weakest without Veterans Affairs |
| Wild cluster bootstrap (9,999 draws) | Voluntary exits p = 0.08, deferred resignations p = 0.15 |
| Finer-grained exposure from FEVS 2024 (78 sub-agencies) | Same direction, larger effect |

Bottom line: the pattern is consistent and survives the checks, but with 38 agencies the evidence is suggestive rather than conclusive. Source: `outputs/tables/robustness.csv`.

**What employees said before the mandate (FEVS 2024, 571,191 respondents):** about 24% said they were considering leaving for another job. Telework status itself barely mattered once other factors were held equal. Frequent teleworkers were no different from others (−0.4 points, not significant), and staff *required* to be on site were 3.1 points *less* likely to plan to leave. The strongest drivers were finding the work meaningful (up to −15.7 points), pay satisfaction (−8.6), and trust in senior leaders (up to −7.2). Employees under 40 were 4.5 points more likely to plan to leave. The 2023 survey shows the same pattern. Source: `outputs/tables/fevs_intent_to_leave_drivers.csv`.

## Recommendation
For a leader deciding on an in-office policy:
1. **Expect the loss through exit offers, not quits.** In this case, people did not walk out on their own. They took a paid way out. If a mandate is paired with a buyout, early retirement or severance window, plan for take-up to rise with how much the policy changes each team's day.
2. **Budget for a wave, then a lull.** Exits clustered in a few months and then fell below trend. Backfill and knowledge transfer need to be front-loaded.
3. **Protect long-tenure knowledge.** Retirement-eligible, long-serving employees moved most. Plan handoffs and documentation for critical roles before the policy takes effect.
4. **Don't treat telework as the main retention lever.** Before the mandate, meaningful work, pay and leadership trust predicted intent to leave far more than telework status did.

## Monitoring plan
| Metric | Why | Signal that would change the recommendation |
|---|---|---|
| Monthly quit rate by unit vs a comparison group | Lagging outcome | Quits in high-change units rising above comparison units for 3+ months |
| Take-up of any exit offer by unit | Tells you whether exits are being pulled forward | Take-up concentrated in critical roles or high performers |
| Exits by tenure band and retirement eligibility | Knowledge-loss risk | Losses among 25+ year staff not matched by documented handoffs |
| Regretted-loss rate (high performers, hard-to-fill roles) | Quality, not just quantity | Rising share of regretted exits |
| Pulse survey: intent to leave, meaningful work, leadership trust | Leading indicator (missing in this case) | Intent to leave up more than 3 points in high-change units |
| Time-to-fill and offer-acceptance rate | Can the organization replace who left | Time-to-fill rising for roles that lost the most people |

## Limitations
- **No post-mandate survey.** OPM cancelled the 2025 FEVS and ended the government-wide survey in 2026. Engagement after the mandate cannot be measured with public data. The Partnership for Public Service ran its own late-2025 survey, but only agency-level scores are public, so it is not used here.
- **Overlapping policies.** 2025 also brought the Deferred Resignation Program, layoffs (reductions in force), probationary terminations and a hiring freeze. Exits are split by type to separate these. The deferred resignation offer itself was linked to the office return, so it is treated as a channel of the mandate. Agencies with big telework drops may also have been targeted for downsizing for other reasons. Layoff and firing rates show no link to the telework drop, which argues against this, but cannot rule it out.
- **Telework measured at agency level.** OPM's telework reports cover agencies, not sub-agencies. FY2024 counts anyone who teleworked during the year, while FY2025 is a two-week snapshot. A FEVS-based sub-agency measure gives the same direction (robustness check, fewer agencies).
- **Federal is not private.** This is a method demonstration with real data, not a forecast for any one employer.

Methods detail: [methodology.md](methodology.md). Reusable framework: [measurement-framework.md](measurement-framework.md).

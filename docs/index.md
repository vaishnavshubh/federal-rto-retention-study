# Did ending remote work push federal employees out?

## The question
A leader is weighing a full return to the office. The worry is losing good people. The 2025 federal return-to-office mandate is the largest real test of that worry: one memo (January 20, 2025) ended most telework across agencies that had very different amounts of it. Some agencies barely changed. Others went from most staff teleworking to almost none.

**Question:** did agencies where telework fell more lose more people afterward, who were they, and through which kind of exit?

## Hypotheses (stated before the analysis)
- **H1:** Agencies with bigger telework drops would see more departures after the mandate than agencies with small drops.
- **H2:** The extra departures would show up as ordinary resignations (quits), beyond the general federal and private quit trend.
- **H3:** Effects would be larger for groups with more outside options: younger, shorter-tenure, professional staff.

## The answer
1. **H1 holds.** For each standard-deviation increase in an agency's telework drop (about 17 percentage points), voluntary exits rose by **1.2 per 1,000 employees per month** during the post-mandate period (p = 0.03, 253 sub-agencies, 38 agency clusters).
2. **H2 does not.** The extra exits came almost entirely through the **Deferred Resignation Program** (+1.5 per 1,000 per month per SD, p = 0.04). Ordinary quits did **not** rise more in hard-hit agencies. If anything they were slightly lower (−0.2 per 1,000 per month per SD, p = 0.05). In the mandate year, quits rose by about 0.4 per 1,000 per month in both groups.
3. **The exits were pulled forward, not added on.** The event study shows the gap opening in Q3 and Q4 2025, when deferred resignations took effect. In 2026, hard-hit agencies had slightly *fewer* exits than trend. People who would have left later took the paid offer instead.
4. **H3, partly.** In hard-hit agencies, the extra exits were largest among employees aged 60+ (+13 per 100 per year vs low-drop agencies), those with 25+ years of service (+14), and those with under 5 years (+8.5). Professionals (+7) outpaced administrative (+5) and technical (+4.5) staff. Mid-career employees (5 to 24 years) moved least.

![Voluntary exits](../outputs/figures/voluntary_exits_by_dose_group.png)
![Event study](../outputs/figures/event_study.png)

**What employees said before the mandate (FEVS 2024, 571,191 respondents):** about 24% said they were considering leaving for another job. Telework status itself barely mattered once other factors were held equal. Frequent teleworkers were no different from others (−0.4 points, not significant), and staff *required* to be on site were 3.1 points *less* likely to plan to leave. The strongest drivers were finding the work meaningful (up to −15.7 points), pay satisfaction (−8.6), and trust in senior leaders (up to −7.2). Employees under 40 were 4.5 points more likely to plan to leave. The 2023 survey shows the same pattern. Source: `outputs/tables/fevs_intent_to_leave_drivers.csv`.

## Recommendation
For a leader deciding on an in-office policy:
1. **Expect the loss through exit offers, not quits.** In this case, people did not walk out on their own. They took a paid way out. If a mandate is paired with a buyout, early retirement or severance window, plan for take-up to rise with how much the policy changes each team's day.
2. **Budget for a wave, then a lull.** Exits clustered in a few months and then fell below trend. Backfill and knowledge transfer need to be front-loaded.
3. **Watch the tails of the tenure curve.** Retirement-eligible and newest employees moved most. Protect critical knowledge held by long-tenure staff and the pipeline of new hires.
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
- **Overlapping policies.** 2025 also brought the Deferred Resignation Program, layoffs (reductions in force), probationary terminations and a hiring freeze. Exits are split by type to separate these. The deferred resignation offer itself was linked to the office return, so it is treated as a channel of the mandate. Agencies with big telework drops may also have been targeted for downsizing for other reasons, which this design cannot fully rule out.
- **Telework measured at agency level.** OPM's telework reports cover agencies, not sub-agencies. FY2024 counts anyone who teleworked during the year, while FY2025 is a two-week snapshot. A FEVS-based sub-agency measure gives the same direction (robustness check, fewer agencies).
- **Federal is not private.** This is a method demonstration with real data, not a forecast for any one employer.

Methods detail: [methodology.md](methodology.md). Reusable framework: [measurement-framework.md](measurement-framework.md).

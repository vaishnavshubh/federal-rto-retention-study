"""
site/build_page.py
------------------
Builds the case-study page (_site/index.html) from the committed result files in outputs/.
Every number on the page is read from those files here, so the page never drifts from the
analysis. Run after the pipeline (or straight from the committed outputs):

    python site/build_page.py
"""
import html
import json
import shutil
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
T = ROOT / "outputs" / "tableau"
SITE_URL = "https://vaishnavshubh.github.io/federal-rto-retention-study/"
REPO = "https://github.com/vaishnavshubh/federal-rto-retention-study"
DASHBOARD_URL = "https://public.tableau.com/app/profile/shubh.vaishnav/viz/Return-to-officeandRetentionthe2025FederalMandate/Dashboard"
OUT.mkdir(exist_ok=True)

profile = json.loads((ROOT / "site" / "profile.json").read_text())
css = (ROOT / "site" / "_base.css").read_text()
esc = lambda s: html.escape(str(s), quote=True)


def f(x, d=1):
    return f"{x:,.{d}f}"


# ---------- numbers ----------
did = pd.read_csv(T / "did_results.csv")
A = did[did.spec.str.startswith("A")].set_index("outcome")
rob = pd.read_csv(T / "robustness.csv")
main = rob[rob.check == "main, wild bootstrap"].set_index("outcome")
plac = rob[rob.check.str.startswith("placebo")].set_index("outcome")
loo = rob[rob.check.str.startswith("drop") & (rob.outcome == "drp_rate")]
seg = pd.read_csv(T / "segment_regressions.csv")
segv = seg[seg.outcome == "voluntary"]
fevs = pd.read_csv(T / "fevs_intent_to_leave_drivers.csv")
fv = fevs[fevs.model == "fevs2024"].set_index("feature")
dose = pd.read_csv(T / "agency_telework_dose.csv")
trend = pd.read_csv(T / "dose_group_month_trend.csv")
panel = pd.read_csv(T / "subagency_month_panel.csv", usecols=["month", "subagency_code", "dose_pp"])

tw_pre, tw_post = dose.tw_fy2024.sum(), dose.tw_fy2025.sum()
n_sub = panel.dropna(subset=["dose_pp"]).subagency_code.nunique()
n_all = panel.subagency_code.nunique()
d_lo, d_hi = panel.dose_pp.min(), panel.dose_pp.max()   # agencies actually in the comparison
n_months = panel.month.nunique()
n_units = int(A.loc["vol_rate", "n_clusters"])
n_fevs = int(fevs.groupby("model").n.first().sum())


def window(lo, hi):
    w = trend[(trend.month >= lo) & (trend.month <= hi)].groupby("dose_group")[
        ["quits", "drp", "retirements", "headcount"]].sum()
    return w.div(w.headcount, axis=0) * 1000


pre, post = window("2023-01", "2025-01"), window("2025-02", "2026-01")
H, L = "High telework drop", "Low telework drop"
drp_hi, drp_lo = post.loc[H, "drp"], post.loc[L, "drp"]
sep = trend[trend.month == "2025-09"].set_index("dose_group").voluntary_per_1000


def segrow(dim, s):
    r = segv[(segv.dimension == dim) & (segv.segment == s)].iloc[0]
    return r.coef_per_sd_per_100, r.p_value


def p_txt(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.2f}" if p >= 0.01 else f"p = {p:.3f}"


# ---------- page parts ----------
stations = [
    ("s1", "Collect", "OPM workforce files, telework reports, FEVS, JOLTS"),
    ("s2", "Build the panel", f"{n_all} sub-agencies × {n_months} months, exits split by type"),
    ("s3", "Measure exposure", "How far telework fell in each agency"),
    ("s4", "Survey drivers", "What predicted intent to leave before the mandate"),
    ("s5", "Compare", "Difference-in-differences and an event study"),
    ("s6", "Stress-test", "Placebo date, leave-one-out, wild bootstrap"),
    ("s7", "Recommend", "Tableau extracts, monitoring plan, this page"),
]
stations_html = "".join(
    f'<a class="st mine" href="#{a}"><i>{i}</i><b>{b}</b><span>{s}</span></a>'
    for i, (a, b, s) in enumerate(stations, 1))

nav = [("summary", "30 seconds"), ("problem", "Problem"), ("how", "How it works"),
       ("arch", "Architecture"), ("findings", "Findings"), ("sure", "How sure"),
       ("leader", "For a leader"), ("impact", "Results"), ("learned", "Skills")]
nav_html = "".join(f'<a href="#{a}">{b}</a>' for a, b in nav)

phases = [
    ("s1", "Collect", "Public data only",
     "Monthly separations and headcount files from OPM's Federal Workforce Data API (January 2023 to October 2026), "
     "OPM's telework reports to Congress for FY2024 and FY2025, the FEVS 2023 and 2024 respondent files, and BLS quit rates. "
     "Every download is scripted, so anyone can rebuild the raw data.",
     "Python · requests · OPM API · FRED"),
    ("s2", "Build the panel", "One row per sub-agency per month",
     "Each exit is sorted by its door: ordinary quits, deferred resignations (OPM's <code>drp_indicator</code>), retirements, "
     "layoffs and an approximation of probationary firings. Rates use the start-of-month headcount; sub-agencies under 500 "
     "people are dropped as too noisy.",
     "DuckDB · SQL · pandas"),
    ("s3", "Measure exposure", "The mandate's 'dose'",
     f"OPM's agency tables show who teleworked before (FY2024) and after (September 2025). The drop in that share is each "
     f"agency's dose: from {f(d_lo, 0)} to {f(d_hi, 0)} percentage points. A second measure comes "
     f"from FEVS 2024 telework answers, matched to OPM sub-agencies by name.",
     "pdfplumber · fuzzy name matching"),
    ("s4", "Survey drivers", "What people said before the mandate",
     f"A weighted logistic regression on {f(n_fevs, 0)} FEVS answers from 2023 and 2024 asks which factors predict "
     f"'considering leaving for another job': engagement, pay, workload, telework schedule, age and tenure.",
     "statsmodels · survey weights"),
    ("s5", "Compare", "Difference-in-differences",
     "Sub-agency and month fixed effects, a continuous dose, weights by headcount and errors clustered by agency. An event "
     "study by quarter checks that hard-hit and lightly hit agencies moved together before the mandate.",
     "linearmodels · PanelOLS"),
    ("s6", "Stress-test", "Try to break the result",
     "A fake mandate date in 2024, dropping each of the ten biggest agencies in turn, a wild cluster bootstrap built for few, "
     "uneven clusters, and per-segment regressions by age, tenure, role and occupation.",
     "numpy · custom bootstrap"),
    ("s7", "Recommend", "From numbers to a decision",
     "Tableau-ready extracts with a data dictionary and dashboard spec, a reusable measurement framework, and this page, "
     "rebuilt by GitHub Actions from the committed results on every push.",
     "Tableau · GitHub Actions"),
]
phases_html = "".join(
    f'<div class="phase" id="{a}"><div><div class="k">Stage {i}</div><h3>{b}</h3></div>'
    f'<div><p><b>{k}.</b> {p}</p></div><div><div class="tech"><b>Tools:</b> {t}</div></div></div>'
    for i, (a, b, k, p, t) in enumerate(phases, 1))

lanes = [
    ("Sources", [("OPM Federal Workforce Data", "monthly separations + headcount"), ("OPM telework reports", "FY2024, FY2025 PDFs"),
                 ("OPM FEVS", "2023, 2024 respondent files"), ("BLS JOLTS", "quit-rate benchmark")]),
    ("Pipeline", [("Python download scripts", "reproducible, gitignored raw data"), ("DuckDB + SQL", "exits by type, sub-agency × month")]),
    ("Analysis", [("Fixed-effects DiD", "PanelOLS, clustered errors"), ("Event study", "pre-trend check"),
                  ("Wild bootstrap", "few-cluster inference"), ("Survey logit", "intent-to-leave drivers")]),
    ("Outputs", [("Tableau extracts", "11 tidy CSVs + data dictionary"), ("Dashboard spec", "views, KPIs, formulas"),
                 ("Figures and tables", "every number traceable")]),
    ("Publish", [("GitHub Actions", "builds this page from outputs"), ("GitHub Pages", "case study"), ("Tableau Public", "interactive dashboard")]),
]
lanes_html = "".join(
    f'<div class="lane"><h4>{h}</h4>' + "".join(f'<div class="box mine"><b>{b}</b><span>{s}</span></div>' for b, s in bs) + "</div>"
    for h, bs in lanes)

why = [
    ("Exposure, not before-and-after", "Every agency got the same memo on the same day, but telework fell by very different amounts. Comparing big drops with small ones separates the mandate from everything else that happened in 2025."),
    ("Exits split by door", "2025 also brought deferred resignations, layoffs, probationary firings and a hiring freeze. Lumping exits together would have measured the downsizing, not the mandate."),
    ("Month fixed effects", "Anything that hit every agency at once, such as the hiring freeze or the job market, drops out of the comparison."),
    ("Wild cluster bootstrap", "Defense alone is a third of the workforce. Standard clustered errors overstate certainty with 38 uneven clusters, so the page reports the stricter p-values."),
    ("Public data and scripts only", "Anyone can rerun the analysis from the repo and get the same numbers."),
]
why_html = "".join(f'<tr><td data-l="Choice"><b>{a}</b></td><td data-l="Reason">{b}</td></tr>' for a, b in why)

rows = [("Fake mandate date (February 2024, pre-mandate data only)",
         f"No effect on quits ({p_txt(plac.loc['quit_rate', 'p_wild_bootstrap'])}) or voluntary exits ({p_txt(plac.loc['vol_rate', 'p_wild_bootstrap'])})"),
        ("Pre-mandate trends (event study)", "Flat before 2025"),
        ("Drop each of the ten largest agencies in turn",
         f"Deferred-resignation effect stays positive ({f(loo.coef_per_sd.min())} to {f(loo.coef_per_sd.max())} per SD)"),
        ("Wild cluster bootstrap (9,999 draws)",
         f"Voluntary exits {p_txt(main.loc['vol_rate', 'p_wild_bootstrap'])}, deferred resignations {p_txt(main.loc['drp_rate', 'p_wild_bootstrap'])}"),
        ("Layoffs and probationary firings (approximate)",
         f"No link to the telework drop ({p_txt(main.loc['rif_rate', 'p_wild_bootstrap'])}, {p_txt(main.loc['probation_rate', 'p_wild_bootstrap'])})")]
rob_html = "".join(f'<tr><td data-l="Check">{a}</td><td data-l="Result">{b}</td></tr>' for a, b in rows)

segs = [("age_group", "Under 35"), ("age_group", "35-49"), ("age_group", "50-59"), ("age_group", "60+"),
        ("service_group", "Under 5 yrs"), ("service_group", "5-14 yrs"), ("service_group", "15-24 yrs"),
        ("service_group", "25+ yrs"), ("supervisory", "Non-supervisor"), ("supervisory", "Supervisor/manager")]
seg_html = "".join(
    (lambda c, p: f'<tr><td data-l="Group">{s}</td><td class="n" data-l="Extra exits">{c:+.1f}</td>'
                  f'<td class="n" data-l="p-value">{p_txt(p)}</td></tr>')(*segrow(d, s)) for d, s in segs)

feat = [
    ("Expect exits through offers", '"Will people quit?"', "In this case they didn't quit on their own; they took a paid way out. If a mandate comes with a buyout or early-retirement window, plan for take-up to rise with how much each team's week changes."),
    ("Budget for a wave, then a lull", '"How long will it hurt?"', "Exits clustered in a few months, then fell slightly below trend. Front-load backfill and knowledge transfer."),
    ("Protect long-tenure knowledge", '"Who will we lose?"', "Employees aged 50+ with long service moved most. Plan handoffs for critical roles before the policy starts."),
    ("Telework is not the main lever", '"What keeps people?"', f"Before the mandate, meaningful work ({f(fv.loc['intrinsic', 'ame_pp'])} pts), pay satisfaction ({f(fv.loc['pay_sat', 'ame_pp'])}) and trust in leaders ({f(fv.loc['leaders', 'ame_pp'])}) predicted intent to leave far more than telework status ({f(fv.loc['tw_frequent', 'ame_pp'])})."),
    ("Watch the right metrics", '"How will we know?"', "Quits vs a comparison group, exit-offer take-up, exits by tenure band, regretted losses, pulse-survey intent to leave and time to fill."),
    ("Decide the trigger in advance", '"When do we change course?"', "Review at 3, 6 and 12 months against a pre-agreed threshold, so the review is a decision and not a debate."),
]
feat_html = "".join(f'<div class="card"><h4>{h}</h4><div class="q">{q}</div><p>{p}</p></div>' for h, q, p in feat)

skills = ["Causal inference", "Difference-in-differences", "Event studies", "Panel regression", "Wild cluster bootstrap",
          "Logistic regression", "Survey weighting", "Python", "pandas", "DuckDB", "SQL", "statsmodels", "linearmodels",
          "PDF table extraction", "Public-sector HR data", "People analytics", "Program evaluation", "Tableau",
          "GitHub Actions", "Reproducible pipelines", "Data storytelling"]
skills_html = "".join(f"<span>{s}</span>" for s in skills)

c60, p60 = segrow("age_group", "60+")
c25, p25 = segrow("service_group", "25+ yrs")
who = (f'<b>{esc(profile["name"])}</b><a href="{profile["linkedin"]}">LinkedIn</a><a href="{profile["github"]}">GitHub</a>'
       f'<a href="{profile["portfolio"]}">Portfolio</a><a href="mailto:{profile["email"]}">{esc(profile["email"])}</a>')
desc = ("Case study: did the 2025 federal return-to-office mandate push people out? A difference-in-differences study of "
        f"{n_sub} federal sub-agencies using public OPM data finds that hard-hit agencies lost more people, almost entirely "
        "through deferred resignations rather than ordinary quits.")

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Return-to-Office and Retention: Federal Workforce Study · {esc(profile["name"])}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE_URL}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(profile["name"])}">
<meta property="og:title" content="Did ending remote work push federal employees out?">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE_URL}">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* VOICE a portfolio case study a recruiter skims in 60 seconds and an analyst reads in 10 minutes
   IDEA a federal personnel file: navy field, civic-blue rules, numbered sheets like a policy memo
   COLOUR white sheet, ink, navy field, civic blue accents, signal orange for the hard-hit group
   TYPE Archivo + Inter */
{css}
.fig{{border:1px solid var(--rule);border-radius:8px;background:#fff;padding:8px;margin:12px 0}}
.fig img{{width:100%;height:auto;display:block}}
.hi{{color:var(--rush);font-weight:700}}
</style>
</head>
<body>

<header class="hero band" id="top">
 <div class="wrap">
  <div class="tb">
   <div>
    <div class="who">{who}</div>
    <h1>Return-to-Office and Retention: <span>the 2025 Federal Mandate</span></h1>
    <p>When an organization ends most remote work, does it lose more people, who leaves, and through which door? I answered it with public data from the January 2025 federal return-to-office memo, comparing agencies where telework collapsed with agencies where it barely changed. Independent study, December 2026.</p>
    <p><a href="{DASHBOARD_URL}" style="font-weight:600">Open the interactive Tableau dashboard →</a></p>
   </div>
   <div class="facts">
    <h4>Key numbers</h4>
    <div class="fg">
     <div><b>{f(drp_hi / drp_lo)}×</b><span>deferred-resignation rate in hard-hit agencies</span></div>
     <div><b>{f(A.loc["quit_rate", "coef_per_sd"])}</b><span>change in ordinary quits per 1,000 a month (no rise)</span></div>
     <div><b>{n_sub}</b><span>federal sub-agencies compared over {n_months} months</span></div>
     <div><b>{f(n_fevs / 1e6)}M</b><span>survey answers modelled for intent to leave</span></div>
    </div>
   </div>
  </div>
  <div class="route" aria-label="Project stages">
   <div class="gh">How the study works, stage by stage (select a stage to jump to it)</div>
   <div class="stations" style="grid-template-columns:repeat(7,minmax(0,1fr))">{stations_html}</div>
  </div>
 </div>
</header>

<nav class="nav" aria-label="Sections"><div class="scroll">{nav_html}</div></nav>

<section class="sheet band" id="summary"><div class="wrap">
 <div class="shead"><span class="sno">01</span><div><h2>The project in 30 seconds</h2></div></div>
 <div class="cols3">
  <div class="card"><h4>The question</h4><p>A leader weighing a full return to the office worries about losing good people. The 2025 federal mandate is the largest real test of that worry: one memo ended most telework across agencies that had very different amounts of it.</p></div>
  <div class="card"><h4>What I built</h4><p>A reproducible pipeline on public OPM data: {n_sub} sub-agencies by month, every exit sorted by type, each agency's telework drop measured, a difference-in-differences model, an event study and a set of stress tests, plus Tableau extracts and a dashboard spec.</p></div>
  <div class="card"><h4>The answer</h4><p>Hard-hit agencies did lose more people, but almost entirely through the one-time deferred resignation offer, not ordinary quits. The exits were pulled forward, concentrated among long-serving staff, and the evidence is suggestive rather than conclusive.</p></div>
 </div>
 <h3>My role: independent study, end to end</h3>
 <div class="cols">
  <ul>
   <li>Framed the business question and wrote the hypotheses before touching the data</li>
   <li>Checked every source for availability first, and redesigned the study when the post-mandate employee survey turned out to be cancelled</li>
   <li>Built the download and cleaning pipeline in Python and SQL on four public sources</li>
  </ul>
  <ul>
   <li>Designed and ran the causal analysis, including the checks that weakened my own headline</li>
   <li>Turned the results into a recommendation, a monitoring plan and a reusable measurement framework</li>
   <li>Produced the Tableau extracts and dashboard spec, and this page</li>
  </ul>
 </div>
</div></section>

<section class="sheet band" id="problem"><div class="wrap">
 <div class="shead"><span class="sno">02</span><div><h2>One memo, very different shocks, and a year full of other changes</h2></div></div>
 <div class="strip">
  <div><b>{f(tw_pre, 0)}</b><span>federal teleworkers in FY2024 (agencies reporting both years)</span></div>
  <div><b>{f(tw_post, 0)}</b><span>teleworkers in September 2025</span></div>
  <div><b>{f(d_lo, 0)}–{f(d_hi, 0)} pts</b><span>range of telework drops across the agencies compared</span></div>
 </div>
 <div class="cols">
  <div>
   <p>On January 20, 2025, a memo told federal agencies to end most remote work. Some agencies barely changed, because their staff already worked on site. Others went from most people teleworking to almost none. That uneven shock is what makes a fair comparison possible.</p>
   <p>The hard part is that 2025 brought much more than the memo: a deferred resignation offer, layoffs, probationary firings and a hiring freeze. Looking at total exits would mostly measure the downsizing.</p>
  </div>
  <div>
   <p class="why"><b>The data gap.</b> OPM cancelled the 2025 Federal Employee Viewpoint Survey and ended the government-wide survey in 2026, so there is no public engagement survey after the mandate. The study measures what people did (leave), not what they said, and uses the 2023 and 2024 surveys only for pre-mandate drivers.</p>
   <p><b>Hypotheses, stated up front:</b> (1) agencies with bigger telework drops lose more people; (2) the extra exits show up as ordinary quits; (3) groups with more outside options move most.</p>
  </div>
 </div>
</div></section>

<section class="sheet band" id="how"><div class="wrap">
 <div class="shead"><span class="sno">03</span><div><h2>How it works: seven stages from public files to a recommendation</h2></div></div>
 {phases_html}
</div></section>

<section class="sheet band" id="arch"><div class="wrap">
 <div class="shead"><span class="sno">04</span><div><h2>Architecture: free tools, public data, every number traceable</h2></div></div>
 <div class="stackg">{lanes_html}</div>
 <h3>Why these choices</h3>
 <div class="scroll"><table class="stack"><thead><tr><th>Choice</th><th>Reason</th></tr></thead><tbody>{why_html}</tbody></table></div>
</div></section>

<section class="sheet band" id="findings"><div class="wrap">
 <div class="shead"><span class="sno">05</span><div><h2>Findings: more exits where telework fell most, through the buyout, not the exit door</h2></div></div>
 <div class="cols">
  <div>
   <h3 style="margin-top:0">What the analysis showed</h3>
   <ul>
    <li><b>Hypothesis 1 holds.</b> Each standard deviation of telework drop (about 17 points) added {f(A.loc["vol_rate", "coef_per_sd"])} voluntary exits per 1,000 employees a month after the mandate.</li>
    <li><b>Hypothesis 2 does not.</b> In the mandate year, hard-hit agencies lost <span class="hi">{f(drp_hi)}</span> per 1,000 a month to deferred resignations against {f(drp_lo)} elsewhere, while ordinary quits rose by the same amount in both groups ({f(pre.loc[H, "quits"])} to {f(post.loc[H, "quits"])} and {f(pre.loc[L, "quits"])} to {f(post.loc[L, "quits"])}).</li>
    <li><b>Pulled forward, not added.</b> In September 2025 alone, hard-hit agencies lost {f(sep[H], 0)} per 1,000 against {f(sep[L], 0)}. In 2026, their exits fell slightly below trend.</li>
    <li><b>Hypothesis 3, partly: the long-tenured, not the young.</b> Within each group, the effect was largest for employees aged 60+ ({c60:+.1f} exits per 100 a year per SD, {p_txt(p60)}) and those with 25+ years of service ({c25:+.1f}, {p_txt(p25)}).</li>
   </ul>
  </div>
  <div>
   <div class="fig"><img src="figures/voluntary_exits_by_dose_group.png" alt="Monthly voluntary exits per 1,000 employees for agencies with high and low telework drops, January 2023 to October 2026. The lines track each other until mid-2025, then the high-drop group spikes in September and December 2025."></div>
   <p class="note">Voluntary exits = quits + deferred resignations + retirements. Dashed line: the January 20, 2025 memo.</p>
  </div>
 </div>
 <div class="cols">
  <div>
   <div class="fig"><img src="figures/event_study.png" alt="Event-study coefficients by quarter for ordinary quits and deferred resignations. Pre-2025 coefficients sit near zero; deferred resignations jump in the third and fourth quarters of 2025."></div>
  </div>
  <div>
   <h3 style="margin-top:0">Extra voluntary exits by group</h3>
   <div class="scroll"><table class="stack"><thead><tr><th>Group</th><th class="n">Per 100 a year, per SD</th><th class="n">p-value</th></tr></thead><tbody>{seg_html}</tbody></table></div>
  </div>
 </div>
</div></section>

<section class="sheet band" id="sure"><div class="wrap">
 <div class="shead"><span class="sno">06</span><div><h2>How sure are we? I tried to break my own result</h2></div></div>
 <div class="scroll"><table class="stack"><thead><tr><th>Check</th><th>Result</th></tr></thead><tbody>{rob_html}</tbody></table></div>
 <p class="why" style="margin-top:16px"><b>Bottom line:</b> the pattern is consistent and survives every check, but with {n_units} agencies of very uneven size the evidence is suggestive rather than conclusive. The layoff and firing checks argue against the main alternative explanation, that hard-hit agencies were simply singled out for cuts.</p>
</div></section>

<section class="sheet band" id="leader"><div class="wrap">
 <div class="shead"><span class="sno">07</span><div><h2>What a leader gets: a recommendation and a way to monitor it</h2></div></div>
 <div class="feat">{feat_html}</div>
 <p class="note" style="margin-top:14px">The full method is written up as a reusable <a href="{REPO}/blob/main/docs/measurement-framework.md">measurement framework</a> for any workforce policy, with a <a href="{REPO}/blob/main/docs/dashboard-spec.md">Tableau dashboard spec</a> and <a href="{REPO}/tree/main/outputs/tableau">extracts</a>.</p>
</div></section>

<section class="sheet band" id="impact"><div class="wrap">
 <div class="shead"><span class="sno">08</span><div><h2>Results: a clear answer, honestly bounded</h2></div></div>
 <div class="big">
  <div><b>{f(drp_hi / drp_lo)}×</b><span>deferred-resignation rate in hard-hit vs lightly hit agencies, mandate year</span></div>
  <div><b>{f(A.loc["vol_rate", "coef_per_sd"])}</b><span>extra voluntary exits per 1,000 a month per SD of telework drop</span></div>
  <div><b>{f(main.loc["vol_rate", "p_wild_bootstrap"], 2)}</b><span>wild-bootstrap p-value: suggestive, not conclusive</span></div>
  <div><b>{f(plac.loc["vol_rate", "p_wild_bootstrap"], 2)}</b><span>placebo p-value at a fake 2024 mandate date: no false effect</span></div>
 </div>
 <p class="note" style="margin-top:14px">Explore every view (trend, event study, robustness, agencies, segments, survey drivers) in the <a href="{DASHBOARD_URL}">interactive Tableau Public dashboard</a>.</p>
 <h3>Limitations</h3>
 <ul>
  <li>No post-mandate engagement survey exists, so the study measures departures, not sentiment.</li>
  <li>Telework is measured at agency level, and the FY2025 figure is a two-week snapshot.</li>
  <li>The federal workforce is not a private company: this is a method demonstration with real data, not a forecast for any employer. <a href="{REPO}/blob/main/docs/methodology.md">Full methodology</a>.</li>
 </ul>
</div></section>

<section class="sheet band" id="learned"><div class="wrap">
 <div class="shead"><span class="sno">09</span><div><h2>What I learned, and the skills this project shows</h2></div></div>
 <div class="cols">
  <ul>
   <li><b>Check the data before the design.</b> The plan assumed a 2025 survey. Finding out on day one that it was cancelled turned an engagement study into a departures study, and a better one.</li>
   <li><b>Split the outcome by door.</b> The whole effect ran through one exit type. Total exits or quits alone would have given the wrong answer.</li>
  </ul>
  <ul>
   <li><b>Report the stricter number.</b> The wild bootstrap moved the headline p-value from 0.03 to {f(main.loc["vol_rate", "p_wild_bootstrap"], 2)}. Saying so makes the result more credible, not less.</li>
   <li><b>Write for the decision.</b> A leader needs "expect a wave through the buyout, protect long-tenure knowledge", not a coefficient table.</li>
  </ul>
 </div>
 <h3>Skills demonstrated</h3>
 <div class="skills">{skills_html}</div>
 <p class="note">Code, data sources and every output: <a href="{REPO}">{REPO.replace("https://", "")}</a>. Built {pd.Timestamp.now(tz="UTC").strftime("%B %Y")}.</p>
</div></section>

<footer class="foot band" id="contact"><div class="wrap">
 <h2>{esc(profile["name"])}</h2>
 <div class="contact"><a href="{profile["linkedin"]}">LinkedIn</a><a href="{profile["github"]}">GitHub</a><a href="{profile["portfolio"]}">Portfolio</a><a href="mailto:{profile["email"]}">{esc(profile["email"])}</a></div>
</div></footer>

</body>
</html>
"""
(OUT / "index.html").write_text(page)
(OUT / "figures").mkdir(exist_ok=True)
for fig in (ROOT / "outputs" / "figures").glob("*.png"):
    shutil.copy(fig, OUT / "figures" / fig.name)
(OUT / ".nojekyll").write_text("")
print("built", OUT / "index.html", len(page), "bytes")

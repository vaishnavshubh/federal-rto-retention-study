"""Build the sub-agency x month panel: headcount and separation rates by type.

Rates are per 1,000 employees on board at the start of the month.
- quit_rate: separation_category_code SC (QUIT), excluding deferred resignations (drp_indicator = Y)
- drp_rate: all separations flagged drp_indicator = Y
- rif_rate: reduction in force (SH)
- other rates kept for context (retirement, termination, transfer out)
"""
import duckdb
from config import RAW, INTERIM, PROCESSED, MIN_HEADCOUNT, MANDATE_MONTH

con = duckdb.connect()
sep = f"{RAW}/opm_separations/*.parquet"
con.sql(f"""CREATE VIEW s AS SELECT *, CAST("count" AS INTEGER) AS n
            FROM read_parquet('{sep}', union_by_name=true)
            WHERE personnel_action_effective_date_yyyymm >= '202301'""")
hc = f"{INTERIM}/opm_headcount/*.csv"

# Inspect category labels first so the mapping below matches the real data.
print(con.sql(f"""
    SELECT separation_category_code, separation_category, drp_indicator, SUM(n) n
    FROM s GROUP BY ALL ORDER BY 4 DESC
""").df().to_string())

con.sql(f"""
CREATE TABLE seps AS
SELECT agency_subelement_code AS sub_code,
       strftime(strptime(CAST(personnel_action_effective_date_yyyymm AS VARCHAR), '%Y%m'), '%Y-%m') AS month,
       SUM(n) FILTER (WHERE drp_indicator = 'Y')                                   AS drp,
       SUM(n) FILTER (WHERE separation_category_code = 'SC' AND drp_indicator <> 'Y')        AS quits,
       SUM(n) FILTER (WHERE separation_category_code = 'SH' AND drp_indicator <> 'Y')        AS rif,
       SUM(n) FILTER (WHERE separation_category_code IN ('SD','SE','SG') AND drp_indicator <> 'Y') AS retirements,
       SUM(n) FILTER (WHERE separation_category_code IN ('SJ','SL') AND drp_indicator <> 'Y') AS terminations_other,
       SUM(n) FILTER (WHERE separation_category_code IN ('SA','SB') AND drp_indicator <> 'Y') AS transfers_out,
       -- Approximation: OPM does not flag probationary terminations. Proxy = terminations
       -- (SJ/SL) of employees with under 1 year of service, outside the deferred resignation program.
       SUM(n) FILTER (WHERE separation_category_code IN ('SJ','SL') AND drp_indicator <> 'Y'
                      AND TRY_CAST(length_of_service_years AS DOUBLE) < 1)                AS probation_proxy,
       SUM(n)                                                                       AS all_seps
FROM s
GROUP BY ALL
""")

con.sql(f"""
CREATE TABLE heads AS
SELECT agency_subelement_code AS sub_code, any_value(agency_subelement) AS sub_name,
       any_value(agency_code) AS agency_code, any_value(department_code) AS department_code,
       month, SUM(headcount) AS headcount
FROM read_csv_auto('{hc}') GROUP BY sub_code, month
""")

# Denominator: prior month-end headcount (start of month).
panel = con.sql(f"""
WITH h AS (
  SELECT *, LAG(headcount) OVER (PARTITION BY sub_code ORDER BY month) AS start_headcount FROM heads
), keep AS (
  SELECT sub_code FROM heads WHERE month < '{MANDATE_MONTH}'
  GROUP BY sub_code HAVING AVG(headcount) >= {MIN_HEADCOUNT}
)
SELECT h.sub_code, h.sub_name, h.agency_code, h.department_code, h.month,
       h.start_headcount,
       coalesce(s.quits, 0) AS quits, coalesce(s.drp, 0) AS drp, coalesce(s.rif, 0) AS rif,
       coalesce(s.retirements, 0) AS retirements, coalesce(s.terminations_other, 0) AS terminations_other,
       coalesce(s.transfers_out, 0) AS transfers_out, coalesce(s.probation_proxy, 0) AS probation_proxy, coalesce(s.all_seps, 0) AS all_seps,
       1000.0 * coalesce(s.quits, 0) / h.start_headcount AS quit_rate,
       1000.0 * coalesce(s.drp, 0)   / h.start_headcount AS drp_rate,
       1000.0 * coalesce(s.rif, 0)   / h.start_headcount AS rif_rate,
       1000.0 * coalesce(s.probation_proxy, 0) / h.start_headcount AS probation_rate,
       (h.month >= '{MANDATE_MONTH}') AS post
FROM h JOIN keep USING (sub_code)
LEFT JOIN seps s ON s.sub_code = h.sub_code AND s.month = h.month
WHERE h.start_headcount > 0
ORDER BY 1, 5
""").df()
panel.to_csv(PROCESSED / "subagency_month_panel.csv", index=False)
print(panel.shape, panel.sub_code.nunique(), "sub-agencies")

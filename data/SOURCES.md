# Data sources

Raw files are not committed (`data/raw/`, `data/interim/` are gitignored). The scripts in `src/` rebuild them. All sources are U.S. government works in the public domain.

| Source | What it gives | URL | Script | Downloaded |
|---|---|---|---|---|
| OPM Federal Workforce Data, Separations (EHRI Dynamics) | Monthly separations by sub-agency, type, deferred resignation flag, age, service, supervisory status, occupation | https://data.opm.gov/api/v1/files/separations | `01_download_opm.py` | 2026-12-08 |
| OPM Federal Workforce Data, Employment (EHRI Status) | Month-end headcount, reduced to sub-agency by month (and by segment for Jan 2024 and Jan 2025) | https://data.opm.gov/api/v1/files/employment | `01_download_opm.py`, `08_segments.py` | 2026-12-08 |
| OPM FWD Data Dictionary | Field definitions | https://data.opm.gov/FWD%20Data%20Dictionary.xlsx | reference | 2026-12-08 |
| OPM Telework Report to Congress, FY2024 (published 2025) | Agency telework counts before the mandate | https://www.opm.gov/telework/history-legislation-reports/status-of-telework-in-the-federal-government-2025.pdf | `05_telework_dose.py` | 2026-12-08 |
| OPM Telework Report to Congress, FY2025 (published 2026) | Agency telework counts after the mandate (two-week snapshot, Sept 7 to 20, 2025) | https://www.opm.gov/telework/history-legislation-reports/status-of-telework-in-the-federal-government-2026-pdf-file.pdf | `05_telework_dose.py` | 2026-12-08 |
| OPM FEVS public release data files, 2023 and 2024 | Respondent-level survey answers, including telework schedule (Q91) and intent to leave | https://www.opm.gov/fevs/public-data-file | `04_download_fevs.py` | 2026-12-08 |
| BLS JOLTS quit rates via FRED (JTS1000QUR, JTS9000QUR) | Private and government quit rates, seasonally adjusted | https://fred.stlouisfed.org/series/JTS9000QUR | `02_download_benchmarks.py` | 2026-12-08 |

Context sources cited in the write-up (not used as data): GAO-26-108477 on the Deferred Resignation Program; Government Executive reporting on the FEVS cancellation (Aug 2025) and its end (Nov 2026).

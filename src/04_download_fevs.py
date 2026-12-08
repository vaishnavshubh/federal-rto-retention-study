"""Download FEVS public release data files (respondent level), 2023 and 2024.

FEVS was cancelled in 2025 and ended governmentwide in 2026, so 2024 is the last year.
The questionnaire was reworked in 2022; 2023-2024 items match, so only those are used.
"""
import zipfile
import requests
from config import RAW

BASE = "https://www.opm.gov"
FILES = {  # from https://www.opm.gov/fevs/public-data-file (year dropdown)
    2023: "/media/knpbcml4/2023_opm_fevs_prdf_revised.zip",
    2024: "/media/xywc4uyy/2024_opm_fevs_prdf_revised.zip",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (research; federal-rto-retention-study)"}


def main():
    for year, path in FILES.items():
        dest_dir = RAW / f"fevs_{year}"
        dest_dir.mkdir(parents=True, exist_ok=True)
        z = dest_dir / f"fevs_{year}.zip"
        if not z.exists():
            r = requests.get(BASE + path, headers=HEADERS, timeout=600)
            r.raise_for_status()
            z.write_bytes(r.content)
        with zipfile.ZipFile(z) as zf:
            zf.extractall(dest_dir)
            print(year, zf.namelist())


if __name__ == "__main__":
    main()

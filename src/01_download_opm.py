"""Download OPM Federal Workforce Data (data.opm.gov) for the study window.

- separations: kept as monthly parquet files (small, 0.1-4 MB each)
- employment: 26-75 MB per month, so each file is reduced to headcount by
  sub-agency and month right after download, then deleted.
Re-running skips months already on disk.
"""
import time
import requests
import pandas as pd
from config import OPM_API, RAW, INTERIM, HTTP_HEADERS, START, END, months

SEP_DIR = RAW / "opm_separations"
EMP_DIR = INTERIM / "opm_headcount"
SEP_DIR.mkdir(parents=True, exist_ok=True)
EMP_DIR.mkdir(parents=True, exist_ok=True)


def current_files(dataset: str) -> dict:
    """Return {(year, month): version} for the current version of each month."""
    r = requests.get(f"{OPM_API}/{dataset}", params={"current": "true"},
                     headers=HTTP_HEADERS, timeout=60)
    r.raise_for_status()
    out = {}
    for f in r.json():
        out[(int(f["year"]), int(f["month"]))] = f["version"]
    return out


def download(dataset: str, y: int, m: int, version, dest):
    url = f"{OPM_API}/{dataset}/{y}/{m:02d}/{version}/download"
    for attempt in range(4):
        r = requests.get(url, headers=HTTP_HEADERS, timeout=300)
        if r.status_code == 429:
            time.sleep(30 * (attempt + 1))
            continue
        r.raise_for_status()
        dest.write_bytes(r.content)
        return
    raise RuntimeError(f"rate-limited: {url}")


def main():
    for dataset in ("separations", "employment"):
        avail = current_files(dataset)
        for y, m in months(START, END):
            if (y, m) not in avail:
                print(f"MISSING {dataset} {y}-{m:02d}")
                continue
            if dataset == "separations":
                dest = SEP_DIR / f"separations_{y}{m:02d}.parquet"
                if not dest.exists():
                    download(dataset, y, m, avail[(y, m)], dest)
            else:
                out = EMP_DIR / f"headcount_{y}{m:02d}.csv"
                if out.exists():
                    continue
                tmp = RAW / f"employment_{y}{m:02d}.parquet"
                download(dataset, y, m, avail[(y, m)], tmp)
                cols = ["department_code", "agency_code", "agency_subelement_code",
                        "agency_subelement", "count"]
                df = pd.read_parquet(tmp, columns=cols)
                df["count"] = pd.to_numeric(df["count"])  # stored as text in the files
                (df.groupby(cols[:-1], dropna=False)["count"].sum()
                   .rename("headcount").reset_index()
                   .assign(month=f"{y}-{m:02d}")
                   .to_csv(out, index=False))
                tmp.unlink()
            print(f"ok {dataset} {y}-{m:02d}")


if __name__ == "__main__":
    main()

"""Download BLS JOLTS quit rates (via FRED) as an outside benchmark."""
import io
import time
import requests
import pandas as pd
from config import RAW

# Seasonally adjusted quit rates (%). Federal-only series is checked in Step 0.
SERIES = {
    "JTS1000QUR": "private",
    "JTS9000QUR": "government",
}


def main():
    frames = []
    for sid, label in SERIES.items():
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        for attempt in range(5):   # FRED occasionally drops connections; retry
            try:
                r = requests.get(url, timeout=60)
                r.raise_for_status()
                break
            except requests.RequestException:
                time.sleep(5 * (attempt + 1))
        else:
            raise RuntimeError(f"could not download {sid}")
        df = pd.read_csv(io.StringIO(r.text))
        df.columns = ["date", "quit_rate"]
        frames.append(df.assign(series_id=sid, sector=label))
    out = pd.concat(frames)
    out.to_csv(RAW / "jolts_quits.csv", index=False)
    print(out.groupby("sector").date.agg(["min", "max", "count"]))


if __name__ == "__main__":
    main()

"""Download official NYC TLC High-Volume For-Hire Vehicle (Uber and Lyft) Parquet files.

Downloads January 2024 and January 2025 (~40M real ride-hailing trips spanning the
January 5, 2025 NYC Congestion Relief Zone toll launch) plus the official taxi zone lookup.

Usage:
    python scripts/download_tlc_data.py
"""

from __future__ import annotations

import subprocess
from pathlib import Path

FILES = {
    "processed/fhvhv_2024_01.parquet": "https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2024-01.parquet",
    "processed/fhvhv_2025_01.parquet": "https://d37ci6vzurychx.cloudfront.net/trip-data/fhvhv_tripdata_2025-01.parquet",
    "raw/taxi_zone_lookup.csv": "https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv",
}


def main() -> None:
    data_dir = Path(__file__).resolve().parents[1] / "data"
    for rel_path, url in FILES.items():
        dest = data_dir / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists() and dest.stat().st_size > 1000:
            print(f"[skip] Already present: {rel_path} ({dest.stat().st_size / 1e6:.1f} MB)")
            continue
        print(f"[download] {url} -> {dest}")
        subprocess.run(["curl", "-fL", "--retry", "3", "-o", str(dest), url], check=True)
    print("[done] NYC TLC Uber/Lyft Parquet files ready.")


if __name__ == "__main__":
    main()

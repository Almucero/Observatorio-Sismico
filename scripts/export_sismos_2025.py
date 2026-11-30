"""Exporta el catálogo USGS 2025 (M≥4) desde PostgreSQL a CSV estático del panel."""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from common.db import connect as db_connect  # noqa: E402

DEFAULT_OUT = ROOT / "frontend" / "public" / "data" / "sismos-2025-m4.csv"

SQL = """
COPY (
  SELECT
    e.event_id,
    e.event_time,
    e.mag,
    e.depth_km,
    e.longitude,
    e.latitude,
    e.country_id,
    COALESCE(p.name_es, '') AS country_name,
    e.source,
    COALESCE(e.place, '') AS place
  FROM evento_actual e
  LEFT JOIN pais p ON p.country_id = e.country_id
  WHERE e.event_time >= TIMESTAMPTZ '2025-01-01 00:00:00+00'
    AND e.event_time <  TIMESTAMPTZ '2026-01-01 00:00:00+00'
    AND e.mag >= 4
    AND NOT (e.source = ANY(ARRAY['geonet','nrcan','usp','kagsr','emsc','isc']))
  ORDER BY e.event_time
) TO STDOUT WITH CSV HEADER
"""


def connect():
    load_dotenv(ROOT / ".env")
    if os.getenv("DATABASE_URL", "").strip():
        return db_connect()
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    return db_connect(host_override="127.0.0.1" if host == "postgres" else None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with connect() as conn, conn.cursor() as cur, args.output.open("w", encoding="utf-8", newline="") as fh:
        with cur.copy(SQL) as copy:
            while data := copy.read():
                fh.write(data.tobytes().decode("utf-8"))
    lines = sum(1 for _ in args.output.open(encoding="utf-8")) - 1
    print(f"OK {args.output} filas={lines}")


if __name__ == "__main__":
    main()

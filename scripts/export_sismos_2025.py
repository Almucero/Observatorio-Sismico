"""Exporta el catálogo USGS 2025 (M≥4) desde PostgreSQL a CSV estático del panel."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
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


def connect() -> psycopg.Connection:
    load_dotenv(ROOT / ".env")
    host = os.getenv("POSTGRES_HOST", "127.0.0.1")
    if host == "postgres":
        host = "127.0.0.1"
    return psycopg.connect(
        host=host,
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "observatorio"),
        user=os.getenv("POSTGRES_USER", "observatorio"),
        password=os.getenv("POSTGRES_PASSWORD", "cambialo_en_local"),
    )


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

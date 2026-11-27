"""
01_build_warehouse.py
Builds the DuckDB warehouse from the raw CSV by running the SQL layers
in order, then exports every named analysis query to outputs/tables/.

Run from the project root:
    python python/01_build_warehouse.py
"""

import re
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "noshow.duckdb"
SQL_DIR = ROOT / "sql"
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_TABLES.mkdir(parents=True, exist_ok=True)


def run_script(con, filename):
    sql = (SQL_DIR / filename).read_text()
    con.execute(sql)
    print(f"  ran {filename}")


def split_named_queries(sql_text):
    """Split 04_analysis.sql into (name, query) pairs using '-- name:' markers."""
    parts = re.split(r"--\s*name:\s*(\w+)", sql_text)
    pairs = []
    for i in range(1, len(parts), 2):
        name = parts[i].strip()
        body = parts[i + 1]
        body = body.split(";")[0].strip()  # first statement after the marker
        pairs.append((name, body))
    return pairs


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = duckdb.connect(str(DB_PATH))
    con.execute(f"SET file_search_path='{ROOT}'")

    print("Building warehouse...")
    for f in ["01_load_raw.sql", "02_staging.sql", "03_marts.sql"]:
        run_script(con, f)

    # Row count reconciliation: raw -> rejects -> clean
    raw_n = con.sql("SELECT COUNT(*) FROM raw.appointments").fetchone()[0]
    rej_n = con.sql("SELECT COUNT(*) FROM stg.appointment_rejects").fetchone()[0]
    cln_n = con.sql("SELECT COUNT(*) FROM stg.appointments").fetchone()[0]
    print(f"\nRow reconciliation: raw {raw_n:,} = rejected {rej_n:,} + clean {cln_n:,}")
    assert raw_n == rej_n + cln_n, "Row counts do not reconcile"

    print("\nRunning analysis queries...")
    analysis_sql = (SQL_DIR / "04_analysis.sql").read_text()
    for name, query in split_named_queries(analysis_sql):
        df = con.sql(query).df()
        df.to_csv(OUT_TABLES / f"{name}.csv", index=False)
        print(f"  {name:<28} {len(df):>4} rows")

    # Power BI extracts
    proc = ROOT / "data" / "processed"
    proc.mkdir(exist_ok=True)
    for tbl in ["fct_appointments", "dim_patient", "dim_clinic", "dim_date"]:
        con.sql(f"SELECT * FROM marts.{tbl}").df().to_csv(proc / f"{tbl}.csv", index=False)
    print(f"\nPower BI extracts written to {proc}")

    con.close()
    print("Done.")


if __name__ == "__main__":
    main()

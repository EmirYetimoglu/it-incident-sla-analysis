"""Load the raw CSV into a SQLite database with two tables.

  events    : every row of the event log (one row per incident update)
  incidents : the final state of each incident (one row per incident)

Run from the project root:  python scripts/build_db.py
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "incident_event_log.csv"
DB = ROOT / "tickets.db"

DATE_COLS = ["opened_at", "sys_created_at", "sys_updated_at", "resolved_at", "closed_at"]
BOOL_COLS = ["active", "made_sla", "knowledge", "u_priority_confirmation"]

# "?" marks a missing value in the source file
df = pd.read_csv(CSV, na_values=["?"], low_memory=False)

# Dates come as day/month/year; store them as ISO text so SQLite can sort and
# use julianday() on them
for col in DATE_COLS:
    df[col] = (pd.to_datetime(df[col], format="%d/%m/%Y %H:%M", errors="coerce")
                 .dt.strftime("%Y-%m-%d %H:%M"))

for col in BOOL_COLS:
    df[col] = df[col].astype(int)

con = sqlite3.connect(DB)
df.to_sql("events", con, index=False, if_exists="replace")

# Keep the most recent update of each incident
con.executescript("""
DROP TABLE IF EXISTS incidents;
CREATE TABLE incidents AS
SELECT * FROM (
    SELECT e.*,
           ROW_NUMBER() OVER (PARTITION BY number
                              ORDER BY sys_mod_count DESC, sys_updated_at DESC) AS rn
    FROM events e
) WHERE rn = 1;
ALTER TABLE incidents DROP COLUMN rn;
CREATE INDEX IF NOT EXISTS ix_events_number ON events(number);
""")
con.commit()

n_events = con.execute("SELECT COUNT(*) FROM events").fetchone()[0]
n_inc = con.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
print(f"events: {n_events:,} rows | incidents: {n_inc:,} rows -> {DB.name}")
con.close()

"""Build the charts used in the README from tickets.db.

Run from the project root:  python scripts/make_charts.py
"""
import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "tickets.db"
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)

BLUE = "#257de0"      # primary series
GRAY = "#c9c9c9"      # context bars
INK = "#191919"       # primary text
INK2 = "#666666"      # secondary text
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.edgecolor": GRID,
    "axes.labelcolor": INK2,
    "xtick.color": INK2,
    "ytick.color": INK2,
    "axes.titleweight": "bold",
    "axes.titlesize": 13,
    "axes.titlecolor": INK,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

con = sqlite3.connect(DB)


def finish(ax, fig, name, note=None):
    ax.grid(axis="y" if ax.get_ylabel() else "x", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    if note:
        fig.text(0.01, 0.01, note, fontsize=8.5, color=INK2, ha="left")
    fig.tight_layout(rect=(0, 0.04 if note else 0, 1, 1))
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)


# 1. SLA hit rate by number of reassignments
q = """
SELECT CASE WHEN reassignment_count = 0 THEN '0'
            WHEN reassignment_count = 1 THEN '1'
            WHEN reassignment_count = 2 THEN '2'
            ELSE '3+' END AS reassignments,
       COUNT(*) AS incidents,
       100.0 * AVG(made_sla) AS sla
FROM incidents GROUP BY reassignments ORDER BY reassignments
"""
d = pd.read_sql(q, con)
fig, ax = plt.subplots(figsize=(7, 4.2))
bars = ax.bar(d["reassignments"], d["sla"], color=BLUE, width=0.55)
for b, s, n in zip(bars, d["sla"], d["incidents"]):
    ax.text(b.get_x() + b.get_width() / 2, s + 1.5, f"{s:.0f}%", ha="center", color=INK, fontweight="bold")
    ax.text(b.get_x() + b.get_width() / 2, 3, f"n={n:,}", ha="center", color="white", fontsize=9)
ax.set_ylim(0, 100)
ax.set_xlabel("Times the incident was reassigned to another group")
ax.set_ylabel("Incidents that met SLA (%)")
ax.set_title("Every reassignment cuts the chance of meeting SLA")
finish(ax, fig, "01_sla_by_reassignment.png",
       "Source: UCI Incident Management Process Enriched Event Log (24,918 incidents)")

# 2. SLA hit rate by priority
q = """
SELECT priority, COUNT(*) AS incidents, 100.0 * AVG(made_sla) AS sla
FROM incidents GROUP BY priority ORDER BY priority
"""
d = pd.read_sql(q, con)
fig, ax = plt.subplots(figsize=(7, 4.2))
colors = [BLUE if p.startswith(("1", "2")) else GRAY for p in d["priority"]]
labels = [f"{p}\nn={n:,}" for p, n in zip(d["priority"], d["incidents"])]
bars = ax.bar(labels, d["sla"], color=colors, width=0.55)
for b, s in zip(bars, d["sla"]):
    ax.text(b.get_x() + b.get_width() / 2, s + 1.5, f"{s:.1f}%", ha="center", color=INK, fontweight="bold")
ax.set_ylim(0, 100)
ax.set_ylabel("Incidents that met SLA (%)")
ax.set_title("Critical and High incidents almost never meet SLA")
finish(ax, fig, "02_sla_by_priority.png",
       "Critical and High together are 2.7% of incidents. See README for data caveats.")

# 3. Assignment groups that produce the most missed SLAs
q = """
SELECT assignment_group, COUNT(*) AS incidents,
       COUNT(*) - SUM(made_sla) AS missed,
       100.0 * AVG(made_sla) AS sla
FROM incidents WHERE assignment_group IS NOT NULL
GROUP BY assignment_group ORDER BY missed DESC LIMIT 10
"""
d = pd.read_sql(q, con).iloc[::-1]
total_missed = pd.read_sql("SELECT COUNT(*) - SUM(made_sla) AS m FROM incidents", con)["m"][0]
fig, ax = plt.subplots(figsize=(7.5, 4.8))
colors = [BLUE if s < 50 else GRAY for s in d["sla"]]
bars = ax.barh(d["assignment_group"], d["missed"], color=colors, height=0.6)
for b, m, s in zip(bars, d["missed"], d["sla"]):
    ax.text(m + 15, b.get_y() + b.get_height() / 2, f"{m:,} missed  ·  {s:.0f}% met SLA",
            va="center", color=INK, fontsize=9)
ax.set_xlim(0, d["missed"].max() * 1.45)
ax.set_xlabel("Incidents that missed SLA")
ax.set_ylabel("")
ax.set_title("10 groups cause half of all missed SLAs")
finish(ax, fig, "03_top_groups_missed_sla.png",
       f"Blue: groups that meet SLA less than half the time. Total missed SLAs: {total_missed:,}")

print("charts written to", OUT)

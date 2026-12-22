# IT Incident SLA Analysis (SQL + Python)

**Question:** Which IT support tickets miss their SLA, and what should the support team fix first?

I analysed **24,918 incidents** (141,712 event-log rows) from a real ServiceNow instance using **SQL (SQLite)** for the analysis and **Python (pandas, matplotlib)** for data loading and charts.

**Headline:** 63.4% of incidents met their SLA. The strongest signal is **reassignment**: incidents that stay with the first group meet SLA 78% of the time, while those passed around 3+ times meet it only 25% of the time.

---

## Key findings

### 1. Every reassignment cuts the chance of meeting SLA

![SLA by reassignment](figures/01_sla_by_reassignment.png)

| Reassignments | Incidents | Met SLA |
|---|---:|---:|
| 0 | 13,549 | 78.4% |
| 1 | 6,238 | 57.1% |
| 2 | 2,283 | 39.9% |
| 3+ | 2,848 | 25.0% |

- 45.6% of incidents (11,369) were reassigned at least once.
- The pattern holds within Moderate priority alone (79.6% → 24.8%), so it is not explained by priority mix.
- *Caveat:* this is a correlation. Slow, complex incidents may also collect more reassignments, so part of the effect may run the other way.

### 2. Critical and High incidents almost never meet SLA

![SLA by priority](figures/02_sla_by_priority.png)

| Priority | Incidents | Met SLA | Median resolution |
|---|---:|---:|---:|
| 1 - Critical | 270 | 1.9% | 80.2 h |
| 2 - High | 408 | 0.5% | 38.2 h |
| 3 - Moderate | 23,466 | 64.5% | 21.5 h |
| 4 - Low | 774 | 84.1% | 5.0 h |

The most urgent incidents take the **longest** to resolve. Either the high-priority process is broken, or the SLA targets for P1/P2 are unrealistic for this team. Both are worth raising with the process owner before anything else, because these are the incidents with the biggest business impact.

### 3. Ten groups cause half of all missed SLAs

![Top groups by missed SLA](figures/03_top_groups_missed_sla.png)

- 10 of 70 assignment groups account for **50.3%** of the 9,115 missed SLAs.
- **Group 70** handles 37.9% of all incidents and misses the most in absolute terms, but its rate (84%) is above average. It is busy, not failing.
- **Groups 25, 66, 10 and 72** combine high volume with SLA rates below 50%. They are the clearest targets.

### 4. Reopened incidents are a warning sign

Only 275 incidents were reopened, but just **24.4%** of them met SLA (vs. 63.9% for the rest).

---

## Recommendations: what to fix first

1. **Route tickets right the first time.** Reassignment is the strongest driver found. Review intake categorisation and routing rules, starting with the categories that bounce most.
2. **Audit the Critical/High process and SLA targets.** A ~1% hit rate on the most important incidents needs an explanation: an escalation path, staffing, or unrealistic targets.
3. **Support the four struggling groups** (25, 66, 10, 72): check workload, skills and backlog.
4. **Track reassignment count and reopen rate as KPIs** alongside the SLA rate, since they warn of a miss before it happens.

---

## Power BI dashboard

[`powerbi/`](powerbi/) has the data as two Power BI-ready CSV files, the DAX measures and a step-by-step guide
for a one-page dashboard (SLA, reassignment, first-time-right, top hand-off paths).

## Data notes

- **made_sla:** each incident starts at 1 and flips to 0 once its deadline is missed. I checked this: 9,114 incidents flip 1 → 0 and none flip back. The final value therefore says whether the incident met SLA.
- **One row per incident:** the `incidents` table keeps the most recent update of each ticket (highest `sys_mod_count`). All 24,918 incidents end in the *Closed* state.
- **Time window:** 98.1% of incidents were opened between March and May 2016. March 2016 had a much lower SLA rate (39.9%) than April/May (~77%), possibly a go-live or backlog effect, so I did not treat the monthly trend as a finding.
- **Missing values:** `?` in the source is treated as missing. 1,556 incidents have no `resolved_at` and are excluded from resolution-time figures.
- **Anonymised:** groups, categories and people are anonymised in the source (e.g. "Group 70").

## Project structure

```
├── data/                     # raw CSV (not committed, see below)
├── figures/                  # charts used in this README
├── scripts/
│   ├── build_db.py           # CSV -> SQLite (events + incidents tables)
│   └── make_charts.py        # charts from the database
└── sql/
    └── analysis.sql          # all analysis queries, commented
```

## How to run

1. Download `incident_event_log.csv` from the [UCI repository](https://archive.ics.uci.edu/dataset/498/incident+management+process+enriched+event+log) into `data/`.
2. `pip install pandas matplotlib`
3. `python scripts/build_db.py`
4. Run the queries in `sql/analysis.sql` (e.g. with DB Browser for SQLite or `sqlite3 tickets.db`).
5. `python scripts/make_charts.py`

## Source

Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident management process enriched event log* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C57S4H. License: CC BY 4.0.

# Power BI dashboard

A one-page Power BI dashboard for the incident SLA analysis. The data is ready in `data/`; the measures are in
[`measures.dax`](measures.dax).

## Data

| File | Rows | Grain | Key columns |
|---|---:|---|---|
| `data/fact_incidents.csv` | 24,918 | one row per incident | `incident_id`, `opened_date`, `priority`, `category`, `first_group`, `final_group`, `reassignment_count`, `made_sla`, `first_time_right`, `resolution_hours` |
| `data/handoffs.csv` | 19,088 | one row per hand-off between groups | `incident_id`, `from_group`, `to_group` |

Built from `tickets.db` (see the main README):

- `first_group` is the first assignment group in the event log; `first_time_right` is 1 when it also resolved the
  incident, 0 when it did not, and empty when either group is unknown.
- `resolution_hours` is empty for the 1,556 incidents without `resolved_at`.

## Build it in Power BI Desktop

1. **Load the data.** Home > Get data > Text/CSV > `fact_incidents.csv` > Load. Repeat for `handoffs.csv`.
   Check that `opened_date` is a Date and `first_time_right`, `made_sla`, `reassigned` are Whole numbers.
2. **Add the date table.** Modeling > New table, paste the `Date` block from `measures.dax`.
   Mark it as a date table (Table tools > Mark as date table > `Date`).
3. **Relationships** (Model view):
   - `Date[Date]` 1 → * `fact_incidents[opened_date]`
   - `fact_incidents[incident_id]` 1 → * `handoffs[incident_id]`
4. **Measures.** Select `fact_incidents`, then Modeling > New measure for each block in `measures.dax`.
   Format the `%` measures as Percentage with 1 decimal.
5. **Check.** Put `SLA Met %`, `Reassigned %` and `First-Time-Right %` in cards. They should show
   63.4%, 45.6% and 64.8%.

## Page layout

| Area | Visual | Fields |
|---|---|---|
| Top | Slicers | `Date[Month]`, `priority`, `category`, `final_group` |
| Row 1 | 5 cards | `SLA Met %`, `Reassigned %`, `First-Time-Right %`, `Long Bounce %`, `Critical + High SLA Met %` |
| Row 2 left | Clustered column | Axis: `reassignment_count` (group 3+ with a bin or a calculated column); Value: `SLA Met %` |
| Row 2 right | Bar chart | Axis: `priority`; Values: `SLA Met %`, tooltip `Median Resolution (h)` |
| Row 3 left | Table | `handoffs[from_group]`, `handoffs[to_group]`, `Handoffs`, top 10 by `Handoffs` |
| Row 3 right | Scatter | Details: `category`; X: `Incidents`; Y: `Reassigned %`; size: `Missed SLA` |

Keep one measure per chart axis (no dual axes), and use a single colour for "met" and a neutral grey for the rest.

## Source

Amaral, C., Fantinato, M., & Peres, S. (2018). *Incident management process enriched event log* [Dataset].
UCI Machine Learning Repository. https://doi.org/10.24432/C57S4H. License: CC BY 4.0. The CSV files here are
derived from that dataset.

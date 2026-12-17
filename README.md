# EnrollIQ — Sales Operations & Revenue Intelligence

An independent portfolio application for a fictional EdTech business. **All names, leads, payments and targets are synthetic.** This is a local demonstration and has no connection to a real company deployment.

## Management questions

Which acquisition channels convert? Where do prospects leave the funnel? Are collections keeping up with targets, and what remains after delivery costs? EnrollIQ connects these questions across seven Streamlit views with common filters for reporting months, course, source and representative.

| View | What to explore |
| --- | --- |
| Executive Overview | Eight KPIs, leading course, collection gap and monthly trend |
| Sales Pipeline | Highest stage reached, current inventory, losses and overdue contacts |
| Sales Representative Performance | Sortable scorecard, time to conversion and target comparisons |
| Revenue and Financial Analytics | Monthly growth, discount value, contribution by source and course |
| Revenue Forecasting | Held-out predictions, errors and a three-month outlook |
| CRM Data Quality | Full audit, original flagged rows, clean CSV and issue CSV |
| Reports and Insights | Calculated recommendations and a formatted Excel workbook |

## Run locally on Windows

Clone the repository, then open PowerShell in the folder containing `app.py`. Use Python 3.11+ (tested on 3.13). Internet access is needed for installation. The dashboard runs locally without credentials or external services.

Install uv once with `python -m pip install uv` if needed. Run these commands in a fresh clone.

```powershell
uv venv --python 3.13
uv pip install -r requirements.txt
uv pip check
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open [localhost](http://localhost:8501). The first dashboard session generates both CSVs and the SQLite database if the database is absent. On subsequent launches only the last command is needed. Stop with Ctrl+C. To intentionally rebuild the synthetic tables and CSVs, stop the app and run `.\.venv\Scripts\python.exe -m src.database` from the project root. Keep personal data out of this directory.

```powershell
uv run pytest -q
.\.venv\Scripts\python.exe -m src.reporting
```

Tests cover generation, validation, KPI reconciliation, empty inputs, temporal isolation, SQLite queries, seven-page navigation, Plotly charts and filtered Excel content. The second command writes the full snapshot to `reports/EnrollIQ-Synthetic.xlsx`. To export a segment, apply filters and use **Reports and Insights → Download Excel workbook**. The CRM audit sheet always covers the full snapshot.

## Reference results

With seed 42, all filters cleared and the tested Python 3.13 environment, 5,015 raw rows yield 4,962 accepted leads. The 53 excluded rows comprise 15 duplicate copies and 38 invalid records.

| Paid enrolments | Conversion | Collections | Gross profit | Margin | Target achievement |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,262 | 25.43% | ₹55,108,225 | ₹19,418,725 | 35.24% | 103.18% |

## Architecture

```mermaid
flowchart LR
  A[NumPy seeded generator] --> B[Raw CRM and targets]
  B --> C[Pandas validation]
  C --> D[(SQLite)]
  D --> E[Sales analytics]
  D --> F[SQL queries]
  E --> G[Scikit-learn Ridge]
  E --> H[Streamlit and Plotly]
  G --> H
  D --> I[Audit and CSV exports]
  H --> J[OpenPyXL workbook]
```

| Path | Contents |
| --- | --- |
| app.py, pages/views/ | Navigation, filters and rendering |
| src/generation.py, src/validation.py | Synthetic snapshot and audit rules |
| src/database.py, data/ | Schema, loading, generated CSVs and SQLite |
| src/analytics.py, src/forecast.py | Metrics, rules and modelling |
| src/reporting.py, reports/ | Workbook writer and local output |
| sql/analytics.sql | Twelve standalone SQLite queries |
| tests/ | Pytest and Streamlit AppTest |
| assets/, .streamlit/ | Styles and theme |

## Data contract

Seed 42 produces 5,000 lead IDs from January 2024 through December 2025, plus 15 repeated rows. Monthly weights model seasonality and growth. Contact and progression probabilities vary by channel and rep. Course determines price and cost. Each of five reps has a target for each month, giving 120 rows.

The raw CRM includes ID, fictional customer, enquiry, contact, conversion and last follow-up dates, source, course, rep, current stage, highest stage reached, list price, discount percent, payment status, amount paid, delivery cost and loss reason. The generated files are `synthetic_leads.csv`, `synthetic_targets.csv` and `synthetic.db`.

The raw table preserves source order. Issues link to one-based raw rows and record the field, original value and action. The first valid copy of an ID survives. Missing required fields, invalid dates or terms, unknown categories, contradictory stages and payment mismatches quarantine affected rows. Whitespace and case repairs retain rows. Open leads with more than seven days since last activity at 31 December 2025 remain valid and receive a follow-up flag. Activity falls back to contact then enquiry. Multiple flags can describe one row. The audit always covers the complete snapshot.

## Metric definitions

- **Leads** count accepted IDs by enquiry month. **Paid enrolments** count those leads with positive collections through the snapshot, including partial payments. Conversion equals paid enrolments divided by leads. Average days uses paid leads only.
- **Funnel** counts every lead that reached each successive step from enquiry to contact, qualification, proposal, enrolment and payment. Lost leads retain their last reached step. Progress divides by the preceding step. Drop-off includes unresolved leads. Current-stage counts are mutually exclusive.
- **Net collected revenue** sums one cumulative paid amount per accepted enrolment by conversion month. The simulated payment occurs at conversion. Full payment equals price × (1 − discount / 100), partial payment is positive and below that amount, pending is zero. Discounts are already reflected in cash. Discount value sums price × discount / 100 for enrolled records.
- **Gross profit** subtracts full delivery cost for every enrolment including pending accounts. Gross margin divides profit by collections. This cash-based management measure excludes overhead, taxes and refunds.
- **Revenue per enrolment** divides collections by positive-paying enrolments in the conversion period. This denominator can differ from the enquiry cohort on the overview.
- **Target achievement** divides collections by selected representative-month targets. Course and channel filters leave targets intact because there are no allocations at that level. Monthly growth equals current divided by prior collections minus one. Ratios display zero for zero denominators, while undefined growth, funnel progression and average duration remain blank.
- **Recommendations** flag sources below 80% of overall conversion with at least 30 leads, positive-revenue courses at or above median revenue with below-average margins, reps below full target and funnel steps below 70% progression. Narrow filters can explain apparent shortfalls.

## Forecast and limitations

The model needs at least 12 contiguous months and positive revenue in the training period. Ridge regression uses elapsed years and annual sine and cosine features. The last three selected months are held out together. A fixed baseline repeats the final training observation. Mean absolute error (MAE) and root mean squared error (RMSE) are in INR. RMSE penalises large misses more heavily. Predictions are floored at zero. The model refits on all selected months for the next three months after the selection.

On the full snapshot, the last-month baseline beat Ridge for October–December 2025. Baseline MAE was ₹291,600 versus ₹445,584 for Ridge. Treat the displayed Ridge outlook as an exploratory estimate.

Two years provide little evidence about recurring patterns. A single holdout cannot establish reliable future accuracy. Sparse segments can be unstable and the naive method may win. Recent cohorts have less time to convert. This snapshot cannot reconstruct historical pipeline states or separate instalment dates. Generated outputs are ignored by Git.

Future improvements include rolling backtests, prediction intervals, payment event history, historical stage events and channel-level target allocation.

MIT licensed.

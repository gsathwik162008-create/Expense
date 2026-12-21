# SpendWise – Personal Expense Tracker

SpendWise is a local-first personal finance dashboard built with Streamlit,
SQLite, Pandas, and Plotly. It keeps expenses, monthly budgets, and savings
goals on your computer in `data/expenses.db`.

## Features

- Dashboard with spending metrics, recent transactions, budget utilization,
  category insights, and month-over-month comparison.
- Add, search, filter, edit, and confirm deletion of expenses.
- Monthly recurring expense templates with safe, one-time-per-month generation.
- Date-filtered category, monthly, daily, and payment-method analytics.
- Per-month budgets and savings goals with progress tracking.
- CSV and formatted Excel downloads for all, filtered, or monthly expenses.
- Downloadable SQLite database backups.

## Requirements

- Python 3.10 or later
- pip

## Install and run

From the project directory, create and activate a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the dependencies and start Streamlit:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`).
The SQLite database and its parent directory are created automatically when
the app starts. Keep `data/expenses.db` to preserve your records between runs.

## Tests

Run the focused database, calculation, recurring-entry, and export tests:

```powershell
python -m unittest discover -s tests -v
```

## Project layout

```text
app.py                 Streamlit shell, navigation, and shared theme
database.py            SQLite schema, persistence, and backup operations
pages/                 Dashboard and feature pages
utils/                 Calculations, Plotly charts, and export helpers
tests/                 Focused unit tests
data/expenses.db       Created automatically at runtime
```

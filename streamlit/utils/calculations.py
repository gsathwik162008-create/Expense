"""Date-aware calculations shared by the dashboard and report pages."""

import calendar
from datetime import date

import pandas as pd


def month_bounds(year, month):
    start = date(int(year), int(month), 1)
    end = date(int(year), int(month), calendar.monthrange(int(year), int(month))[1])
    return start, end


def monthly_total(expenses, year, month):
    if expenses.empty:
        return 0.0
    dates = pd.to_datetime(expenses["date"], errors="coerce")
    mask = (dates.dt.year == int(year)) & (dates.dt.month == int(month))
    return float(expenses.loc[mask, "amount"].sum())


def total_on_date(expenses, target_date):
    if expenses.empty:
        return 0.0
    dates = pd.to_datetime(expenses["date"], errors="coerce").dt.date
    return float(expenses.loc[dates == target_date, "amount"].sum())


def highest_category(expenses):
    if expenses.empty:
        return None, 0.0
    totals = expenses.groupby("category", dropna=False)["amount"].sum()
    if totals.empty:
        return None, 0.0
    category = str(totals.idxmax())
    return category, float(totals.max())


def average_daily_spending(expenses, year, month, today=None):
    today = today or date.today()
    total = monthly_total(expenses, year, month)
    if (int(year), int(month)) == (today.year, today.month):
        days = today.day
    elif (int(year), int(month)) < (today.year, today.month):
        days = calendar.monthrange(int(year), int(month))[1]
    else:
        return 0.0
    return total / max(days, 1)


def filter_expenses(
    expenses,
    title_query="",
    category_query="",
    start_date=None,
    end_date=None,
    categories=None,
    payment_methods=None,
):
    result = expenses.copy()
    if title_query:
        result = result[
            result["title"].astype(str).str.contains(title_query, case=False, na=False)
        ]
    if category_query:
        result = result[
            result["category"].astype(str).str.contains(
                category_query, case=False, na=False
            )
        ]
    if start_date is not None:
        result = result[pd.to_datetime(result["date"]).dt.date >= start_date]
    if end_date is not None:
        result = result[pd.to_datetime(result["date"]).dt.date <= end_date]
    if categories:
        result = result[result["category"].isin(categories)]
    if payment_methods:
        result = result[result["payment_method"].isin(payment_methods)]
    return result

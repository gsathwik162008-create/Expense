from datetime import date, timedelta

import streamlit as st

from database import get_expenses
from pages.common import empty_state, inr, metric_card, page_heading
from utils.calculations import (
    average_daily_spending,
    filter_expenses,
    highest_category,
    monthly_total,
)
from utils.charts import category_pie, daily_line, monthly_bar, payment_donut


def _month_delta(current_total, previous_total):
    if previous_total:
        return (
            f"{(current_total - previous_total) / previous_total:+.1%}",
            "vs. previous month",
        )
    if current_total:
        return "New", "spending vs. no spending last month"
    return 0, "vs. previous month"


def render_analytics():
    page_heading(
        "Spending analytics",
        "Understand your financial habits and spending patterns.",
        ":material/monitoring:",
    )
    expenses = get_expenses()
    today = date.today()
    first, second = st.columns(2)
    start_date = first.date_input(
        "From",
        value=today - timedelta(days=89),
        key="analytics_start",
    )
    end_date = second.date_input("To", value=today, key="analytics_end")
    if start_date > end_date:
        st.error("The start date must be on or before the end date.")
        return

    filtered = filter_expenses(expenses, start_date=start_date, end_date=end_date)
    total = float(filtered["amount"].sum())
    category, category_amount = highest_category(filtered)
    current_total = monthly_total(expenses, today.year, today.month)
    previous_month = today.month - 1 or 12
    previous_year = today.year if today.month > 1 else today.year - 1
    previous_total = monthly_total(expenses, previous_year, previous_month)
    month_delta, month_delta_description = _month_delta(
        current_total, previous_total
    )

    metrics = st.columns(4)
    metric_card(
        metrics[0],
        "Spending in range",
        inr(total),
        "payments",
        context=f"{len(filtered):,} transactions",
    )
    metric_card(
        metrics[1],
        "Top category",
        category or "—",
        "donut_large",
        context=inr(category_amount) if category else "No category spending in range",
    )
    metric_card(
        metrics[2],
        "Average daily spend",
        inr(average_daily_spending(expenses, today.year, today.month, today)),
        "calendar_today",
        context="This month",
    )
    metric_card(
        metrics[3],
        "Monthly change",
        inr(current_total),
        "compare_arrows",
        delta=month_delta,
        delta_color="inverse",
        delta_description=month_delta_description,
        context=f"Previous month · {inr(previous_total)}",
    )

    if filtered.empty:
        empty_state(
            "No expenses fall within this date range. Try widening the dates or add a transaction."
        )
        return

    category_column, payment_column = st.columns(2)
    with category_column.container(border=True, height="stretch"):
        st.subheader("Category-wise spending")
        st.caption("Share of the total spend in the selected period.")
        st.plotly_chart(
            category_pie(filtered),
            width="stretch",
            alt="Expense totals and percentages by category",
            config={"displayModeBar": False},
        )
    with payment_column.container(border=True, height="stretch"):
        st.subheader("Payment method breakdown")
        st.caption("How transactions were paid.")
        st.plotly_chart(
            payment_donut(filtered),
            width="stretch",
            alt="Expense totals and percentages by payment method",
            config={"displayModeBar": False},
        )

    monthly_column, daily_column = st.columns(2)
    with monthly_column.container(border=True, height="stretch"):
        st.subheader("Monthly spending")
        st.caption("Compare month-by-month totals.")
        st.plotly_chart(
            monthly_bar(filtered),
            width="stretch",
            alt="Monthly expense totals in the selected date range",
            config={"displayModeBar": False},
        )
    with daily_column.container(border=True, height="stretch"):
        st.subheader("Daily spending trend")
        st.caption("Daily totals across the selected period.")
        st.plotly_chart(
            daily_line(filtered),
            width="stretch",
            alt="Daily expense totals in the selected date range",
            config={"displayModeBar": False},
        )

    with st.expander("View category totals", icon=":material/category:"):
        breakdown = filtered.groupby("category", as_index=False)["amount"].sum()
        breakdown = breakdown.sort_values("amount", ascending=False)
        breakdown["amount"] = breakdown["amount"].map(inr)
        breakdown = breakdown.rename(
            columns={"category": "Category", "amount": "Total spent"}
        )
        st.dataframe(
            breakdown,
            hide_index=True,
            alt="Expense totals grouped by category",
        )

from datetime import date

import pandas as pd
import streamlit as st

from database import get_expenses
from pages.common import (
    empty_state,
    inr,
    metric_card,
    month_year_picker,
    page_heading,
)
from utils.calculations import (
    filter_expenses,
    highest_category,
    month_bounds,
    monthly_total,
)
from utils.charts import category_pie
from utils.export import to_csv_bytes, to_excel_bytes


def _download_pair(label, filename, expenses, key):
    csv_column, excel_column = st.columns(2)
    try:
        csv_data = to_csv_bytes(expenses)
        excel_data = to_excel_bytes(expenses)
    except Exception as exc:
        st.error(f"Could not prepare the {label.lower()} report: {exc}")
        return
    csv_column.download_button(
        "Download CSV",
        data=csv_data,
        file_name=f"{filename}.csv",
        mime="text/csv",
        key=f"{key}_csv",
        width="stretch",
        icon=":material/download:",
    )
    excel_column.download_button(
        "Download Excel",
        data=excel_data,
        file_name=f"{filename}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        key=f"{key}_excel",
        width="stretch",
        icon=":material/table_view:",
    )


def render_reports():
    page_heading(
        "Reports",
        "A concise monthly snapshot, with exports ready when you need them.",
        ":material/description:",
    )
    expenses = get_expenses()
    month, year = month_year_picker("monthly_report")
    month_start, month_end = month_bounds(year, month)
    monthly = filter_expenses(expenses, start_date=month_start, end_date=month_end)
    total = monthly_total(expenses, year, month)
    category, category_amount = highest_category(monthly)

    metrics = st.columns(3)
    metric_card(
        metrics[0],
        "Total spending",
        inr(total),
        "payments",
        context=f"{month:02d}/{year}",
    )
    metric_card(
        metrics[1],
        "Transactions",
        f"{len(monthly):,}",
        "receipt_long",
        context="For the selected month",
    )
    metric_card(
        metrics[2],
        "Top category",
        category or "—",
        "donut_large",
        context=inr(category_amount) if category else "No spending in this month",
    )

    with st.container(border=True):
        st.subheader("Monthly expense summary")
        if monthly.empty:
            empty_state("There are no expenses for the selected month.")
        else:
            chart_column, breakdown_column = st.columns([1.2, 1])
            with chart_column:
                st.plotly_chart(
                    category_pie(monthly),
                    width="stretch",
                    alt="Monthly spending share by category",
                    config={"displayModeBar": False},
                )
            with breakdown_column:
                breakdown = monthly.groupby("category", as_index=False)["amount"].sum()
                breakdown = breakdown.sort_values("amount", ascending=False)
                breakdown["amount"] = breakdown["amount"].map(inr)
                breakdown = breakdown.rename(
                    columns={"category": "Category", "amount": "Total"}
                )
                st.dataframe(
                    breakdown,
                    hide_index=True,
                    alt="Monthly expense totals by category",
                )
        st.markdown("#### Download this month's report")
        _download_pair(
            "Monthly expenses",
            f"spendwise_{year}_{month:02d}",
            monthly,
            "monthly_report",
        )

    with st.expander("Export all expenses", icon=":material/download:"):
        st.caption(
            f"{len(expenses):,} transactions in your local database, including all months."
        )
        _download_pair(
            "All expenses",
            "spendwise_all_expenses",
            expenses,
            "all_report",
        )

    with st.expander("Export a filtered selection", icon=":material/filter_alt:"):
        if expenses.empty:
            start = end = date.today()
            category_options = []
            payment_options = []
        else:
            start = pd.to_datetime(expenses["date"]).dt.date.min()
            end = pd.to_datetime(expenses["date"]).dt.date.max()
            category_options = sorted(expenses["category"].dropna().unique().tolist())
            payment_options = sorted(
                expenses["payment_method"].dropna().unique().tolist()
            )
        date_column, end_column = st.columns(2)
        filter_start = date_column.date_input(
            "From", value=start, key="report_filter_start"
        )
        filter_end = end_column.date_input(
            "To", value=end, key="report_filter_end"
        )
        selected_categories = st.multiselect(
            "Categories", category_options, key="report_categories"
        )
        selected_methods = st.multiselect(
            "Payment methods", payment_options, key="report_methods"
        )
        if filter_start > filter_end:
            st.error("The start date must be on or before the end date.")
        else:
            filtered = filter_expenses(
                expenses,
                start_date=filter_start,
                end_date=filter_end,
                categories=selected_categories,
                payment_methods=selected_methods,
            )
            st.caption(
                f"{len(filtered):,} transactions · {inr(filtered['amount'].sum())}"
            )
            _download_pair(
                "Filtered expenses",
                "spendwise_filtered_expenses",
                filtered,
                "filtered_report",
            )

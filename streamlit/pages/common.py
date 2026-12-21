"""Small UI helpers used by pages."""

import calendar
from datetime import date
from html import escape

import streamlit as st

CATEGORIES = [
    "Food",
    "Transportation",
    "Shopping",
    "Education",
    "Entertainment",
    "Health",
    "Bills & Utilities",
    "Rent",
    "Travel",
    "Other",
]
PAYMENT_METHODS = ["Cash", "UPI", "Debit Card", "Credit Card", "Net Banking"]
CATEGORY_ICONS = {
    "Food": "restaurant",
    "Transportation": "directions_car",
    "Shopping": "shopping_bag",
    "Education": "school",
    "Entertainment": "movie",
    "Health": "medical_services",
    "Bills & Utilities": "receipt_long",
    "Rent": "home",
    "Travel": "flight",
    "Other": "category",
}


def page_heading(title, subtitle, icon):
    if not icon.startswith(":material/"):
        icon = ":material/dashboard:"
    st.title(title, icon=icon)
    st.markdown(
        f'<p class="sw-page-subtitle">{escape(subtitle)}</p>',
        unsafe_allow_html=True,
    )


def metric_card(
    column,
    label,
    value,
    icon,
    context=None,
    delta=None,
    delta_color="normal",
    delta_description=None,
):
    column.metric(
        label,
        value,
        delta=delta,
        delta_color=delta_color,
        delta_description=delta_description,
        icon=f":material/{icon}:",
        border=True,
        height="stretch",
        help=context,
    )


def budget_status(utilization):
    if utilization > 90:
        return "danger", "Above plan"
    if utilization >= 70:
        return "warning", "Approaching limit"
    return "healthy", "On track"


def budget_progress(utilization):
    status, label = budget_status(utilization)
    progress = min(max(float(utilization), 0.0), 100.0)
    st.markdown(
        f'<div class="sw-budget-track" role="progressbar" '
        f'aria-label="{escape(label)}" aria-valuemin="0" aria-valuemax="100" '
        f'aria-valuenow="{progress:.1f}">'
        f'<div class="sw-budget-fill {status}" style="width:{progress:.1f}%"></div>'
        f"</div>",
        unsafe_allow_html=True,
    )


def status_badge(label, status):
    if status not in {"healthy", "warning", "danger"}:
        raise ValueError(f"Unknown status: {status}")
    st.markdown(
        f'<span class="sw-status {status}">{escape(label)}</span>',
        unsafe_allow_html=True,
    )


def empty_state(message):
    st.markdown(
        f'<div class="sw-empty-state">{escape(message)}</div>',
        unsafe_allow_html=True,
    )


def transaction_row(expense):
    category = str(expense["category"])
    icon = CATEGORY_ICONS.get(category, "category")
    title = escape(str(expense["title"]))
    payment_method = escape(str(expense["payment_method"]))
    expense_date = date.fromisoformat(str(expense["date"])).strftime("%d %b %Y")

    with st.container(border=True):
        title_column, payment_column, amount_column = st.columns(
            [2.4, 1.15, 1], vertical_alignment="center"
        )
        with title_column:
            st.markdown(f"**{title}**")
            st.caption(
                f":material/{icon}: {escape(category)}  ·  {expense_date}"
            )
        with payment_column:
            st.caption("PAID WITH")
            st.markdown(f"**{payment_method}**")
        with amount_column:
            st.markdown(f"**−{inr(expense['amount'])}**", text_alignment="right")


def month_year_picker(key_prefix, default=None):
    default = default or date.today()
    years = list(range(date.today().year - 8, date.today().year + 6))
    month_names = list(calendar.month_name)[1:]
    first, second = st.columns([1, 1])
    with first:
        month_name = st.selectbox(
            "Month",
            month_names,
            index=default.month - 1,
            key=f"{key_prefix}_month",
        )
    with second:
        year = st.selectbox(
            "Year",
            years,
            index=years.index(default.year),
            key=f"{key_prefix}_year",
        )
    return month_names.index(month_name) + 1, int(year)


def amount_input(label, value=0.0, key=None):
    return st.number_input(
        label,
        min_value=0.0,
        value=float(value),
        step=500.0,
        format="%.2f",
        key=key,
    )


def inr(amount):
    return f"₹{float(amount):,.2f}"

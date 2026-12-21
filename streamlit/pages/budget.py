import streamlit as st

from database import get_budget, get_expenses, set_budget
from pages.common import (
    amount_input,
    budget_progress,
    budget_status,
    inr,
    metric_card,
    month_year_picker,
    page_heading,
    status_badge,
)
from utils.calculations import monthly_total


def render_budget():
    page_heading(
        "Budgets",
        "Set a monthly plan, follow your progress, and make adjustments when you need to.",
        ":material/account_balance_wallet:",
    )
    month, year = month_year_picker("budget")
    budget = get_budget(month, year)
    expenses = get_expenses()
    spent = monthly_total(expenses, year, month)
    remaining = budget - spent
    utilization = (spent / budget * 100) if budget else 0.0
    status, label = budget_status(utilization)

    metrics = st.columns(3)
    metric_card(
        metrics[0],
        "Monthly budget",
        inr(budget) if budget else "Not set",
        "savings",
        context=f"{month:02d}/{year}",
    )
    metric_card(
        metrics[1],
        "Total spent",
        inr(spent),
        "payments",
        context="Recorded for this month",
    )
    metric_card(
        metrics[2],
        "Remaining",
        inr(remaining) if budget else "—",
        "account_balance_wallet",
        context="Available to spend" if budget else "Add a budget to see what remains",
    )

    with st.container(border=True):
        st.markdown("#### Budget utilization")
        if budget:
            budget_progress(utilization)
            info, status_column = st.columns([3, 1], vertical_alignment="center")
            info.markdown(
                f"**{utilization:.1f}% used** · {inr(spent)} of {inr(budget)}"
            )
            status_column.markdown(
                f'<span class="sw-status {status}">{label}</span>',
                unsafe_allow_html=True,
            )
            if utilization >= 100:
                st.error("You have exceeded this month's budget.")
            elif utilization >= 80:
                st.warning("You have used at least 80% of your monthly budget.")
        else:
            st.caption("Create a budget for this month to start tracking utilization.")

    st.subheader("Manage monthly budget")
    with st.form("budget_form"):
        amount = amount_input("Monthly budget (₹)", budget)
        saved = st.form_submit_button(
            "Save monthly budget",
            type="primary",
            icon=":material/check:",
        )
    if saved:
        if amount <= 0:
            st.error("Monthly budget must be greater than ₹0.")
        else:
            try:
                set_budget(month, year, amount)
                st.session_state["flash_message"] = "Monthly budget saved."
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save your budget: {exc}")

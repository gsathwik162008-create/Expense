from datetime import date, datetime

import pandas as pd
import streamlit as st

from database import add_expense, get_budget, get_expenses
from pages.common import (
    CATEGORIES,
    PAYMENT_METHODS,
    budget_progress,
    budget_status,
    empty_state,
    inr,
    metric_card,
    status_badge,
    transaction_row,
)
from utils.calculations import (
    average_daily_spending,
    highest_category,
    monthly_total,
    total_on_date,
)
from utils.charts import category_pie, monthly_bar


def _greeting():
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning!"
    if hour < 17:
        return "Good afternoon!"
    return "Good evening!"


def render_dashboard(transactions_page=None, budgets_page=None):
    expenses = get_expenses()
    today = date.today()
    month_spend = monthly_total(expenses, today.year, today.month)
    today_spend = total_on_date(expenses, today)
    budget = get_budget(today.month, today.year)
    remaining = budget - month_spend

    heading, quick_action = st.columns([3, 1], vertical_alignment="center")
    with heading:
        st.title(_greeting(), icon=":material/waving_hand:")
        st.markdown(
            '<p class="sw-page-subtitle">Here’s your financial overview.</p>',
            unsafe_allow_html=True,
        )
    with quick_action:
        st.caption(today.strftime("%A, %d %B %Y"))
        with st.popover(
            "Quick add expense",
            type="primary",
            icon=":material/add:",
            width="stretch",
        ):
            st.markdown("#### Add a transaction")
            with st.form("dashboard_quick_add"):
                title = st.text_input(
                    "Expense title",
                    max_chars=120,
                    placeholder="e.g. Coffee with a friend",
                )
                amount = st.number_input(
                    "Amount (₹)", min_value=0.0, step=50.0, format="%.2f"
                )
                category = st.selectbox("Category", CATEGORIES)
                payment_method = st.selectbox("Payment method", PAYMENT_METHODS)
                expense_date = st.date_input("Date", value=today)
                submitted = st.form_submit_button(
                    "Save expense", type="primary", width="stretch"
                )
            if submitted:
                if not title.strip():
                    st.error("Enter an expense title.")
                elif amount <= 0:
                    st.error("Amount must be greater than ₹0.")
                else:
                    try:
                        add_expense(
                            title,
                            amount,
                            category,
                            expense_date,
                            payment_method,
                        )
                        st.session_state["flash_message"] = (
                            "Expense added from the overview."
                        )
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not add this expense: {exc}")

    previous_month = today.month - 1 or 12
    previous_year = today.year if today.month > 1 else today.year - 1
    previous_total = monthly_total(expenses, previous_year, previous_month)
    if previous_total:
        monthly_delta = f"{(month_spend - previous_total) / previous_total:+.1%}"
        monthly_delta_description = "vs. last month"
    elif month_spend:
        monthly_delta = "New"
        monthly_delta_description = "spending vs. no spending last month"
    else:
        monthly_delta = 0
        monthly_delta_description = "vs. last month"

    metrics = st.columns(4)
    metric_card(
        metrics[0],
        "Total expenses",
        inr(expenses["amount"].sum()),
        "payments",
        context="All recorded transactions",
    )
    metric_card(
        metrics[1],
        "Monthly spending",
        inr(month_spend),
        "calendar_month",
        delta=monthly_delta,
        delta_color="inverse",
        delta_description=monthly_delta_description,
        context="Compared with the previous month",
    )
    metric_card(
        metrics[2],
        "Remaining budget",
        inr(remaining) if budget else "Not set",
        "account_balance_wallet",
        context="For this month" if budget else "Set a monthly budget to track progress",
    )
    metric_card(
        metrics[3],
        "Transactions",
        f"{len(expenses):,}",
        "receipt_long",
        context="Across all time",
    )

    monthly_data = expenses.copy()
    if not monthly_data.empty:
        monthly_data["date"] = pd.to_datetime(monthly_data["date"])
        cutoff = pd.Timestamp(today.year, today.month, 1) - pd.DateOffset(months=11)
        monthly_data = monthly_data[monthly_data["date"] >= cutoff]

    this_month = expenses[
        (pd.to_datetime(expenses["date"]).dt.year == today.year)
        & (pd.to_datetime(expenses["date"]).dt.month == today.month)
    ] if not expenses.empty else expenses
    top_category, top_amount = highest_category(this_month)

    trend_column, category_column = st.columns([1.45, 1])
    with trend_column.container(border=True, height="stretch"):
        st.subheader("Monthly spending trend")
        st.caption("A rolling view of your actual recorded spending.")
        if monthly_data.empty:
            empty_state("Your spending trend will appear when you add a transaction.")
        else:
            st.plotly_chart(
                monthly_bar(monthly_data),
                width="stretch",
                alt="Monthly spending trend over the last 12 months",
                config={"displayModeBar": False},
            )
        st.caption(f"Today · {inr(today_spend)}")

    with category_column.container(border=True, height="stretch"):
        st.subheader("Spending by category")
        st.caption(today.strftime("%B %Y"))
        if this_month.empty:
            empty_state("No category spending recorded this month yet.")
        else:
            st.plotly_chart(
                category_pie(this_month),
                width="stretch",
                alt="Monthly spending share by category",
                config={"displayModeBar": False},
            )
            st.caption(f"Top category · {top_category} · {inr(top_amount)}")

    recent_column, budget_column = st.columns([1.4, 1])
    with recent_column:
        title_column, link_column = st.columns([2, 1], vertical_alignment="center")
        title_column.subheader("Recent transactions")
        if transactions_page is not None:
            link_column.page_link(
                transactions_page,
                label="View all",
                icon=":material/arrow_forward:",
                width="stretch",
            )
        st.caption(
            f"Average daily spend this month · "
            f"{inr(average_daily_spending(expenses, today.year, today.month, today))}"
        )
        if expenses.empty:
            empty_state("No transactions yet. Use Quick add expense to get started.")
        else:
            for _, expense in expenses.head(5).iterrows():
                transaction_row(expense)

    with budget_column.container(border=True, height="stretch"):
        st.subheader("Budget overview")
        if budget <= 0:
            st.markdown("Set a monthly limit to keep spending on track.")
            if budgets_page is not None:
                st.page_link(
                    budgets_page,
                    label="Set a monthly budget",
                    icon=":material/arrow_forward:",
                )
        else:
            utilization = month_spend / budget * 100
            status, status_label = budget_status(utilization)
            st.markdown(
                f'<div class="sw-budget-row"><span class="sw-section-heading">'
                f'{inr(remaining)} left</span></div>',
                unsafe_allow_html=True,
            )
            budget_progress(utilization)
            st.markdown(
                f'<div class="sw-budget-meta"><span>{utilization:.1f}% used</span>'
                f'<span>{inr(month_spend)} of {inr(budget)}</span></div>',
                unsafe_allow_html=True,
            )
            status_badge(status_label, status)
            if utilization >= 100:
                st.error("This month's budget has been exceeded.")
            elif utilization >= 80:
                st.warning("You have used at least 80% of your monthly budget.")

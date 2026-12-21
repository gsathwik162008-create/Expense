from datetime import date

import streamlit as st

from database import add_expense, create_recurring_expenses_for_month
from pages.common import (
    CATEGORIES,
    PAYMENT_METHODS,
    empty_state,
    month_year_picker,
    page_heading,
)


def render_add_expense():
    page_heading(
        "Add expense",
        "Capture a purchase now and keep your monthly picture up to date.",
        ":material/add_circle:",
    )
    left, form_column, right = st.columns([1, 1.8, 1])
    with form_column:
        st.markdown("#### Transaction details")
        with st.form("add_expense_form", clear_on_submit=True):
            title = st.text_input(
                "Expense title",
                max_chars=120,
                placeholder="e.g. Weekly groceries",
            )
            amount = st.number_input(
                "Amount (₹)",
                min_value=0.0,
                step=50.0,
                format="%.2f",
                help="Enter an amount greater than ₹0.",
            )
            category = st.selectbox("Category", CATEGORIES)
            expense_date = st.date_input("Date", value=date.today())
            payment_method = st.selectbox("Payment method", PAYMENT_METHODS)
            description = st.text_area(
                "Description (optional)",
                max_chars=500,
                placeholder="Add a note to help you remember this expense",
            )
            recurring = st.checkbox("Repeat monthly")
            save_column, cancel_column = st.columns(2)
            submitted = save_column.form_submit_button(
                "Save expense",
                type="primary",
                icon=":material/check:",
                width="stretch",
            )
            cancelled = cancel_column.form_submit_button(
                "Cancel",
                type="secondary",
                width="stretch",
            )

    if submitted:
        if not title.strip():
            st.error("Enter an expense title.")
        elif amount <= 0:
            st.error("Amount must be greater than ₹0.")
        elif not isinstance(expense_date, date):
            st.error("Choose a valid expense date.")
        else:
            try:
                add_expense(
                    title,
                    amount,
                    category,
                    expense_date,
                    payment_method,
                    description,
                    recurring,
                )
                st.session_state["flash_message"] = "Expense saved successfully."
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save this expense: {exc}")
    elif cancelled:
        st.toast("Entry cleared.", icon=":material/close:")

    with st.expander("Manage recurring expenses", icon=":material/repeat:"):
        st.caption(
            "Copy recurring templates into a selected month. Each template is added "
            "once per month, with its original day retained where possible."
        )
        month, year = month_year_picker("recurring_target")
        if st.button(
            "Create recurring entries",
            type="secondary",
            icon=":material/event_repeat:",
        ):
            try:
                created = create_recurring_expenses_for_month(month, year)
                if created:
                    st.session_state["flash_message"] = (
                        f"Created {created} recurring expense"
                        f"{'s' if created != 1 else ''}."
                    )
                    st.rerun()
                empty_state("No recurring entries needed to be created for this month.")
            except Exception as exc:
                st.error(f"Could not create recurring entries: {exc}")

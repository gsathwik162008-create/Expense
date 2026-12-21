import pandas as pd
import streamlit as st

from database import delete_expense, get_expense, get_expenses, update_expense
from pages.common import (
    CATEGORIES,
    PAYMENT_METHODS,
    empty_state,
    inr,
    page_heading,
)
from utils.calculations import filter_expenses

PAGE_SIZE = 20
SORT_OPTIONS = [
    "Newest first",
    "Oldest first",
    "Highest amount",
    "Lowest amount",
]


def _rerun_with_message(message):
    st.session_state["flash_message"] = message
    st.rerun()


def _clear_filters(min_date, max_date):
    st.session_state["transaction_search"] = ""
    st.session_state["transaction_category_search"] = ""
    st.session_state["transaction_categories"] = []
    st.session_state["transaction_methods"] = []
    st.session_state["transaction_dates"] = (min_date, max_date)
    st.session_state["transaction_sort"] = SORT_OPTIONS[0]
    st.session_state["transaction_page"] = 1


def _edit_form(expense):
    expense_id = int(expense["id"])
    with st.form(f"edit_expense_{expense_id}"):
        title = st.text_input(
            "Expense title",
            value=expense["title"],
            max_chars=120,
            key=f"edit_title_{expense_id}",
        )
        amount = st.number_input(
            "Amount (₹)",
            min_value=0.01,
            value=float(expense["amount"]),
            step=50.0,
            format="%.2f",
            key=f"edit_amount_{expense_id}",
        )
        col1, col2 = st.columns(2)
        category_options = list(dict.fromkeys(CATEGORIES + [expense["category"]]))
        category = col1.selectbox(
            "Category",
            category_options,
            index=category_options.index(expense["category"]),
            key=f"edit_category_{expense_id}",
        )
        payment_options = list(dict.fromkeys(PAYMENT_METHODS + [expense["payment_method"]]))
        payment_method = col2.selectbox(
            "Payment method",
            payment_options,
            index=payment_options.index(expense["payment_method"]),
            key=f"edit_payment_{expense_id}",
        )
        expense_date = col1.date_input(
            "Date",
            value=pd.to_datetime(expense["date"]).date(),
            key=f"edit_date_{expense_id}",
        )
        recurring = col2.checkbox(
            "Repeat monthly",
            value=bool(expense["is_recurring"]),
            key=f"edit_recurring_{expense_id}",
        )
        description = st.text_area(
            "Additional notes",
            value=expense["description"],
            max_chars=500,
            key=f"edit_description_{expense_id}",
        )
        saved = st.form_submit_button(
            "Save changes",
            type="primary",
            icon=":material/check:",
        )

    if saved:
        if not title.strip():
            st.error("Expense title cannot be empty.")
        else:
            try:
                updated = update_expense(
                    expense_id,
                    title,
                    amount,
                    category,
                    expense_date,
                    payment_method,
                    description,
                    recurring,
                )
                if updated:
                    _rerun_with_message("Expense updated.")
                else:
                    st.error("This transaction was not found and could not be updated.")
            except Exception as exc:
                st.error(f"Could not update this expense: {exc}")


def render_expense_history():
    page_heading(
        "Transactions",
        "Track and manage all your spending in one place.",
        ":material/receipt_long:",
    )
    expenses = get_expenses()
    if expenses.empty:
        empty_state("No transactions yet. Add an expense to start your history.")
        return

    min_date = pd.to_datetime(expenses["date"]).dt.date.min()
    max_date = pd.to_datetime(expenses["date"]).dt.date.max()
    with st.container(border=True):
        search_column, category_search_column = st.columns(2)
        title_query = search_column.text_input(
            "Search transactions",
            placeholder="Search by expense title",
            key="transaction_search",
        )
        category_query = category_search_column.text_input(
            "Search categories",
            placeholder="e.g. Food",
            key="transaction_category_search",
        )
        filter_columns = st.columns(3)
        date_range = filter_columns[0].date_input(
            "Date range",
            value=(min_date, max_date),
            key="transaction_dates",
        )
        category_values = sorted(expenses["category"].dropna().unique().tolist())
        categories = filter_columns[1].multiselect(
            "Category",
            category_values,
            key="transaction_categories",
        )
        payment_values = sorted(
            expenses["payment_method"].dropna().unique().tolist()
        )
        payment_methods = filter_columns[2].multiselect(
            "Payment method",
            payment_values,
            key="transaction_methods",
        )
        bottom_row = st.columns([1, 1, 3], vertical_alignment="bottom")
        sort_order = bottom_row[0].selectbox(
            "Sort",
            SORT_OPTIONS,
            key="transaction_sort",
        )
        bottom_row[1].button(
            "Clear filters",
            icon=":material/filter_alt_off:",
            on_click=_clear_filters,
            args=(min_date, max_date),
            key="clear_transaction_filters",
        )
        bottom_row[2].caption(
            "Search, choose a date range, or narrow by category and payment method."
        )

    if not date_range:
        start_date, end_date = min_date, max_date
    elif len(date_range) == 1:
        start_date = end_date = date_range[0]
    else:
        start_date, end_date = date_range
    if start_date > end_date:
        st.error("The start date must be on or before the end date.")
        return

    filtered = filter_expenses(
        expenses,
        title_query=title_query,
        category_query=category_query,
        start_date=start_date,
        end_date=end_date,
        categories=categories,
        payment_methods=payment_methods,
    )
    if sort_order == "Oldest first":
        filtered = filtered.sort_values(["date", "id"], ascending=[True, True])
    elif sort_order == "Highest amount":
        filtered = filtered.sort_values(["amount", "date"], ascending=[False, False])
    elif sort_order == "Lowest amount":
        filtered = filtered.sort_values(["amount", "date"], ascending=[True, False])
    else:
        filtered = filtered.sort_values(["date", "id"], ascending=[False, False])

    summary, count = st.columns([1, 2], vertical_alignment="center")
    summary.metric(
        "Filtered spending",
        inr(filtered["amount"].sum()),
        border=True,
        icon=":material/payments:",
        height="stretch",
    )
    count.caption(f"{len(filtered):,} matching transactions")
    if filtered.empty:
        empty_state("No transactions match these filters.")
        return

    total_pages = max((len(filtered) + PAGE_SIZE - 1) // PAGE_SIZE, 1)
    page_key = "transaction_page"
    current_page = min(max(int(st.session_state.get(page_key, 1)), 1), total_pages)
    st.session_state[page_key] = current_page
    start_index = (current_page - 1) * PAGE_SIZE
    visible = filtered.iloc[start_index : start_index + PAGE_SIZE]

    table = visible[
        [
            "date",
            "title",
            "description",
            "category",
            "payment_method",
            "amount",
            "is_recurring",
        ]
    ].copy()
    table["date"] = pd.to_datetime(table["date"])
    table["description"] = table.apply(
        lambda row: (
            f"{row['title']} · {row['description']}"
            if row["description"]
            else row["title"]
        ),
        axis=1,
    )
    table["is_recurring"] = table["is_recurring"].map({1: "Monthly", 0: "—"})
    table = table.rename(
        columns={
            "date": "Date",
            "description": "Description",
            "category": "Category",
            "payment_method": "Payment method",
            "amount": "Amount",
            "is_recurring": "Recurring",
        }
    )
    st.dataframe(
        table,
        hide_index=True,
        height=min(540, max(180, 38 * (len(table) + 1))),
        column_config={
            "Date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
            "Description": st.column_config.TextColumn("Description", width="large"),
            "Category": st.column_config.TextColumn("Category", width="medium"),
            "Payment method": st.column_config.TextColumn(
                "Payment method", width="medium"
            ),
            "Amount": st.column_config.NumberColumn(
                "Amount", format="₹%.2f", width="small"
            ),
            "Recurring": st.column_config.TextColumn("Recurring", width="small"),
        },
        alt="Transactions with dates, categories, payment methods, and amounts",
    )

    if total_pages > 1:
        previous, page_label, next_column = st.columns([1, 2, 1])
        if previous.button(
            "Previous",
            icon=":material/arrow_back:",
            disabled=current_page == 1,
            width="stretch",
        ):
            st.session_state[page_key] = current_page - 1
            st.rerun()
        page_label.markdown(
            f"<div class='sw-page-number'>Page {current_page} of {total_pages}</div>",
            unsafe_allow_html=True,
        )
        if next_column.button(
            "Next",
            icon=":material/arrow_forward:",
            disabled=current_page == total_pages,
            width="stretch",
        ):
            st.session_state[page_key] = current_page + 1
            st.rerun()

    with st.expander("Edit or delete a transaction", icon=":material/edit:"):
        visible_ids = visible["id"].astype(int).tolist()
        labels = {
            int(row.id): f"{row.title} · {inr(row.amount)} · {row.date}"
            for row in visible.itertuples()
        }
        selected_id = st.selectbox(
            "Select a transaction",
            visible_ids,
            format_func=labels.__getitem__,
        )
        expense = get_expense(selected_id)
        if expense is None:
            st.warning("That transaction no longer exists. Refresh and try again.")
            return

        _edit_form(expense)
        st.warning("Deleting an expense is permanent.")
        confirmed = st.checkbox(
            "I confirm deleting this transaction",
            key=f"confirm_delete_{selected_id}",
        )
        if st.button(
            "Delete transaction",
            type="secondary",
            icon=":material/delete:",
            disabled=not confirmed,
            key=f"delete_expense_{selected_id}",
        ):
            try:
                if delete_expense(selected_id):
                    _rerun_with_message("Expense deleted.")
                else:
                    st.error("This transaction was not found and could not be deleted.")
            except Exception as exc:
                st.error(f"Could not delete this expense: {exc}")

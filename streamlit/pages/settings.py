from datetime import datetime

import streamlit as st

from database import DB_PATH, backup_database, get_expenses
from pages.common import page_heading


def render_settings():
    page_heading(
        "Settings",
        "A few preferences for your local SpendWise workspace.",
        ":material/settings:",
    )
    with st.container(border=True):
        st.subheader("Appearance")
        st.selectbox(
            "Display density",
            ["Comfortable", "Compact"],
            help="Compact mode reduces page spacing and card padding.",
            key="display_density",
        )
        st.caption("A light theme is used to keep financial information easy to read.")

    with st.container(border=True):
        st.subheader("Currency")
        st.selectbox(
            "Display currency",
            ["Indian Rupee · ₹ (INR)"],
            disabled=True,
            help="This workspace records and reports expenses in Indian Rupees.",
        )

    expenses = get_expenses()
    with st.container(border=True):
        st.subheader("Application information")
        left, right = st.columns(2)
        left.metric("SpendWise version", "1.0")
        right.metric("Stored transactions", f"{len(expenses):,}")
        st.caption("Personal finance tracking · Local SQLite storage")
        st.caption(f"Database location · `{DB_PATH}`")
        size = DB_PATH.stat().st_size / 1024 if DB_PATH.exists() else 0
        st.caption(f"Database size · {size:,.1f} KB")

    with st.container(border=True):
        st.subheader("Database backup")
        st.caption(
            "Download a portable snapshot of expenses, budgets, and savings goals."
        )
        try:
            backup = backup_database()
            st.download_button(
                "Download database backup",
                data=backup,
                file_name=f"spendwise_backup_{datetime.now():%Y%m%d_%H%M%S}.db",
                mime="application/x-sqlite3",
                type="primary",
                icon=":material/download:",
            )
        except Exception as exc:
            st.error(f"Could not create a database backup: {exc}")

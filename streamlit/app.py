from pathlib import Path

import streamlit as st

from database import initialize_db
from pages.add_expense import render_add_expense
from pages.analytics import render_analytics
from pages.budget import render_budget
from pages.dashboard import render_dashboard
from pages.expense_history import render_expense_history
from pages.reports import render_reports
from pages.savings import render_savings
from pages.settings import render_settings

st.set_page_config(
    page_title="SpendWise | Personal Finance",
    page_icon=":material/account_balance_wallet:",
    layout="wide",
    initial_sidebar_state="auto",
)

stylesheet = Path(__file__).parent / "assets" / "spendwise.css"
custom_css = stylesheet.read_text(encoding="utf-8")
if st.session_state.get("display_density") == "Compact":
    custom_css += """
    .block-container { padding-top: 1.35rem; padding-bottom: 1.6rem; }
    div[data-testid="stMetric"] { padding: .8rem .95rem; }
    """
st.markdown(f"<style>{custom_css}</style>", unsafe_allow_html=True)

try:
    initialize_db()
except Exception as exc:
    st.error(f"Could not initialize the SpendWise database: {exc}")
    st.stop()

notice = st.session_state.pop("flash_message", None)
if notice:
    st.toast(notice, icon=":material/check_circle:")

st.logo(
    str(Path(__file__).parent / "assets" / "spendwise-logo.svg"),
    size="large",
    icon_image=str(Path(__file__).parent / "assets" / "spendwise-mark.svg"),
)

transactions_page = st.Page(
    render_expense_history,
    title="Transactions",
    icon=":material/receipt_long:",
    url_path="transactions",
)
budgets_page = st.Page(
    render_budget,
    title="Budgets",
    icon=":material/account_balance_wallet:",
    url_path="budgets",
)
add_expense_page = st.Page(
    render_add_expense,
    title="Add Expense",
    icon=":material/add_circle:",
    url_path="add-expense",
)


def overview():
    render_dashboard(
        transactions_page=transactions_page,
        budgets_page=budgets_page,
    )


overview_page = st.Page(
    overview,
    title="Overview",
    icon=":material/dashboard:",
    url_path="overview",
    default=True,
)

page = st.navigation(
    [
        overview_page,
        transactions_page,
        add_expense_page,
        st.Page(
            render_analytics,
            title="Analytics",
            icon=":material/monitoring:",
            url_path="analytics",
        ),
        budgets_page,
        st.Page(
            render_savings,
            title="Savings Goals",
            icon=":material/savings:",
            url_path="savings-goals",
        ),
        st.Page(
            render_reports,
            title="Reports",
            icon=":material/download:",
            url_path="reports",
        ),
        st.Page(
            render_settings,
            title="Settings",
            icon=":material/settings:",
            url_path="settings",
        ),
    ]
)

with st.sidebar:
    st.markdown(
        """
        <div class="sw-profile">
          <div class="sw-profile-avatar">SW</div>
          <div>
            <div class="sw-profile-name">Personal account</div>
            <div class="sw-profile-caption">Local workspace</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

page.run()

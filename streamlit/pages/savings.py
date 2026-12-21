import streamlit as st

from database import get_savings_goal, set_savings_goal
from pages.common import amount_input, inr, metric_card, month_year_picker, page_heading


def render_savings():
    page_heading(
        "Savings goals",
        "Give the things you are saving for a clear, achievable monthly target.",
        ":material/savings:",
    )
    month, year = month_year_picker("savings")
    goal = get_savings_goal(month, year) or {
        "target_amount": 0.0,
        "saved_amount": 0.0,
    }
    target = float(goal["target_amount"])
    saved_amount = float(goal["saved_amount"])
    remaining = max(target - saved_amount, 0.0)
    completion = min(saved_amount / target, 1.0) if target else 0.0
    percent = min(completion * 100, 100.0)

    metrics = st.columns(3)
    metric_card(
        metrics[0],
        "Savings goal",
        inr(target) if target else "Not set",
        "flag",
        context=f"{month:02d}/{year}",
    )
    metric_card(
        metrics[1],
        "Saved so far",
        inr(saved_amount),
        "savings",
        context="Updated by you",
    )
    metric_card(
        metrics[2],
        "Left to save",
        inr(remaining) if target else "—",
        "trending_up",
        context="To reach this month's goal",
    )

    with st.container(border=True):
        st.markdown("#### Your progress")
        if target:
            st.progress(completion, text=f"{percent:.1f}% complete")
            if saved_amount >= target:
                st.success("Goal reached. Great work!")
        else:
            st.caption("Set a monthly goal below to start tracking your progress.")

    st.subheader("Manage savings goal")
    with st.form("savings_goal_form"):
        goal_target = amount_input("Monthly savings goal (₹)", target)
        amount_saved = amount_input("Saved so far this month (₹)", saved_amount)
        submitted = st.form_submit_button(
            "Save savings goal",
            type="primary",
            icon=":material/check:",
        )
    if submitted:
        if goal_target <= 0:
            st.error("Savings goal must be greater than ₹0.")
        elif amount_saved < 0:
            st.error("Saved amount cannot be negative.")
        else:
            try:
                set_savings_goal(month, year, goal_target, amount_saved)
                st.session_state["flash_message"] = "Savings goal updated."
                st.rerun()
            except Exception as exc:
                st.error(f"Could not save your goal: {exc}")

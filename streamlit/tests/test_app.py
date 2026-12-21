import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import database
from pages.add_expense import render_add_expense
from pages.analytics import render_analytics
from pages.budget import render_budget
from pages.dashboard import render_dashboard
from pages.expense_history import render_expense_history
from pages.reports import render_reports
from pages.savings import render_savings
from pages.settings import render_settings


APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


class SpendWiseAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path_patch = patch.object(
            database, "DB_PATH", Path(self.temp_dir.name) / "app.db"
        )
        self.path_patch.start()
        database.initialize_db()

    @staticmethod
    def _render_page(renderer):
        source = (
            f"from {renderer.__module__} import {renderer.__name__}\n"
            f"{renderer.__name__}()"
        )
        return AppTest.from_string(source).run()

    def tearDown(self):
        self.path_patch.stop()
        self.temp_dir.cleanup()

    def test_all_navigation_pages_render(self):
        app = AppTest.from_file(str(APP_PATH)).run()
        self.assertFalse(app.exception)
        self.assertIn(
            app.title[0].value,
            {"Good morning!", "Good afternoon!", "Good evening!"},
        )

        renderers_titles = [
            (render_dashboard, "Good afternoon!"),
            (render_add_expense, "Add expense"),
            (render_expense_history, "Transactions"),
            (render_analytics, "Spending analytics"),
            (render_budget, "Budgets"),
            (render_savings, "Savings goals"),
            (render_reports, "Reports"),
            (render_settings, "Settings"),
        ]
        for renderer, title in renderers_titles:
            app = self._render_page(renderer)
            self.assertFalse(app.exception, f"{renderer.__name__} raised {app.exception}")
            if renderer is render_dashboard:
                self.assertIn(
                    app.title[0].value,
                    {"Good morning!", "Good afternoon!", "Good evening!"},
                )
            else:
                self.assertEqual(app.title[0].value, title)

    def test_add_expense_form_persists_transaction(self):
        app = self._render_page(render_add_expense)
        app.text_input[0].set_value("App test lunch")
        app.number_input[0].set_value(125.5)
        app.form_submit_button[0].click().run()

        self.assertFalse(app.exception)
        expenses = database.get_expenses()
        self.assertEqual(len(expenses), 1)
        self.assertEqual(expenses.iloc[0]["title"], "App test lunch")
        self.assertEqual(float(expenses.iloc[0]["amount"]), 125.5)
        self.assertEqual(
            app.session_state["flash_message"],
            "Expense saved successfully.",
        )

    def test_dashboard_quick_add_persists_transaction(self):
        app = self._render_page(render_dashboard)
        app.text_input[0].set_value("Quick coffee")
        app.number_input[0].set_value(75)
        app.form_submit_button[0].click().run()

        self.assertFalse(app.exception)
        expenses = database.get_expenses()
        self.assertEqual(len(expenses), 1)
        self.assertEqual(expenses.iloc[0]["title"], "Quick coffee")

    def test_data_driven_pages_render_with_real_transactions(self):
        today = date.today()
        database.add_expense(
            "Groceries", 640, "Food", today, "UPI", "Weekly shop"
        )
        database.add_expense(
            "Bus pass", 120, "Transportation", today, "Cash"
        )
        database.set_budget(today.month, today.year, 5000)
        database.set_savings_goal(today.month, today.year, 1500, 400)

        for renderer in (
            render_dashboard,
            render_expense_history,
            render_analytics,
            render_budget,
            render_savings,
            render_reports,
            render_settings,
        ):
            app = self._render_page(renderer)
            self.assertFalse(app.exception, f"{renderer.__name__} raised {app.exception}")

    def test_transaction_edit_and_confirmed_delete_work_in_ui(self):
        expense_id = database.add_expense(
            "Lunch", 200, "Food", date.today(), "UPI"
        )
        app = self._render_page(render_expense_history)
        app.text_input[2].set_value("Client lunch")
        app.number_input[0].set_value(350)
        app.form_submit_button[0].click().run()

        updated = database.get_expense(expense_id)
        self.assertEqual(updated["title"], "Client lunch")
        self.assertEqual(float(updated["amount"]), 350)

        app = self._render_page(render_expense_history)
        app.checkbox(key=f"confirm_delete_{expense_id}").check().run()
        app.button(key=f"delete_expense_{expense_id}").click().run()
        self.assertIsNone(database.get_expense(expense_id))


if __name__ == "__main__":
    unittest.main()

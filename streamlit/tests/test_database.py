import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

import database
from utils.calculations import filter_expenses, monthly_total
from utils.export import to_csv_bytes, to_excel_bytes


class SpendWiseDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.path_patch = patch.object(database, "DB_PATH", self.db_path)
        self.path_patch.start()
        database.initialize_db()

    def tearDown(self):
        self.path_patch.stop()
        self.temp_dir.cleanup()

    def test_expense_crud_keeps_parameterized_text_and_validates_persistence(self):
        expense_id = database.add_expense(
            "Sam's lunch",
            245.5,
            "Food",
            date(2026, 12, 21),
            "UPI",
            "Cafe bill",
            True,
        )
        self.assertEqual(database.get_expense(expense_id)["title"], "Sam's lunch")
        self.assertTrue(
            database.update_expense(
                expense_id,
                "Updated lunch",
                300,
                "Food",
                date(2026, 12, 22),
                "Cash",
            )
        )
        self.assertEqual(database.get_expenses().iloc[0]["amount"], 300)
        self.assertTrue(database.delete_expense(expense_id))
        self.assertTrue(database.get_expenses().empty)

    def test_budget_and_savings_upsert_by_month(self):
        database.set_budget(12, 2026, 20000)
        database.set_budget(12, 2026, 25000)
        database.set_savings_goal(12, 2026, 5000, 1200)
        database.set_savings_goal(12, 2026, 6000, 1800)
        self.assertEqual(database.get_budget(12, 2026), 25000)
        self.assertEqual(
            database.get_savings_goal(12, 2026),
            {"target_amount": 6000.0, "saved_amount": 1800.0},
        )

    def test_recurring_expenses_are_idempotent_and_clamp_month_end(self):
        database.add_expense(
            "Monthly rent", 18000, "Rent", date(2025, 1, 31), "UPI", is_recurring=True
        )
        self.assertEqual(database.create_recurring_expenses_for_month(2, 2025), 1)
        self.assertEqual(database.create_recurring_expenses_for_month(2, 2025), 0)
        expenses = database.get_expenses()
        generated = expenses[expenses["recurring_source_id"].notna()].iloc[0]
        self.assertEqual(generated["date"], "2025-02-28")
        self.assertEqual(float(generated["amount"]), 18000)

    def test_database_backup_is_a_valid_sqlite_file(self):
        database.add_expense("Coffee", 120, "Food", date(2026, 12, 1), "Cash")
        backup = database.backup_database()
        self.assertTrue(backup.startswith(b"SQLite format 3\x00"))
        backup_path = Path(self.temp_dir.name) / "backup.db"
        backup_path.write_bytes(backup)
        connection = database.sqlite3.connect(backup_path)
        try:
            count = connection.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
        finally:
            connection.close()
        self.assertEqual(count, 1)

    def test_month_filter_and_exports_include_only_requested_transactions(self):
        database.add_expense("Coffee", 120.5, "Food", date(2026, 12, 1), "Cash")
        database.add_expense("Train", 80, "Transportation", date(2026, 11, 1), "UPI")
        expenses = database.get_expenses()
        self.assertEqual(monthly_total(expenses, 2026, 12), 120.5)
        filtered = filter_expenses(
            expenses,
            title_query="coFf",
            start_date=date(2026, 12, 1),
            end_date=date(2026, 12, 31),
            categories=["Food"],
        )
        csv_report = to_csv_bytes(filtered).decode("utf-8-sig")
        self.assertIn("Amount (₹)", csv_report)
        self.assertIn("Coffee", csv_report)
        self.assertNotIn("Train", csv_report)
        excel_report = to_excel_bytes(filtered)
        self.assertTrue(excel_report.startswith(b"PK"))


if __name__ == "__main__":
    unittest.main()

"""SQLite persistence for SpendWise."""

import calendar
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parent / "data" / "expenses.db"
EXPENSE_COLUMNS = [
    "id",
    "title",
    "amount",
    "category",
    "date",
    "payment_method",
    "description",
    "is_recurring",
    "created_at",
    "recurring_source_id",
]


@contextmanager
def _connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_db():
    """Create the app tables and add the recurring-source column if needed."""
    with _connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                amount REAL NOT NULL CHECK (amount > 0),
                category TEXT NOT NULL,
                date TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                is_recurring INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
                year INTEGER NOT NULL,
                budget_amount REAL NOT NULL CHECK (budget_amount > 0),
                UNIQUE (month, year)
            );
            CREATE TABLE IF NOT EXISTS savings_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
                year INTEGER NOT NULL,
                target_amount REAL NOT NULL CHECK (target_amount > 0),
                saved_amount REAL NOT NULL DEFAULT 0 CHECK (saved_amount >= 0),
                UNIQUE (month, year)
            );
            """
        )
        savings_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(savings_goals)")
        }
        if "saved_amount" not in savings_columns:
            connection.execute(
                "ALTER TABLE savings_goals ADD COLUMN saved_amount "
                "REAL NOT NULL DEFAULT 0 CHECK (saved_amount >= 0)"
            )
        columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(expenses)")
        }
        if "recurring_source_id" not in columns:
            connection.execute(
                "ALTER TABLE expenses ADD COLUMN recurring_source_id "
                "INTEGER REFERENCES expenses(id) ON DELETE SET NULL"
            )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS recurring_occurrences (
                source_expense_id INTEGER NOT NULL REFERENCES expenses(id) ON DELETE CASCADE,
                month INTEGER NOT NULL,
                year INTEGER NOT NULL,
                expense_id INTEGER NOT NULL UNIQUE REFERENCES expenses(id) ON DELETE CASCADE,
                PRIMARY KEY (source_expense_id, month, year)
            )
            """
        )


def get_expenses():
    with _connection() as connection:
        rows = connection.execute(
            f"SELECT {', '.join(EXPENSE_COLUMNS)} FROM expenses ORDER BY date DESC, id DESC"
        ).fetchall()
    return pd.DataFrame([dict(row) for row in rows], columns=EXPENSE_COLUMNS)


def get_expense(expense_id):
    with _connection() as connection:
        row = connection.execute(
            f"SELECT {', '.join(EXPENSE_COLUMNS)} FROM expenses WHERE id = ?",
            (int(expense_id),),
        ).fetchone()
    return dict(row) if row else None


def add_expense(
    title,
    amount,
    category,
    expense_date,
    payment_method,
    description="",
    is_recurring=False,
):
    with _connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO expenses
                (title, amount, category, date, payment_method, description, is_recurring)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title.strip(),
                float(amount),
                category,
                expense_date.isoformat(),
                payment_method,
                description.strip(),
                int(is_recurring),
            ),
        )
        return cursor.lastrowid


def update_expense(
    expense_id,
    title,
    amount,
    category,
    expense_date,
    payment_method,
    description="",
    is_recurring=False,
):
    with _connection() as connection:
        cursor = connection.execute(
            """
            UPDATE expenses
            SET title = ?, amount = ?, category = ?, date = ?, payment_method = ?,
                description = ?, is_recurring = ?
            WHERE id = ?
            """,
            (
                title.strip(),
                float(amount),
                category,
                expense_date.isoformat(),
                payment_method,
                description.strip(),
                int(is_recurring),
                int(expense_id),
            ),
        )
        return cursor.rowcount == 1


def delete_expense(expense_id):
    with _connection() as connection:
        cursor = connection.execute(
            "DELETE FROM expenses WHERE id = ?", (int(expense_id),)
        )
        return cursor.rowcount == 1


def get_budget(month, year):
    with _connection() as connection:
        row = connection.execute(
            "SELECT budget_amount FROM budgets WHERE month = ? AND year = ?",
            (int(month), int(year)),
        ).fetchone()
    return float(row["budget_amount"]) if row else 0.0


def set_budget(month, year, amount):
    with _connection() as connection:
        connection.execute(
            """
            INSERT INTO budgets (month, year, budget_amount) VALUES (?, ?, ?)
            ON CONFLICT(month, year) DO UPDATE SET budget_amount = excluded.budget_amount
            """,
            (int(month), int(year), float(amount)),
        )


def get_savings_goal(month, year):
    with _connection() as connection:
        row = connection.execute(
            "SELECT target_amount, saved_amount FROM savings_goals "
            "WHERE month = ? AND year = ?",
            (int(month), int(year)),
        ).fetchone()
    return dict(row) if row else None


def set_savings_goal(month, year, target_amount, saved_amount):
    with _connection() as connection:
        connection.execute(
            """
            INSERT INTO savings_goals (month, year, target_amount, saved_amount)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(month, year) DO UPDATE SET
                target_amount = excluded.target_amount,
                saved_amount = excluded.saved_amount
            """,
            (int(month), int(year), float(target_amount), float(saved_amount)),
        )


def create_recurring_expenses_for_month(month, year):
    """Copy recurring templates once per month; safe to run again after a rerun."""
    month, year = int(month), int(year)
    with _connection() as connection:
        templates = connection.execute(
            """
            SELECT id, title, amount, category, date, payment_method, description
            FROM expenses
            WHERE is_recurring = 1 AND recurring_source_id IS NULL
            """
        ).fetchall()
        created = 0
        for item in templates:
            source_date = date.fromisoformat(item["date"])
            if (source_date.month, source_date.year) == (month, year):
                continue
            already_created = connection.execute(
                """
                SELECT 1 FROM recurring_occurrences
                WHERE source_expense_id = ? AND month = ? AND year = ?
                """,
                (item["id"], month, year),
            ).fetchone()
            if already_created:
                continue

            day = min(source_date.day, calendar.monthrange(year, month)[1])
            occurrence_date = date(year, month, day).isoformat()
            cursor = connection.execute(
                """
                INSERT INTO expenses
                    (title, amount, category, date, payment_method, description,
                     is_recurring, recurring_source_id)
                VALUES (?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    item["title"],
                    item["amount"],
                    item["category"],
                    occurrence_date,
                    item["payment_method"],
                    item["description"],
                    item["id"],
                ),
            )
            connection.execute(
                """
                INSERT INTO recurring_occurrences
                    (source_expense_id, month, year, expense_id)
                VALUES (?, ?, ?, ?)
                """,
                (item["id"], month, year, cursor.lastrowid),
            )
            created += 1
        return created


def backup_database():
    """Return a consistent SQLite backup as downloadable bytes."""
    source = sqlite3.connect(DB_PATH, timeout=10)
    destination = sqlite3.connect(":memory:")
    try:
        source.backup(destination)
        return destination.serialize()
    finally:
        destination.close()
        source.close()

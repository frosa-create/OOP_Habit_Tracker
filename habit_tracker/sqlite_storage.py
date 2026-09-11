"""
sqlite_storage.py

Implementation of HabitStorage backed by SQLite.

This is the only file in the project that should have SQL.
HabitTracker and the CLI never touch SQLite directly, as they only know about the
HabitStorage interface. This means the persistance technology (SQLite) is fully swappable without touching 
other layers. It is the proof of the Dependency Inversion Principle that was 
described in the conception doc.

"""

import sqlite3
from datetime import datetime

from habit_tracker.storage import HabitStorage
from habit_tracker.habit import Habit, Periodicity


class SQLiteHabitStorage (HabitStorage):
    """
    Persists Habit and completion-entry data in a SQLite database

    Schema:
        habits(name TEXT PRIMARY KEY, periodicity TEXT, creation_date TEXT)
        entries(id INTEGER PRIMARY KEY AUTOINCREMENT,
        habit_name TEXT, completed_at TEXT,
        FOREIGN KEY(habit_name) REFERENCES habits(name)
        ON DELETE CASCADE)

    Design Note:
    - "name" is the Primary Key on "habits" rather a seperate 
    auto increment id. This matches Habit's own __eq__/__hash__,
    which treats name and periodicity as identity, keeping the database
    schema consistent with the domain model's notion of identity.
    - ON DELETE CASCADE means deleting a habit automatically deletes it's entries at the 
    database level. This matches the behavior already shown by InMemoryHabitStorage's tests,
    so both backends behave the same from HabitTracker's view.
    - Dates are stored as ISO 8601 strings (via datetime.isoformat()) instead of 
    SQLite's native type because SQLite has no real datetime type.
    """

    def __init__(self, db_path: str = "habit_tracker.db"):
        self._db_path = db_path
        self._connection = sqlite3.connect(self._db_path)
        # Foreign keys are off by default in SQLite.
        # They must be explicity enabled per connection,
        # or ON DELETE CASCADE does nothing
        self._connection.execute("Pragma foreign_keys = ON")
        self._create_tables()

    def _create_tables(self) -> None:
        """
        Creates the habitd/entries tables if they dont exist.

        Called automatically on construction so a fresh database file
        is always ready to use immediately, callers never need a seperate "setup".
        """

        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS habits(
                name TEXT PRIMARY KEY,
                periodicity TEXT NOT NULL,
                creation_date TEXT NOT NULL
                )
        """)
        self._connection.execute("""
            CREATE TABLE IF NOT EXISTS entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_name TEXT NOT NULL,
                completed_at TEXT NOT NULL,
                FOREIGN KEY(habit_name) REFERENCES habits(name)
                ON DELETE CASCADE
                )
        """)
        self._connection.commit()

    ### HabitStorage interface implementation 
    
    def save_habit(self, habit: Habit) -> None:
        # Parameterized query, values are passed 
        # seperately from the SQL string, never interpolated
        # directly into it. This is the defense against SQL
        # injection.
        self._connection.execute(
            "INSERT OR REPLACE INTO habits (name, periodicity, creation_date)"
            "VALUES (?, ?, ?)",
            (habit.name, habit.periodicity.value, habit.creation_date.isoformat())
        )  
        self._connection.commit()

    def load_habits(self) -> list[Habit]:
        cursor = self._connection.execute(
            "SELECT name, periodicity, creation_date FROM habits"
        )
        habits = []
        for name, periodicity_value, creation_date_str in cursor.fetchall():
            habits.append(Habit(
                name = name,
                periodicity = Periodicity(periodicity_value),
                creation_date = datetime.fromisoformat(creation_date_str)
            ))
        return habits

    def delete_habit(self, habit_name: str) -> None:
        self._connection.execute(
            "DELETE FROM habits WHERE name = ?", (habit_name,)
        )
        self._connection.commit()

    def save_entry(self, habit_name: str, completed_at: datetime) -> None:
        self._connection.execute(
            "INSERT INTO entries (habit_name, completed_at) VALUES (?, ?)",
            (habit_name, completed_at.isoformat())
        )
        self._connection.commit()

    def load_entries(self, habit_name: str) -> list[datetime]:
        cursor = self._connection.execute(
            "SELECT completed_at FROM entries WHERE habit_name = ?"
            "ORDER BY completed_at",
            (habit_name,)
        )
        return [datetime.fromisoformat(row[0]) for row in cursor.fetchall()]

    def close(self) -> None:
        """Closes the underlying database connection."""
        self._connection.close()
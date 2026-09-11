"""
test_sqlite_storage.py

Unit tests for SQLiteHabitStorage,the SQLite-backed
implementation of HabitStorage.

Unlike test_storage.py (which used an in-memory fake), these tests
use a real SQLite database file, so they verify:
1. The schema actually gets created correctly.
2. SQL statements behave as intended (inserts, selects, deletes).
3. ON DELETE CASCADE genuinely removes entries when a habit is deleted.
4. Data survives a round trip (Habit -> SQL -> Habit) without corruption.

Run with:
    pytest tests/test_sqlite_storage.py -v
"""

import pytest
from datetime import datetime

from habit_tracker.sqlite_storage import SQLiteHabitStorage
from habit_tracker.habit import Habit, Periodicity


@pytest.fixture
def storage(tmp_path):
    """
    Provides a fresh SQLiteHabitStorage backed by a temporary file
    for each test.

    tmp_path is a built-in pytest fixture: it gives each test its own
    unique temp directory on disk, automatically cleaned up afterward.
    Using a real file (rather than ":memory:") also lets us catch any
    bugs specific to file-based SQLite connections, closer to how the
    real app will actually run.

    Because this fixture is a generator (it has a `yield`), pytest
    runs everything before yield as setup, hands the yielded object
    to the test, then runs everything after yield as teardown —
    guaranteeing the connection is closed even if the test fails.
    """
    db_file = tmp_path / "test_habits.db"
    store = SQLiteHabitStorage(db_path=str(db_file))
    yield store
    store.close()


class TestSaveAndLoadHabits:
    """Verifies habits survive a full trip through SQLite."""

    def test_save_and_load_single_habit(self, storage):
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        storage.save_habit(habit)

        loaded = storage.load_habits()

        assert len(loaded) == 1
        assert loaded[0] == habit

    def test_load_habits_returns_empty_list_when_none_saved(self, storage):
        assert storage.load_habits() == []

    def test_save_multiple_habits(self, storage):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Exercise", periodicity=Periodicity.WEEKLY)
        storage.save_habit(h1)
        storage.save_habit(h2)

        loaded_names = {h.name for h in storage.load_habits()}
        assert loaded_names == {"Read", "Exercise"}

    def test_creation_date_is_preserved_exactly(self, storage):
        fixed_date = datetime(2025, 3, 15, 14, 30, 0)
        habit = Habit(name="Read", periodicity=Periodicity.DAILY,
                       creation_date=fixed_date)
        storage.save_habit(habit)

        loaded = storage.load_habits()[0]
        assert loaded.creation_date == fixed_date

    def test_saving_same_name_twice_overwrites(self, storage):
        # save_habit uses INSERT OR REPLACE, so re-saving a habit
        # with the same name should update it, not create a duplicate.
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Read", periodicity=Periodicity.WEEKLY)
        storage.save_habit(h1)
        storage.save_habit(h2)

        loaded = storage.load_habits()
        assert len(loaded) == 1
        assert loaded[0].periodicity == Periodicity.WEEKLY


class TestDeleteHabit:
    """Verifies deletion, including the cascade to entries."""

    def test_delete_habit_removes_it(self, storage):
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        storage.save_habit(habit)

        storage.delete_habit("Read")

        assert storage.load_habits() == []

    def test_delete_nonexistent_habit_does_not_raise(self, storage):
        # Deleting something that was never saved should be a no-op,
        # not an error, callers shouldn't have to check existence first.
        storage.delete_habit("Ghost")  # should not raise

    def test_delete_habit_cascades_to_entries(self, storage):
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        storage.save_habit(habit)
        storage.save_entry("Read", datetime(2025, 6, 1))
        storage.save_entry("Read", datetime(2025, 6, 2))

        storage.delete_habit("Read")

        # This is the critical test: it proves PRAGMA foreign_keys = ON
        # and ON DELETE CASCADE are actually working together. If the
        # PRAGMA were missing, this assertion would fail because the
        # orphaned entries would still be in the database.
        assert storage.load_entries("Read") == []


class TestSaveAndLoadEntries:
    """Verifies completion entries round-trip correctly."""

    def test_save_and_load_single_entry(self, storage):
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        storage.save_habit(habit)
        completed_at = datetime(2025, 6, 1, 8, 0, 0)

        storage.save_entry("Read", completed_at)

        entries = storage.load_entries("Read")
        assert entries == [completed_at]

    def test_load_entries_for_unknown_habit_returns_empty_list(self, storage):
        assert storage.load_entries("Ghost") == []

    def test_entries_are_returned_in_chronological_order(self, storage):
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        storage.save_habit(habit)

        later = datetime(2025, 6, 5)
        earlier = datetime(2025, 6, 1)
        # Save out of order on purpose, to prove the ORDER BY in the
        # SQL query, not insertion order, is what determines the
        # returned order.
        storage.save_entry("Read", later)
        storage.save_entry("Read", earlier)

        entries = storage.load_entries("Read")
        assert entries == [earlier, later]

    def test_multiple_habits_entries_do_not_mix(self, storage):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Exercise", periodicity=Periodicity.DAILY)
        storage.save_habit(h1)
        storage.save_habit(h2)

        storage.save_entry("Read", datetime(2025, 6, 1))
        storage.save_entry("Exercise", datetime(2025, 6, 2))

        assert storage.load_entries("Read") == [datetime(2025, 6, 1)]
        assert storage.load_entries("Exercise") == [datetime(2025, 6, 2)]


class TestConformsToInterface:
    """Confirms SQLiteHabitStorage is a valid HabitStorage."""

    def test_is_instance_of_habit_storage(self, storage):
        from habit_tracker.storage import HabitStorage
        assert isinstance(storage, HabitStorage)
"""
test_tracker.py

Unit tests for HabitTracker.

These tests use InMemoryHabitStorage insetad of SQLiteHabitStorage.
This is the pro of building HabitTracker against the HabitStorage interface instead of a backend.
HabitTracker's logic can be fully tested in isolation with no real database and fast test runs.

Run with:
    pytest tests/test_tracker.py -v
"""


import pytest 
from datetime import datetime 

from habit_tracker.tracker import HabitTracker
from habit_tracker.habit import Periodicity
from tests.test_storage import InMemoryHabitStorage

@pytest.fixture
def tracker():
    """
    Provides a fresh HabitTracker, wired up with a fresh
    InMemoryHabitStorage, for each test.

    Because this is a plain fixture, pytest just
    calls it and hands back the returned value,no teardown needed
    here since InMemoryHabitStorage holds nothing that needs closing
    (unlike the SQLite fixture, which had to close a real connection).
    """
    storage = InMemoryHabitStorage()
    return HabitTracker(storage)


class TestAddHabit:
    """Verifies habit creation and duplicate-name rejection."""

    def test_add_habit_returns_habit_and_persists_it(self, tracker):
        habit = tracker.add_habit("Read", Periodicity.DAILY)

        assert habit.name == "Read"
        assert habit.periodicity == Periodicity.DAILY
        assert habit in tracker.list_habits()

    def test_add_habit_with_duplicate_name_raises_value_error(self, tracker):
        tracker.add_habit("Read", Periodicity.DAILY)

        with pytest.raises(ValueError):
            tracker.add_habit("Read", Periodicity.WEEKLY)

    def test_invalid_habit_data_still_raises_from_habit_class(self, tracker):
        # HabitTracker doesn't duplicate Habit's own validation, an
        # empty name should still fail, but the error originates
        # from Habit.__init__, not from HabitTracker itself.
        with pytest.raises(ValueError):
            tracker.add_habit("", Periodicity.DAILY)


class TestCompleteHabit:
    """Verifies completion recording and its guard rails."""

    def test_complete_habit_records_an_entry(self, tracker):
        tracker.add_habit("Read", Periodicity.DAILY)
        completed_at = datetime(2025, 6, 1, 8, 0, 0)

        tracker.complete_habit("Read", completed_at)

        assert tracker.get_entries("Read") == [completed_at]

    def test_complete_habit_defaults_to_now_when_no_timestamp_given(self, tracker):
        tracker.add_habit("Read", Periodicity.DAILY)
        before = datetime.now()

        tracker.complete_habit("Read")

        entries = tracker.get_entries("Read")
        assert len(entries) == 1
        assert entries[0] >= before

    def test_complete_nonexistent_habit_raises_value_error(self, tracker):
        with pytest.raises(ValueError):
            tracker.complete_habit("Ghost")

    def test_multiple_completions_are_all_recorded(self, tracker):
        tracker.add_habit("Read", Periodicity.DAILY)
        tracker.complete_habit("Read", datetime(2025, 6, 1))
        tracker.complete_habit("Read", datetime(2025, 6, 2))

        entries = tracker.get_entries("Read")
        assert len(entries) == 2


class TestListHabits:
    """Verifies habit listing behavior."""

    def test_list_habits_empty_when_none_added(self, tracker):
        assert tracker.list_habits() == []

    def test_list_habits_returns_all_added_habits(self, tracker):
        tracker.add_habit("Read", Periodicity.DAILY)
        tracker.add_habit("Exercise", Periodicity.WEEKLY)

        names = {h.name for h in tracker.list_habits()}
        assert names == {"Read", "Exercise"}


class TestGetEntries:
    """Verifies entry retrieval and its guard rail."""

    def test_get_entries_for_nonexistent_habit_raises_value_error(self, tracker):
        with pytest.raises(ValueError):
            tracker.get_entries("Ghost")

    def test_get_entries_empty_when_no_completions_yet(self, tracker):
        tracker.add_habit("Read", Periodicity.DAILY)
        assert tracker.get_entries("Read") == []


class TestDeleteHabit:
    """Verifies deletion removes the habit and its entries."""

    def test_delete_habit_removes_it_from_list(self, tracker):
        tracker.add_habit("Read", Periodicity.DAILY)

        tracker.delete_habit("Read")

        assert tracker.list_habits() == []

    def test_delete_nonexistent_habit_raises_value_error(self, tracker):
        with pytest.raises(ValueError):
            tracker.delete_habit("Ghost")

    def test_delete_habit_also_removes_its_entries(self, tracker):
        tracker.add_habit("Read", Periodicity.DAILY)
        tracker.complete_habit("Read", datetime(2025, 6, 1))

        tracker.delete_habit("Read")
        tracker.add_habit("Read", Periodicity.DAILY)  # re-add, same name

        # If old entries had leaked through, this fresh habit would
        # incorrectly show a completion history it never earned.
        assert tracker.get_entries("Read") == []
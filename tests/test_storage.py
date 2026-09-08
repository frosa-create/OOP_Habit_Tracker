"""
test_storage.py

Unit tests for the HabitStorage abstract interface.

Since HabitStorage is an ABC, we can;t instantiate it directly.
These tests verify two things:
1. The abstract contract is enforced.
2. A complete, minimal implementation behaves as expected. 
Also doubles as a template for an in-memory fake storage class 
we can reuse later when testing HabitTracker without a real database.

Run with: 
    pytest tests/test_storage.py -v
"""


import pytest
from datetime import datetime

from habit_tracker.storage import HabitStorage
from habit_tracker.habit import Habit, Periodicity


class TestHabitStorageIsAbstract:
    """Confirms HabitStorage enforces its contract at the interface level."""

    def test_cannot_instantiate_habit_storage_directly(self):
        #HabitStorage has @abstractmethods, so instantiating it
        # directly should fail.
        # This is python enforcing the interface, along with documenting it.
        with pytest.raises(TypeError):
            HabitStorage()

    
    def test_incomplete_subclass_cannot_be_instantiated(self):
        # A subclass that forgets to implement one abstract
        # method should also fail to instantiate. This proves the contract applies
        # to every future backend and not just the base class.
        class IncompleteStorage(HabitStorage):
            def save_habit(self, habit):
                pass
            # Missing: load_habits, delete_habit, save_entry, and load_entries

        with pytest.raises(TypeError):
            IncompleteStorage()


class InMemoryHabitStorage(HabitStorage):
    """
    A minimal, complete in-memory implementation of HabitStorage.

    This exists for testing, proving the interface can be correctly implemented,
    giving us a fast, no dependency storage backend to use later when
    testing HabitTracker in isolation from SQLite
    """

    def __init__(self):
        self._habits:dict[str, Habit] = {}
        self._entries: dict[str, list[datetime]] = {}

    def save_habit(self, habit: Habit) -> None:
        self._habits[habit.name] = habit
        self._entries.setdefault(habit.name, [])

    def load_habits(self) -> list[Habit]:
        return list(self._habits.values())

    def delete_habit(self, habit_name:str) -> None:
        self._habits.pop(habit_name, None)
        self._entries.pop(habit_name, None)

    def save_entry(self, habit_name:str, completed_at: datetime) -> None:
        self._entries.setdefault(habit_name, []). append(completed_at)

    def load_entries(self, habit_name: str) -> list[datetime]:
        return list(self._entries.get(habit_name, []))



class TestInMemoryStorage:
    """
    Tests the complete fake implementation to confirm the interface
    is useable and behaves normally end-to-end.
    """

    def test_complete_subclass_can_be_instantiated(self):
        storage = InMemoryHabitStorage()
        assert isinstance(storage, HabitStorage)

    def test_save_and_load_habits(self):
        storage = InMemoryHabitStorage()
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)

        storage.save_habit(habit)
        loaded = storage.load_habits()

        assert len(loaded) == 1
        assert loaded[0] == habit

    def test_delete_habit_removes_it(self):
        storage = InMemoryHabitStorage()
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        storage.save_habit(habit)

        storage.delete_habit("Read")

        assert storage.load_habits() == []

    def test_save_and_load_entries(self):
        storage = InMemoryHabitStorage()
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        storage.save_habit(habit)

        completed_at = datetime(2025, 6, 1, 8, 0, 0)
        storage.save_entry("Read", completed_at)

        entries = storage.load_entries("Read")
        assert entries == [completed_at]

    def test_load_entries_for_unknown_habit_returns_empty_list(self):
        storage = InMemoryHabitStorage()
        # No habit named Ghost was ever saved
        assert storage.load_entries("Ghost") == []

    def test_delete_habit_also_removes_its_entries(self):
        storage = InMemoryHabitStorage()
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        storage.save_habit(habit)
        storage.save_entry("Read", datetime(2025, 6, 1))

        storage.delete_habit("Read")

        assert storage.load_entries("Read") == []



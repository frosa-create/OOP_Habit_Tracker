"""
tracker.py

Defines HabitTracker, the coordinating class that ties Habit objects
together with a HabitStorage backend.

Dependency Inversion in practice:
HabitTracker depends on the ABSTRACT HabitStorage interface, not on
any concrete backend. The actual storage implementation (SQLite, or
an in-memory fake for testing) is injected into HabitTracker via
its constructor rather than created inside it. This is what makes it
possible to test HabitTracker's logic completely in isolation from
SQLite, no real database needed, no test ever touches disk.

This pattern is called Dependency Injection, and it's the concrete
mechanism by which the Dependency Inversion Principle gets applied
in this codebase.
"""

from datetime import datetime

from habit_tracker.habit import Habit, Periodicity
from habit_tracker.storage import HabitStorage


class HabitTracker:
    """
    Coordinates habit creation, completion, and retrieval, leaving
    all persistence to an injected HabitStorage implementation.

    HabitTracker itself contains NO SQL and NO knowledge of how data
    is stored.
    """

    def __init__(self, storage: HabitStorage):
        # The storage backend is injected, not constructed here.
        # HabitTracker doesn't know or care whether this is
        # SQLiteHabitStorage, InMemoryHabitStorage, or anything else
        # — it only relies on the HabitStorage interface contract.
        self._storage = storage

    def add_habit(self, name: str, periodicity: Periodicity) -> Habit:
        """
        Creates a new habit and persists it.

        Raises:
            ValueError: if a habit with this name already exists.
        """
        existing_names = {h.name for h in self._storage.load_habits()}
        if name in existing_names:
            raise ValueError(f"A habit named {name!r} already exists.")

        # Validation of name/periodicity itself (empty name, wrong
        # type, etc.) is already handled inside Habit.__init__ no
        # need to duplicate that logic here. HabitTracker only adds
        # the ONE extra rule that's specific to its own job:
        # preventing duplicate habits.
        habit = Habit(name=name, periodicity=periodicity)
        self._storage.save_habit(habit)
        return habit

    def complete_habit(self, name: str, completed_at: datetime = None) -> None:
        """
        Records a completion event for an existing habit.

        Raises:
            ValueError: if no habit with this name exists.
        """
        self._require_habit_exists(name)
        # Default to "now" if no timestamp given, same pattern as
        # Habit.__init__, kept consistent across the codebase.
        self._storage.save_entry(name, completed_at or datetime.now())

    def list_habits(self) -> list[Habit]:
        """Returns all currently tracked habits."""
        return self._storage.load_habits()

    def get_entries(self, name: str) -> list[datetime]:
        """
        Returns all completion timestamps for a given habit.

        Raises:
            ValueError: if no habit with this name exists.
        """
        self._require_habit_exists(name)
        return self._storage.load_entries(name)

    def delete_habit(self, name: str) -> None:
        """
        Deletes a habit and all of its completion entries.

        Raises:
            ValueError: if no habit with this name exists.
        """
        self._require_habit_exists(name)
        self._storage.delete_habit(name)

    # Internal helper 

    def _require_habit_exists(self, name: str) -> None:
        """
        Shared existence check used by complete_habit, get_entries,
        and delete_habit.

        Pulled into one method (rather than repeating this check
        three times) so the "habit must exist" rule is defined in
        exactly one place. If this rule ever changes, there's only
        one line to update.
        """
        existing_names = {h.name for h in self._storage.load_habits()}
        if name not in existing_names:
            raise ValueError(f"No habit named {name!r} exists.")
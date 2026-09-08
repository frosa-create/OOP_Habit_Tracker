"""
storage.py

Defines the HabitStorage interface, an abstract contract for how habit data 
is persisted. Concrete backends (ex. SQLiteHabtStorage) implement
this interface.

The seperation will follow the Dependency Inversion Principle. HabitTracker 
will depend on the HabitDtorage interface, not on SQLite directly.
This means the storage backend could be swapped without changing HabitTracker's
code at all. (Ex. swapped for a JSON file.)
"""

from abc import ABC, abstractmethod
from datetime import datetime

from habit_tracker.habit import Habit


class HabitStorage(ABC):
    """
    Abstract interface for habit persistance.

    Any stroage backend must implement all of these methods.
    Inherits fromABC and uses @abstractmethod, Python will raise \
    a TypeError if someone tries to instantiate HabitStorage directly, or a subclass that hasn't yet 
    implemented every method below.
    """

    @abstractmethod
    def save_habit(self, habit: Habit) -> None:
        """ Persist a new Habit."""
        raise NotImplementedError

    @abstractmethod
    def load_habits(self) -> list[Habit]:
        """Load and return all stored Habit objects."""
        raise NotImplementedError

    @abstractmethod
    def delete_habit(self, habit_name: str) -> None:
        """Delete a habit and it's associated entries by name."""
        raise NotImplementedError

    @abstractmethod
    def save_entry(self, habit_name: str, completed_at: datetime) -> None:
        """Persist a single completion event for a habit."""
        raise NotImplementedError

    @abstractmethod
    def load_entried(self, habit_name: str) -> list[datetime]:
        """Load and return all completion timestamps for a habit."""
        raise NotImplementedError

        
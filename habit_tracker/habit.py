### 

# habit.py

# Defines the Habit class, which represents a habits name, how often it shoudld be done
# and when it was created

# habit doesn't track completions, that belongs to HabitEntry and HabitTracker.
# The class is focused on describing what a habit is.

from datetime import datetime
from enum import Enum


class Periodicity(Enum):
    """
    Restricts Periodicity to a fixed set of valid values.

    Using Enum instead of a string prevents typos like daly from creating a broken habit,
    and allows actual values to be discoverable
    """

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class Habit:
    """
    Represents a single habit definition.

    Attributes:
        name (str): The habit's name, ex. "Drink Water".
        periodicity (Periodicity): How often should the habit be completed.
        creation_date (datetime): When the habit was created.
    """

    def __init__(self, name: str, periodicity: Periodicity,
                creation_date: datetime = None):
        # Validation happens in the constructor
        # This guarantees that if a Habit object exists, it is valid
        # No code elsewhere in the app has to re-check this.
        if not name or not name.strip():
            raise ValueError("Habit name cannot be empty.")

        if not isinstance(periodicity, Periodicity):
            raise ValueError(
                f"periodicity must be a Periodicity enum, got {periodicity!r}"
            )

        self._name = name.strip()
        self._periodicity = periodicity
        # defaulting inside the constructor avoids
        # the classic python bug of mutable/shared default argument,
        # and ensures "creation_date=None" really means "use now".
        self._creation_date = creation_date or datetime.now()

# These attributes describe what the habit is. Once created,
# a habit's name/periodicity/creation date shouldn't be silently 
# mutated by other parts of the app.
# If you want later editing, add an explicit rename() method instead
# of exposing raw attribute assignment.


    @property
    def name(self) -> str:
        return self._name

    @property
    def periodicity(self) -> Periodicity:
        return self._periodicity

    @property
    def creation_date(self) -> datetime:
        return self._creation_date


    def __repr__(self) -> str:
        # __repr__ is for debugging
        return (f"Habit(name={self._name!r}, "
                f"periodicity={self._periodicity!r}, "
                f"creation_date={self._creation_date.isoformat()!r}")

    def __eq__(self, other) -> bool:
        # Two habits are "the same" if name and periodicity match
        # creation date is excluded: two habits created at different
        # times but with the same name/periodicity should be treated
        # as duplicates, not distinct habits.)
    # Two habits are "the same" if name and periodicity match
    # creation date is excluded: two habits created at different
    # times but with the same name/periodicity should be treated
    # as duplicates, not distinct habits.)
        if not isinstance(other, Habit):
            return NotImplemented
        return (self._name == other._name and 
                self._periodicity == other._periodicity)

    def __hash__(self) -> int:
    # Needed because we defined __eq__, and lets Habit objects be used 
    # in sets/dicts with equality consistently
        return hash((self._name, self._periodicity))

    


"""
tests_habit.py

Unit tests for the habits class

Run this with:
    pytest tests/test_habit.py

These tests will validate
1. Valid construction sets attributes correctly
2. Empty/whitespace names are rejected
3. Invalid periodicity values are rejected
4. Equality (__eq__) behaves as designed.
5. __repr__ contains the key identifying info
"""

import pytest
from datetime import datetime

from habit_tracker.habit import Habit, Periodicity


class TestHabitConstruction:
    """Tests that valid Habit objects are built correctly."""

    def test_valid_construction_sets_attributes(self):
        habit = Habit(name="Drink Water", periodicity=Periodicity.DAILY)

        assert habit.name =="Drink Water"
        assert habit.periodicity == Periodicity.DAILY
        #creation_date should default to "now" when not provided
        assert isinstance(habit.creation_date, datetime)

    def test_explicit_creation_date_is_respected(self):
        fixed_date = datetime(2025, 1, 1, 9, 0, 0)
        habit = Habit(name="Read", periodicity=Periodicity.WEEKLY,
                      creation_date=fixed_date)
        
        assert habit.creation_date == fixed_date

    def test_name_is_stripped_of_whitespace(self):
        habit = Habit(name=" Meditate ", periodicity=Periodicity.DAILY)
        assert habit.name == "Meditate"



class TestHabitValidation:
    """Tests that invalid input is rejected at construction time."""

    def test_empty_name_raises_value_error(self):
        with pytest.raises(ValueError):
            Habit(name="", periodicity=Periodicity.DAILY)

    def test_whitespace_only_name_raises_value_error(self):
        with pytest.raises(ValueError):
            Habit(name="   ", periodicity=Periodicity.DAILY)

    def test_invalid_periodicity_raises_value_error(self):
        with pytest.raises(ValueError):
            Habit(name="Exercise", periodicity="daily")


class TestHabitEquality:
    """Tests __eq__ and __hash__ behavior."""

    def test_same_name_and_periodicity_are_equal(self):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Read", periodicity=Periodicity.DAILY)
        
        assert h1 == h2

    def test_different_name_are_not_equal(self):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Write", periodicity=Periodicity.DAILY)
        
        assert h1 != h2

    def test_different_periodicity_are_not_equal(self):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Read", periodicity=Periodicity.WEEKLY)
        
        assert h1 != h2

    def test_equal_habits_have_equal_hash(self):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Read", periodicity=Periodicity.DAILY)
        
        assert hash(h1) == hash(h2)

    def test_not_equal_to_non_habit_object(self):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        assert h1 != "Read" # comparing to unrelated type shouldn't crash



class TestHabitRepr:
    """Tests that __repr__ is useful for debugging."""

    def test_repr_contains_key_info(self):
        habit = Habit(name="Read", periodicity=Periodicity.DAILY)
        result = repr(habit)

        assert "Read" in result
        assert "DAILY" in result or "daily" in result

        

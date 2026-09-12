"""
seed.py

Populates the database with example habits and 4 weeks of example completion data,
so the app has meaningful history to demonstrate anayltics on a fresh install.

Design Notes:
- The database file is deleted and recreated every time this script runs,
making it idempotent. Running twice will produce the same result, rather than raising 
duplicate habit errors on the second run.
- 5 habits are seeded, those being 3 Daily, 2 Weekly, covering both periodicity
code paths in analytics.py
- Completion history is deliberately Varied:
    - one habit is completed perfectly for all 4 weeks
    - one habit has a gap partway through (this demonstrates a broken current streak against a longer historical one.)
    - one habit is barely maintained (demonstartes low completion vs. high failure rates.)

Run with:
    python -m habit_tracker.seed
"""


import os
from datetime import datetime, timedelta

from habit_tracker.habit import Periodicity
from habit_tracker.tracker import HabitTracker
from habit_tracker.sqlite_storage import SQLiteHabitStorage

DB_PATH = "habit_tracker.db"
WEEKS_OF_HISTORY = 4

def _days_ago(n: int) -> datetime:
    """Returns a datetime n days before now, at a fixed hour (8am)."""
    return (datetime.now() - timedelta(days=n)).replace(
        hour=8, minute=0, second=0, microsecond=0
    )


def seed() -> None:
    # Delete any existing database file first, so this script is
    # safely re-runnable and always produces the same known dataset.
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    storage = SQLiteHabitStorage(db_path=DB_PATH)
    tracker = HabitTracker(storage)

    total_days = WEEKS_OF_HISTORY * 7

    # Habit 1: DAILY, perfectly maintained every day 
    tracker.add_habit("Drink Water", Periodicity.DAILY)
    for day_offset in range(total_days, -1, -1):
        tracker.complete_habit("Drink Water", _days_ago(day_offset))

    # Habit 2: DAILY, perfect except for a 3-day gap in week 3 
    tracker.add_habit("Read", Periodicity.DAILY)
    gap_start, gap_end = 15, 13  # days ago; a gap in the middle of the range
    for day_offset in range(total_days, -1, -1):
        if gap_end <= day_offset <= gap_start:
            continue  # deliberately skipped - creates a broken streak
        tracker.complete_habit("Read", _days_ago(day_offset))

    # Habit 3: DAILY, barely maintained (low completion rate) 
    tracker.add_habit("Meditate", Periodicity.DAILY)
    for day_offset in range(total_days, -1, -1):
        if day_offset % 4 == 0:  # completed roughly 1 in every 4 days
            tracker.complete_habit("Meditate", _days_ago(day_offset))

    # Habit 4: WEEKLY, perfectly maintained (>=3x/week every week) 
    tracker.add_habit("Exercise", Periodicity.WEEKLY)
    for week in range(WEEKS_OF_HISTORY):
        # 3 completions per week, spaced roughly Mon/Wed/Fri
        for day_in_week in (0, 2, 4):
            day_offset = (week * 7) + day_in_week
            tracker.complete_habit("Exercise", _days_ago(day_offset))

    # Habit 5: WEEKLY, one week fails to hit the 3x minimum
    tracker.add_habit("Call Family", Periodicity.WEEKLY)
    for week in range(WEEKS_OF_HISTORY):
        if week == 1:
            # Only 1 completion this week - fails the >=3 threshold,
            # breaking the streak in analytics' weekly logic.
            day_offsets = [week * 7]
        else:
            day_offsets = [week * 7, week * 7 + 2, week * 7 + 4]
        for day_offset in day_offsets:
            tracker.complete_habit("Call Family", _days_ago(day_offset))

    storage.close()
    print(f"Seeded {DB_PATH} with 5 habits and {WEEKS_OF_HISTORY} weeks of history.")


if __name__ == "__main__":
    seed()


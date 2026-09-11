"""
analytics.py

Pure functions for computing the habit's stats: streaks, completion rate, and failure rate.

Every function here is pure, given the same inputs it will always return the same output, with no 
side effects and no internal state. These functions will never touch HabitStorage or HabitTracker directly;
they operate only on the data handed to them (a habit and it's list of completion datetimes). This
will keep the analytics completely seperated from persistence and OOp domain layer, and makes
every function easily testable.

Streak Definition:
 - Daily Habit - each period is counted as one calendar day. A day counts if it has atleats one completion
 A streak starts when consectuvie calendar days are maintained.
 - Weekly Habit - each period is one ISO calendar week (Mon-Sun). A week counts as maintained only 
 if it has atleast 3 completions. Maintaning a weekly habit is more effort showing once a week.

 Completion Rate:
Calculated from the first date of the first completion, not from when the habit is created. A habit
only starts being tracked for consistency when the user does it for the first time.

Failure Rate:
 Defined as the complement of completion rate (1 - completion_rate)
"""


from datetime import date, datetime, timedelta

from habit_tracker.habit import Habit, Periodicity

#  Internal helpers (not part of the public analytics API) 

def _completed_dates(entries: list[datetime]) -> list[date]:
    """
    Converts completion datetimes into a sorted list of unique
    calendar dates, drops time-of-day and same-day duplicates.
    Used by every DAILY-based calculation below.
    """
    return sorted({e.date() for e in entries})


def _iso_week_key(d: date) -> tuple[int, int]:
    """
    Returns (ISO year, ISO week number) for a date.

    ISO year is used instead of d.year because dates near Jan 1 can
    belong to the previous or next calendar year's ISO week,
    isocalendar() avoids an off-by-one bug at year boundaries.
    """
    iso = d.isocalendar()
    return (iso[0], iso[1])


def _week_counts(entries: list[datetime]) -> dict[tuple[int, int], int]:
    """Groups completions by ISO week, counting completions per week."""
    counts: dict[tuple[int, int], int] = {}
    for e in entries:
        key = _iso_week_key(e.date())
        counts[key] = counts.get(key, 0) + 1
    return counts


def _consecutive_iso_weeks(start: tuple[int, int],
                            end: tuple[int, int]) -> list[tuple[int, int]]:
    """
    Generates every ISO (year, week) pair from start to end inclusive.
    Needed to detect gap weeks (zero completions) that wouldn't show
    up just from the keys of _week_counts.
    """
    weeks = []
    year, week = start
    while (year, week) <= end:
        weeks.append((year, week))
        d = date.fromisocalendar(year, week, 1) + timedelta(weeks=1)
        year, week, _ = d.isocalendar()
    return weeks


# --- Public analytics functions ---

def current_streak(habit: Habit, entries: list[datetime]) -> int:
    """
    Returns the current streak length (in periods), counting backward
    from the most recent maintained period until the first gap.
    Returns 0 if there are no entries.
    """
    if not entries:
        return 0

    if habit.periodicity == Periodicity.DAILY:
        dates = _completed_dates(entries)
        streak = 1
        for i in range(len(dates) - 1, 0, -1):
            if (dates[i] - dates[i - 1]).days == 1:
                streak += 1
            else:
                break
        return streak

    else:  # WEEKLY
        counts = _week_counts(entries)
        weeks_sorted = sorted(counts.keys())
        expected_week = weeks_sorted[-1]
        streak = 0
        for week in reversed(weeks_sorted):
            if week != expected_week:
                break  # a gap week (zero completions) exists here
            if counts[week] < 3:
                break  # didn't meet the >=3-per-week bar
            streak += 1
            d = date.fromisocalendar(week[0], week[1], 1) - timedelta(weeks=1)
            expected_week = d.isocalendar()[:2]
        return streak


def longest_streak(habit: Habit, entries: list[datetime]) -> int:
    """
    Returns the longest streak ever achieved for this habit (in
    periods), scanning the full completion history, not just the
    most recent run. Returns 0 if there are no entries.
    """
    if not entries:
        return 0

    if habit.periodicity == Periodicity.DAILY:
        dates = _completed_dates(entries)
        longest = current = 1
        for i in range(1, len(dates)):
            if (dates[i] - dates[i - 1]).days == 1:
                current += 1
                longest = max(longest, current)
            else:
                current = 1
        return longest

    else:  # WEEKLY
        counts = _week_counts(entries)
        weeks_sorted = sorted(counts.keys())
        all_weeks = _consecutive_iso_weeks(weeks_sorted[0], weeks_sorted[-1])
        longest = current = 0
        for week in all_weeks:
            if counts.get(week, 0) >= 3:
                current += 1
                longest = max(longest, current)
            else:
                current = 0
        return longest


def completion_rate(habit: Habit, entries: list[datetime]) -> float:
    """
    Returns the fraction (0.0-1.0) of expected periods maintained,
    counted from the first completion through today. Returns 0.0 if
    there are no entries yet.
    """
    if not entries:
        return 0.0

    if habit.periodicity == Periodicity.DAILY:
        dates = _completed_dates(entries)
        total_days = (date.today() - dates[0]).days + 1
        return len(dates) / total_days

    else:  # WEEKLY
        counts = _week_counts(entries)
        weeks_sorted = sorted(counts.keys())
        today_week = _iso_week_key(date.today())
        all_weeks = _consecutive_iso_weeks(weeks_sorted[0], today_week)
        maintained = sum(1 for w in all_weeks if counts.get(w, 0) >= 3)
        return maintained / len(all_weeks)


def failure_rate(habit: Habit, entries: list[datetime]) -> float:
    """Returns 1 - completion_rate: the fraction of periods missed."""
    return 1 - completion_rate(habit, entries)


def habits_by_periodicity(habits: list[Habit],
                           periodicity: Periodicity) -> list[Habit]:
    """Returns only the habits matching the given periodicity."""
    return [h for h in habits if h.periodicity == periodicity]


def habits_with_longest_streak(
    habits: list[Habit],
    entries_by_habit: dict[str, list[datetime]]
) -> list[Habit]:
    """
    Returns the habit(s) with the longest all-time streak across all
    given habits. Returns a list (not a single Habit) because ties
    are possible, more than one habit can share the max streak.
    """
    if not habits:
        return []

    streaks = {
        h.name: longest_streak(h, entries_by_habit.get(h.name, []))
        for h in habits
    }
    max_streak = max(streaks.values())
    return [h for h in habits if streaks[h.name] == max_streak]
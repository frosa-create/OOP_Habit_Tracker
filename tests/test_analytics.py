"""
test_analytics.py

Unit Tests for the analytics module (pure functions only).

These tests are grouped by function, and within each group, by periodicity (Daily vs Weekly), since the
two periodicities use different calculation logic internally.

Run with:
    pytest tests/test_analytics.py
"""

from datetime import date, datetime, timedelta

from habit_tracker import analytics
from habit_tracker.habit import Habit, Periodicity


#  Helpers to build test data 

def daily_habit():
    return Habit(name="Read", periodicity=Periodicity.DAILY)


def weekly_habit():
    return Habit(name="Exercise", periodicity=Periodicity.WEEKLY)


def entries_on(*dates: date) -> list[datetime]:
    """Converts date objects into datetime entries (midnight)."""
    return [datetime(d.year, d.month, d.day) for d in dates]


def week_dates(year: int, week: int, weekdays: list[int]) -> list[date]:
    """
    Returns dates within a given ISO (year, week) for the given
    ISO weekdays (1=Monday ... 7=Sunday). Lets us build "3
    completions in week X" without hand-calculating calendar dates.
    """
    return [date.fromisocalendar(year, week, wd) for wd in weekdays]


class TestCurrentStreakDaily:
    def test_no_entries_returns_zero(self):
        assert analytics.current_streak(daily_habit(), []) == 0

    def test_single_entry_returns_one(self):
        entries = entries_on(date(2025, 6, 1))
        assert analytics.current_streak(daily_habit(), entries) == 1

    def test_three_consecutive_days_returns_three(self):
        entries = entries_on(
            date(2025, 6, 1), date(2025, 6, 2), date(2025, 6, 3)
        )
        assert analytics.current_streak(daily_habit(), entries) == 3

    def test_gap_breaks_streak_counts_only_most_recent_run(self):
        # Gap between June 1 and June 5, only the June 5-7 run
        # should count as the CURRENT streak.
        entries = entries_on(
            date(2025, 6, 1),
            date(2025, 6, 5), date(2025, 6, 6), date(2025, 6, 7),
        )
        assert analytics.current_streak(daily_habit(), entries) == 3

    def test_duplicate_same_day_entries_count_once(self):
        entries = entries_on(date(2025, 6, 1), date(2025, 6, 1))
        assert analytics.current_streak(daily_habit(), entries) == 1


class TestLongestStreakDaily:
    def test_no_entries_returns_zero(self):
        assert analytics.longest_streak(daily_habit(), []) == 0

    def test_finds_longest_run_even_if_not_most_recent(self):
        # First run: June 1-5 (5 days). Second run: June 10-11 (2 days).
        # Longest should be 5, even though it's not the most recent.
        entries = entries_on(
            date(2025, 6, 1), date(2025, 6, 2), date(2025, 6, 3),
            date(2025, 6, 4), date(2025, 6, 5),
            date(2025, 6, 10), date(2025, 6, 11),
        )
        assert analytics.longest_streak(daily_habit(), entries) == 5


class TestCurrentStreakWeekly:
    def test_no_entries_returns_zero(self):
        assert analytics.current_streak(weekly_habit(), []) == 0

    def test_week_with_three_completions_counts_as_one_streak(self):
        entries = entries_on(*week_dates(2025, 10, [1, 3, 5]))  # 3 in one week
        assert analytics.current_streak(weekly_habit(), entries) == 1

    def test_week_with_only_two_completions_does_not_count(self):
        entries = entries_on(*week_dates(2025, 10, [1, 3]))  # only 2
        assert analytics.current_streak(weekly_habit(), entries) == 0

    def test_two_consecutive_qualifying_weeks_streak_is_two(self):
        entries = entries_on(
            *week_dates(2025, 10, [1, 3, 5]),
            *week_dates(2025, 11, [2, 4, 6]),
        )
        assert analytics.current_streak(weekly_habit(), entries) == 2

    def test_gap_week_breaks_the_streak(self):
        # Week 10: qualifies. Week 11: ZERO completions (a true gap,
        # doesn't appear in the data at all). Week 12: qualifies.
        # Current streak should only count week 12, since week 11's
        # gap breaks continuity.
        entries = entries_on(
            *week_dates(2025, 10, [1, 3, 5]),
            *week_dates(2025, 12, [1, 3, 5]),
        )
        assert analytics.current_streak(weekly_habit(), entries) == 1


class TestLongestStreakWeekly:
    def test_scans_full_history_not_just_recent_run(self):
        # Weeks 1-4: all qualify (longest run = 4).
        # Week 5: gap.
        # Week 6: qualifies (recent run = 1).
        entries = entries_on(
            *week_dates(2025, 1, [1, 3, 5]),
            *week_dates(2025, 2, [1, 3, 5]),
            *week_dates(2025, 3, [1, 3, 5]),
            *week_dates(2025, 4, [1, 3, 5]),
            *week_dates(2025, 6, [1, 3, 5]),
        )
        assert analytics.longest_streak(weekly_habit(), entries) == 4


class TestCompletionRate:
    def test_no_entries_returns_zero(self):
        assert analytics.completion_rate(daily_habit(), []) == 0.0

    def test_daily_all_days_completed_since_first_entry_is_full_rate(self):
        # Completed every day from 4 days ago through today.
        today = date.today()
        dates = [today - timedelta(days=i) for i in range(4, -1, -1)]
        entries = entries_on(*dates)

        rate = analytics.completion_rate(daily_habit(), entries)
        assert rate == 1.0

    def test_daily_partial_completion_gives_fractional_rate(self):
        # First completion 9 days ago, but only completed 5 of those
        # 10 total days (today inclusive) -> rate should be 0.5.
        today = date.today()
        first = today - timedelta(days=9)
        entries = entries_on(
            first,
            first + timedelta(days=2),
            first + timedelta(days=4),
            first + timedelta(days=6),
            first + timedelta(days=8),
        )

        rate = analytics.completion_rate(daily_habit(), entries)
        assert rate == 0.5

    def test_rate_counts_from_first_completion_not_habit_creation(self):
        # Even though the habit "existed" earlier conceptually, the
        # rate calculation only cares about entries, there's no
        # creation_date parameter at all, proving the denominator
        # starts at first completion by construction.
        today = date.today()
        entries = entries_on(today)  # completed today, just once
        rate = analytics.completion_rate(daily_habit(), entries)
        assert rate == 1.0  # 1 completion / 1 day (today) = full rate


class TestFailureRate:
    def test_failure_rate_is_complement_of_completion_rate(self):
        today = date.today()
        dates = [today - timedelta(days=i) for i in range(4, -1, -1)]
        entries = entries_on(*dates)

        completion = analytics.completion_rate(daily_habit(), entries)
        failure = analytics.failure_rate(daily_habit(), entries)
        assert failure == 1 - completion

    def test_no_entries_gives_full_failure_rate(self):
        assert analytics.failure_rate(daily_habit(), []) == 1.0


class TestHabitsByPeriodicity:
    def test_filters_correctly(self):
        d = daily_habit()
        w = weekly_habit()
        result = analytics.habits_by_periodicity([d, w], Periodicity.DAILY)
        assert result == [d]

    def test_returns_empty_list_when_no_matches(self):
        d = daily_habit()
        result = analytics.habits_by_periodicity([d], Periodicity.WEEKLY)
        assert result == []


class TestHabitsWithLongestStreak:
    def test_single_clear_winner(self):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Write", periodicity=Periodicity.DAILY)

        entries_by_habit = {
            "Read": entries_on(
                date(2025, 6, 1), date(2025, 6, 2), date(2025, 6, 3)
            ),
            "Write": entries_on(date(2025, 6, 1)),
        }

        result = analytics.habits_with_longest_streak(
            [h1, h2], entries_by_habit
        )
        assert result == [h1]

    def test_tie_returns_all_tied_habits(self):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        h2 = Habit(name="Write", periodicity=Periodicity.DAILY)

        entries_by_habit = {
            "Read": entries_on(date(2025, 6, 1), date(2025, 6, 2)),
            "Write": entries_on(date(2025, 7, 1), date(2025, 7, 2)),
        }

        result = analytics.habits_with_longest_streak(
            [h1, h2], entries_by_habit
        )
        assert set(h.name for h in result) == {"Read", "Write"}

    def test_empty_habit_list_returns_empty_list(self):
        assert analytics.habits_with_longest_streak([], {}) == []

    def test_habit_missing_from_entries_dict_treated_as_zero_streak(self):
        h1 = Habit(name="Read", periodicity=Periodicity.DAILY)
        # entries_by_habit has no key for "Read" at all
        result = analytics.habits_with_longest_streak([h1], {})
        assert result == [h1]  # only habit, wins by default with streak 0
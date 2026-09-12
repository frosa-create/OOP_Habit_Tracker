"""
cli.py

Command-line interface for the habit tracker, being built on argparse.

This file will contain no business logic. Every subcommand handler does 3 things: 
read parsed arguments, call into HabitTracker or analytics, and format the result for the terminal. 
This lets HabitTrakcer and analytics be fully unit-tested without every touching argparse, and it's also why
the file doesn't need a large test suite. 

This will be the only place where HabitStorage (SQLieHabitStorage) gets constructed and injected into HabitTracker.
Every other layer only ever sees the abstract HabitStorage interface.
"""

import argparse
import sys

from habit_tracker.habit import Periodicity
from habit_tracker.tracker import HabitTracker
from habit_tracker.sqlite_storage import SQLiteHabitStorage
from habit_tracker import analytics


def build_parser() -> argparse.ArgumentParser:
    """
    Builds the argparse parser with one subcommand per action.

    Kept in it's own function so it can be import and inspected independently.
    """
    parser = argparse.ArgumentParser(
        prog="habit",
        description="Track habits and view your consistency stats."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # habit add "name" "periodicity"
    add_parser = subparsers.add_parser("add", help="Add a new habit.")
    add_parser.add_argument("name", help="Name of the habit.")
    add_parser.add_argument(
        "periodicity", choices=["daily","weekly"],
        help="How often the habit should be done."
    )

    # habit complete "name"
    complete_parser = subparsers.add_parser(
        "complete", help="Record a completion for a habit."
    )
    complete_parser.add_argument("name", help="Name of the habit.")

    # habit list [periodicity daily|weekly]
    list_parser = subparsers.add_parser("list", help="List tracked habits.")
    list_parser.add_argument(
        "--periodicity", choices=["daily", "weekly"], default=None,
        help="Optionally filter by periodicity."
    )

    # habit stats "name" | habit stats longest
    stats_parser = subparsers.add_parser(
        "stats", help="View stats for a habit, or the overall longest streak."
    )
    stats_group = stats_parser.add_mutually_exclusive_group(required=True)
    stats_group.add_argument(
        "name", nargs="?", default=None,
        help="Name of the habit to view stats for."
    )
    stats_group.add_argument(
        "--longest", action="store_true",
        help="Show the habit(s) with the longest streak overall."
    )

    return parser


#  Subcommand handlers (thin: parse -> call -> format) 

def handle_add(tracker: HabitTracker, args: argparse.Namespace) -> None:
    periodicity = Periodicity(args.periodicity)
    try:
        tracker.add_habit(args.name, periodicity)
        print(f"Added habit '{args.name}' ({args.periodicity}).")
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def handle_complete(tracker: HabitTracker, args: argparse.Namespace) -> None:
    try:
        tracker.complete_habit(args.name)
        print(f"Marked '{args.name}' complete.")
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def handle_list(tracker: HabitTracker, args: argparse.Namespace) -> None:
    habits = tracker.list_habits()
    if args.periodicity:
        habits = analytics.habits_by_periodicity(
            habits, Periodicity(args.periodicity)
        )

    if not habits:
        print("No habits found.")
        return

    for habit in habits:
        print(f"- {habit.name} ({habit.periodicity.value})")


def handle_stats(tracker: HabitTracker, args: argparse.Namespace) -> None:
    if args.longest:
        habits = tracker.list_habits()
        entries_by_habit = {h.name: tracker.get_entries(h.name) for h in habits}
        winners = analytics.habits_with_longest_streak(habits, entries_by_habit)

        if not winners:
            print("No habits found.")
            return

        for habit in winners:
            streak = analytics.longest_streak(habit, entries_by_habit[habit.name])
            print(f"{habit.name}: {streak}-period longest streak")
        return

    try:
        entries = tracker.get_entries(args.name)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    habit = next(h for h in tracker.list_habits() if h.name == args.name)

    print(f"Stats for '{habit.name}' ({habit.periodicity.value}):")
    print(f"  Current streak:   {analytics.current_streak(habit, entries)}")
    print(f"  Longest streak:   {analytics.longest_streak(habit, entries)}")
    print(f"  Completion rate:  {analytics.completion_rate(habit, entries):.0%}")
    print(f"  Failure rate:     {analytics.failure_rate(habit, entries):.0%}")


# --- Entry point ---

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # This is the one place the storage backend is chosen
    # and constructed. Swapping SQLiteHabitStorage for a different
    # backend later would only require changing this single line.
    storage = SQLiteHabitStorage()
    tracker = HabitTracker(storage)

    handlers = {
        "add": handle_add,
        "complete": handle_complete,
        "list": handle_list,
        "stats": handle_stats,
    }
    handlers[args.command](tracker, args)


if __name__ == "__main__":
    main()
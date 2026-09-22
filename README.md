# Habit Tracker

A command-line habit tracking application built in Python as a portfolio project for the *Object Oriented and Functional Programming with Python* course (DLBDSOOFPP01) at IU International University of Applied Sciences.

The app lets you define habits, log completions, and analyze your consistency: streaks, completion rate, and failure rate for both daily and weekly habits.

## Design

The project combines three paradigms deliberately, to satisfy the course's core requirement of showing both OOP and functional programming applied to the same problem:

- **Object-oriented core** — `Habit` (an immutable value object with validation baked into its constructor) and `HabitTracker` (a coordinator that owns the business rules, e.g. "no duplicate habit names") model the domain.
- **Dependency Inversion / Dependency Injection** — `HabitTracker` depends only on the abstract `HabitStorage` interface (`abc.ABC`), never on a concrete backend. The SQLite backend is injected into it from the CLI's entry point. This is also what lets the test suite fake storage entirely in memory, with no database ever touched during testing.
- **Functional analytics** — `analytics.py` is a set of pure functions (no side effects, no shared state) that take a habit and its completion history and return streaks/rates. Keeping analytics pure and separate from the domain/storage layers means every calculation can be tested in isolation with plain data.
- **SQLite persistence** — habits and completions are stored in two tables (`habits`, `entries`) with a foreign key and `ON DELETE CASCADE`, so deleting a habit also removes its history at the database level. All queries are parameterized against SQL injection.

### Streak & rate definitions

- **Daily habits**: a day counts if it has at least one completion; a streak is a run of consecutive calendar days.
- **Weekly habits**: an ISO calendar week (Mon–Sun) counts as maintained only if it has **at least 3 completions**; a streak is a run of consecutive maintained weeks.
- **Completion rate**: completions ÷ expected periods, counted from the date of the *first* completion (not habit creation) through today.
- **Failure rate**: `1 - completion_rate`.

## Project structure

```
habit_tracker/
    habit.py            Habit domain class + Periodicity enum
    storage.py           HabitStorage abstract interface
    sqlite_storage.py     SQLiteHabitStorage implementation
    tracker.py           HabitTracker coordinator (dependency injection)
    analytics.py          Pure functions: streaks, completion/failure rate
    cli.py               argparse-based CLI, thin w/ no business logic
    seed.py               Populates the DB with 5 example habits + 4 weeks of history
tests/
    test_habit.py
    test_storage.py
    test_sqlite_storage.py
    test_tracker.py
    test_analytics.py
requirements.txt
```

## Requirements

- Python 3.10+ (uses `list[...]` built-in generics and `datetime.fromisoformat`)
- No external services, SQLite is part of the Python standard library

## Installation

```bash
git clone https://github.com/frosa-create/OOP_Habit_Tracker.git
cd OOP_Habit_Tracker

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

## Usage

The CLI is invoked as a module. All commands operate on `habit_tracker.db` in the current directory (created automatically on first use).

### Load example data (optional but recommended)

Seeds 5 habits with 4 weeks of varied, realistic completion history — useful for trying out `stats` without tracking habits manually for a month:

```bash
python -m habit_tracker.seed
```

### Add a habit

```bash
python -m habit_tracker.cli add "Drink Water" daily
python -m habit_tracker.cli add "Exercise" weekly
```

### Record a completion

```bash
python -m habit_tracker.cli complete "Drink Water"
```

### List habits

```bash
python -m habit_tracker.cli list
python -m habit_tracker.cli list --periodicity weekly
```

### View stats

```bash
python -m habit_tracker.cli stats "Drink Water"
```
```
Stats for 'Drink Water' (daily):
  Current streak:   29
  Longest streak:   29
  Completion rate:  100%
  Failure rate:     0%
```

("Drink Water" is seeded with a perfect completion history, try `stats "Read"` after seeding to see a broken streak, or `stats "Meditate"` for a low completion rate.)

Or see which habit(s) hold the longest streak overall:

```bash
python -m habit_tracker.cli stats --longest
```

## Running the tests

72 tests across 5 files cover the domain model, both storage backends (via a shared `HabitStorage` contract test pattern plus SQLite-specific cases), the tracker's business rules, and every analytics function.

```bash
pip install pytest
pytest
```

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

## Known limitations

- Periodicity is currently limited to `daily` and `weekly`; the analytics module's streak/rate logic is written specifically for these two, so any future periodicity (e.g. monthly) would need its own calculation branch, not just a new enum value.
- The SQLite backend uses a single connection with no explicit locking, so it's designed for single-user, single-process use, not concurrent access.

# Dev Log

## 5/9/2026 - Session 1

- Set up project structure and outline
- Created .gitignore file 
- Created requireents.txt file
- Initialized Git repo and committed initial files
- Created habit module with Habit and Periodicity classes

## 7/9/2026 - Session 2

- Created storage module with HabitStorage abstract base class
- Created InMemoryHabitStorage implementation
- Added comprehensive tests for storage interface and implementation
- Fixed bug in delete_habit method (was using wrong parameter name)
- All tests passing

## 10/9/2026 - Session 3

- Created SQLiteHabitStorage implementation
- Added comprehensive tests for SQLite storage interface and implementation
- Added cascading delete functionality
- Fixed Bug in the delete_habit parameter (had used delete_habits instead)
- Fixed bug in load_entries method (was using wrong parameter order)
- All tests passing

## 11/9/2026 - Session 4

- Created analytics module with streaks, completion, failure rates, and streak testing
- Added comprehensive tests for analytics module
- All tests passing

## 12/9/2026 - Session 5

- Created CLI module with argparse subcommands
- Added comprehensive tests for CLI module
- All tests passing
- 




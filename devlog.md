# Dev Log

## 14/7/2026 - Session 1

- Set up project structure and outline
- Created .gitignore file 
- Created requireents.txt file
- Initialized Git repo and committed initial files
- Created habit module with Habit and Periodicity classes
- field in created_at is coming up with a NameError as not defined
- realised I forgot to import it from dataclasses at first
- wasn't getting the output I wanted, had the Periodicity enum values as tuples instead of just as strings
- Added complete() method to Habit class and tested it with Habit instance
- using a REPL to test out habit.py, got the return [datetime.datetime(2026, 7, 14, 12, 11, 14, 953377)]

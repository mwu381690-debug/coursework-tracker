# Coursework Tracker development

Build a local CLI that manages coursework deadlines, completion, filtering,
summary and CSV export using SQLite. Keep database and CLI responsibilities
separate. Dates are ISO calendar dates, not timezone-sensitive timestamps.
Use parameterized SQL, validate inputs before mutation and close connections.
Never overwrite user databases or export files silently. No network is required.

Use uv for environment and lockfile management. Tests must use temporary
databases and a fixed date for overdue checks. Provide an installable package,
Ruff configuration and GitHub Actions with real tests and build artifacts.
Record incremental commits and actual verification, not invented student review.

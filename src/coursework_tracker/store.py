"""Local coursework storage with explicit validation and transactions."""

import csv
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(frozen=True)
class Task:
    id: int
    course: str
    title: str
    due: str
    done: bool

    def overdue(self, today: date) -> bool:
        return not self.done and date.fromisoformat(self.due) < today


class TaskStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        with closing(self._connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY, course TEXT NOT NULL, title TEXT NOT NULL,
                due TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0 CHECK(done IN (0,1)))""")

    def _connect(self):
        return sqlite3.connect(self.path)

    def add(self, course: str, title: str, due: str) -> int:
        course, title = course.strip(), title.strip()
        if not course or not title:
            raise ValueError("course and title must not be blank")
        normalized = date.fromisoformat(due).isoformat()
        with closing(self._connect()) as db, db:
            cursor = db.execute(
                "INSERT INTO tasks(course,title,due) VALUES (?,?,?)",
                (course, title, normalized),
            )
            return cursor.lastrowid

    def list(self, course: str | None = None, status: str = "all") -> list[Task]:
        if status not in {"all", "pending", "done"}:
            raise ValueError("status must be all, pending or done")
        conditions, params = [], []
        if course is not None:
            conditions.append("course = ?")
            params.append(course)
        if status != "all":
            conditions.append("done = ?")
            params.append(int(status == "done"))
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT id,course,title,due,done FROM tasks"
                + where
                + " ORDER BY due,id",
                params,
            ).fetchall()
        return [Task(*row[:4], bool(row[4])) for row in rows]

    def complete(self, task_id: int, done: bool = True) -> None:
        with closing(self._connect()) as db, db:
            cursor = db.execute(
                "UPDATE tasks SET done=? WHERE id=?", (int(done), task_id)
            )
            if cursor.rowcount == 0:
                raise ValueError(f"task {task_id} does not exist")

    def summary(self, today: date) -> dict[str, int]:
        tasks = self.list()
        return {
            "total": len(tasks),
            "done": sum(t.done for t in tasks),
            "pending": sum(not t.done for t in tasks),
            "overdue": sum(t.overdue(today) for t in tasks),
        }

    def export(self, path: str | Path) -> int:
        tasks = self.list()
        with Path(path).open("x", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["id", "course", "title", "due", "done"])
            for task in tasks:
                # Prevent spreadsheet software from interpreting titles as formulas.
                safe = [
                    "'" + s if s.startswith(("=", "+", "-", "@")) else s
                    for s in (task.course, task.title)
                ]
                writer.writerow([task.id, *safe, task.due, int(task.done)])
        return len(tasks)

"""Command line interface for the offline task manager."""

import argparse
import sqlite3
from datetime import date
from pathlib import Path

from .store import TaskStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Track coursework and deadlines locally"
    )
    parser.add_argument("--db", default=str(Path.home() / ".coursework-tracker.db"))
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add coursework")
    add.add_argument("course")
    add.add_argument("title")
    add.add_argument("--due", required=True, help="deadline in YYYY-MM-DD")
    listing = commands.add_parser("list", help="list by deadline")
    listing.add_argument("--course")
    listing.add_argument("--status", choices=["all", "pending", "done"], default="all")
    listing.add_argument("--overdue", action="store_true")
    for name in ("done", "reopen"):
        command = commands.add_parser(name)
        command.add_argument("id", type=int)
    commands.add_parser("summary")
    export = commands.add_parser("export")
    export.add_argument("path")
    args = parser.parse_args(argv)
    try:
        store = TaskStore(args.db)
        if args.command == "add":
            task_id = store.add(args.course, args.title, args.due)
            print(f"Added task #{task_id}")
        elif args.command == "list":
            tasks = store.list(args.course, args.status)
            today = date.today()
            if args.overdue:
                tasks = [t for t in tasks if t.overdue(today)]
            for task in tasks:
                status = (
                    "done"
                    if task.done
                    else ("overdue" if task.overdue(today) else "pending")
                )
                print(f"{task.id}\t{task.course}\t{task.title}\t{task.due}\t{status}")
            print(f"{len(tasks)} task(s)")
        elif args.command in {"done", "reopen"}:
            store.complete(args.id, done=args.command == "done")
            print(f"Task #{args.id}: {args.command}")
        elif args.command == "summary":
            for key, value in store.summary(date.today()).items():
                print(f"{key}: {value}")
        else:
            print(f"Exported {store.export(args.path)} task(s)")
    except (ValueError, OSError, sqlite3.Error) as exc:
        parser.exit(1, f"Error: {exc}\n")
    return 0

import csv
import runpy
import sys
from datetime import date

import pytest

from coursework_tracker import TaskStore, main


@pytest.fixture
def store(tmp_path):
    return TaskStore(tmp_path / "test.db")


def test_lifecycle_order_and_persistence(store):
    later = store.add("OSSDT", "Report", "2027-01-10")
    early = store.add("Math", "Practice", "2027-01-02")
    assert [t.id for t in store.list()] == [early, later]
    store.complete(early)
    assert [t.id for t in store.list(status="done")] == [early]
    assert [t.id for t in store.list(status="pending")] == [later]
    assert TaskStore(store.path).list()[0].done is True
    store.complete(early, False)
    assert all(not t.done for t in store.list())
    assert [t.id for t in store.list(course="OSSDT")] == [later]


@pytest.mark.parametrize(
    "course,title,due",
    [
        (" ", "A", "2027-01-01"),
        ("A", "", "2027-01-01"),
        ("A", "B", "2027-02-30"),
        ("A", "B", "invalid"),
    ],
)
def test_invalid_add_does_not_write(store, course, title, due):
    with pytest.raises(ValueError):
        store.add(course, title, due)
    assert store.list() == []


def test_nonexistent_and_invalid_status(store):
    with pytest.raises(ValueError, match="does not exist"):
        store.complete(42)
    with pytest.raises(ValueError, match="status"):
        store.list(status="wrong")


def test_overdue_boundaries_and_summary(store):
    store.add("A", "Past", "2027-01-01")
    store.add("A", "Today", "2027-01-02")
    done = store.add("A", "Finished", "2026-12-01")
    store.complete(done)
    assert store.summary(date(2027, 1, 2)) == {
        "total": 3,
        "done": 1,
        "pending": 2,
        "overdue": 1,
    }
    assert store.summary(date(2027, 1, 1))["overdue"] == 0


def test_quotes_unicode_and_export_safety(store, tmp_path):
    title = "报告, 'SQL'; DROP TABLE tasks;"
    store.add("开源课程", title, "2027-01-01")
    store.add("=formula", "+unsafe", "2027-01-02")
    path = tmp_path / "tasks.csv"
    assert store.export(path) == 2
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows[0]["course"] == "开源课程"
    assert rows[0]["title"] == title
    assert rows[1]["course"] == "'=formula"
    assert rows[1]["title"] == "'+unsafe"
    with pytest.raises(FileExistsError):
        store.export(path)
    assert len(store.list()) == 2


def test_empty_export_and_summary(store, tmp_path):
    assert store.summary(date(2027, 1, 1)) == dict(
        total=0, done=0, pending=0, overdue=0
    )
    assert store.export(tmp_path / "empty.csv") == 0


def test_cli_workflow(tmp_path, capsys):
    db = str(tmp_path / "cli.db")
    prefix = ["--db", db]
    assert main(prefix + ["add", "OSSDT", "Report", "--due", "2099-01-01"]) == 0
    assert "Added task #1" in capsys.readouterr().out
    main(prefix + ["list", "--course", "OSSDT", "--status", "pending"])
    assert "pending" in capsys.readouterr().out
    main(prefix + ["done", "1"])
    main(prefix + ["summary"])
    assert "done: 1" in capsys.readouterr().out
    main(prefix + ["reopen", "1"])
    capsys.readouterr()
    main(prefix + ["export", str(tmp_path / "cli.csv")])
    assert "Exported 1 task(s)" in capsys.readouterr().out


def test_cli_overdue(tmp_path, capsys):
    prefix = ["--db", str(tmp_path / "overdue.db")]
    main(prefix + ["add", "A", "Late", "--due", "2000-01-01"])
    capsys.readouterr()
    main(prefix + ["list", "--overdue"])
    assert "overdue" in capsys.readouterr().out


def test_cli_errors(tmp_path, capsys):
    prefix = ["--db", str(tmp_path / "errors.db")]
    with pytest.raises(SystemExit) as exc:
        main(prefix + ["done", "999"])
    assert exc.value.code == 1
    assert "does not exist" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        main(["--db", str(tmp_path / "missing" / "a.db"), "summary"])


def test_course_filter_not_sql(store):
    store.add("A", "one", "2027-01-01")
    assert store.list(course="A' OR 1=1 --") == []


def test_module_entrypoint(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        ["coursework-tracker", "--db", str(tmp_path / "module.db"), "summary"],
    )
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("coursework_tracker", run_name="__main__")
    assert exc.value.code == 0
    assert "total: 0" in capsys.readouterr().out

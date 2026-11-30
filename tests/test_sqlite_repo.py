import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

import pytest

from todo_app.domain import Todo
from todo_app.repository import StorageError
from todo_app.storage.sqlite_repo import SqliteTodoRepository


def test_schema_and_version(data_dir):
    SqliteTodoRepository(data_dir)
    with closing(sqlite3.connect(data_dir / "todos.db")) as conn:
        assert conn.execute("PRAGMA user_version").fetchone() == (1,)
        assert conn.execute("PRAGMA table_info(todos)").fetchall() == [
            (0, "id", "INTEGER", 0, None, 1),
            (1, "title", "TEXT", 1, None, 0),
            (2, "done", "INTEGER", 1, None, 0),
        ]
        schema = conn.execute("SELECT sql FROM sqlite_schema WHERE name = 'todos'").fetchone()[0]
        assert "AUTOINCREMENT" in schema
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO todos (title, done) VALUES (?, ?)", ("invalid done", 2))


def test_reject_newer_database_version(data_dir):
    data_dir.mkdir()
    database = data_dir / "todos.db"
    with closing(sqlite3.connect(database)) as conn:
        conn.execute("PRAGMA user_version = 2")
    original = database.read_bytes()
    with pytest.raises(StorageError, match="version: 2"):
        SqliteTodoRepository(data_dir)
    assert database.read_bytes() == original


def test_titles_round_trip_and_out_of_range_ids_are_missing(data_dir):
    repository = SqliteTodoRepository(data_dir)
    todo = repository.add("Alice's list; 中文🙂")
    assert repository.get(todo.id) == todo
    updated = Todo(todo.id, 'buy "tea" ?', True)
    assert repository.save(updated)
    assert repository.get(todo.id) == updated

    missing_id = 1 << 63
    assert repository.get(missing_id) is None
    assert not repository.save(Todo(missing_id, "missing", True))
    assert not repository.delete(missing_id)


def test_concurrent_adds_write_fifty_unique_todos(data_dir):
    repository = SqliteTodoRepository(data_dir)
    with ThreadPoolExecutor(max_workers=10) as pool:
        created = list(pool.map(repository.add, map(str, range(50))))

    stored = SqliteTodoRepository(data_dir).list_all()
    assert stored == sorted(created, key=lambda todo: todo.id)
    assert [todo.id for todo in stored] == list(range(1, 51))

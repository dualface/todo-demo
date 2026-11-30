import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from threading import Lock

from todo_app.domain import Todo
from todo_app.repository import StorageError

_MAX_ID = (1 << 63) - 1


class SqliteTodoRepository:
    def __init__(self, data_dir: Path):
        self._path = data_dir / "todos.db"
        self._lock = Lock()
        try:
            data_dir.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError("Cannot create todo data directory") from error

        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS todos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        title TEXT NOT NULL,
                        done INTEGER NOT NULL CHECK (done IN (0, 1))
                    )
                    """)
                conn.execute("PRAGMA user_version = 1")
            elif version != 1:
                raise StorageError(f"Unsupported todo database version: {version}")

    @contextmanager
    def _connect(self):
        try:
            with closing(sqlite3.connect(self._path, timeout=5)) as conn, conn:
                yield conn
        except (sqlite3.Error, OverflowError) as error:
            raise StorageError("Cannot access todo database") from error

    def list_all(self) -> list[Todo]:
        with self._connect() as conn:
            rows = conn.execute("SELECT id, title, done FROM todos ORDER BY id")
            return [Todo(todo_id, title, bool(done)) for todo_id, title, done in rows]

    def get(self, todo_id: int) -> Todo | None:
        if not 0 < todo_id <= _MAX_ID:
            return None
        with self._connect() as conn:
            row = conn.execute("SELECT title, done FROM todos WHERE id = ?", (todo_id,)).fetchone()
            return None if row is None else Todo(todo_id, row[0], bool(row[1]))

    def add(self, title: str) -> Todo:
        with self._lock, self._connect() as conn:
            cursor = conn.execute("INSERT INTO todos (title, done) VALUES (?, ?)", (title, 0))
            return Todo(cursor.lastrowid, title, False)

    def save(self, todo: Todo) -> bool:
        if not 0 < todo.id <= _MAX_ID:
            return False
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                "UPDATE todos SET title = ?, done = ? WHERE id = ?",
                (todo.title, todo.done, todo.id),
            )
            return cursor.rowcount == 1

    def delete(self, todo_id: int) -> bool:
        if not 0 < todo_id <= _MAX_ID:
            return False
        with self._lock, self._connect() as conn:
            return conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,)).rowcount == 1

    def import_todos(self, todos: list[Todo], next_id: int) -> None:
        with self._lock, self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if conn.execute("SELECT 1 FROM todos LIMIT 1").fetchone() is not None:
                raise StorageError("目标数据库已有待办，未导入")
            used_sequence = conn.execute(
                "SELECT 1 FROM sqlite_sequence WHERE name = ? AND seq > ?", ("todos", 0)
            ).fetchone()
            if used_sequence is not None:
                raise StorageError("目标数据库曾分配过待办 ID，未导入")
            conn.executemany(
                "INSERT INTO todos (id, title, done) VALUES (?, ?, ?)",
                ((todo.id, todo.title, todo.done) for todo in todos),
            )
            seq = max(next_id - 1, max((todo.id for todo in todos), default=0))
            cursor = conn.execute(
                "UPDATE sqlite_sequence SET seq = ? WHERE name = ?", (seq, "todos")
            )
            if cursor.rowcount == 0:
                conn.execute(
                    "INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)", ("todos", seq)
                )

import sqlite3
import subprocess
import sys

from todo_app.domain import Todo
from todo_app.storage import migrate_text_to_sqlite
from todo_app.storage.sqlite_repo import SqliteTodoRepository
from todo_app.storage.text_repo import TextTodoRepository


def run_migration(data_dir):
    return subprocess.run(
        [sys.executable, "-m", migrate_text_to_sqlite.__name__, "--data-dir", str(data_dir)],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )


def test_migration_preserves_todos_sequence_and_source(data_dir):
    source = TextTodoRepository(data_dir)
    first = source.add("第一条\t🙂\\\n")
    source.delete(source.add("跳过").id)
    third = source.add("第三条")
    source.save(Todo(third.id, third.title, True))
    highest = source.add("已删除")
    source.delete(highest.id)
    text_file = data_dir / "todos.txt"
    original = text_file.read_bytes()
    repository = SqliteTodoRepository(data_dir)

    result = run_migration(data_dir)
    assert result.returncode == 0, result.stderr
    assert "2" in result.stdout
    assert repository.list_all() == [first, Todo(third.id, third.title, True)]
    assert repository.add("迁移后新增").id == highest.id + 1

    database = data_dir / "todos.db"
    before_retry = database.read_bytes()
    result = run_migration(data_dir)
    assert result.returncode == 1
    assert "已有待办" in result.stderr
    assert database.read_bytes() == before_retry
    assert text_file.read_bytes() == original


def test_migration_rejects_a_previously_used_empty_database(data_dir):
    first = TextTodoRepository(data_dir).add("原始待办")
    text_file = data_dir / "todos.txt"
    original_text = text_file.read_bytes()
    result = run_migration(data_dir)
    assert result.returncode == 0, result.stderr

    repository = SqliteTodoRepository(data_dir)
    second = repository.add("迁移后新增")
    assert repository.delete(first.id)
    assert repository.delete(second.id)
    database = data_dir / "todos.db"
    original_database = database.read_bytes()

    result = run_migration(data_dir)
    assert result.returncode == 1
    assert "曾分配过待办 ID" in result.stderr
    assert database.read_bytes() == original_database
    assert text_file.read_bytes() == original_text
    assert repository.list_all() == []
    assert repository.add("清空后新增").id == second.id + 1


def test_missing_source_leaves_database_uncreated(data_dir):
    result = run_migration(data_dir)
    assert result.returncode == 1
    assert "找不到 todos.txt" in result.stderr
    assert not (data_dir / "todos.db").exists()


def test_empty_source_preserves_next_id(data_dir):
    data_dir.mkdir()
    (data_dir / "todos.txt").write_text("#todo-text v1 next_id=12\n", encoding="utf-8")
    result = run_migration(data_dir)
    assert result.returncode == 0, result.stderr
    repository = SqliteTodoRepository(data_dir)
    assert repository.list_all() == []
    assert repository.add("首条新待办").id == 12


def test_malformed_source_leaves_database_uncreated(data_dir):
    data_dir.mkdir()
    (data_dir / "todos.txt").write_text("#todo-text v1 next_id=0\n", encoding="utf-8")
    result = run_migration(data_dir)
    assert result.returncode == 1
    assert not (data_dir / "todos.db").exists()


def test_mid_import_failure_rolls_back(data_dir, monkeypatch, capsys):
    source = TextTodoRepository(data_dir)
    source.add("第一条")
    source.add("第二条")
    text_file = data_dir / "todos.txt"
    original = text_file.read_bytes()
    connect = sqlite3.connect

    class InterruptedConnection(sqlite3.Connection):
        def executemany(self, sql, parameters):
            def interrupted():
                yield next(parameters)
                assert self.execute("SELECT count(*) FROM todos").fetchone() == (1,)
                raise sqlite3.OperationalError("simulated mid-import failure")

            return super().executemany(sql, interrupted())

    def connect_with_failure(*args, **kwargs):
        return connect(*args, **kwargs, factory=InterruptedConnection)

    with monkeypatch.context() as patch:
        patch.setattr(sqlite3, "connect", connect_with_failure)
        patch.setattr(sys, "argv", [migrate_text_to_sqlite.__name__, "--data-dir", str(data_dir)])
        assert migrate_text_to_sqlite.main() == 1
    assert "迁移失败" in capsys.readouterr().err
    assert text_file.read_bytes() == original
    repository = SqliteTodoRepository(data_dir)
    assert repository.list_all() == []
    assert repository.add("回滚后新增").id == 1

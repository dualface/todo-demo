import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from todo_app.repository import StorageError
from todo_app.storage.text_repo import TextTodoRepository


def test_utf8_format_and_escaping(data_dir):
    title = "反斜杠\\t、中文🙂\t\n\r\u2028\\"
    added = TextTodoRepository(data_dir).add(title)
    expected = "#todo-text v1 next_id=2\n1\t0\t反斜杠\\\\t、中文🙂\\t\\n\\r\u2028\\\\\n"
    assert (data_dir / "todos.txt").read_bytes() == expected.encode("utf-8")
    assert TextTodoRepository(data_dir).get(added.id) == added


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"#todo-text v1 next_id=0\n",
        b"#todo-text v1 next_id=2\n2\t0\tbad id\n",
        b"#todo-text v1 next_id=2\n1\t2\tbad done\n",
        b"#todo-text v1 next_id=2\n1\t0\tbad\\escape\n",
        b"#todo-text v1 next_id=2\n1\t0\tbad\ttitle\n",
        b"#todo-text v1 next_id=2\n1\t0\tbad\xff\n",
        b"#todo-text v1 next_id=2\n1\t0\tone\n1\t1\tduplicate\n",
    ],
)
def test_corrupt_file_cannot_be_overwritten(data_dir, content):
    data_dir.mkdir()
    file = data_dir / "todos.txt"
    file.write_bytes(content)
    with pytest.raises(StorageError):
        TextTodoRepository(data_dir).add("新待办")
    assert file.read_bytes() == content


def test_failed_temp_write_preserves_original(data_dir, monkeypatch):
    repository = TextTodoRepository(data_dir)
    repository.add("原始待办")
    file = data_dir / "todos.txt"
    original = file.read_bytes()

    def fail_fsync(_fd):
        raise OSError("simulated write failure")

    monkeypatch.setattr(os, "fsync", fail_fsync)
    with pytest.raises(StorageError):
        repository.add("新待办")
    assert file.read_bytes() == original
    assert list(data_dir.iterdir()) == [file]
    monkeypatch.undo()
    assert repository.add("恢复写入").id == 2


def test_concurrent_adds_write_fifty_unique_todos(data_dir):
    repository = TextTodoRepository(data_dir)
    start = Barrier(50, timeout=5)

    def add(index):
        start.wait()
        return repository.add(str(index))

    with ThreadPoolExecutor(max_workers=50) as pool:
        created = list(pool.map(add, range(50)))
    stored = TextTodoRepository(data_dir).list_all()
    assert stored == sorted(created, key=lambda todo: todo.id)
    assert [todo.id for todo in stored] == list(range(1, 51))

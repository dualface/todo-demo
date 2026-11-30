import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock

from todo_app.domain import Todo
from todo_app.repository import StorageError

_HEADER = "#todo-text v1 next_id="
_POSITIVE_INT = re.compile(r"[1-9][0-9]*")
_ESCAPES = {"\\": "\\\\", "\t": r"\t", "\n": r"\n", "\r": r"\r"}
_UNESCAPES = {encoded[1]: raw for raw, encoded in _ESCAPES.items()}


def _decode_title(encoded: str) -> str:
    if not re.fullmatch(r"(?:[^\t\r\\]|\\[\\tnr])*", encoded):
        raise ValueError("Invalid title encoding")
    return re.sub(r"\\(.)", lambda match: _UNESCAPES[match[1]], encoded)


class TextTodoRepository:
    def __init__(self, data_dir: Path):
        self._path = data_dir / "todos.txt"
        self._lock = Lock()

    def _read(self) -> tuple[int, dict[int, Todo]]:
        try:
            with self._path.open(encoding="utf-8", newline="") as file:
                text = file.read()
        except FileNotFoundError:
            return 1, {}
        except (OSError, UnicodeError) as error:
            raise StorageError("Cannot read todo file") from error

        try:
            header, *rows = text.removesuffix("\n").split("\n")
            next_id_text = header.removeprefix(_HEADER)
            if not header.startswith(_HEADER) or not _POSITIVE_INT.fullmatch(next_id_text):
                raise ValueError("Invalid todo file header")
            next_id = int(next_id_text)
            todos = {}
            previous_id = 0
            for row in rows:
                id_text, done, title = row.split("\t")
                if not _POSITIVE_INT.fullmatch(id_text) or done not in {"0", "1"}:
                    raise ValueError("Invalid todo row")
                todo_id = int(id_text)
                if not previous_id < todo_id < next_id:
                    raise ValueError("Invalid todo ID sequence")
                todos[todo_id] = Todo(todo_id, _decode_title(title), done == "1")
                previous_id = todo_id
            return next_id, todos
        except ValueError as error:
            raise StorageError("Invalid todo file") from error

    def _write(self, next_id: int, todos: dict[int, Todo]) -> None:
        temporary = None
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with NamedTemporaryFile(
                    mode="w", encoding="utf-8", newline="\n", dir=self._path.parent, delete=False
                ) as file:
                    temporary = Path(file.name)
                    file.write(f"{_HEADER}{next_id}\n")
                    for todo in todos.values():
                        title = "".join(
                            _ESCAPES.get(character, character) for character in todo.title
                        )
                        file.write(f"{todo.id}\t{int(todo.done)}\t{title}\n")
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temporary, self._path)
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
        except (OSError, UnicodeError) as error:
            raise StorageError("Cannot write todo file") from error

    def list_all(self) -> list[Todo]:
        with self._lock:
            return list(self._read()[1].values())

    def get(self, todo_id: int) -> Todo | None:
        with self._lock:
            return self._read()[1].get(todo_id)

    def add(self, title: str) -> Todo:
        with self._lock:
            next_id, todos = self._read()
            todo = todos[next_id] = Todo(next_id, title, False)
            self._write(next_id + 1, todos)
            return todo

    def save(self, todo: Todo) -> bool:
        with self._lock:
            next_id, todos = self._read()
            if todo.id not in todos:
                return False
            todos[todo.id] = todo
            self._write(next_id, todos)
            return True

    def delete(self, todo_id: int) -> bool:
        with self._lock:
            next_id, todos = self._read()
            if todo_id not in todos:
                return False
            del todos[todo_id]
            self._write(next_id, todos)
            return True

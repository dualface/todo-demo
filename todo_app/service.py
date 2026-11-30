from threading import Lock
from unicodedata import category

from todo_app.domain import NotFoundError, Todo, ValidationError
from todo_app.repository import TodoRepository


def _normalize_title(title: str) -> str:
    if not isinstance(title, str):
        raise ValidationError("标题必须是字符串")
    title = title.strip()
    if not 1 <= len(title) <= 200:
        raise ValidationError("标题长度必须为 1 至 200 个字符")
    if any(category(character) in {"Cc", "Cs"} for character in title):
        raise ValidationError("标题不能包含控制字符或无效的 Unicode 字符")
    return title


class TodoService:
    def __init__(self, repository: TodoRepository):
        self._repository = repository
        self._update_lock = Lock()

    def list_todos(self) -> list[Todo]:
        return self._repository.list_all()

    def create_todo(self, title: str) -> Todo:
        return self._repository.add(_normalize_title(title))

    def update_todo(
        self, todo_id: int, *, title: str | None = None, done: bool | None = None
    ) -> Todo:
        if title is None and done is None:
            raise ValidationError("至少提供一个要更新的字段")
        if done is not None and not isinstance(done, bool):
            raise ValidationError("完成状态必须是布尔值")
        if title is not None:
            title = _normalize_title(title)

        # A partial update must not overwrite another update to a different field.
        with self._update_lock:
            current = self._repository.get(todo_id)
            if current is not None:
                updated = Todo(
                    todo_id,
                    current.title if title is None else title,
                    current.done if done is None else done,
                )
                if self._repository.save(updated):
                    return updated
        raise NotFoundError("该待办已不存在")

    def delete_todo(self, todo_id: int) -> None:
        if not self._repository.delete(todo_id):
            raise NotFoundError("该待办已不存在")

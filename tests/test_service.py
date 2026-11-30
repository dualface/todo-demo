import pytest

from todo_app.domain import NotFoundError, Todo, ValidationError
from todo_app.service import TodoService


class MemoryRepository:
    def __init__(self):
        self.todo = None

    def list_all(self):
        return [self.todo] if self.todo is not None else []

    def add(self, title):
        self.todo = Todo(1, title, False)
        return self.todo

    def get(self, todo_id):
        return self.todo if self.todo is not None and self.todo.id == todo_id else None

    def save(self, todo):
        if self.get(todo.id) is None:
            return False
        self.todo = todo
        return True

    def delete(self, todo_id):
        if self.get(todo_id) is None:
            return False
        self.todo = None
        return True


@pytest.fixture
def service():
    return TodoService(MemoryRepository())


def test_service_normalizes_and_updates_only_provided_fields(service):
    title = "🙂" * 200
    assert service.create_todo(f" {title} ") == Todo(1, title, False)
    assert service.update_todo(1, done=True) == Todo(1, title, True)
    assert service.update_todo(1, title=" 新标题 ") == Todo(1, "新标题", True)
    assert service.list_todos() == [Todo(1, "新标题", True)]
    service.delete_todo(1)
    assert service.list_todos() == []


@pytest.mark.parametrize("title", [None, 1, "   ", "x" * 201, "a\x00b", "\ud800"])
def test_create_rejects_invalid_titles(service, title):
    with pytest.raises(ValidationError):
        service.create_todo(title)
    assert service.list_todos() == []


@pytest.mark.parametrize("patch", [{}, {"done": 0}, {"done": 1}, {"title": "\t"}])
def test_update_rejects_invalid_fields_without_saving(service, patch):
    todo = service.create_todo("原始标题")
    with pytest.raises(ValidationError):
        service.update_todo(todo.id, **patch)
    assert service.list_todos() == [todo]


def test_missing_records_raises_not_found(service):
    with pytest.raises(NotFoundError):
        service.update_todo(1, done=True)
    with pytest.raises(NotFoundError):
        service.delete_todo(1)

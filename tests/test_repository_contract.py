import pytest
from conftest import REPOSITORY_FACTORIES

from todo_app.domain import Todo


@pytest.mark.parametrize(
    "factory", [pytest.param(factory, id=name) for name, factory in REPOSITORY_FACTORIES]
)
def test_repository_contract(factory, data_dir):
    repository = factory(data_dir)
    assert repository.list_all() == []
    assert repository.get(42) is None
    assert not repository.save(Todo(42, "missing", True))
    assert not repository.delete(42)

    first = repository.add("买牛奶")
    second = repository.add("买水果")
    assert first == Todo(1, "买牛奶", False)
    assert second == Todo(2, "买水果", False)
    assert repository.get(second.id) == second

    updated = Todo(first.id, "买咖啡", True)
    assert repository.save(updated)
    assert repository.list_all() == [updated, second]
    assert repository.delete(second.id)
    assert repository.get(second.id) is None

    reopened = factory(data_dir)
    assert reopened.add("买面包") == Todo(3, "买面包", False)
    assert reopened.list_all() == [updated, Todo(3, "买面包", False)]

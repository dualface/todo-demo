import sys

import pytest

from todo_app import main
from todo_app.storage.text_repo import TextTodoRepository


@pytest.fixture
def startup(data_dir, monkeypatch):
    monkeypatch.setenv("TODO_DATA_DIR", str(data_dir))
    monkeypatch.setattr(sys, "argv", ["todo_app.main", "--port", "0"])
    make_server = main.make_server

    def make_test_server(host, port, service, web_root):
        server = make_server(host, port, service, web_root)
        server.serve_forever = lambda: service.create_todo("新待办")
        return server

    monkeypatch.setattr(main, "make_server", make_test_server)


@pytest.mark.parametrize("legacy_file", [False, True])
def test_defaults_to_sqlite(startup, data_dir, legacy_file, monkeypatch, capsys):
    monkeypatch.delenv("TODO_STORAGE", raising=False)
    text_file = data_dir / "todos.txt"
    if legacy_file:
        TextTodoRepository(data_dir).add("旧待办")
        original = text_file.read_bytes()

    main.main()

    assert [todo.title for todo in main.build_repository("sqlite", data_dir).list_all()] == [
        "新待办"
    ]
    stderr = capsys.readouterr().err
    if legacy_file:
        assert text_file.read_bytes() == original
        assert len(stderr.splitlines()) == 1
        assert "先停止服务并运行" in stderr
        assert "todo_app.storage.migrate_text_to_sqlite" in stderr
    else:
        assert not text_file.exists()
        assert stderr == ""


def test_text_mode(startup, data_dir, monkeypatch):
    monkeypatch.setenv("TODO_STORAGE", "text")
    source = TextTodoRepository(data_dir)
    source.add("旧待办")
    main.main()
    assert [todo.title for todo in source.list_all()] == ["旧待办", "新待办"]
    assert not (data_dir / "todos.db").exists()


def test_reject_unknown_storage(startup, data_dir, monkeypatch, capsys):
    monkeypatch.setenv("TODO_STORAGE", "unknown")
    with pytest.raises(SystemExit) as error:
        main.main()
    assert error.value.code == 2
    assert "TODO_STORAGE" in capsys.readouterr().err
    assert not data_dir.exists()

from pathlib import Path
from threading import Thread

import pytest

from todo_app.api import make_server
from todo_app.service import TodoService
from todo_app.storage.sqlite_repo import SqliteTodoRepository
from todo_app.storage.text_repo import TextTodoRepository

REPOSITORY_FACTORIES = [("text", TextTodoRepository), ("sqlite", SqliteTodoRepository)]


@pytest.fixture
def data_dir(tmp_path):
    return tmp_path / "data"


@pytest.fixture
def server(data_dir):
    web_root = Path(__file__).resolve().parents[1] / "web"
    service = TodoService(TextTodoRepository(data_dir))
    with make_server("127.0.0.1", 0, service, web_root) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()

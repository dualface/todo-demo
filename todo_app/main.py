import argparse
import os
from pathlib import Path

from todo_app.api import make_server
from todo_app.repository import TodoRepository
from todo_app.service import TodoService
from todo_app.storage.text_repo import TextTodoRepository


def build_repository(storage: str, data_dir: Path) -> TodoRepository:
    if storage == "text":
        return TextTodoRepository(data_dir)
    raise ValueError("TODO_STORAGE 只支持 text")


def main() -> None:
    parser = argparse.ArgumentParser(description="启动待办事项服务")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    try:
        repository = build_repository(
            os.environ.get("TODO_STORAGE", "text"), Path(os.environ.get("TODO_DATA_DIR", "data"))
        )
    except ValueError as error:
        parser.error(str(error))

    web_root = Path(__file__).resolve().parent.parent / "web"
    with make_server(args.host, args.port, TodoService(repository), web_root) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

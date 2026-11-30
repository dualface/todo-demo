import argparse
import os
import sys
from pathlib import Path

from todo_app.api import make_server
from todo_app.repository import StorageError, TodoRepository
from todo_app.service import TodoService
from todo_app.storage.sqlite_repo import SqliteTodoRepository
from todo_app.storage.text_repo import TextTodoRepository


def build_repository(storage: str, data_dir: Path) -> TodoRepository:
    if storage == "text":
        return TextTodoRepository(data_dir)
    if storage == "sqlite":
        return SqliteTodoRepository(data_dir)
    raise ValueError("TODO_STORAGE 只支持 text 或 sqlite")


def main() -> None:
    parser = argparse.ArgumentParser(description="启动待办事项服务")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    storage = os.environ.get("TODO_STORAGE", "sqlite")
    data_dir = Path(os.environ.get("TODO_DATA_DIR", "data"))
    if (
        storage == "sqlite"
        and (data_dir / "todos.txt").exists()
        and not (data_dir / "todos.db").exists()
    ):
        print(
            "发现 todos.txt，请先停止服务并运行 "
            "uv run python -m todo_app.storage.migrate_text_to_sqlite --data-dir <目录>"
            " 再启动服务。",
            file=sys.stderr,
        )
    try:
        repository = build_repository(storage, data_dir)
    except (ValueError, StorageError) as error:
        parser.error(str(error))

    web_root = Path(__file__).resolve().parent.parent / "web"
    with make_server(args.host, args.port, TodoService(repository), web_root) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

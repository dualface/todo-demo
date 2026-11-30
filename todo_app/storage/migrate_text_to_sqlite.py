import argparse
import re
import sys
from pathlib import Path

from todo_app.repository import StorageError
from todo_app.storage.sqlite_repo import SqliteTodoRepository
from todo_app.storage.text_repo import TextTodoRepository


def main() -> int:
    parser = argparse.ArgumentParser(description="将纯文本待办迁移到 SQLite")
    parser.add_argument("--data-dir", type=Path, required=True)
    data_dir = parser.parse_args().data_dir
    source = data_dir / "todos.txt"
    try:
        if not source.exists():
            raise StorageError("找不到 todos.txt")
        todos = TextTodoRepository(data_dir).list_all()
        with source.open(encoding="utf-8", newline="") as file:
            header = re.fullmatch(r"#todo-text v1 next_id=([1-9][0-9]*)\n?", file.readline())
        if header is None:
            raise StorageError("todos.txt 的首行格式无效")
        next_id = int(header[1])
        SqliteTodoRepository(data_dir).import_todos(todos, next_id)
    except (StorageError, OSError, ValueError) as error:
        print(f"迁移失败：{error}", file=sys.stderr)
        return 1

    print(f"已导入 {len(todos)} 条待办")
    return 0


if __name__ == "__main__":
    sys.exit(main())

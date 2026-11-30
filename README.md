# Todo Demo

一个待办事项应用示例。基础界面用原生 HTML、CSS 和 JavaScript 实现，无需前端构建。

## 安装与检查

需要 Python 3.12 或更高版本、uv 和 Node.js 22 或更高版本。

在仓库根目录运行以下命令。

```bash
uv sync
./scripts/check.sh
```

检查脚本依次运行 Ruff lint、Ruff 格式检查、pytest 和 Node.js 前端测试，任一检查失败时以非零状态退出。

## 启动应用

在仓库根目录运行以下命令，然后打开 <http://127.0.0.1:8000/>。服务默认只监听 `127.0.0.1`。

```bash
uv run python -m todo_app.main --port 8000
```

HTTP 请求须带唯一的 `Host`。默认接受 `127.0.0.1:8000` 和 `localhost:8000`。自定义监听时，请使用配置的主机名或实际绑定的 IP 及端口。HTML 页面禁止被其他页面嵌入。服务同时处理至多 32 个连接，每个连接须在进入 HTTP 处理后的 10 秒内读完请求头和请求体。

可以新增、勾选、编辑、删除和筛选待办。默认模式会把修改写入文件，刷新页面或重启服务不会清空列表。打开 <http://127.0.0.1:8000/?store=memory> 可以使用不请求 API 的内存模式，刷新页面会清空该模式的列表。

环境变量 `TODO_DATA_DIR` 指定存储目录，默认是相对当前工作目录的 `data`。`TODO_STORAGE` 默认为 `sqlite`，使用 `<TODO_DATA_DIR>/todos.db`。设置 `TODO_STORAGE=text` 则读写同目录下的 `todos.txt`。

`<TODO_DATA_DIR>/todos.txt` 为 UTF-8 纯文本，使用 LF 换行。首行为 `#todo-text v1 next_id=<N>`，`N` 是下一次分配的 ID。其余行按 ID 升序排列，格式为 `<id>\t<0|1>\t<转义后的标题>`，字段之间是真正的制表符。标题中的反斜杠、制表符、换行和回车分别转义为 `\\`、`\t`、`\n` 和 `\r`。服务支持同一进程内的并发请求，不支持多个服务进程同时写同一数据目录。

### 从纯文本升级到 SQLite

先停止服务 → 运行迁移命令 → 再启动服务。`<目录>` 请替换为原来存放 `todos.txt` 的目录，默认是 `data`。

```bash
uv run python -m todo_app.storage.migrate_text_to_sqlite --data-dir <目录>
```

迁移会保留旧待办的 ID、标题和完成状态，不修改或删除 `todos.txt`。如果 `todos.db` 已有待办或已记录历史 ID，即使列表现已清空，命令也会拒绝导入。迁移成功后，使用同一数据目录以默认模式启动服务。

如需回滚，先停服，再设置 `TODO_STORAGE=text` 启动。迁移后新写入的数据只在 `todos.db` 中，回滚到纯文本时看不到这些数据。

## HTTP 接口

单条待办采用 `{"id": 1, "title": "买牛奶", "done": false}` 格式。ID 从 1 开始递增，删除后不复用。POST 和 PATCH 需要 `Content-Length` 和 `Content-Type: application/json`，请求体不得超过 65536 字节。标题去掉首尾空白后须为 1–200 个 Unicode 字符，且不能包含控制字符。

| 请求 | 成功响应 |
| --- | --- |
| `GET /api/todos` | `200`，按 ID 升序返回数组 |
| `POST /api/todos`，提供 `title` | `201`，返回新待办 |
| `PATCH /api/todos/{id}`，提供 `title` 或 `done` 或两者 | `200`，返回更新后的待办 |
| `DELETE /api/todos/{id}` | `204`，无响应体 |

错误采用 `{"error":{"code":"validation","message":"说明"}}` 格式。错误码包括 `bad_request`（400）、`length_required`（411）、`payload_too_large`（413）、`unsupported_media_type`（415）、`not_found`（404）、`method_not_allowed`（405）、`validation`（422）和 `internal`（500）。

## 分层与仓储接口

`todo_app/main.py` 组装 HTTP 表现层 `api.py`、逻辑层 `domain.py` 与 `service.py`、数据层接口 `repository.py` 及 SQLite 和纯文本仓储。`TodoRepository` 定义以下方法。

| 方法 | 约定 |
| --- | --- |
| `list_all()` | 返回按 ID 升序排列的 `Todo` 列表 |
| `get(todo_id)` | 返回对应的 `Todo`，不存在时返回 `None` |
| `add(title)` | 分配新 ID，返回未完成的 `Todo` |
| `save(todo)` | 覆盖同 ID 待办并返回 `True`，不存在时返回 `False` |
| `delete(todo_id)` | 删除同 ID 待办并返回 `True`，不存在时返回 `False` |

仓储负责并发安全和数据完整性，文件损坏或读写失败时抛出 `StorageError`。业务校验由 service 负责。

前端表现层（`web/index.html`、`web/css/`、`web/js/view.js`）、纯逻辑层（`web/js/todo-logic.js`）与数据层（`web/js/store-api.js`、`web/js/store-memory.js`）由 `web/js/app.js` 组装。数据层的 `list()`、`create(title)`、`update(id, patch)` 和 `remove(id)` 都返回 Promise。`list()` 按 ID 升序返回待办，`create()` 和 `update()` 返回单条待办，`remove()` 不返回数据。待办包含 `id`（数字）、`title`（字符串）和 `done`（布尔值）。失败时拒绝一个带 `code` 属性的 `Error`，取值为 `validation`、`not_found` 或 `unavailable`。

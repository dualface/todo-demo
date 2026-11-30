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

## 纯前端预览

在仓库根目录运行：

```bash
uv run python -m http.server -d web 8000
```

在浏览器打开 <http://127.0.0.1:8000/>。可以新增、勾选、编辑、删除和筛选待办。刷新页面会清空列表。

前端的表现层（`web/index.html`、`web/css/`、`web/js/view.js`）、纯逻辑层（`web/js/todo-logic.js`）与数据层（`web/js/store-memory.js`）由 `web/js/app.js` 组装。数据层的 `list()`、`create(title)`、`update(id, patch)` 和 `remove(id)` 都返回 Promise。`list()` 按 ID 升序返回待办，`create()` 和 `update()` 返回单条待办，`remove()` 不返回数据。待办包含 `id`（数字）、`title`（字符串）和 `done`（布尔值）。失败时拒绝一个带 `code` 属性的 `Error`，取值为 `validation`、`not_found` 或 `unavailable`。

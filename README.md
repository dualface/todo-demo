# Todo Demo

一个待办事项应用示例，当前提供 Python 项目脚手架和统一检查入口。

## 安装与检查

需要 Python 3.12 或更高版本和 uv。存在 `web/tests/` 时，还需要 Node.js 22 或更高版本来运行前端测试。

在仓库根目录运行以下命令。

```bash
uv sync
./scripts/check.sh
```

检查脚本依次运行 Ruff lint、Ruff 格式检查和 pytest。没有 `web/tests/` 时跳过前端测试，任一检查失败时以非零状态退出。

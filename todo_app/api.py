import json
import re
import traceback
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from todo_app.domain import NotFoundError, ValidationError
from todo_app.service import TodoService

_TODOS = "/api/todos"
_TODO_ITEM = re.compile(r"/api/todos/([1-9][0-9]*)")
_MAX_BODY_BYTES = 65536
_CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".ico": "image/x-icon",
}


class _RequestError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code


def _reject_constant(value: str) -> None:
    raise ValueError(f"Invalid JSON constant: {value}")


class _TodoHTTPServer(ThreadingHTTPServer):
    service: TodoService
    web_root: Path


class _Handler(BaseHTTPRequestHandler):
    server: _TodoHTTPServer

    def _send(
        self,
        status: int,
        body: bytes = b"",
        content_type: str | None = None,
        *,
        allow: str | None = None,
    ) -> None:
        self.send_response(status)
        if allow is not None:
            self.send_header("Allow", allow)
        if status != 204:
            self.send_header("Content-Length", str(len(body)))
        if content_type is not None:
            self.send_header("Content-Type", content_type)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD" and body:
            self.wfile.write(body)

    def _json(self, status: int, data: object, *, allow: str | None = None) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send(status, body, "application/json; charset=utf-8", allow=allow)

    def _error(self, status: int, code: str, message: str, *, allow: str | None = None) -> None:
        self._json(status, {"error": {"code": code, "message": message}}, allow=allow)

    def _not_allowed(self, allow: str) -> None:
        self._error(405, "method_not_allowed", "不支持此请求方法", allow=allow)

    def _read_object(self, fields: set[str]) -> dict:
        lengths = self.headers.get_all("Content-Length", [])
        if not lengths:
            raise _RequestError(411, "length_required", "缺少 Content-Length")
        if len(lengths) != 1 or not re.fullmatch(r"[0-9]+", lengths[0]):
            raise _RequestError(400, "bad_request", "Content-Length 无效")
        digits = lengths[0].lstrip("0") or "0"
        length = int(digits) if len(digits) <= len(str(_MAX_BODY_BYTES)) else _MAX_BODY_BYTES + 1
        if length > _MAX_BODY_BYTES:
            raise _RequestError(413, "payload_too_large", "请求体不能超过 65536 字节")
        if "Transfer-Encoding" in self.headers:
            raise _RequestError(400, "bad_request", "不支持 Transfer-Encoding")
        media_type = self.headers.get("Content-Type", "").partition(";")[0].strip().lower()
        if media_type != "application/json":
            raise _RequestError(415, "unsupported_media_type", "请求体必须为 application/json")
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                raise ValueError("Incomplete body")
            data = json.loads(body.decode("utf-8"), parse_constant=_reject_constant)
            if not isinstance(data, dict):
                raise ValueError("Expected object")
        except (ValueError, RecursionError) as error:
            raise _RequestError(400, "bad_request", "请求体必须是有效的 JSON 对象") from error
        if data.keys() - fields:
            raise ValidationError("请求包含不支持的字段")
        return data

    def _api(self, path: str) -> None:
        service = self.server.service
        if path == _TODOS:
            if self.command == "GET":
                self._json(200, [asdict(todo) for todo in service.list_todos()])
            elif self.command == "POST":
                data = self._read_object({"title"})
                self._json(201, asdict(service.create_todo(data.get("title"))))
            else:
                self._not_allowed("GET, POST")
            return

        match = _TODO_ITEM.fullmatch(path)
        if match is None:
            raise NotFoundError("未找到资源")
        try:
            todo_id = int(match[1])
        except ValueError:
            raise NotFoundError("未找到资源") from None
        if self.command == "PATCH":
            data = self._read_object({"title", "done"})
            if any(value is None for value in data.values()):
                raise ValidationError("更新字段不能为 null")
            self._json(200, asdict(service.update_todo(todo_id, **data)))
        elif self.command == "DELETE":
            service.delete_todo(todo_id)
            self._send(204)
        else:
            self._not_allowed("PATCH, DELETE")

    def _static(self, path: str) -> None:
        relative = unquote(path).lstrip("/") or "index.html"
        if "\x00" in relative or any(part.startswith(".") for part in relative.split("/")):
            raise NotFoundError("未找到文件")
        root = self.server.web_root
        try:
            file = (root / relative).resolve()
            if not file.is_relative_to(root) or not file.is_file():
                raise NotFoundError("未找到文件")
            content = file.read_bytes()
        except (FileNotFoundError, NotADirectoryError, RuntimeError):
            raise NotFoundError("未找到文件") from None
        content_type = _CONTENT_TYPES.get(file.suffix, "application/octet-stream")
        self._send(200, content, content_type)

    def _dispatch(self) -> None:
        try:
            try:
                path = urlsplit(self.path).path
            except ValueError as error:
                raise _RequestError(400, "bad_request", "请求路径无效") from error
            if path == "/api" or path.startswith("/api/"):
                self._api(path)
            elif self.command in {"GET", "HEAD"}:
                self._static(path)
            else:
                self._not_allowed("GET, HEAD")
        except _RequestError as error:
            self._error(error.status, error.code, str(error))
        except ValidationError as error:
            self._error(422, "validation", error.message)
        except NotFoundError as error:
            self._error(404, "not_found", str(error))
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True
        except Exception as error:
            self.log_error(
                "%s\n%s", type(error).__name__, "".join(traceback.format_tb(error.__traceback__))
            )
            self._error(500, "internal", "服务暂时无法处理请求")

    do_GET = do_HEAD = do_POST = do_PATCH = do_DELETE = do_PUT = do_OPTIONS = _dispatch

    def send_error(self, code, message=None, explain=None) -> None:
        if code == HTTPStatus.NOT_IMPLEMENTED:
            self._dispatch()
            return
        self.close_connection = True
        self._error(code, "bad_request", "HTTP 请求无效")


def make_server(host: str, port: int, service: TodoService, web_root: Path) -> ThreadingHTTPServer:
    root = web_root.resolve()
    server = _TodoHTTPServer((host, port), _Handler)
    server.service = service
    server.web_root = root
    return server

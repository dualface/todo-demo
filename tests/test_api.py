import json
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from urllib.request import urlopen

import pytest

from todo_app.api import make_server

_TODOS = "/api/todos"
_ITEM = f"{_TODOS}/1"
_JSON = {"Content-Type": "application/json"}


@pytest.fixture
def request_http(server):
    def send(method, path, body=None, headers=None):
        connection = HTTPConnection(*server.server_address, timeout=3)
        try:
            connection.putrequest(method, path)
            for name, value in (headers or {}).items():
                connection.putheader(name, value)
            if body is not None and "Content-Length" not in (headers or {}):
                connection.putheader("Content-Length", str(len(body)))
            connection.endheaders(body)
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    return send


def assert_error(response, status, code):
    actual_status, headers, content = response
    assert actual_status == status
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["Cache-Control"] == "no-store"
    payload = json.loads(content)
    assert set(payload) == {"error"}
    assert set(payload["error"]) == {"code", "message"}
    assert payload["error"]["code"] == code
    assert isinstance(payload["error"]["message"], str) and payload["error"]["message"]
    return payload["error"]["message"]


def test_todo_round_trip(server, request_http):
    host, port = server.server_address
    with urlopen(f"http://{host}:{port}{_TODOS}", timeout=3) as response:
        assert response.status == 200
        assert json.load(response) == []

    status, _, body = request_http("POST", _TODOS, '{"title":"买牛奶"}'.encode(), _JSON)
    assert status == 201
    assert json.loads(body) == {"id": 1, "title": "买牛奶", "done": False}

    status, _, body = request_http("PATCH", _ITEM, b'{"done":true}', _JSON)
    assert status == 200
    assert json.loads(body) == {"id": 1, "title": "买牛奶", "done": True}

    status, _, body = request_http("DELETE", _ITEM)
    assert (status, body) == (204, b"")
    status, _, body = request_http("POST", _TODOS, b'{"title":"after delete"}', _JSON)
    assert status == 201
    assert json.loads(body)["id"] == 2


@pytest.mark.parametrize(
    ("body", "headers", "status", "code"),
    [
        (None, _JSON, 411, "length_required"),
        (None, {**_JSON, "Content-Length": "65537"}, 413, "payload_too_large"),
        (None, {**_JSON, "Content-Length": "-1"}, 400, "bad_request"),
        (b'{"title":"x"}', {"Content-Type": "text/plain"}, 415, "unsupported_media_type"),
        (b"{", _JSON, 400, "bad_request"),
        (b"[]", _JSON, 400, "bad_request"),
        (b'{"title":"\xff"}', _JSON, 400, "bad_request"),
        (b'{"title":NaN}', _JSON, 400, "bad_request"),
        (b'{"title":"   "}', _JSON, 422, "validation"),
        (b'{"title":"x","done":true}', _JSON, 422, "validation"),
    ],
)
def test_post_errors(request_http, body, headers, status, code):
    assert_error(request_http("POST", _TODOS, body, headers), status, code)


def test_max_sized_json_request_is_accepted(request_http):
    body = b'{"title":"x"}'.ljust(65536)
    status, _, _ = request_http(
        "POST", _TODOS, body, {"Content-Type": "application/json; charset=utf-8"}
    )
    assert status == 201


@pytest.mark.parametrize("body", [b"{}", b'{"extra":true}', b'{"title":null,"done":true}'])
def test_patch_rejects_invalid_fields(request_http, body):
    assert_error(request_http("PATCH", _ITEM, body, _JSON), 422, "validation")


def test_concurrent_partial_updates_keep_both_fields(request_http):
    request_http("POST", _TODOS, b'{"title":"first"}', _JSON)
    with ThreadPoolExecutor(max_workers=2) as pool:
        responses = pool.map(
            lambda body: request_http("PATCH", _ITEM, body, _JSON),
            [b'{"title":"updated"}', b'{"done":true}'],
        )
        assert [response[0] for response in responses] == [200, 200]
    _, _, body = request_http("GET", _TODOS)
    assert json.loads(body) == [{"id": 1, "title": "updated", "done": True}]


@pytest.mark.parametrize(
    ("method", "path", "body", "status", "code"),
    [
        ("PATCH", _ITEM, b'{"done":true}', 404, "not_found"),
        ("DELETE", _ITEM, None, 404, "not_found"),
        ("DELETE", f"{_TODOS}/0", None, 404, "not_found"),
        ("GET", "/api/other", None, 404, "not_found"),
        ("PUT", _TODOS, None, 405, "method_not_allowed"),
        ("PROPFIND", _ITEM, None, 405, "method_not_allowed"),
        ("OPTIONS", _TODOS, None, 405, "method_not_allowed"),
    ],
)
def test_routing_errors(request_http, method, path, body, status, code):
    response = request_http(method, path, body, _JSON)
    assert_error(response, status, code)
    assert "Access-Control-Allow-Origin" not in response[1]


def test_storage_error_hides_internal_details(data_dir, request_http):
    data_dir.mkdir()
    (data_dir / "todos.txt").write_text("invalid header", encoding="utf-8")
    message = assert_error(request_http("GET", _TODOS), 500, "internal")
    assert message == "服务暂时无法处理请求"


def test_static_files_with_query_and_head(server, request_http):
    expected = (server.web_root / "index.html").read_bytes()
    status, headers, content = request_http("GET", "/?store=memory")
    assert (status, content) == (200, expected)
    assert headers["Content-Type"] == "text/html; charset=utf-8"
    assert headers["Content-Security-Policy"] == "frame-ancestors 'none'"
    status, headers, content = request_http("HEAD", "/js/store-api.js")
    assert (status, content) == (200, b"")
    assert headers["Content-Type"] == "text/javascript; charset=utf-8"
    assert int(headers["Content-Length"]) == (server.web_root / "js/store-api.js").stat().st_size


@pytest.mark.parametrize("path", ["/../pyproject.toml", "/%2e%2e/pyproject.toml", "/.hidden"])
def test_static_path_boundary(request_http, path):
    assert_error(request_http("GET", path), 404, "not_found")


def test_static_symlink_cannot_leave_web_root(tmp_path):
    root = tmp_path / "web"
    root.mkdir()
    private = tmp_path / "private.txt"
    private.write_text("private", encoding="utf-8")
    (root / "public.txt").symlink_to(private)
    with make_server("127.0.0.1", 0, None, root) as server:
        connection = HTTPConnection(*server.server_address, timeout=3)
        try:
            connection.request("GET", "/public.txt")
            server.handle_request()
            response = connection.getresponse()
            assert_error((response.status, response.headers, response.read()), 404, "not_found")
        finally:
            connection.close()

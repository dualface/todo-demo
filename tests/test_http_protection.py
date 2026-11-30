import socket
from email.message import Message
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock, sentinel

import pytest

from todo_app import api


def make_handler(server):
    handler = object.__new__(api._Handler)
    handler.server = server
    handler.request_version = "HTTP/1.1"
    handler.headers = Message()
    handler.close_connection = False
    handler._read_deadline = float("inf")
    return handler


@pytest.mark.parametrize(
    ("hosts", "accepted"),
    [
        (["127.0.0.1:{port}"], True),
        (["LOCALHOST:{port}"], True),
        ([], False),
        (["localhost:{port}", "localhost:{port}"], False),
        (["unconfigured.invalid:{port}"], False),
        (["127.0.0.1"], False),
    ],
)
def test_host_gate_checks_parsed_headers_without_network(server, monkeypatch, hosts, accepted):
    handler = make_handler(server)
    for host in hosts:
        handler.headers["Host"] = host.format(port=server.server_port)
    handler._error = Mock()
    monkeypatch.setattr(BaseHTTPRequestHandler, "parse_request", lambda _handler: True)

    assert handler.parse_request() is accepted
    if accepted:
        handler._error.assert_not_called()
    else:
        assert handler.close_connection
        assert handler._error.call_args.args[:2] == (400, "bad_request")


def test_read_timer_interrupts_input_and_is_cleaned_up(monkeypatch):
    handler = make_handler(None)
    handler.connection = Mock()
    timer = Mock()
    make_timer = Mock(return_value=timer)
    monkeypatch.setattr(api, "Timer", make_timer)
    monkeypatch.setattr(api, "monotonic", lambda: 100)
    monkeypatch.setattr(BaseHTTPRequestHandler, "handle", lambda _: make_timer.call_args.args[1]())

    handler.handle()

    assert handler._read_deadline == 100 + handler.timeout
    make_timer.assert_called_once_with(handler.timeout, handler._stop_reading)
    timer.start.assert_called_once_with()
    handler.connection.shutdown.assert_called_once_with(socket.SHUT_RD)
    timer.cancel.assert_called_once_with()
    timer.join.assert_called_once_with()


def test_headers_finishing_at_deadline_cannot_dispatch(monkeypatch):
    handler = make_handler(SimpleNamespace(allowed_hosts={"localhost:8000"}))
    handler.headers["Host"] = "localhost:8000"
    handler._read_deadline = 100
    monkeypatch.setattr(api, "monotonic", lambda: 100)
    monkeypatch.setattr(BaseHTTPRequestHandler, "parse_request", lambda _handler: True)

    assert not handler.parse_request()
    assert handler.close_connection


def test_body_finishing_at_deadline_cannot_write(monkeypatch):
    service = Mock()
    handler = make_handler(SimpleNamespace(service=service))
    body = b'{"title": "a normal todo"}'
    handler.command = "POST"
    handler.path = "/api/todos"
    handler.headers["Content-Type"] = "application/json"
    handler.headers["Content-Length"] = str(len(body))
    handler.rfile = BytesIO(body)
    handler._read_deadline = 100
    monkeypatch.setattr(api, "monotonic", lambda: 100)

    handler._dispatch()

    assert handler.close_connection
    assert service.mock_calls == []


def test_connection_cap_precedes_thread_creation_and_recycles_slots(tmp_path, monkeypatch):
    start_thread = Mock(side_effect=[RuntimeError("thread unavailable"), None, None])
    finish_thread = Mock()
    monkeypatch.setattr(api, "_MAX_CONNECTIONS", 1)
    monkeypatch.setattr(ThreadingHTTPServer, "process_request", start_thread)
    monkeypatch.setattr(ThreadingHTTPServer, "process_request_thread", finish_thread)

    with api.make_server("127.0.0.1", 0, None, tmp_path) as server:
        server.shutdown_request = Mock()
        with pytest.raises(RuntimeError, match="thread unavailable"):
            server.process_request(sentinel.first, sentinel.address)
        server.process_request(sentinel.first, sentinel.address)
        server.process_request(sentinel.second, sentinel.address)
        assert start_thread.call_count == 2
        server.shutdown_request.assert_called_once_with(sentinel.second)

        server.process_request_thread(sentinel.first, sentinel.address)
        finish_thread.assert_called_once_with(sentinel.first, sentinel.address)
        server.process_request(sentinel.second, sentinel.address)
        assert start_thread.call_count == 3
        start_thread.assert_called_with(sentinel.second, sentinel.address)

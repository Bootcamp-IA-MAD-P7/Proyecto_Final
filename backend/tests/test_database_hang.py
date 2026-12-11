"""A database that stops answering without closing its connections (a lost or paused host)."""

import json
import socket
import threading
import time
from concurrent.futures import Future
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.exc import OperationalError

from app import main
from app.db import is_database_unavailable, make_engine
from app.logs import JsonFormatter
from app.main import create_app
from tests.conftest import SETTINGS
from tests.test_routes import TEACHER, assert_error

ANSWER_TIMEOUT = 1
BOUNDED_SECONDS = 8
"""ANSWER_TIMEOUT, the 3 seconds of a new connection and a margin for a busy computer."""


class HangingProxy:
    """TCP proxy in front of PostgreSQL that can stop forwarding and keep every socket open."""

    def __init__(self, host: str, port: int) -> None:
        self._target = (host, port)
        self._forwarding = threading.Event()
        self._forwarding.set()
        self._sockets: list[socket.socket] = []
        self._listener = socket.create_server(("127.0.0.1", 0))
        self.port = self._listener.getsockname()[1]
        threading.Thread(target=self._accept, daemon=True).start()

    def hang(self) -> None:
        self._forwarding.clear()

    def resume(self) -> None:
        self._forwarding.set()

    def close(self) -> None:
        self.resume()
        for open_socket in [self._listener, *self._sockets]:
            open_socket.close()

    def _accept(self) -> None:
        while True:
            try:
                client, _ = self._listener.accept()
                server = socket.create_connection(self._target)
            except OSError:
                return
            self._sockets += [client, server]
            for source, target in ((client, server), (server, client)):
                threading.Thread(target=self._forward, args=(source, target), daemon=True).start()

    def _forward(self, source: socket.socket, target: socket.socket) -> None:
        try:
            while data := source.recv(65536):
                self._forwarding.wait()
                target.sendall(data)
            target.shutdown(socket.SHUT_WR)
        except OSError:
            pass  # One of the sides closed the connection.


@pytest.fixture
def proxy(pg):
    proxy = HangingProxy(pg.url.host, pg.url.port or 5432)
    yield proxy
    proxy.close()


@pytest.fixture
def settings(pg, proxy):
    url = pg.url.set(host="127.0.0.1", port=proxy.port)
    return replace(SETTINGS, database_url=url.render_as_string(hide_password=False))


@pytest.fixture
def client(settings, proxy, monkeypatch):
    """The api as it starts in production, with a shorter limit and a connection already open."""
    monkeypatch.setattr(main, "DATABASE_ANSWER_TIMEOUT_SECONDS", ANSWER_TIMEOUT)
    app = create_app(settings)
    client = TestClient(app)
    assert client.get("/ready").status_code == 200
    yield client
    proxy.resume()
    app.state.engine.dispose()


def in_time(request):
    """Response of the request, which fails the test instead of blocking it if it never comes."""
    answer = Future()

    def run():
        try:
            answer.set_result(request())
        except BaseException as error:
            answer.set_exception(error)

    threading.Thread(target=run, daemon=True).start()
    return answer.result(BOUNDED_SECONDS)


def get_job(client):
    return in_time(lambda: client.get("/v1/jobs/job-1", headers=TEACHER))


def test_a_request_gets_a_retryable_503_and_is_logged(client, proxy, caplog):
    proxy.hang()

    body = assert_error(get_job(client), 503, "service_unavailable", True)

    [entry] = [
        json.loads(JsonFormatter("api").format(record))
        for record in caplog.records
        if record.name.startswith("app.api")
    ]
    assert (entry["level"], entry["request_id"]) == ("warning", body["request_id"])
    assert entry["error_type"] == "OperationalError"


def test_a_database_that_hangs_in_the_middle_of_a_request_gets_a_503(client, proxy):
    # The check of the connection passes and the query of the request is the one that waits.
    @event.listens_for(client.app.state.engine, "before_cursor_execute")
    def hang(*_):
        proxy.hang()

    assert_error(get_job(client), 503, "service_unavailable", True)


def test_ready_answers_503(client, proxy):
    proxy.hang()

    response = in_time(lambda: client.get("/ready"))

    assert response.status_code == 503
    assert response.json()["dependencies"] == {"database": "unavailable"}


def test_the_api_recovers_when_the_database_answers_again(client, proxy):
    proxy.hang()
    assert_error(get_job(client), 503, "service_unavailable", True)

    proxy.resume()

    assert_error(get_job(client), 404, "resource_not_available")


def test_a_database_that_hangs_on_commit_fails_in_time(client, proxy):
    engine = client.app.state.engine

    def write():
        with engine.begin() as connection:
            connection.execute(text("SELECT 1"))
            proxy.hang()

    with pytest.raises(OperationalError) as error:
        in_time(write)
    assert is_database_unavailable(error.value)


def test_a_query_shorter_than_the_limit_ends_and_a_longer_one_loses_its_connection(pg):
    engine = make_engine(pg.url.render_as_string(hide_password=False), answer_timeout=2)
    try:
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 1 FROM pg_sleep(1)")).scalar() == 1
            started = time.monotonic()
            with pytest.raises(OperationalError) as error:
                connection.execute(text("SELECT 1 FROM pg_sleep(5)"))
            assert time.monotonic() - started < 4
            # A late answer must never reach the next request.
            assert error.value.connection_invalidated
        with engine.connect() as connection:
            assert connection.execute(text("SELECT 2")).scalar() == 2
    finally:
        engine.dispose()

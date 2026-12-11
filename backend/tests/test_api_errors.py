"""Errors of the service: a database that is down, and finding each one by its request_id."""

import json
import logging

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.exc import DBAPIError, IntegrityError, InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from app.db import make_engine
from app.jobs import InMemoryJobStore
from app.logs import JsonFormatter
from app.main import create_app
from tests.conftest import SETTINGS, load_fixture
from tests.test_routes import TEACHER, assert_error, submit

PRIVATE = "Marta said hello"
"""Stands for the names and texts that the message of a database error can carry."""


@pytest.fixture
def down():
    """Engine of a database that refuses the connections."""
    engine = make_engine("postgresql+psycopg://secret-user:secret-pass@127.0.0.1:1/nowhere")
    yield engine
    engine.dispose()


def failing_client(error: Exception) -> TestClient:
    class FailingStore(InMemoryJobStore):
        def get_job(self, job_id):
            raise error

    return TestClient(create_app(SETTINGS, store=FailingStore()), raise_server_exceptions=False)


def get_job(client: TestClient):
    return client.get("/v1/jobs/job-demo-01", headers=TEACHER)


def api_logs(caplog) -> list[dict]:
    return [
        json.loads(JsonFormatter("api").format(record))
        for record in caplog.records
        if record.name.startswith("app.api")
    ]


# --- The database is down ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path", "body"),
    [
        ("GET", "/v1/classes", None),
        ("GET", "/v1/classes/class-1", None),
        ("GET", "/v1/jobs/job-1", None),
        ("GET", "/v1/classes/class-1/result", None),
        ("PATCH", "/v1/classes/class-1/review", {}),
        ("POST", "/v1/classes/class-1/approve", {"expected_result_version": 1}),
    ],
)
def test_every_route_answers_a_retryable_503_without_the_database(down, method, path, body):
    client = TestClient(create_app(SETTINGS, engine=down))

    response = client.request(method, path, json=body, headers=TEACHER)

    assert_error(response, 503, "service_unavailable", True)
    assert "secret" not in response.text


def test_a_submission_without_the_database_keeps_no_audio(down, audio_storage, probe):
    client = TestClient(create_app(SETTINGS, engine=down, storage=audio_storage, probe=probe))

    response = submit(client, load_fixture("valid/class-metadata.json"), headers=TEACHER)

    assert_error(response, 503, "service_unavailable", True)
    assert audio_storage.list() == []


@pytest.mark.parametrize(
    "error",
    [
        OperationalError("SELECT 1", {}, Exception("server closed the connection")),
        InterfaceError("SELECT 1", {}, Exception("the connection is closed")),
        DBAPIError("SELECT 1", {}, Exception("lost"), connection_invalidated=True),
        PoolTimeoutError("no free connection"),
    ],
)
def test_errors_of_the_connection_are_retryable(error):
    assert_error(get_job(failing_client(error)), 503, "service_unavailable", True)


@pytest.mark.parametrize(
    "error",
    [
        IntegrityError("INSERT", {"display_name": PRIVATE}, Exception(PRIVATE)),
        DBAPIError("SELECT 1", {}, Exception("wrong query")),
        RuntimeError(PRIVATE),
    ],
)
def test_any_other_error_is_internal(error):
    response = get_job(failing_client(error))

    assert_error(response, 500, "internal_error")
    assert PRIVATE not in response.text


def test_the_api_recovers_when_the_database_comes_back(pg):
    engine = make_engine(pg.url.render_as_string(hide_password=False))
    down = True

    @event.listens_for(engine, "do_connect")
    def refuse(*_):
        if down:
            raise psycopg.OperationalError("connection refused")

    client = TestClient(create_app(SETTINGS, engine=engine))
    try:
        assert_error(get_job(client), 503, "service_unavailable", True)
        down = False
        assert_error(get_job(client), 404, "resource_not_available")
    finally:
        engine.dispose()


# --- Finding an error by its request_id -------------------------------------------------------


def test_an_unexpected_error_is_logged_with_its_request_id_and_place(caplog):
    caplog.set_level(logging.INFO)

    body = assert_error(get_job(failing_client(RuntimeError(PRIVATE))), 500, "internal_error")

    [entry] = api_logs(caplog)
    assert entry["level"] == "error"
    assert entry["request_id"] == body["request_id"]
    assert (entry["method"], entry["route"], entry["status"]) == ("GET", "/v1/jobs/{job_id}", 500)
    assert (entry["error_code"], entry["error_type"]) == ("internal_error", "RuntimeError")
    assert any(place.startswith("app/api/routes.py:") for place in entry["trace"])
    assert "get_job" in entry["trace"][-1]


def test_a_database_that_is_down_is_logged_as_a_warning(down, caplog):
    caplog.set_level(logging.INFO)

    response = get_job(TestClient(create_app(SETTINGS, engine=down)))

    [entry] = api_logs(caplog)
    assert entry["level"] == "warning"
    assert entry["request_id"] == response.json()["request_id"]
    assert (entry["error_code"], entry["error_type"]) == ("service_unavailable", "OperationalError")


def test_a_service_without_a_configured_database_is_logged_too(caplog):
    response = get_job(TestClient(create_app(SETTINGS)))

    [entry] = api_logs(caplog)
    assert entry["request_id"] == response.json()["request_id"]
    assert (entry["error_code"], entry["status"]) == ("service_unavailable", 503)
    assert "get_store" in entry["trace"][-1]


def test_the_message_of_the_error_never_reaches_the_logs(caplog):
    caplog.set_level(logging.DEBUG)
    error = IntegrityError("INSERT", {"display_name": PRIVATE}, Exception(PRIVATE))

    # It does not reach the server either, which would print it with its trace.
    client = failing_client(error)
    client = TestClient(client.app, raise_server_exceptions=True)
    get_job(client)

    assert api_logs(caplog)
    assert PRIVATE not in caplog.text
    assert PRIVATE not in json.dumps(api_logs(caplog))
    assert TEACHER["Authorization"].split()[1] not in caplog.text


def test_an_error_of_the_client_is_not_logged(client, caplog):
    caplog.set_level(logging.INFO)

    assert_error(get_job(client), 404, "resource_not_available")

    assert api_logs(caplog) == []


def test_the_server_writes_these_logs_as_json_lines(capsys):
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    try:
        with TestClient(failing_client(RuntimeError(PRIVATE)).app) as client:
            body = get_job(client).json()
    finally:
        root.handlers[:] = handlers
        root.setLevel(level)

    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    [entry] = [line for line in lines if line.get("request_id") == body["request_id"]]
    assert entry["process"] == "api"

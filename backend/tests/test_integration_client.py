"""Example client of the integration guide (scripts/integration-client.py) against the real API."""

from __future__ import annotations

import importlib.util
import threading
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

from app.auth.principal import Principal, Role
from app.auth.tokens import verify_token
from app.inference.fake import FakePipeline
from app.worker import Worker
from tests.conftest import SETTINGS

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "integration-client.py"


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("integration_client", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sign(script, subject: str, role: str) -> str:
    return script.sign_token(
        SETTINGS.auth_secret, SETTINGS.auth_issuer, SETTINGS.auth_audience, subject, role
    )


@pytest.fixture
def send(client):
    """Sends the requests of the script to the API of the tests instead of the network."""

    def send(method, url, headers, body):
        response = client.request(method, url, headers=headers, content=body)
        return response.status_code, response.json()

    return send


def test_the_service_accepts_the_token_signed_by_hand(script):
    token = sign(script, "odoo-7", "teacher")

    assert verify_token(SETTINGS, token) == Principal("odoo-7", Role.TEACHER)


def test_completes_a_class_from_the_audio_to_the_student(script, send, store):
    worker = Worker(store, FakePipeline(), timedelta(hours=24))

    result = script.run(
        lambda subject, role: script.Client(
            "http://testserver", lambda: sign(script, subject, role), send
        ),
        audio=b"synthetic",
        external_id="odoo-class-1",
        teacher="odoo-7",
        student="odoo-8",
        sleep=lambda _: worker.run_once(),
    )

    assert result["result_version"] == 2
    assert result["analysis"]["general_summary"].startswith("[Revisado] ")
    assert result["transcript"]["speakers"][0]["participant_id"] == "odoo-7"
    assert result["publication"]["mode"] == "teacher_approved"


def test_a_wrong_secret_fails_before_sending_the_audio(script, send):
    methods: list[str] = []

    def recording(method, *rest):
        methods.append(method)
        return send(method, *rest)

    def client_of(subject, role):
        wrong = script.sign_token(
            "another-secret-with-enough-length-for-hs256",
            SETTINGS.auth_issuer,
            SETTINGS.auth_audience,
            subject,
            role,
        )
        return script.Client("http://testserver", lambda: wrong, recording)

    with pytest.raises(script.ApiError) as error:
        script.run(client_of, b"synthetic", "odoo-class-1", "odoo-7", "odoo-8")

    assert error.value.status == 401
    assert methods == ["GET"]


def test_repeats_a_retryable_error_and_gives_up_on_the_others(script):
    answers = [
        ConnectionRefusedError(),
        (503, {"error": {"code": "service_unavailable", "retryable": True}}),
        (502, {}),
        (200, {"state": "queued"}),
        (409, {"error": {"code": "result_version_conflict", "retryable": False}}),
    ]
    waits: list[float] = []

    def send(*_):
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return answer

    client = script.Client("http://testserver", lambda: "token", send, waits.append)

    assert client.call("GET", "/v1/jobs/job-1") == {"state": "queued"}
    assert waits == [2, 4, 8]
    with pytest.raises(script.ApiError) as error:
        client.call("GET", "/v1/jobs/job-1")
    assert error.value.code == "result_version_conflict"
    assert not answers


def test_repeats_an_unexpected_error_only_when_it_is_safe(script):
    calls: list[str] = []

    def send(method, *_):
        calls.append(method)
        return 500, {"error": {"code": "internal_error", "retryable": False}}

    client = script.Client("http://testserver", lambda: "token", send, lambda _: None)

    for method, headers, expected in (
        ("GET", {}, script.ATTEMPTS),
        ("POST", {"Idempotency-Key": "class-1"}, script.ATTEMPTS),
        ("PATCH", {}, 1),
    ):
        calls.clear()
        with pytest.raises(script.ApiError):
            client.call(method, "/v1/classes", headers=headers)
        assert len(calls) == expected


def test_over_the_network_it_repeats_a_cut_answer_and_follows_no_redirect(script):
    requests: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(self.path)
            if self.path == "/moved":
                self.send_response(308)
                self.send_header("Location", "/cut")
                self.end_headers()
                return
            self.send_response(200)
            self.send_header("Content-Length", "100" if len(requests) == 1 else "2")
            self.end_headers()
            self.wfile.write(b"<>" if self.path == "/web" else b"{}")

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = script.Client(
            f"http://127.0.0.1:{server.server_port}", lambda: "token", sleep=lambda _: None
        )
        assert client.call("GET", "/cut") == {}
        with pytest.raises(script.ApiError) as error:
            client.call("GET", "/moved")
        with pytest.raises(script.ApiError, match="not_the_api"):
            client.call("GET", "/web")
    finally:
        server.shutdown()
        server.server_close()

    assert error.value.status == 308
    assert requests == ["/cut", "/cut", "/moved", "/web"]

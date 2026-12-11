"""Example client of the API: plays the part of CoTeach's platform (Odoo) with one class.

It signs its own tokens, submits the audio, follows the job, corrects and approves the result as
the teacher and reads it as the student. It uses only the Python standard library and imports
nothing of the backend, so its functions can be copied into another project. The guide is
docs/CONTRACTS/coteach-integration.md.

    AUTH_SECRET=... python integration-client.py --api http://localhost:8000 --audio class.mp3

It prints states and counts, never the content of the class. Use synthetic audio: it corrects the
summary and publishes the class.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import http.client
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

# Longer than the slowest upload: the API checks the token again once it has the whole audio.
TOKEN_SECONDS = 900
ATTEMPTS = 5
FINISHED = {"ready_for_review", "published"}
STOPPED = {"failed", "expired"}


class ApiError(Exception):
    """An error answer of the API, with the code of the contract."""

    def __init__(self, status: int, code: str, retryable: bool, request_id: str) -> None:
        super().__init__(f"HTTP {status} {code} (request_id {request_id})")
        self.status = status
        self.code = code
        self.retryable = retryable


# --- Token ------------------------------------------------------------------------------------


def _base64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def sign_token(secret: str, issuer: str, audience: str, subject: str, role: str) -> str:
    """JWT signed with HS256. `subject` is the participant_id of the person, always as text."""
    header = {"alg": "HS256", "typ": "JWT"}
    claims = {
        "sub": subject,
        "role": role,
        "iss": issuer,
        "aud": audience,
        "exp": int(time.time()) + TOKEN_SECONDS,
    }
    content = ".".join(_base64url(json.dumps(part).encode()) for part in (header, claims))
    signature = hmac.new(secret.encode(), content.encode(), hashlib.sha256).digest()
    return f"{content}.{_base64url(signature)}"


# --- HTTP -------------------------------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """A redirect is an error: following it would send the token and lose the body of a POST."""

    def redirect_request(self, *_: Any) -> None:
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def send(
    method: str, url: str, headers: dict[str, str], body: bytes | None
) -> tuple[int, dict[str, Any]]:
    """Status and JSON body of one request, also when the API answers with an error."""
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with _opener.open(request, timeout=300) as response:
            status, content = response.status, response.read()
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read())
        except ValueError:  # An answer of a proxy, not of the API.
            return error.code, {}
    try:
        return status, json.loads(content)
    except ValueError:  # Some other service, such as the web, answers at that address.
        raise ApiError(status, "not_the_api", False, "-") from None


class Client:
    """One person or the service credential, with a new short-lived token for each request."""

    def __init__(
        self,
        api: str,
        token: Callable[[], str],
        send: Callable[..., tuple[int, dict[str, Any]]] = send,
        sleep: Callable[[float], object] = time.sleep,
    ) -> None:
        self._api = api.rstrip("/")
        self._token = token
        self._send = send
        self._sleep = sleep

    def call(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        content_type: str = "application/json",
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Repeats a lost connection, an error marked retryable and, if it changes nothing to
        repeat it, an unexpected error, such as the one of a database that is restarting."""
        repeatable = method == "GET" or "Idempotency-Key" in (headers or {})
        for attempt in range(1, ATTEMPTS + 1):
            all_headers = {"Authorization": f"Bearer {self._token()}", **(headers or {})}
            if body is not None:
                all_headers["Content-Type"] = content_type
            try:
                status, answer = self._send(method, self._api + path, all_headers, body)
            except (OSError, http.client.HTTPException):  # Refused, lost or cut connection.
                if attempt == ATTEMPTS:
                    raise
            else:
                if status < 300:
                    return answer
                error = answer.get("error", {})
                failure = ApiError(
                    status,
                    error.get("code", "unknown"),
                    # Without the error of the API, 502 to 504 come from a proxy in front of it.
                    error.get("retryable", status in (502, 503, 504))
                    or (repeatable and status == 500),
                    answer.get("request_id", "-"),
                )
                if not failure.retryable or attempt == ATTEMPTS:
                    raise failure
            self._sleep(2**attempt)
        raise AssertionError("unreachable")

    def call_json(self, method: str, path: str, content: dict[str, Any]) -> dict[str, Any]:
        return self.call(method, path, json.dumps(content).encode())


# --- A class, step by step --------------------------------------------------------------------


def submit(client: Client, audio: bytes, metadata: dict[str, Any], key: str) -> dict[str, Any]:
    """POST /v1/classes. Repeating it with the same key never creates a second class."""
    boundary = uuid.uuid4().hex
    body = b"".join(
        [
            f'--{boundary}\r\nContent-Disposition: form-data; name="metadata"\r\n\r\n'.encode(),
            json.dumps(metadata).encode(),
            f'\r\n--{boundary}\r\nContent-Disposition: form-data; name="audio"; '
            'filename="class"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode(),
            audio,
            f"\r\n--{boundary}--\r\n".encode(),
        ]
    )
    return client.call(
        "POST",
        "/v1/classes",
        body,
        f"multipart/form-data; boundary={boundary}",
        {"Idempotency-Key": key},
    )


def wait_for_result(
    client: Client, job_id: str, poll_seconds: float, sleep: Callable[[float], object] = time.sleep
) -> str:
    """Asks for the job until it finishes. `retry_wait` is not a failure: the service repeats it."""
    last = None
    while True:
        job = client.call("GET", f"/v1/jobs/{job_id}")
        state = job["state"]
        if state != last:
            print(f"  {state}")
            last = state
        if state in FINISHED:
            return state
        if state in STOPPED:
            code = (job.get("error") or {}).get("code", "audio expired")
            raise SystemExit(f"The class was not processed: {state} ({code})")
        sleep(poll_seconds)


def correct(client: Client, class_id: str, participants: list[str]) -> dict[str, Any]:
    """Corrects the summary and says who each voice is, as the teacher would on a screen.

    The example gives the first voice to the first participant only to show the request: the order
    does not tell who is who. In the platform, the teacher chooses.
    """
    result = client.call("GET", f"/v1/classes/{class_id}/result")
    speakers = result["transcript"]["speakers"]
    analysis = result["analysis"]
    return client.call_json(
        "PATCH",
        f"/v1/classes/{class_id}/review",
        {
            # The version that was read: if someone changed it meanwhile, the API answers 409.
            "expected_result_version": result["result_version"],
            "changes": {
                # A section replaces the whole previous one: send it complete.
                "analysis": {
                    **analysis,
                    "general_summary": f"[Revisado] {analysis['general_summary']}",
                },
                "speaker_assignments": [
                    {"speaker_id": speaker["speaker_id"], "participant_id": participant}
                    for speaker, participant in zip(speakers, participants, strict=False)
                ],
            },
        },
    )


def run(
    client_of: Callable[[str, str], Client],
    audio: bytes,
    external_id: str,
    teacher: str,
    student: str,
    poll_seconds: float = 10,
    sleep: Callable[[float], object] = time.sleep,
) -> dict[str, Any]:
    """The whole journey of a class. Returns the result that the student receives."""
    platform = client_of("coteach-platform", "service")
    # A small request first: with a wrong token, the API answers and closes while a long audio is
    # still being sent, and the client would see a lost connection instead of the 401.
    platform.call("GET", "/v1/classes")
    metadata = {
        "external_class_id": external_id,
        "participant_count": 2,
        "participants": [
            {"participant_id": teacher, "role": "teacher"},
            {"participant_id": student, "role": "student"},
        ],
        "consent_reference": f"consent-{external_id}",
    }
    print(f"Class of the platform: {external_id} (repeat it with --class-id if this stops)")
    accepted = submit(platform, audio, metadata, f"class-{external_id}")
    class_id = accepted["class_id"]
    print(f"Submitted: {class_id}, {accepted['job_id']}")
    if wait_for_result(platform, accepted["job_id"], poll_seconds, sleep) == "published":
        print("Already published: there is nothing to review")
    else:
        as_teacher = client_of(teacher, "teacher")
        corrected = correct(as_teacher, class_id, [teacher, student])
        print(f"Corrected: version {corrected['result_version']}")
        approval = as_teacher.call_json(
            "POST",
            f"/v1/classes/{class_id}/approve",
            {"expected_result_version": corrected["result_version"]},
        )
        print(f"Approved: {approval['publication']['mode']}")

    result = client_of(student, "student").call("GET", f"/v1/classes/{class_id}/result")
    print(
        f"The student reads version {result['result_version']}: "
        f"{len(result['transcript']['segments'])} segments and "
        f"{len(result['analysis']['items'])} review items"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Example client of the CoTeach-AI API")
    parser.add_argument("--api", default="http://localhost:8000", help="address of the API")
    parser.add_argument("--audio", type=Path, required=True, help="Opus, MP3 or AAC, 1 min or more")
    parser.add_argument("--class-id", default=None, help="id of the class in the platform")
    parser.add_argument("--teacher", default="example-teacher", help="participant_id and sub")
    parser.add_argument("--student", default="example-student", help="participant_id and sub")
    parser.add_argument("--poll-seconds", type=float, default=10)
    args = parser.parse_args()

    # From the environment, not from an argument: arguments are visible in the process list.
    secret = os.environ.get("AUTH_SECRET")
    if not secret:
        sys.exit("AUTH_SECRET is not set: it must be the one of the service")
    issuer = os.environ.get("AUTH_ISSUER", "coteach-ai-dev-issuer")
    audience = os.environ.get("AUTH_AUDIENCE", "coteach-ai-api")

    def client_of(subject: str, role: str) -> Client:
        return Client(args.api, lambda: sign_token(secret, issuer, audience, subject, role))

    try:
        run(
            client_of,
            args.audio.read_bytes(),
            args.class_id or f"example-{uuid.uuid4().hex[:8]}",
            args.teacher,
            args.student,
            args.poll_seconds,
        )
    except ApiError as error:
        sys.exit(f"The API rejected the request: {error}")
    except (OSError, http.client.HTTPException) as error:
        sys.exit(f"Could not read the audio or reach the API: {error}")


if __name__ == "__main__":
    main()

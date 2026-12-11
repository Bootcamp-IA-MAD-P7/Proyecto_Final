"""Batch rehearsal through the API, with a report of numbers only (E6, spec service-operation).

Usage, in a container of the worker service on the Compose network (`make rehearse AUDIO_DIR=...`):

    python scripts/rehearse.py prepare --work <dir>
    python scripts/rehearse.py submit --audio-dir <folder> --work <dir> [--timeout-hours 12]
    python scripts/rehearse.py report --work <dir> --out <dir>

`submit` sends every audio of the folder as a synthetic class, as CoTeach would, and polls each
job until a final state or the timeout. It asks the test issuer for a teacher token and renews it
before it expires, because a batch lasts hours and a token one. Where the issuer is off, as in a
server, it signs the token with AUTH_SECRET, as the platform would. The Idempotency-Key and the
external class id come from the sha256 of the audio, so sending the same folder again (or the
same file in another batch) returns the classes already created instead of duplicating them.
An optional `voices.json` in the folder gives the number of voices of a file ({"<file>": 4});
the default is 2, the most voices diarization looks for.

`prepare` empties the work directory before a batch. `report` reads what `submit` wrote, the
worker log and the memory and database figures that `make rehearse` collected in the work
directory, adds this batch to `report.json` and `report.md` of the output directory and removes
the work directory: several batches of the same rehearsal (for example, two or three classes
each night) accumulate in one report. Classes are numbered and never named: no
file names, text, names or tokens are written. A figure that cannot be read is `null` in the
JSON and «n/d» in the Markdown, never estimated.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import shutil
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable, Iterable, Iterator
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

STAGES = ("normalizing", "transcribing", "diarizing", "analyzing")
FINAL_STATES = frozenset({"ready_for_review", "published", "failed", "expired"})
PROCESSED_STATES = frozenset({"ready_for_review", "published"})
SERVICES = ("worker", "backend", "maintenance", "db", "frontend")
VOICES_FILE = "voices.json"
# Containers of Opus, MP3 and AAC (contract): the API still checks the content.
AUDIO_EXTENSIONS = frozenset(
    {
        ".mp3",
        ".ogg",
        ".opus",
        ".oga",
        ".webm",
        ".mka",
        ".mkv",
        ".m4a",
        ".aac",
        ".mp4",
        ".mov",
        ".3gp",
    }
)
DEFAULT_VOICES = 2
TOKEN_MARGIN_SECONDS = 120
TOKEN_SECONDS = 3600
CHUNK_BYTES = 1024 * 1024
TIMEOUT_EXIT = 3
KEY_LENGTH = 16


def _now() -> datetime:
    return datetime.now(UTC)


def _iso(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


# --- API client -------------------------------------------------------------------------------


class ApiError(Exception):
    def __init__(self, status: int, code: str | None) -> None:
        super().__init__(f"HTTP {status} {code or ''}".strip())
        self.status = status
        self.code = code


class Transport(Protocol):
    def request(
        self,
        method: str,
        path: str,
        *,
        headers: dict[str, str] | None = None,
        body: bytes | Iterable[bytes] | None = None,
    ) -> dict[str, Any]:
        """JSON body of a 2xx answer, or ApiError with the contract error code."""
        ...


class HttpTransport:
    def __init__(self, base_url: str, timeout_seconds: float = 900) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds

    def request(self, method, path, *, headers=None, body=None):
        request = urllib.request.Request(
            self._base_url + path, data=body, method=method, headers=headers or {}
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                raw = response.read()
        except urllib.error.HTTPError as error:
            code = None
            with contextlib.suppress(ValueError, AttributeError):
                code = json.loads(error.read()).get("error", {}).get("code")
            raise ApiError(error.code, code) from None
        return json.loads(raw) if raw else {}


class Api:
    """The calls of the rehearsal, with a teacher token of the test issuer renewed on time."""

    def __init__(
        self,
        transport: Transport,
        user: str = "demo-teacher",
        monotonic: Callable[[], float] = time.monotonic,
        sign: Callable[[str], dict[str, Any]] | None = None,
    ) -> None:
        self._transport = transport
        self._sign = sign
        self._user = user
        self._monotonic = monotonic
        self._token: str | None = None
        self._renew_at = 0.0
        self.tokens_issued = 0

    def _renew(self) -> None:
        try:
            answer = self._transport.request(
                "POST",
                "/dev/token",
                headers={"Content-Type": "application/json"},
                body=json.dumps({"user": self._user}).encode(),
            )
        except ApiError as error:
            if error.status != 404:
                raise
            if self._sign is None:
                raise SystemExit(
                    "The test issuer did not give a token and there is no AUTH_SECRET to sign "
                    f"one for the teacher {self._user!r}."
                ) from None
            answer = self._sign(self._user)
        self._token = answer["access_token"]
        lifetime = float(answer.get("expires_in") or 0)
        self._renew_at = self._monotonic() + max(lifetime - TOKEN_MARGIN_SECONDS, lifetime / 2)
        self.tokens_issued += 1

    def _authorized(
        self,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        body: bytes | Iterable[bytes] | None = None,
    ) -> dict[str, Any]:
        if self._token is None or self._monotonic() >= self._renew_at:
            self._renew()
        headers = {**(headers or {}), "Authorization": f"Bearer {self._token}"}
        return self._transport.request(method, path, headers=headers, body=body)

    def _with_fresh_token(self, call: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        """Run `call`; on a 401 (a token revoked or expired early), renew it and run it again."""
        try:
            return call()
        except ApiError as error:
            if error.status != 401:
                raise
        self._token = None
        return call()

    def ready(self) -> None:
        self._transport.request("GET", "/ready")

    def submit(self, audio: Path, metadata: dict[str, Any], key: str) -> dict[str, Any]:
        def call() -> dict[str, Any]:
            # A new stream each time: a file stream cannot be sent twice.
            boundary = uuid.uuid4().hex
            body, length = _multipart(boundary, metadata, audio)
            headers = {
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Content-Length": str(length),
                "Idempotency-Key": key,
            }
            return self._authorized("POST", "/v1/classes", headers, body)

        return self._with_fresh_token(call)

    def job(self, job_id: str) -> dict[str, Any]:
        return self._with_fresh_token(lambda: self._authorized("GET", f"/v1/jobs/{job_id}"))


def _multipart(boundary: str, metadata: dict[str, Any], audio: Path) -> tuple[Iterator[bytes], int]:
    """Stream the form of POST /v1/classes: the audio is never read whole into memory."""
    head = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="metadata"\r\n\r\n'
        f"{json.dumps(metadata)}\r\n"
        f"--{boundary}\r\n"
        # The API checks the content, not the name: the file name never leaves the equipment.
        'Content-Disposition: form-data; name="audio"; filename="audio"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode()
    tail = f"\r\n--{boundary}--\r\n".encode()

    def chunks() -> Iterator[bytes]:
        yield head
        with audio.open("rb") as source:
            while chunk := source.read(CHUNK_BYTES):
                yield chunk
        yield tail

    return chunks(), len(head) + audio.stat().st_size + len(tail)


# --- Submit and wait --------------------------------------------------------------------------


@dataclass
class ClassRun:
    """One audio of the batch, identified by the hash of its content, never by its name."""

    key: str
    audio_minutes: float | None
    audio_mb: float
    voices: int
    class_id: str | None = None
    job_id: str | None = None
    submitted_at: str | None = None
    state: str | None = None
    attempts: int | None = None
    error_code: str | None = None


@dataclass
class BatchRun:
    started_at: str
    finished_at: str | None = None
    complete: bool = False
    tokens_issued: int = 0
    classes: list[ClassRun] = field(default_factory=list)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while chunk := source.read(CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()


def audio_files(folder: Path) -> list[Path]:
    """Files with the extension of an admitted container; Thumbs.db and the like are skipped."""
    return sorted(
        path
        for path in folder.iterdir()
        if path.is_file()
        and not path.name.startswith(".")
        and path.suffix.lower() in AUDIO_EXTENSIONS
    )


def read_voices(folder: Path) -> dict[str, int]:
    path = folder / VOICES_FILE
    if not path.is_file():
        return {}
    values = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict) or not all(
        isinstance(count, int) and count >= 1 for count in values.values()
    ):
        raise SystemExit(f'{VOICES_FILE} must map file names to voices: {{"<file>": 3}}')
    return values


def class_metadata(key: str, voices: int) -> dict[str, Any]:
    """Synthetic metadata: no names, a rehearsal consent reference and one participant per voice."""
    participants = [{"participant_id": "teacher-1", "role": "teacher"}] + [
        {"participant_id": f"student-{n}", "role": "student"} for n in range(1, voices)
    ]
    return {
        "external_class_id": f"rehearsal-{key[:16]}",
        "participant_count": voices,
        "participants": participants,
        "consent_reference": "rehearsal-synthetic",
    }


def _say(message: str) -> None:
    print(f"[{datetime.now(UTC):%H:%M:%S}] {message}", flush=True)


def submit_batch(
    api: Api,
    folder: Path,
    *,
    probe: Callable[[Path], float | None],
    timeout_seconds: float,
    poll_seconds: float,
    clock: Callable[[], datetime] = _now,
    monotonic: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], object] = time.sleep,
    save: Callable[[BatchRun], None] = lambda batch: None,
) -> BatchRun:
    files = audio_files(folder)
    if not files:
        raise SystemExit("The folder has no audio files.")
    voices = read_voices(folder)
    skipped = sum(
        1 for p in folder.iterdir() if p.is_file() and p not in files and p.name != VOICES_FILE
    )
    if skipped:
        _say(f"Skipped {skipped} file(s) without an audio extension.")
    unknown = set(voices) - {path.name for path in files}
    if unknown:
        raise SystemExit(f"{VOICES_FILE} names {len(unknown)} file(s) that are not in the folder.")
    api.ready()

    batch = BatchRun(started_at=_iso(clock()))
    deadline = monotonic() + timeout_seconds
    for number, path in enumerate(files, start=1):
        key = _sha256(path)
        minutes = probe(path)
        run = ClassRun(
            key=key,
            audio_minutes=round(minutes, 2) if minutes is not None else None,
            audio_mb=round(path.stat().st_size / 1024 / 1024, 2),
            voices=voices.get(path.name, DEFAULT_VOICES),
        )
        try:
            accepted = api.submit(path, class_metadata(key, run.voices), key)
        except ApiError as error:
            run.state, run.error_code = "rejected", error.code or f"http_{error.status}"
            _say(f"Audio {number}/{len(files)} rejected by the API: {run.error_code}")
        else:
            run.class_id, run.job_id = accepted["class_id"], accepted["job_id"]
            run.state = accepted["state"]
            run.submitted_at = _iso(clock())
            _say(f"Audio {number}/{len(files)} sent ({run.audio_minutes} min): {run.state}")
        batch.classes.append(run)
        save(batch)

    try:
        _wait(api, batch, deadline, poll_seconds, monotonic, sleep, save)
    finally:
        batch.finished_at = _iso(clock())
        save(batch)
    return batch


def _wait(api, batch, deadline, poll_seconds, monotonic, sleep, save) -> None:
    last_states: list[str] = []
    while True:
        pending = [run for run in batch.classes if run.state not in FINAL_STATES | {"rejected"}]
        for run in pending:
            try:
                job = api.job(run.job_id)
            except (ApiError, OSError) as error:
                # A restarted API or a network cut must not end a batch of hours: try next round.
                if isinstance(error, ApiError) and error.status < 500:
                    raise
                _say(f"The API did not answer ({type(error).__name__}); trying again.")
                break
            run.state, run.attempts = job["state"], job["attempt"]
            run.error_code = (job.get("error") or {}).get("code")
        done = len(batch.classes) - sum(
            run.state not in FINAL_STATES | {"rejected"} for run in batch.classes
        )
        batch.tokens_issued = api.tokens_issued
        save(batch)
        states = sorted(run.state for run in batch.classes)
        if states != last_states:
            # Only when something changed: a batch of hours polls thousands of times.
            _say(f"{done}/{len(batch.classes)} classes in a final state: {_summary(states)}.")
            last_states = states
        if done == len(batch.classes):
            batch.complete = True
            return
        if monotonic() >= deadline:
            _say(f"Timeout: {done}/{len(batch.classes)} classes in a final state.")
            return
        sleep(poll_seconds)


def _summary(states: list[str]) -> str:
    return ", ".join(f"{state} {states.count(state)}" for state in sorted(set(states)))


def _ffprobe_minutes(path: Path) -> float | None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.storage.probe import FfprobeAudioProbe, UnreadableAudioError

    try:
        return FfprobeAudioProbe().probe(path).duration_seconds / 60
    except (UnreadableAudioError, OSError):
        return None


# --- Report -----------------------------------------------------------------------------------


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def read_worker_log(lines: Iterable[str]) -> list[dict[str, Any]]:
    """The JSON events of the worker; any other line (a library warning) is skipped."""
    events = []
    for line in lines:
        start = line.find("{")
        if start < 0:
            continue
        try:
            event = json.loads(line[start:])
        except ValueError:
            continue
        if isinstance(event, dict) and "event" in event:
            events.append(event)
    return events


def stage_durations(events: list[dict[str, Any]], job_id: str, attempt: int | None) -> dict:
    """Seconds of each stage in the given attempt, from `job stage finished`."""
    durations: dict[str, float | None] = dict.fromkeys(STAGES)
    for event in events:
        if (
            event.get("event") == "job stage finished"
            and event.get("job_id") == job_id
            and event.get("attempt") == attempt
            and event.get("stage") in durations
        ):
            durations[event["stage"]] = event.get("duration_seconds")
    return durations


def queue_wait(events: list[dict[str, Any]], job_id: str, submitted_at: str | None) -> float | None:
    """Seconds from the submission to the first time the worker claimed the job."""
    submitted = _parse_time(submitted_at)
    for event in events:
        if event.get("event") == "job claimed" and event.get("job_id") == job_id:
            claimed = _parse_time(event.get("time"))
            if submitted is None or claimed is None:
                return None
            return round(max((claimed - submitted).total_seconds(), 0.0), 1)
    return None


def _read_number(path: Path) -> int | None:
    try:
        text = path.read_text(encoding="utf-8").strip()
        return int(text.split()[0])
    except (OSError, ValueError, IndexError):
        return None


def _mib(value: float | None, digits: int = 1) -> float | None:
    return round(value / 1024 / 1024, digits) if value is not None else None


def compute_rates(classes: list[dict[str, Any]]) -> tuple[dict[str, float | None], float]:
    """Seconds of compute per minute of audio, per stage and in total, of the processed classes.

    Only classes that reached review with every stage timed count, so that a partial class does
    not lower the rate. Returns the rates and the minutes of audio they cover.
    """
    timed = [
        record
        for record in classes
        if record["state"] in PROCESSED_STATES
        and record.get("audio_minutes")
        and all(record["stages"].get(stage) is not None for stage in STAGES)
    ]
    minutes = sum(record["audio_minutes"] for record in timed)
    if not minutes:
        return {**dict.fromkeys(STAGES), "total": None}, 0.0
    rates: dict[str, float | None] = {
        stage: round(sum(r["stages"][stage] for r in timed) / minutes, 2) for stage in STAGES
    }
    rates["total"] = round(sum(sum(r["stages"].values()) for r in timed) / minutes, 2)
    return rates, round(minutes, 2)


def _count_states(classes: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for record in classes:
        counts[record["state"]] = counts.get(record["state"], 0) + 1
    return dict(sorted(counts.items()))


def build_report(work: Path, previous: dict[str, Any] | None) -> dict[str, Any]:
    """Add the batch of `work` to the previous report, if any, and recompute the totals."""
    batch = json.loads((work / "batch.json").read_text(encoding="utf-8"))
    log = work / "worker.log"
    events = read_worker_log(log.read_text(encoding="utf-8").splitlines()) if log.exists() else []

    report = previous or {"batches": [], "classes": []}
    by_key = {record["key"]: record for record in report["classes"]}
    measured = []
    batch_number = len(report["batches"]) + 1
    batch_records = []
    for run in batch["classes"]:
        stages = (
            stage_durations(events, run["job_id"], run["attempts"])
            if run["job_id"]
            else dict.fromkeys(STAGES)
        )
        fresh = {
            "audio_minutes": run["audio_minutes"],
            "audio_mb": run["audio_mb"],
            "voices": run["voices"],
            "queue_wait_seconds": queue_wait(events, run["job_id"], run["submitted_at"]),
            "stages": stages,
            "attempts": run["attempts"],
            "state": run["state"],
            "error_code": run["error_code"],
            "job_id": run["job_id"],
        }
        # Enough to merge batches; the whole hash would let anyone confirm which file it was.
        key = run["key"][:KEY_LENGTH]
        record = by_key.get(key)
        if record is None:
            record = {"class": len(report["classes"]) + 1, "batch": batch_number, "key": key}
            record.update(fresh)
            report["classes"].append(record)
            by_key[key] = record
            measured.append(fresh)
        elif record["state"] in FINAL_STATES:
            # Finished in an earlier batch: this one did not process it again.
            pass
        elif fresh["state"] == "rejected":
            # Its metadata changed (voices.json): the API refused it, the class keeps its state.
            pass
        else:
            # Unfinished in an earlier batch: keep what it measured unless this one measured anew.
            measured.append(fresh)
            for name, value in fresh.items():
                if name == "stages":
                    if any(value[stage] is not None for stage in STAGES):
                        record["stages"] = value
                elif value is not None:
                    record[name] = value
        batch_records.append({**fresh, "class": record["class"]})

    started, finished = _parse_time(batch["started_at"]), _parse_time(batch["finished_at"])
    duration = (finished - started).total_seconds() if started and finished else None
    rates, minutes = compute_rates(measured)
    db_before, db_after = _read_number(work / "db-before"), _read_number(work / "db-after")
    report["batches"].append(
        {
            "batch": batch_number,
            "started_at": batch["started_at"],
            "finished_at": batch["finished_at"],
            "duration_seconds": round(duration, 1) if duration is not None else None,
            "complete": batch["complete"],
            "classes": [record["class"] for record in batch_records],
            "states": _count_states(batch_records),
            "tokens_issued": batch.get("tokens_issued"),
            "processed_audio_minutes": minutes,
            "compute_seconds_per_audio_minute": rates,
            "audio_minutes_per_hour": _per_hour(measured, minutes, duration),
            "memory_peak_mib": {
                service: _mib(_read_number(work / f"memory-{service}")) for service in SERVICES
            },
            "db_growth_mib": _mib(db_after - db_before, 2)
            if db_before is not None and db_after is not None
            else None,
        }
    )
    report["totals"] = _totals(report)
    return report


def _per_hour(records: list[dict[str, Any]], minutes: float, seconds: float | None):
    """Minutes of audio processed per hour, or None if a processed class was not timed."""
    untimed = [
        r
        for r in records
        if r["state"] in PROCESSED_STATES and None in [r["stages"].get(s) for s in STAGES]
    ]
    if not seconds or untimed:
        return None
    return round(minutes / seconds * 3600, 1)


def _totals(report: dict[str, Any]) -> dict[str, Any]:
    batches = report["batches"]
    rates, minutes = compute_rates(report["classes"])
    durations = [b["duration_seconds"] for b in batches]
    duration = sum(durations) if None not in durations else None
    processed = sum(b["processed_audio_minutes"] for b in batches)
    per_hour = [b["audio_minutes_per_hour"] for b in batches]
    peaks = {}
    for service in SERVICES:
        values = [b["memory_peak_mib"][service] for b in batches]
        known = [value for value in values if value is not None]
        peaks[service] = max(known) if known else None
    growths = [b["db_growth_mib"] for b in batches]
    return {
        "batches": len(batches),
        # Every class in a final state, even if an earlier batch timed out before it finished.
        "complete": all(r["state"] in FINAL_STATES | {"rejected"} for r in report["classes"]),
        "classes": len(report["classes"]),
        "states": _count_states(report["classes"]),
        "audio_minutes": round(sum(r["audio_minutes"] or 0 for r in report["classes"]), 2),
        "processed_audio_minutes": minutes,
        "duration_seconds": round(duration, 1) if duration is not None else None,
        "compute_seconds_per_audio_minute": rates,
        "audio_minutes_per_hour": round(processed / duration * 3600, 1)
        if duration and None not in per_hour
        else None,
        "memory_peak_mib": peaks,
        "db_growth_mib": round(sum(growths), 2) if None not in growths else None,
    }


def _cell(value: Any) -> str:
    if value is None:
        return "n/d"
    if isinstance(value, bool):
        return "sí" if value else "no"
    return str(value)


def render_markdown(report: dict[str, Any]) -> str:
    totals = report["totals"]
    rates = totals["compute_seconds_per_audio_minute"]
    lines = [
        "# Informe del ensayo por lotes",
        "",
        "Generado por `make rehearse`. Solo números, estados y códigos: cada clase figura con un "
        "número, nunca con el nombre de su archivo. «n/d»: dato no disponible, no estimado.",
        "",
        "## Total",
        "",
        "| Dato | Valor |",
        "|---|---|",
        f"| Tandas | {totals['batches']} |",
        f"| Todas las clases en un estado final | {_cell(totals['complete'])} |",
        f"| Clases | {totals['classes']} |",
        f"| Estados | {', '.join(f'{k}: {v}' for k, v in totals['states'].items())} |",
        f"| Minutos de audio enviados | {totals['audio_minutes']} |",
        f"| Minutos de audio procesados y cronometrados | {totals['processed_audio_minutes']} |",
        f"| Duración de las tandas (s) | {_cell(totals['duration_seconds'])} |",
        f"| Minutos de audio procesados por hora | {_cell(totals['audio_minutes_per_hour'])} |",
        f"| Crecimiento de la base de datos (MiB) | {_cell(totals['db_growth_mib'])} |",
        "",
        "Segundos de cálculo por minuto de audio:",
        "",
        "| " + " | ".join([*STAGES, "total"]) + " |",
        "|" + "---|" * (len(STAGES) + 1),
        "| " + " | ".join(_cell(rates[s]) for s in [*STAGES, "total"]) + " |",
        "",
        "Pico de memoria de cada contenedor (MiB, el mayor de las tandas):",
        "",
        "| " + " | ".join(SERVICES) + " |",
        "|" + "---|" * len(SERVICES),
        "| " + " | ".join(_cell(totals["memory_peak_mib"][s]) for s in SERVICES) + " |",
        "",
        "## Tandas",
        "",
        "| Tanda | Inicio | Fin | Duración (s) | Completa | Clases | s/min total "
        "| min audio/h | Pico worker (MiB) | Crecimiento BD (MiB) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for batch in report["batches"]:
        lines.append(
            f"| {batch['batch']} | {batch['started_at']} | {_cell(batch['finished_at'])} "
            f"| {_cell(batch['duration_seconds'])} | {_cell(batch['complete'])} "
            f"| {', '.join(map(str, batch['classes']))} "
            f"| {_cell(batch['compute_seconds_per_audio_minute']['total'])} "
            f"| {_cell(batch['audio_minutes_per_hour'])} "
            f"| {_cell(batch['memory_peak_mib']['worker'])} | {_cell(batch['db_growth_mib'])} |"
        )
    lines += [
        "",
        "El pico del worker es el de cada tanda, porque `make rehearse` lo reinicia antes; el de "
        "los demás contenedores cuenta desde su último arranque.",
        "",
        "## Clases",
        "",
        "Duración de cada etapa en segundos, del último intento.",
        "",
        "| Clase | Tanda | Min audio | MB | Voces | Espera en cola (s) | "
        + " | ".join(STAGES)
        + " | Intentos | Estado | Error |",
        "|" + "---|" * (9 + len(STAGES)),
    ]
    for record in report["classes"]:
        stages = " | ".join(_cell(record["stages"][s]) for s in STAGES)
        lines.append(
            f"| {record['class']} | {record['batch']} | {_cell(record['audio_minutes'])} "
            f"| {record['audio_mb']} | {record['voices']} | {_cell(record['queue_wait_seconds'])} "
            f"| {stages} | {_cell(record['attempts'])} | {record['state']} "
            f"| {record['error_code'] or '—'} |"
        )
    return "\n".join(lines) + "\n"


def write_report(work: Path, out: Path) -> dict[str, Any]:
    target = out / "report.json"
    previous = json.loads(target.read_text(encoding="utf-8")) if target.exists() else None
    report = build_report(work, previous)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "report.md").write_text(render_markdown(report), encoding="utf-8")
    return report


# --- Command line -----------------------------------------------------------------------------


def _token_signer() -> Callable[[str], dict[str, Any]]:
    # Only `submit` needs the application. Python looks in scripts/, not in the folder above.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.auth.principal import Principal, Role
    from app.auth.tokens import issue_token
    from app.settings import Settings

    settings = Settings.from_env()

    def sign(user: str) -> dict[str, Any]:
        token = issue_token(settings, Principal(user, Role.TEACHER), TOKEN_SECONDS)
        return {"access_token": token, "expires_in": TOKEN_SECONDS}

    return sign


def _save_to(path: Path) -> Callable[[BatchRun], None]:
    def save(batch: BatchRun) -> None:
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(asdict(batch), indent=2), encoding="utf-8")
        temporary.replace(path)

    return save


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    submit = commands.add_parser("submit")
    submit.add_argument("--audio-dir", type=Path, required=True)
    submit.add_argument("--work", type=Path, required=True)
    submit.add_argument("--api", default="http://backend:8000")
    submit.add_argument("--user", default="demo-teacher")
    submit.add_argument("--timeout-hours", type=float, default=12)
    submit.add_argument("--poll-seconds", type=float, default=15)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--work", type=Path, required=True)
    report = commands.add_parser("report")
    report.add_argument("--work", type=Path, required=True)
    report.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    if args.command == "prepare":
        # Files left by an interrupted batch must not mix with this one. The directory itself
        # belongs to the host, which writes the worker log and the figures into it.
        args.work.mkdir(parents=True, exist_ok=True)
        for entry in args.work.iterdir():
            if entry.is_dir():
                shutil.rmtree(entry)
            else:
                entry.unlink()
        return 0

    if args.command == "submit":
        batch = submit_batch(
            Api(HttpTransport(args.api), user=args.user, sign=_token_signer()),
            args.audio_dir,
            probe=_ffprobe_minutes,
            timeout_seconds=args.timeout_hours * 3600,
            poll_seconds=args.poll_seconds,
            save=_save_to(args.work / "batch.json"),
        )
        return 0 if batch.complete else TIMEOUT_EXIT

    totals = write_report(args.work, args.out)["totals"]
    # The copy of the worker log and the other inputs are not kept: only the report stays.
    for entry in args.work.iterdir():
        entry.unlink()
    rate = totals["compute_seconds_per_audio_minute"]["total"]
    print(
        f"Report updated: {totals['classes']} classes in {totals['batches']} batch(es), "
        f"{_cell(rate)} s of compute per audio minute."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

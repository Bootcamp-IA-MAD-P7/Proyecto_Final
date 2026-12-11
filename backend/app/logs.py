"""Structured logs of the api and the background processes, one JSON object per line.

Only the event name and the fields passed in `extra` are written: never audio, transcripts,
names or tokens (spec service-operation). Callers pass opaque identifiers and counts.
"""

from __future__ import annotations

import json
import logging
import sys
import traceback
from datetime import UTC, datetime
from pathlib import Path

FIELDS = (
    "job_id",
    "class_id",
    "stage",
    "state",
    "attempt",
    "outcome",
    "duration_seconds",
    "error_code",
    "error_type",
    "wait_seconds",
    "count",
    "pipeline",
    "model",
    "revision",
    "device",
    "compute_type",
    "request_id",
    "method",
    "route",
    "status",
    "trace",
)

_ROOT = Path(__file__).resolve().parent.parent
_LIBRARIES = "site-packages"


def safe_trace(error: BaseException) -> list[str]:
    """Where an error happened: the lines of this project and the last one, from a library or not.

    Never its message, which can carry names, texts of a class or credentials.
    """
    frames = [
        (Path(frame.f_code.co_filename), f"{line} {frame.f_code.co_name}")
        for frame, line in traceback.walk_tb(error.__traceback__)
    ]
    return [
        f"{_short_path(path)}:{place}"
        for index, (path, place) in enumerate(frames)
        if _is_own(path) or index == len(frames) - 1
    ]


def _is_own(path: Path) -> bool:
    return path.is_relative_to(_ROOT) and _LIBRARIES not in path.parts


def _short_path(path: Path) -> str:
    if _is_own(path):
        return path.relative_to(_ROOT).as_posix()
    if _LIBRARIES in path.parts:
        return "/".join(path.parts[path.parts.index(_LIBRARIES) + 1 :])
    return path.name


class JsonFormatter(logging.Formatter):
    def __init__(self, process: str) -> None:
        super().__init__()
        self._process = process

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, object] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname.lower(),
            "process": self._process,
            "event": record.getMessage(),
        }
        entry.update({name: getattr(record, name) for name in FIELDS if hasattr(record, name)})
        return json.dumps(entry, ensure_ascii=False)


def configure_logging(process: str, level: int = logging.INFO) -> None:
    """Send the logs of the process to stdout as JSON lines."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter(process))
    logging.basicConfig(level=level, handlers=[handler], force=True)

import io
import json
from pathlib import Path

import pytest

from app.inference import llama_runtime
from app.inference.llama_runtime import cgroup_peak_memory_mib, post_json


@pytest.mark.parametrize(("given", "expected"), [({}, 600.0), ({"timeout": 900.0}, 900.0)])
def test_post_json_waits_for_the_given_timeout(monkeypatch, given, expected) -> None:
    waits: list[float] = []

    def fake_urlopen(request, timeout):
        waits.append(timeout)
        return io.BytesIO(json.dumps({"ok": True}).encode("utf-8"))

    monkeypatch.setattr(llama_runtime, "urlopen", fake_urlopen)

    assert post_json("http://127.0.0.1:8089/completion", {}, **given) == {"ok": True}
    assert waits == [expected]


def test_cgroup_peak_memory_reports_the_whole_container_peak(tmp_path: Path) -> None:
    (tmp_path / "memory.peak").write_text(str(3 * 1024 * 1024), encoding="utf-8")

    assert cgroup_peak_memory_mib(tmp_path) == 3.0


def test_cgroup_peak_memory_is_unavailable_without_cgroup_v2_file(tmp_path: Path) -> None:
    assert cgroup_peak_memory_mib(tmp_path) is None

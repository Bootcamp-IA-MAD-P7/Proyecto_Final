from pathlib import Path

from app.inference.llama_runtime import cgroup_peak_memory_mib


def test_cgroup_peak_memory_reports_the_whole_container_peak(tmp_path: Path) -> None:
    (tmp_path / "memory.peak").write_text(str(3 * 1024 * 1024), encoding="utf-8")

    assert cgroup_peak_memory_mib(tmp_path) == 3.0


def test_cgroup_peak_memory_is_unavailable_without_cgroup_v2_file(tmp_path: Path) -> None:
    assert cgroup_peak_memory_mib(tmp_path) is None

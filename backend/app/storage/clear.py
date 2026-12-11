"""Delete every file of the audio storage: `python -m app.storage.clear`.

Only for the public demo, which has no maintenance process to purge what its visitors upload
(`make demo-reset`, ADR-0007). It removes nothing but the opaque files of AUDIO_STORAGE_DIR.
"""

from __future__ import annotations

from app.settings import Settings
from app.storage.disk import AudioStorage, DiskAudioStorage


def clear(storage: AudioStorage) -> int:
    """Delete every stored file, committed or temporary, and return how many there were."""
    files = storage.list()
    for file in files:
        storage.delete(file.key)
    return len(files)


if __name__ == "__main__":
    deleted = clear(DiskAudioStorage(Settings.from_env().audio_storage_dir))
    print(f"Deleted {deleted} audio file(s).")

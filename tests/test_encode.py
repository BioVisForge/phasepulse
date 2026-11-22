"""Failure paths of the encoders: clear errors and never a partial output file."""

import shutil
import stat
from pathlib import Path

import numpy as np
import pytest

from phasepulse import RenderError, animate_phase
from phasepulse.encode import GifSink, Mp4Sink


def fake_ffmpeg(tmp_path: Path, body: str) -> str:
    script = tmp_path / "bin" / "ffmpeg"
    script.parent.mkdir()
    script.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "-version" ]; then echo "ffmpeg version fake-1.0"; exit 0; fi\n' + body
    )
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return str(script)


def outputs(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.iterdir() if p.is_file())


def test_ffmpeg_failure_is_reported_and_leaves_no_file(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    exe = fake_ffmpeg(tmp_path, 'cat > /dev/null\necho "Unknown encoder libx264" >&2\nexit 1\n')
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: exe)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    with pytest.raises(
        RenderError, match=r"ffmpeg failed with exit code 1: Unknown encoder libx264"
    ):
        animate_phase(
            orbit_csv, trajectory="trajectory", output=out_dir / "o.mp4", n_frames=3, dpi=40
        )
    assert outputs(out_dir) == []


def test_ffmpeg_exiting_early_is_reported_and_leaves_no_file(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    exe = fake_ffmpeg(tmp_path, 'echo "cannot open output" >&2\nexit 3\n')
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: exe)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    # Frames (240x200 RGBA = 192 kB) exceed the pipe buffer, so the write itself fails.
    with pytest.raises(RenderError, match=r"ffmpeg stopped accepting frames: cannot open output"):
        animate_phase(
            orbit_csv, trajectory="trajectory", output=out_dir / "o.mp4", n_frames=3, dpi=40
        )
    assert outputs(out_dir) == []


def test_failure_during_gif_rendering_leaves_no_file(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = {"n": 0}
    original = GifSink.write

    def failing_write(self: GifSink, frame: np.ndarray) -> None:
        calls["n"] += 1
        if calls["n"] == 3:
            raise KeyboardInterrupt
        original(self, frame)

    monkeypatch.setattr(GifSink, "write", failing_write)
    with pytest.raises(KeyboardInterrupt):
        animate_phase(
            orbit_csv, trajectory="trajectory", output=tmp_path / "o.gif", n_frames=5, dpi=30
        )
    assert outputs(tmp_path) == []


def test_gif_sink_without_frames() -> None:
    sink = GifSink(Path("unused.gif"), 10.0, np.zeros((4, 4, 4), dtype=np.uint8))
    with pytest.raises(RenderError, match="no frames"):
        sink.close()


def test_gif_delay_never_zero() -> None:
    assert GifSink(Path("unused.gif"), 1000.0, np.zeros((2, 2, 4), dtype=np.uint8)).delay_ms == 10


@pytest.mark.skipif(
    shutil.which("ffmpeg") is None,
    reason="ffmpeg not installed",
)
def test_mp4_sink_rejects_wrong_frame_size(tmp_path: Path) -> None:
    sink = Mp4Sink(tmp_path / "o.mp4", 10.0, 8, 6)
    with pytest.raises(RenderError, match="frame shape"):
        sink.write(np.zeros((5, 8, 4), dtype=np.uint8))
    sink.abort()
    assert outputs(tmp_path) == []

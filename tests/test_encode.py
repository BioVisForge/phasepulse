"""Failure paths of the encoders: clear errors and never a partial output file."""

import shutil
import stat
import sys
from pathlib import Path

import numpy as np
import pytest

from phasepulse import RenderError, animate_phase
from phasepulse.encode import GifSink, Mp4Sink, fixed_palette

posix_only = pytest.mark.skipif(
    sys.platform == "win32", reason="fake ffmpeg is a POSIX shell script"
)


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


@posix_only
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


@posix_only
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
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)  # Pillow fallback sink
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
    sink = GifSink(Path("unused.gif"), 10.0, fixed_palette(np.zeros((4, 4, 4), dtype=np.uint8)))
    with pytest.raises(RenderError, match="no frames"):
        sink.close()


def test_gif_delay_never_zero() -> None:
    assert (
        GifSink(
            Path("unused.gif"), 1000.0, fixed_palette(np.zeros((2, 2, 4), dtype=np.uint8))
        ).delay_ms
        == 10
    )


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


@posix_only
def test_mp4_metadata_records_ffmpeg_version_and_exact_arguments(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # A fake ffmpeg that writes a valid-looking file and records its own argv.
    argv_log = tmp_path / "argv.txt"
    exe = fake_ffmpeg(
        tmp_path,
        f'printf "%s\\n" "$@" > {argv_log}\n'
        'for last; do :; done\ncat > /dev/null\nprintf "MP4" > "$last"\nexit 0\n',
    )
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: exe)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    result = animate_phase(
        orbit_csv, trajectory="trajectory", output=out_dir / "o.mp4", fps=12.5, n_frames=3, dpi=41
    )
    enc = result.metadata["animation"]["encoder"]
    assert enc["ffmpeg_version"] == "ffmpeg version fake-1.0"
    args = enc["ffmpeg_args"]
    # Exactly what ffmpeg received, except the temporary output path shown as a placeholder.
    received = argv_log.read_text().splitlines()
    assert args[:-1] == received[:-1]
    assert args[-1] == "<output>" and received[-1].endswith(".o.mp4.partial")
    assert args[args.index("-framerate") + 1] == "25/2"
    assert args[args.index("-s") + 1] == "246x205"
    assert args[args.index("-c:v") + 1] == "libx264"
    assert "reproducible" in enc and "same ffmpeg version" in enc["reproducible"]


@posix_only
def test_ffmpeg_gif_failure_leaves_no_file(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    exe = fake_ffmpeg(tmp_path, 'cat > /dev/null\necho "Invalid palette" >&2\nexit 1\n')
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: exe)
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    with pytest.raises(RenderError, match=r"ffmpeg failed with exit code 1: Invalid palette"):
        animate_phase(
            orbit_csv, trajectory="trajectory", output=out_dir / "o.gif", n_frames=3, dpi=40
        )
    assert outputs(out_dir) == []

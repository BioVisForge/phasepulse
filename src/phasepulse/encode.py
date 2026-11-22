"""Frame sinks: GIF via Pillow, MP4 via an ffmpeg pipe.

Files are written to a temporary name next to the target and renamed only on success, so a failed
or interrupted encode never leaves a partial output. There is no silent format fallback.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path
from typing import IO, Any, Protocol

import numpy as np
from numpy.typing import NDArray

from .errors import EncoderNotFoundError, RenderError

ANIMATION_FORMATS = (".gif", ".mp4")
#: Pillow holds every GIF frame in memory (about width x height bytes each), so GIFs are capped.
#: There is deliberately no override; longer animations should be written as MP4.
GIF_MAX_FRAMES = 300
MP4_CRF = 18
MP4_PRESET = "medium"


class FrameSink(Protocol):
    """Receives RGBA frames one at a time."""

    def write(self, frame: NDArray[np.uint8]) -> None:
        """Consume one ``(height, width, 4)`` RGBA frame (the array may be reused afterwards)."""

    def close(self) -> dict[str, Any]:
        """Finish the file and return encoder facts for the metadata."""

    def abort(self) -> None:
        """Discard everything written so far."""


def require_ffmpeg() -> str:
    """Return the ffmpeg executable path or raise :class:`EncoderNotFoundError`."""
    path = shutil.which("ffmpeg")
    if path is None:
        raise EncoderNotFoundError(
            "MP4 output needs the ffmpeg executable, which was not found on PATH. Install ffmpeg "
            "(e.g. 'apt install ffmpeg', 'brew install ffmpeg' or 'conda install ffmpeg') or write "
            "a .gif instead; PhasePulse has no fallback to another format."
        )
    return path


def _partial(path: Path) -> Path:
    return path.with_name(f".{path.name}.partial")


class GifSink:
    """GIF through Pillow with one fixed palette for every frame.

    Pillow's multi-frame GIF writer keeps every (palettised) frame in memory until the file is
    written, so memory grows with the number of frames (about width x height bytes per frame).
    """

    def __init__(self, path: Path, fps: float, palette_reference: NDArray[np.uint8]) -> None:
        from PIL import Image

        self._image = Image
        self.path = path
        # GIF stores frame delays in hundredths of a second.
        self.delay_ms = max(1, round(100.0 / fps)) * 10
        self._palette = Image.fromarray(np.ascontiguousarray(palette_reference[..., :3])).quantize(
            colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
        )
        self._frames: list[Any] = []

    def write(self, frame: NDArray[np.uint8]) -> None:
        """Palettise one frame with the fixed palette and keep it for writing."""
        rgb = self._image.fromarray(np.ascontiguousarray(frame[..., :3]))
        self._frames.append(rgb.quantize(palette=self._palette, dither=self._image.Dither.NONE))

    def close(self) -> dict[str, Any]:
        """Write the GIF atomically and return encoder facts."""
        if not self._frames:
            raise RenderError("no frames were rendered")
        tmp = _partial(self.path)
        try:
            self._frames[0].save(
                tmp,
                format="GIF",
                save_all=True,
                append_images=self._frames[1:],
                duration=self.delay_ms,
                loop=0,
                optimize=False,
            )
            with self._image.open(tmp) as written:
                frames_in_file = int(getattr(written, "n_frames", 1))
            os.replace(tmp, self.path)
        finally:
            tmp.unlink(missing_ok=True)
            self._frames.clear()
        import PIL

        return {
            "format": "gif",
            "library": f"Pillow {PIL.__version__}",
            "frame_delay_ms": self.delay_ms,
            "effective_fps": 1000.0 / self.delay_ms,
            "frames_in_file": frames_in_file,
            "max_frames": GIF_MAX_FRAMES,
            "reproducible": (
                "byte-identical output is expected only for the same Pillow version with the same "
                "frames"
            ),
            "palette": "one 256-colour median-cut palette from the final frame, no dithering",
            "buffering": "Pillow holds every palettised frame in memory until the file is written",
        }

    def abort(self) -> None:
        """Drop buffered frames and any partial file."""
        self._frames.clear()
        _partial(self.path).unlink(missing_ok=True)


class Mp4Sink:
    """H.264 MP4 through an ffmpeg pipe: one RGBA frame in memory at a time."""

    def __init__(self, path: Path, fps: float, width: int, height: int) -> None:
        self.path, self.width, self.height = path, width, height
        self.padded = (width + width % 2, height + height % 2)  # yuv420p needs even sizes
        exe = require_ffmpeg()
        self.version = subprocess.run(
            [exe, "-version"], capture_output=True, text=True, check=False
        ).stdout.splitlines()[:1]
        rate = Fraction(fps).limit_denominator(100000)
        self._tmp = _partial(self.path)
        # Lives as long as the encoder process; closed in close()/abort().
        self._log: IO[bytes] = tempfile.TemporaryFile()  # noqa: SIM115
        cmd = [
            exe, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{width}x{height}",
            "-framerate", str(rate), "-i", "-",
            "-vf", f"pad={self.padded[0]}:{self.padded[1]}:0:0:white",
            "-c:v", "libx264", "-preset", MP4_PRESET, "-crf", str(MP4_CRF), "-pix_fmt", "yuv420p",
            "-fflags", "+bitexact", "-flags:v", "+bitexact", "-map_metadata", "-1",
            "-movflags", "+faststart", "-f", "mp4", str(self._tmp),
        ]  # fmt: skip
        # Recorded verbatim in the metadata, with the temporary output path as a placeholder.
        self.args = [*cmd[1:-1], "<output>"]
        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=self._log)

    def _stderr(self) -> str:
        self._log.seek(0)
        return self._log.read().decode(errors="replace").strip()[-2000:]

    def write(self, frame: NDArray[np.uint8]) -> None:
        """Send one frame to ffmpeg's stdin."""
        if frame.shape != (self.height, self.width, 4):
            raise RenderError(f"frame shape {frame.shape} differs from {self.height}x{self.width}")
        assert self._proc.stdin is not None
        try:
            self._proc.stdin.write(np.ascontiguousarray(frame).tobytes())
        except BrokenPipeError:
            self._proc.wait()
            message = self._stderr()
            self.abort()
            raise RenderError(f"ffmpeg stopped accepting frames: {message}") from None

    def close(self) -> dict[str, Any]:
        """Finish encoding, check ffmpeg's exit status and move the file into place."""
        assert self._proc.stdin is not None
        self._proc.stdin.close()
        code = self._proc.wait()
        if code != 0:
            message = self._stderr()
            self.abort()
            raise RenderError(f"ffmpeg failed with exit code {code}: {message}")
        os.replace(self._tmp, self.path)
        self._log.close()
        return {
            "format": "mp4",
            "encoder": "ffmpeg",
            "ffmpeg_version": self.version[0] if self.version else None,
            "ffmpeg_args": self.args,
            "reproducible": (
                "byte-identical output is expected only for the same ffmpeg version (and build) "
                "with the same arguments and frames"
            ),
            "codec": "libx264",
            "pix_fmt": "yuv420p",
            "crf": MP4_CRF,
            "preset": MP4_PRESET,
            "frame_size": [self.width, self.height],
            "padded_size": list(self.padded),
            "buffering": "frames streamed to ffmpeg through a pipe, one RGBA frame at a time",
        }

    def abort(self) -> None:
        """Stop ffmpeg, release its pipe and delete the partial file (safe to call twice)."""
        stdin = self._proc.stdin
        if stdin is not None and not stdin.closed:
            with contextlib.suppress(OSError):  # BrokenPipeError when ffmpeg already exited
                stdin.close()
        if self._proc.poll() is None:
            self._proc.kill()
            self._proc.wait()
        self._tmp.unlink(missing_ok=True)
        self._log.close()

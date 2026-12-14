"""Frame sinks: GIF via ffmpeg (streaming) or capped Pillow (fallback), MP4 via an ffmpeg pipe.

A sink writes only to the path it is given; callers pass a staged temporary path and publish it
with :class:`phasepulse.output.OutputSet`, so a failed or interrupted encode never leaves a
partial output. There is no silent format fallback.
"""

from __future__ import annotations

import contextlib
import hashlib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import IO, Any, Protocol

import numpy as np
from numpy.typing import NDArray

from .errors import EncoderNotFoundError, RenderError

ANIMATION_FORMATS = (".gif", ".mp4")
#: The Pillow GIF fallback holds every frame in memory (about width x height bytes each), so it is
#: capped; there is no override. The ffmpeg GIF path streams and has no cap.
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


@dataclass(frozen=True)
class Palette:
    """One fixed GIF palette shared by both encoders (256 entries, ffmpeg's requirement)."""

    colors: NDArray[np.uint8]  # (256, 3)
    distinct: int
    sha256: str

    def record(self, mapping: str) -> dict[str, Any]:
        """Metadata description of the palette and how pixels were mapped to it."""
        return {
            "method": (
                "median cut (Pillow MEDIANCUT, 256 colours) of the final frame; each entry snapped "
                "to the most frequent actual colour in its bucket; padded to 256 entries"
            ),
            "entries": len(self.colors),
            "distinct_colours": self.distinct,
            "dither": "none",
            "mapping": mapping,
            "sha256": self.sha256,
        }


def fixed_palette(reference: NDArray[np.uint8]) -> Palette:
    """Palette from the final frame: exact colours for the dominant pixels (white, text, data)."""
    from PIL import Image

    rgb = np.ascontiguousarray(reference[..., :3])
    quantized = Image.fromarray(rgb).quantize(
        colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    )
    index = np.asarray(quantized, dtype=np.int64).ravel()
    key = _rgb_key(rgb).ravel().astype(np.int64)
    # Most frequent actual colour per palette bucket.
    pairs, counts = np.unique(index * (1 << 24) + key, return_counts=True)
    bucket, colour = pairs >> 24, pairs & 0xFFFFFF
    order = np.lexsort((-counts, bucket))  # per bucket, most frequent first
    first = np.r_[True, bucket[order][1:] != bucket[order][:-1]]
    chosen = colour[order][first]
    cols = np.stack([(chosen >> 16) & 255, (chosen >> 8) & 255, chosen & 255], axis=1).astype(
        np.uint8
    )
    distinct = len(cols)
    padded = np.vstack([cols, np.repeat(cols[:1], 256 - distinct, axis=0)])
    return Palette(padded, distinct, hashlib.sha256(padded.tobytes()).hexdigest())


def _rgb_key(rgb: NDArray[np.uint8]) -> NDArray[np.uint32]:
    r, g, b = (rgb[..., k].astype(np.uint32) for k in range(3))
    return ((r << 16) | (g << 8) | b).astype(np.uint32)


def map_to_palette(rgb: NDArray[np.uint8], palette: Palette) -> NDArray[np.uint8]:
    """Exact nearest palette entry (squared Euclidean RGB; ties -> lowest index) per pixel."""
    unique, inverse = np.unique(_rgb_key(rgb).ravel(), return_inverse=True)
    u = np.stack([(unique >> 16) & 255, (unique >> 8) & 255, unique & 255], axis=1).astype(np.int32)
    dist = ((u[:, None, :] - palette.colors[None, :, :].astype(np.int32)) ** 2).sum(axis=2)
    lut = dist.argmin(axis=1).astype(np.uint8)
    return lut[inverse].reshape(rgb.shape[:2])


def gif_frame_delays(path: Path) -> list[int]:
    """Per-frame delays (ms) as stored in a GIF file."""
    from PIL import Image

    with Image.open(path) as im:
        delays = []
        for k in range(int(getattr(im, "n_frames", 1))):
            im.seek(k)
            delays.append(int(im.info.get("duration", 0)))
    return delays


def _gif_timing(path: Path) -> dict[str, Any]:
    delays = gif_frame_delays(path)
    return {
        "frames_in_file": len(delays),
        "frame_delays_ms": sorted(set(delays)),
        "effective_fps": 1000.0 * len(delays) / sum(delays) if sum(delays) else None,
    }


class GifSink:
    """Fallback GIF encoder (Pillow) used only when ffmpeg is absent; capped at 300 frames.

    Pixels are mapped to the fixed palette exactly in NumPy (Pillow's own palette lookup is
    approximate and turns white grey). Pillow's multi-frame GIF writer keeps every palettised frame
    in memory until the file is written (about width x height bytes per frame).
    """

    def __init__(self, path: Path, fps: float, palette: Palette) -> None:
        from PIL import Image

        self._image = Image
        self.path = path
        self.palette = palette
        # GIF stores frame delays in hundredths of a second.
        self.delay_ms = max(1, round(100.0 / fps)) * 10
        self._flat_palette = palette.colors.ravel().tolist()
        self._frames: list[Any] = []

    def write(self, frame: NDArray[np.uint8]) -> None:
        """Map one frame exactly to the fixed palette and keep it for writing."""
        index = map_to_palette(frame[..., :3], self.palette)
        image = self._image.frombytes("P", (index.shape[1], index.shape[0]), index.tobytes())
        image.putpalette(self._flat_palette)
        self._frames.append(image)

    def close(self) -> dict[str, Any]:
        """Write the GIF to this sink's path and return encoder facts."""
        if not self._frames:
            raise RenderError("no frames were rendered")
        try:
            self._frames[0].save(
                self.path,
                format="GIF",
                save_all=True,
                append_images=self._frames[1:],
                duration=self.delay_ms,
                loop=0,
                optimize=False,
            )
            timing = _gif_timing(self.path)
        except BaseException:
            self.path.unlink(missing_ok=True)
            raise
        finally:
            self._frames.clear()
        import PIL

        return {
            "format": "gif",
            "encoder": "pillow",
            "library": f"Pillow {PIL.__version__}",
            "fallback_reason": "ffmpeg not found on PATH",
            **timing,
            "max_frames": GIF_MAX_FRAMES,
            "palette": self.palette.record(
                "exact nearest palette colour (squared Euclidean RGB), computed in NumPy"
            ),
            "reproducible": (
                "byte-identical output is expected only for the same Pillow version with the same "
                "frames"
            ),
            "buffering": "Pillow holds every palettised frame in memory until the file is written",
        }

    def abort(self) -> None:
        """Drop buffered frames and any partial file."""
        self._frames.clear()
        self.path.unlink(missing_ok=True)


class _FfmpegPipe:
    """Feed RGBA frames to an ffmpeg process through stdin (one frame in memory at a time)."""

    def __init__(
        self,
        path: Path,
        fps: float,
        width: int,
        height: int,
        *,
        middle: list[str],
        placeholders: dict[str, str],
        what: str,
    ) -> None:
        self.path, self.width, self.height = path, width, height
        exe = shutil.which("ffmpeg")
        if exe is None:
            raise EncoderNotFoundError(f"{what} needs the ffmpeg executable, which was not found")
        self.version = subprocess.run(
            [exe, "-version"], capture_output=True, text=True, check=False
        ).stdout.splitlines()[:1]
        rate = Fraction(fps).limit_denominator(100000)
        # Lives as long as the encoder process; closed in close()/abort().
        self._log: IO[bytes] = tempfile.TemporaryFile()  # noqa: SIM115
        cmd = [
            exe, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{width}x{height}",
            "-framerate", str(rate), "-i", "-", *middle, str(self.path),
        ]  # fmt: skip
        # Recorded verbatim in the metadata; machine-specific paths become placeholders.
        swap = {**placeholders, str(self.path): "<output>"}
        self.args = [swap.get(a, a) for a in cmd[1:]]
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

    def _finish(self) -> None:
        assert self._proc.stdin is not None
        self._proc.stdin.close()
        code = self._proc.wait()
        if code != 0:
            message = self._stderr()
            self.abort()
            raise RenderError(f"ffmpeg failed with exit code {code}: {message}")
        self._log.close()

    def _common(self) -> dict[str, Any]:
        return {
            "encoder": "ffmpeg",
            "ffmpeg_version": self.version[0] if self.version else None,
            "ffmpeg_args": self.args,
            "reproducible": (
                "byte-identical output is expected only for the same ffmpeg version (and build) "
                "with the same arguments and frames"
            ),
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
        self.path.unlink(missing_ok=True)
        self._log.close()


class FfmpegGifSink(_FfmpegPipe):
    """Streaming GIF: ffmpeg ``paletteuse`` with the fixed palette, no dithering, no frame cap."""

    def __init__(self, path: Path, fps: float, width: int, height: int, palette: Palette) -> None:
        from PIL import Image

        self.palette = palette
        handle = tempfile.NamedTemporaryFile(suffix=".png", delete=False)  # noqa: SIM115
        handle.close()
        self._palette_png = Path(handle.name)
        Image.fromarray(palette.colors.reshape(16, 16, 3)).save(self._palette_png)
        try:
            super().__init__(
                path, fps, width, height,
                middle=[
                    "-i", str(self._palette_png),
                    "-lavfi", "[0:v][1:v]paletteuse=dither=none",
                    "-loop", "0", "-fflags", "+bitexact", "-f", "gif",
                ],
                placeholders={str(self._palette_png): "<palette>"},
                what="streaming GIF output",
            )  # fmt: skip
        except BaseException:
            self._palette_png.unlink(missing_ok=True)
            raise

    def close(self) -> dict[str, Any]:
        """Finish encoding; read back the stored frame delays."""
        try:
            self._finish()
        finally:
            self._palette_png.unlink(missing_ok=True)
        return {
            "format": "gif",
            **self._common(),
            **_gif_timing(self.path),
            "palette": self.palette.record(
                "ffmpeg paletteuse (dither=none) with the fixed palette"
            ),
        }

    def abort(self) -> None:
        """Stop ffmpeg and delete the partial file and the palette image."""
        super().abort()
        self._palette_png.unlink(missing_ok=True)


class Mp4Sink(_FfmpegPipe):
    """H.264 MP4 through an ffmpeg pipe: one RGBA frame in memory at a time."""

    def __init__(self, path: Path, fps: float, width: int, height: int) -> None:
        require_ffmpeg()
        self.padded = (width + width % 2, height + height % 2)  # yuv420p needs even sizes
        super().__init__(
            path, fps, width, height,
            middle=[
                "-vf", f"pad={self.padded[0]}:{self.padded[1]}:0:0:white",
                "-c:v", "libx264", "-preset", MP4_PRESET, "-crf", str(MP4_CRF),
                "-pix_fmt", "yuv420p", "-fflags", "+bitexact", "-flags:v", "+bitexact",
                "-map_metadata", "-1", "-movflags", "+faststart", "-f", "mp4",
            ],
            placeholders={},
            what="MP4 output",
        )  # fmt: skip

    def close(self) -> dict[str, Any]:
        """Finish encoding and check ffmpeg's exit status (the file stays at this sink's path)."""
        self._finish()
        return {
            "format": "mp4",
            **self._common(),
            "codec": "libx264",
            "pix_fmt": "yuv420p",
            "crf": MP4_CRF,
            "preset": MP4_PRESET,
            "frame_size": [self.width, self.height],
            "padded_size": list(self.padded),
        }


def ffmpeg_available() -> bool:
    """Whether the ffmpeg executable is on PATH (selects the streaming GIF encoder)."""
    return shutil.which("ffmpeg") is not None

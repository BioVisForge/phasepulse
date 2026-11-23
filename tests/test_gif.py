"""GIF encoding: streaming ffmpeg with a fixed palette, exact capped Pillow fallback."""

import shutil
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from phasepulse import animate_phase, read_csv
from phasepulse.animation import _final_frame, plan_frames
from phasepulse.geometry import prepare
from phasepulse.render import PhaseScene

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


@pytest.fixture
def no_ffmpeg(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)


def decoded_last_frame(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        im.seek(im.n_frames - 1)
        return np.asarray(im.convert("RGB"))


def rendered_final_frame(orbit_csv: Path, n: int, dpi: int) -> np.ndarray:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    geom = prepare(ts, ("x", "y"))
    plan = plan_frames(ts, fps=10.0, n_frames=n)
    scene = PhaseScene(ts, geom, head=True, time_label=True, dpi=dpi)
    return _final_frame(ts, geom, plan, None, scene)[..., :3]


@needs_ffmpeg
def test_gif_uses_streaming_ffmpeg_with_fixed_palette_when_available(
    orbit_csv: Path, tmp_path: Path
) -> None:
    out = tmp_path / "o.gif"
    enc = animate_phase(
        orbit_csv, trajectory="trajectory", output=out, fps=10.0, n_frames=6, dpi=30
    ).metadata["animation"]["encoder"]
    assert enc["encoder"] == "ffmpeg" and enc["format"] == "gif"
    assert enc["ffmpeg_version"].startswith("ffmpeg version")
    assert "paletteuse=dither=none" in " ".join(enc["ffmpeg_args"])
    assert enc["ffmpeg_args"][-1] == "<output>" and "<palette>" in enc["ffmpeg_args"]
    assert "max_frames" not in enc
    assert "streamed" in enc["buffering"]
    assert enc["palette"]["entries"] == 256 and len(enc["palette"]["sha256"]) == 64
    assert enc["frames_in_file"] == 6 and enc["frame_delays_ms"] == [100]
    with Image.open(out) as im:
        assert im.n_frames == 6


@needs_ffmpeg
def test_ffmpeg_gif_is_not_capped(orbit_csv: Path, tmp_path: Path) -> None:
    enc = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "long.gif", n_frames=301, dpi=12
    ).metadata["animation"]["encoder"]
    assert enc["encoder"] == "ffmpeg" and enc["frames_in_file"] == 301


@needs_ffmpeg
def test_ffmpeg_gif_bytes_identical_across_runs(orbit_csv: Path, tmp_path: Path) -> None:
    a, b = tmp_path / "a.gif", tmp_path / "b.gif"
    for out in (a, b):
        animate_phase(orbit_csv, trajectory="trajectory", output=out, n_frames=8, dpi=30)
    assert a.read_bytes() == b.read_bytes()


def test_pillow_fallback_records_encoder_reason_and_cap(
    orbit_csv: Path, tmp_path: Path, no_ffmpeg: None
) -> None:
    enc = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "p.gif", fps=10.0, n_frames=4, dpi=30
    ).metadata["animation"]["encoder"]
    assert enc["encoder"] == "pillow" and enc["library"].startswith("Pillow ")
    assert enc["fallback_reason"] == "ffmpeg not found on PATH"
    assert enc["max_frames"] == 300 and "holds every" in enc["buffering"]
    assert enc["palette"]["mapping"].startswith("exact nearest palette colour")
    assert enc["frame_delays_ms"] == [100]


@needs_ffmpeg
def test_both_encoders_use_the_same_palette(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ff = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "f.gif", n_frames=3, dpi=30
    )
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)
    pil = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "p.gif", n_frames=3, dpi=30
    )
    assert (
        ff.metadata["animation"]["encoder"]["palette"]["sha256"]
        == pil.metadata["animation"]["encoder"]["palette"]["sha256"]
    )


@pytest.mark.parametrize("force_fallback", [False, True])
def test_gif_keeps_white_white_and_matches_the_rendered_frame(
    orbit_csv: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, force_fallback: bool
) -> None:
    if force_fallback:
        monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)
    elif shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg not installed")
    out = tmp_path / "w.gif"
    animate_phase(orbit_csv, trajectory="trajectory", output=out, fps=10.0, n_frames=5, dpi=40)
    got = decoded_last_frame(out)
    want = rendered_final_frame(orbit_csv, 5, 40)
    assert got[1, 1].tolist() == [255, 255, 255]  # no greying of the white background
    exact = float((got == want).all(axis=2).mean())
    assert exact > 0.97, exact

from pathlib import Path

import numpy as np
import pytest
from matplotlib.colors import to_hex
from PIL import Image

from phasepulse import InputError, animate_phase, plot_phase, read_csv
from phasepulse.geometry import prepare
from phasepulse.render import THEMES, TRAJECTORY_COLORS, PhaseScene


def test_light_is_the_default_theme(orbit_csv: Path, tmp_path: Path) -> None:
    meta = plot_phase(orbit_csv, trajectory="trajectory", output=tmp_path / "l.png").metadata
    assert meta["render"]["theme"]["name"] == "light"


@pytest.mark.parametrize("axes", [("x", "y"), ("x", "y", "z")])
def test_dark_theme_colours_every_non_data_element(orbit_csv: Path, axes: tuple[str, ...]) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    scene = PhaseScene(ts, prepare(ts, axes), theme="dark", title="T")
    dark = THEMES["dark"]
    fig, ax = scene.figure, scene.ax
    assert to_hex(fig.get_facecolor()) == dark["background"]
    assert to_hex(ax.get_facecolor()) == dark["background"]
    assert to_hex(ax.xaxis.label.get_color()) == dark["text"]
    assert to_hex(ax.title.get_color()) == dark["text"]
    assert {to_hex(t.get_color()) for t in ax.get_legend().get_texts()} == {dark["text"]}
    assert to_hex(ax.xaxis.get_ticklabels()[0].get_color()) == dark["text"]
    # Data colours are the same in both themes (user decision).
    art = scene.artists[0]
    assert art is not None and to_hex(art.line.get_color()[0]) == TRAJECTORY_COLORS[0].lower()
    # The open start marker is filled with the background colour, not white.
    assert to_hex(art.start.get_markerfacecolor()) == dark["background"]


def test_dark_png_background_pixels(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "d.png"
    meta = plot_phase(orbit_csv, trajectory="trajectory", output=out, theme="dark", dpi=50).metadata
    corner = np.asarray(Image.open(out).convert("RGB"))[1, 1]
    assert "#{:02x}{:02x}{:02x}".format(*corner) == THEMES["dark"]["background"]
    assert meta["render"]["theme"] == {"name": "dark", **THEMES["dark"]}


def test_dark_animation(orbit_csv: Path, tmp_path: Path) -> None:
    result = animate_phase(
        orbit_csv,
        trajectory="trajectory",
        output=tmp_path / "d.gif",
        n_frames=2,
        dpi=20,
        theme="dark",
    )
    assert result.metadata["render"]["theme"]["name"] == "dark"


def test_unknown_theme(orbit_csv: Path, tmp_path: Path) -> None:
    with pytest.raises(InputError, match="unknown theme 'sepia'; use light or dark"):
        plot_phase(orbit_csv, trajectory="trajectory", output=tmp_path / "x.png", theme="sepia")

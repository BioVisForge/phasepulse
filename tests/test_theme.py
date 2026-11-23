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


# ----------------------------------------------------------------------------- contrast-safe styles


def wcag_ratio(a: str, b: str) -> float:
    # Independent WCAG 2.x implementation (not the package's).
    def lum(h: str) -> float:
        c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    hi, lo = sorted([lum(a), lum(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_every_default_line_colour_reaches_3_to_1(theme: str) -> None:
    from phasepulse.render import trajectory_style

    bg = THEMES[theme]["background"]
    for j in range(60):
        colour, _, _ = trajectory_style(j, theme)
        assert wcag_ratio(colour, bg) >= 3.0, (theme, j, colour)


def test_light_theme_switches_line_style_instead_of_reusing_failing_colours() -> None:
    from phasepulse.render import trajectory_style

    light = [trajectory_style(j, "light")[:2] for j in range(9)]
    assert light[:4] == [
        ("#0072B2", "solid"),
        ("#D55E00", "solid"),
        ("#009E73", "solid"),
        ("#CC79A7", "solid"),
    ]
    assert light[4:9] == [
        ("#0072B2", "dashed"),
        ("#D55E00", "dashed"),
        ("#009E73", "dashed"),
        ("#CC79A7", "dashed"),
        ("#0072B2", "dotted"),
    ]
    dark = [trajectory_style(j, "dark")[:2] for j in range(8)]
    assert [c for c, _ in dark[:7]] == list(TRAJECTORY_COLORS) and {s for _, s in dark[:7]} == {
        "solid"
    }
    assert dark[7] == ("#0072B2", "dashed")
    assert (
        len(
            set(
                light[:16]
                if len(light) >= 16
                else [trajectory_style(j, "light")[:2] for j in range(16)]
            )
        )
        == 16
    )


def test_styles_are_drawn_and_recorded(tmp_path: Path) -> None:
    from phasepulse import TrajectorySet

    t = np.linspace(0, 1, 20)
    ts = TrajectorySet.from_trajectories(
        [(f"t{j}", t, np.column_stack([t, t * j])) for j in range(6)], states=["x", "y"]
    )
    result = plot_phase(ts, output=tmp_path / "s.svg")
    styles = [tr["style"] for tr in result.metadata["trajectories"]]
    assert styles[4] == {"color": "#0072B2", "linestyle": "dashed"}
    assert styles[0] == {"color": "#0072B2", "linestyle": "solid"}
    scene = PhaseScene(ts, prepare(ts, ("x", "y")))
    art = scene.artists[4]
    assert art is not None
    ((_offset, dashes),) = art.line.get_linestyle()
    assert dashes is not None and len(dashes) == 2  # dashed: on/off pattern
    assert to_hex(art.line.get_color()[0]) == "#0072b2"

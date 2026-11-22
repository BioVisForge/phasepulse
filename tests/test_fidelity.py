"""Rendered output must contain every drawn sample: no backend path simplification."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from phasepulse import TrajectorySet, plot_phase

SVG = "{http://www.w3.org/2000/svg}"


def long_gapped() -> TrajectorySet:
    # 2000 samples on a very gentle arc: Matplotlib's default path simplification (threshold 1/9 px,
    # active for paths with >= 128 vertices) would merge most of these nearly collinear vertices.
    n = 2000
    t = np.linspace(0.0, 1.0, n)
    values = np.column_stack([t, 1e-3 * np.sin(np.pi * t), 0.1 * t])
    values[700:705, 0] = np.nan  # gap: segments [0, 700) and [705, 2000)
    return TrajectorySet.from_arrays(values, time=t, states=["x", "y", "z"])


def svg_vertex_counts(path: Path, gid: str) -> list[int]:
    root = ET.parse(path).getroot()
    group = next(g for g in root.iter(f"{SVG}g") if g.get("id") == gid)
    counts = []
    for p in group.iter(f"{SVG}path"):
        d = p.get("d", "")
        counts.append(len(re.findall(r"[ML]\s", d)))
    return counts


@pytest.mark.parametrize("axes", [("x", "y"), ("x", "y", "z")])
def test_svg_path_vertices_equal_drawn_samples(tmp_path: Path, axes: tuple[str, ...]) -> None:
    out = tmp_path / "long.svg"
    plot_phase(long_gapped(), axes=axes, output=out)
    assert svg_vertex_counts(out, "line:trajectory") == [700, 1295]


def test_metadata_records_disabled_path_simplification(tmp_path: Path) -> None:
    result = plot_phase(long_gapped(), axes=("x", "y"), output=tmp_path / "l.svg")
    assert result.metadata["render"]["path_simplify"] is False


def zigzag_with_spikes() -> TrajectorySet:
    # 400 samples of a sharp zigzag (alternating +-1) with single-sample spikes to +-50: every
    # vertex is a corner. Simplification, smoothing or decimation would visibly move these.
    n = 400
    t = np.arange(n, dtype=float)
    y = np.where(np.arange(n) % 2 == 0, -1.0, 1.0)
    y[[57, 211, 333]] = [50.0, -50.0, 50.0]
    return TrajectorySet.from_arrays(np.column_stack([t, y]), time=t, states=["x", "y"])


def test_sharp_corners_and_spikes_reach_the_svg_exactly(tmp_path: Path) -> None:
    from phasepulse.geometry import prepare
    from phasepulse.render import render_static, save_figure

    ts = zigzag_with_spikes()
    fig = render_static(ts, prepare(ts, ("x", "y")), dpi=72)  # 72 dpi: SVG units equal pixels
    out = tmp_path / "zigzag.svg"
    save_figure(fig, out)
    ax = fig.axes[0]
    expected = ax.transData.transform(ts.values)
    expected[:, 1] = fig.bbox.height - expected[:, 1]  # SVG y axis points down
    root = ET.parse(out).getroot()
    group = next(g for g in root.iter(f"{SVG}g") if g.get("id") == "line:trajectory")
    (path,) = group.iter(f"{SVG}path")
    nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", path.get("d", ""))]
    got = np.array(nums).reshape(-1, 2)
    assert got.shape == expected.shape
    np.testing.assert_allclose(got, expected, atol=1e-3)  # SVG stores 6 significant decimals

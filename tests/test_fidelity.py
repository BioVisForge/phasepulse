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

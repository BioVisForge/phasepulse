import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from phasepulse import InputError, PlotResult, TrajectorySet, plot_phase, validate_trajectories


def test_svg_written_and_parses(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "orbit.svg"
    result = plot_phase(orbit_csv, axes=("x", "y"), trajectory="trajectory", output=out)
    assert isinstance(result, PlotResult)
    assert result.output == out
    root = ET.parse(out).getroot()
    assert root.tag.endswith("svg")
    assert len(root.findall(".//{http://www.w3.org/2000/svg}path")) > 10


def test_svg_is_byte_deterministic(orbit_csv: Path, tmp_path: Path) -> None:
    a, b = tmp_path / "a.svg", tmp_path / "b.svg"
    plot_phase(orbit_csv, axes=("x", "y"), trajectory="trajectory", output=a)
    plot_phase(orbit_csv, axes=("x", "y"), trajectory="trajectory", output=b)
    assert a.read_bytes() == b.read_bytes()
    meta_a = json.loads((tmp_path / "a.svg.metadata.json").read_text())
    meta_b = json.loads((tmp_path / "b.svg.metadata.json").read_text())
    assert {**meta_a, "output": None} == {**meta_b, "output": None}


def test_metadata_sidecar_written(gaps_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "gaps.svg"
    result = plot_phase(
        gaps_csv, axes=("x", "y"), trajectory="trajectory", output=out, units={"x": "a.u."}
    )
    assert result.metadata_path == tmp_path / "gaps.svg.metadata.json"
    meta = json.loads(result.metadata_path.read_text())
    assert meta == result.metadata
    assert meta["trajectories"][0]["n_segments"] == 2
    assert meta["trajectories"][0]["nan_samples"] == 3
    assert meta["units"] == {"x": "a.u.", "y": None}
    assert meta["render"]["format"] == "svg"


def test_metadata_can_be_disabled(orbit_csv: Path, tmp_path: Path) -> None:
    result = plot_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "o.svg", metadata=False
    )
    assert result.metadata_path is None
    assert not (tmp_path / "o.svg.metadata.json").exists()


@pytest.mark.parametrize(("suffix", "magic"), [(".png", b"\x89PNG"), (".pdf", b"%PDF")])
def test_png_and_pdf(orbit_csv: Path, tmp_path: Path, suffix: str, magic: bytes) -> None:
    out = tmp_path / f"orbit{suffix}"
    plot_phase(orbit_csv, trajectory="trajectory", output=out)
    assert out.read_bytes().startswith(magic)


def test_png_pixel_size(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "orbit.png"
    plot_phase(orbit_csv, trajectory="trajectory", output=out, figsize=(4.0, 3.0), dpi=100)
    header = out.read_bytes()[16:24]
    assert (int.from_bytes(header[:4], "big"), int.from_bytes(header[4:], "big")) == (400, 300)


def test_trajectory_set_input(tmp_path: Path) -> None:
    t = np.linspace(0, 6, 50)
    ts = TrajectorySet.from_arrays(
        np.column_stack([np.cos(t), np.sin(t)]), time=t, states=["u", "v"]
    )
    result = plot_phase(ts, axes=("u", "v"), output=tmp_path / "uv.svg")
    assert result.metadata["input"]["source"] == "arrays"


def test_file_options_rejected_for_trajectory_set(tmp_path: Path) -> None:
    ts = TrajectorySet.from_arrays(np.eye(2), time=[0, 1], states=["x", "y"])
    with pytest.raises(InputError, match="units"):
        plot_phase(ts, output=tmp_path / "o.svg", units={"x": "m"})


def test_raw_array_input_explains_from_arrays(tmp_path: Path) -> None:
    with pytest.raises(InputError, match=r"TrajectorySet\.from_arrays"):
        plot_phase(np.zeros((3, 2)), output=tmp_path / "o.svg")  # type: ignore[arg-type]


def test_unsupported_extension_message(orbit_csv: Path, tmp_path: Path) -> None:
    with pytest.raises(InputError, match=r"unsupported output format '\.jpg'.*\.svg, \.png, \.pdf"):
        plot_phase(orbit_csv, trajectory="trajectory", output=tmp_path / "o.jpg")


def test_missing_output_directory(orbit_csv: Path, tmp_path: Path) -> None:
    with pytest.raises(InputError, match=r"output directory .* does not exist"):
        plot_phase(orbit_csv, trajectory="trajectory", output=tmp_path / "no" / "o.svg")


def test_validate_report(orbit_csv: Path) -> None:
    report = validate_trajectories(orbit_csv, trajectory="trajectory")
    assert report["valid"] is True
    assert report["n_trajectories"] == 2
    assert [t["id"] for t in report["trajectories"]] == ["orbit", "spiral"]
    assert report["trajectories"][0]["nonfinite"] == {"x": 0, "y": 0, "z": 0}
    assert report["trajectories"][1]["t_end"] == pytest.approx(14.0)


def test_validate_report_counts_gaps(gaps_csv: Path) -> None:
    report = validate_trajectories(gaps_csv, trajectory="trajectory")
    assert report["trajectories"][0]["nonfinite"] == {"x": 3, "y": 0}


def test_metadata_records_marker_samples(write_csv, tmp_path: Path) -> None:  # type: ignore[no-untyped-def]
    # Row 2 (file line 2) has x missing, so the start marker is on sample 1 (file line 3).
    path = write_csv("id,time,x,y\na,0,,0\na,1,1,1\na,2,2,4\na,3,3,9\nb,5,0,0\nb,6,1,1\n")
    meta = plot_phase(path, trajectory="id", output=tmp_path / "m.svg").metadata
    a, b = meta["trajectories"]
    assert a["start_marker"] == {"sample": 1, "time": 1.0, "file_line": 3}
    assert a["end_marker"] == {"sample": 3, "time": 3.0, "file_line": 5}
    assert b["start_marker"] == {"sample": 0, "time": 5.0, "file_line": 6}


def test_metadata_marker_samples_without_file_lines_and_disabled(tmp_path: Path) -> None:
    ts = TrajectorySet.from_arrays(np.eye(2), time=[0.0, 1.0], states=["x", "y"])
    meta = plot_phase(ts, output=tmp_path / "m.svg").metadata
    assert meta["trajectories"][0]["end_marker"] == {"sample": 1, "time": 1.0, "file_line": None}
    off = plot_phase(ts, output=tmp_path / "n.svg", show_markers=False).metadata
    assert off["trajectories"][0]["start_marker"] is None


def test_metadata_records_matplotlib_version_and_resolved_font(
    orbit_csv: Path, tmp_path: Path
) -> None:
    import matplotlib

    meta = plot_phase(orbit_csv, trajectory="trajectory", output=tmp_path / "f.svg").metadata
    render = meta["render"]
    assert render["matplotlib_version"] == matplotlib.__version__
    font = render["font"]
    assert font["family"]
    assert font["file"].lower().endswith((".ttf", ".otf", ".ttc"))
    assert "/" not in font["file"]  # file name only; local paths are not recorded
    assert font["size_pt"] == pytest.approx(matplotlib.rcParams["font.size"])

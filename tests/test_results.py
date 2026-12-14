"""to_dict() and the CLI JSON come from the same source as the metadata sidecar."""

import json
from pathlib import Path

import pytest

from phasepulse import animate_phase, plot_phase
from phasepulse.cli import main

# to_dict key -> path into the written sidecar JSON (independent of the implementation).
SHARED = {
    "format": ("render", "format"),
    "axes": ("axes",),
    "units": ("units",),
    "time_unit": ("time_unit",),
    "n_trajectories": ("input", "n_trajectories"),
    "n_samples": ("input", "n_samples"),
    "transformations": ("transformations",),
}
ANIMATION_SHARED = {
    "fps": ("animation", "fps"),
    "n_frames": ("animation", "n_frames"),
    "duration_s": ("animation", "duration_s"),
    "time_range": ("animation", "time_range"),
}


def dig(meta: dict, path: tuple[str, ...]) -> object:  # type: ignore[type-arg]
    for key in path:
        meta = meta[key]
    return meta


def check_overlap(summary: dict, sidecar: dict, mapping: dict[str, tuple[str, ...]]) -> None:  # type: ignore[type-arg]
    for key, path in mapping.items():
        assert summary[key] == dig(sidecar, path), key
    per_traj = [
        {k: t[k] for k in ("id", "n_samples", "n_segments", "nan_samples", "inf_samples")}
        for t in sidecar["trajectories"]
    ]
    assert summary["trajectories"] == per_traj


def test_plot_result_to_dict_matches_sidecar(gaps_csv: Path, tmp_path: Path) -> None:
    result = plot_phase(
        gaps_csv, trajectory="trajectory", output=tmp_path / "g.svg", units={"x": "mM"}
    )
    data = result.to_dict()
    sidecar = json.loads((tmp_path / "g.svg.metadata.json").read_text())
    assert data["output"] == str(tmp_path / "g.svg")
    assert data["metadata_path"] == str(tmp_path / "g.svg.metadata.json")
    check_overlap(data, sidecar, SHARED)
    json.dumps(data, allow_nan=False)  # strict JSON


def test_animation_result_to_dict_matches_sidecar(orbit_csv: Path, tmp_path: Path) -> None:
    result = animate_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "a.gif", n_frames=4, dpi=20
    )
    data = result.to_dict()
    sidecar = json.loads((tmp_path / "a.gif.metadata.json").read_text())
    check_overlap(data, sidecar, {**SHARED, **ANIMATION_SHARED})
    assert data["encoder"]["frames_in_file"] == sidecar["animation"]["encoder"]["frames_in_file"]


def test_to_dict_without_sidecar(orbit_csv: Path, tmp_path: Path) -> None:
    data = plot_phase(
        orbit_csv, trajectory="trajectory", output=tmp_path / "n.svg", metadata=False
    ).to_dict()
    assert data["metadata_path"] is None and data["n_trajectories"] == 2


@pytest.mark.parametrize("command", ["plot", "animate"])
def test_cli_prints_to_dict_json(
    orbit_csv: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    out = tmp_path / ("o.svg" if command == "plot" else "o.gif")
    args = [command, str(orbit_csv), "--trajectory-id", "trajectory", "-o", str(out)]
    if command == "animate":
        args += ["--n-frames", "3", "--dpi", "20"]
    assert main(args) == 0
    printed = json.loads(capsys.readouterr().out)
    sidecar = json.loads(Path(str(out) + ".metadata.json").read_text())
    assert printed["output"] == str(out)
    check_overlap(printed, sidecar, SHARED if command == "plot" else {**SHARED, **ANIMATION_SHARED})

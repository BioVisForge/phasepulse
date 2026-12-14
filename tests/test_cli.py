import json
from pathlib import Path

import pytest

from phasepulse import __version__
from phasepulse.cli import main


def test_cli_plot_orbit(
    orbit_csv: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "orbit.svg"
    code = main(
        [
            "plot",
            str(orbit_csv),
            "--x",
            "x",
            "--y",
            "y",
            "--trajectory-id",
            "trajectory",
            "-o",
            str(out),
        ]
    )
    assert code == 0
    assert out.read_bytes().startswith(b"<?xml")
    assert (tmp_path / "orbit.svg.metadata.json").is_file()
    assert json.loads(capsys.readouterr().out)["output"] == str(out)


def test_cli_validate_json(gaps_csv: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["validate", str(gaps_csv), "--trajectory-id", "trajectory"])
    assert code == 0
    report = json.loads(capsys.readouterr().out)
    assert report["valid"] is True
    assert report["trajectories"][0]["nonfinite"] == {"x": 3, "y": 0}


def test_cli_input_error_exit_2_no_traceback(
    write_csv, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:  # type: ignore[no-untyped-def]
    path = write_csv("time,x,y\n0,1,1\n0,2,2\n")
    code = main(["plot", str(path), "--x", "x", "--y", "y", "-o", str(tmp_path / "o.svg")])
    assert code == 2
    err = capsys.readouterr().err
    assert err.startswith("phasepulse: error: TimeOrderError: ")
    assert "file line 3" in err
    assert "Traceback" not in err


def test_cli_validate_reports_invalid_input(write_csv, capsys: pytest.CaptureFixture[str]) -> None:  # type: ignore[no-untyped-def]
    code = main(["validate", str(write_csv("time,x\n0,abc\n"))])
    assert code == 2
    assert "is not a number" in capsys.readouterr().err


def test_unsupported_extension_message(
    orbit_csv: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    code = main(
        ["plot", str(orbit_csv), "--trajectory-id", "trajectory", "-o", str(tmp_path / "o.gif")]
    )
    assert code == 2
    assert "unsupported output format '.gif'" in capsys.readouterr().err


def test_cli_unit_parsing(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "o.svg"
    main(
        [
            "plot",
            str(orbit_csv),
            "--trajectory-id",
            "trajectory",
            "-o",
            str(out),
            "--unit",
            "x=mM",
            "--unit",
            "y=µM",
            "--time-unit",
            "s",
            "--states",
            "x,y",
        ]
    )
    meta = json.loads((tmp_path / "o.svg.metadata.json").read_text(encoding="utf-8"))
    assert meta["units"] == {"x": "mM", "y": "µM"}
    assert meta["time_unit"] == "s"
    assert meta["input"]["states"] == ["x", "y"]


def test_cli_bad_unit_syntax(
    orbit_csv: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["plot", str(orbit_csv), "-o", str(tmp_path / "o.svg"), "--unit", "mM"])
    assert exc.value.code == 2
    assert "expected NAME=UNIT" in capsys.readouterr().err


def test_cli_no_metadata_and_options(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "o.png"
    code = main(
        [
            "plot",
            str(orbit_csv),
            "--trajectory-id",
            "trajectory",
            "-o",
            str(out),
            "--no-metadata",
            "--title",
            "T",
            "--equal-aspect",
            "--no-markers",
            "--width",
            "4",
            "--height",
            "3",
            "--dpi",
            "50",
        ]
    )
    assert code == 0
    assert out.read_bytes()[16:24] == (200).to_bytes(4, "big") + (150).to_bytes(4, "big")
    assert not (tmp_path / "o.png.metadata.json").exists()


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"phasepulse {__version__}"


def test_no_command_prints_usage(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main([])
    assert exc.value.code == 2


def test_python_dash_m_entry_point(orbit_csv: Path, tmp_path: Path) -> None:
    import subprocess
    import sys

    out = tmp_path / "m.svg"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "phasepulse",
            "plot",
            str(orbit_csv),
            "--trajectory-id",
            "trajectory",
            "-o",
            str(out),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert out.is_file()


def test_cli_plot_3d(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "o3.svg"
    code = main(
        [
            "plot",
            str(orbit_csv),
            "--trajectory-id",
            "trajectory",
            "--x",
            "x",
            "--y",
            "y",
            "--z",
            "z",
            "--elev",
            "20",
            "--azim",
            "-30",
            "-o",
            str(out),
        ]
    )
    assert code == 0
    meta = json.loads((tmp_path / "o3.svg.metadata.json").read_text())
    assert meta["axes"] == ["x", "y", "z"]
    assert meta["render"]["camera"]["azim"] == -30.0


@pytest.mark.parametrize("command", ["plot", "validate"])
def test_cli_backward_time_within_trajectory_exits_2(
    write_csv,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    command: str,  # type: ignore[no-untyped-def]
) -> None:
    # Trajectory 'b' goes backwards (t=2.0 then 1.5); trajectory 'a' restarting at t=0 is legal.
    path = write_csv("id,time,x,y\na,0,0,0\na,1,1,1\nb,0,0,0\nb,2.0,1,1\nb,1.5,2,2\n")
    args = [command, str(path), "--trajectory-id", "id"]
    if command == "plot":
        args += ["-o", str(tmp_path / "o.svg")]
    assert main(args) == 2
    err = capsys.readouterr().err
    assert err.startswith("phasepulse: error: TimeOrderError: ")
    assert "trajectory 'b': sample 2 (file line 6)" in err
    assert "t=1.5 follows t=2" in err
    assert "never reorders" in err
    assert not (tmp_path / "o.svg").exists()


def test_cli_animate_gif(
    orbit_csv: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "o.gif"
    code = main(
        [
            "animate",
            str(orbit_csv),
            "--trajectory-id",
            "trajectory",
            "--x",
            "x",
            "--y",
            "y",
            "--fps",
            "8",
            "--n-frames",
            "5",
            "--dpi",
            "40",
            "--time-unit",
            "s",
            "-o",
            str(out),
        ]
    )
    assert code == 0
    meta = json.loads((tmp_path / "o.gif.metadata.json").read_text())
    assert (meta["animation"]["fps"], meta["animation"]["n_frames"]) == (8.0, 5)
    assert meta["time_unit"] == "s"
    assert json.loads(capsys.readouterr().out)["output"] == str(out)


def test_cli_animate_duration_trail_and_3d(orbit_csv: Path, tmp_path: Path) -> None:
    out = tmp_path / "o3.gif"
    code = main(
        [
            "animate",
            str(orbit_csv),
            "--trajectory-id",
            "trajectory",
            "--z",
            "z",
            "--fps",
            "4",
            "--duration",
            "1",
            "--trail",
            "2.5",
            "--no-head",
            "--no-time-label",
            "--dpi",
            "30",
            "-o",
            str(out),
        ]
    )
    assert code == 0
    anim = json.loads((tmp_path / "o3.gif.metadata.json").read_text())["animation"]
    assert (anim["n_frames"], anim["n_frames_source"], anim["trail"], anim["head_marker"]) == (
        4,
        "duration",
        2.5,
        None,
    )


def test_cli_animate_duration_and_n_frames_are_exclusive(
    orbit_csv: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as exc:
        main(
            [
                "animate",
                str(orbit_csv),
                "-o",
                str(tmp_path / "o.gif"),
                "--duration",
                "1",
                "--n-frames",
                "3",
            ]
        )
    assert exc.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err


def test_cli_animate_mp4_without_ffmpeg_exits_2(
    orbit_csv: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("phasepulse.encode.shutil.which", lambda name: None)
    code = main(
        ["animate", str(orbit_csv), "--trajectory-id", "trajectory", "-o", str(tmp_path / "o.mp4")]
    )
    assert code == 2
    assert "EncoderNotFoundError" in capsys.readouterr().err
    assert not (tmp_path / "o.mp4").exists()


def test_cli_animate_gif_over_cap_exits_2_and_suggests_mp4(
    orbit_csv: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "phasepulse.encode.shutil.which", lambda name: None
    )  # cap = Pillow fallback
    code = main(
        [
            "animate",
            str(orbit_csv),
            "--trajectory-id",
            "trajectory",
            "--n-frames",
            "301",
            "-o",
            str(tmp_path / "o.gif"),
        ]
    )
    assert code == 2
    err = capsys.readouterr().err
    assert "GIF output is limited to 300 frames" in err and ".mp4" in err
    assert not (tmp_path / "o.gif").exists()

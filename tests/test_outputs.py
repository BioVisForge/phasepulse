"""OSError while writing outputs: clear error (CLI exit 2) and never a partial or orphaned file."""

import os
import sys
from pathlib import Path

import pytest

from phasepulse import OutputError, animate_phase, plot_phase
from phasepulse.cli import main


def files(directory: Path) -> list[str]:
    return sorted(p.name for p in directory.iterdir())


@pytest.fixture
def out_dir(tmp_path: Path) -> Path:
    d = tmp_path / "out"
    d.mkdir()
    return d


def disk_full_after_some_bytes(
    path: str | os.PathLike[str], *args: object, **kwargs: object
) -> None:
    Path(path).write_bytes(b"partial")
    raise OSError(28, "No space left on device")


def test_static_save_failure_leaves_nothing(
    orbit_csv: Path, out_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "matplotlib.figure.Figure.savefig",
        lambda self, path, **kw: disk_full_after_some_bytes(path),
    )
    with pytest.raises(OutputError, match=r"could not write .*orbit\.svg.*No space left on device"):
        plot_phase(orbit_csv, trajectory="trajectory", output=out_dir / "orbit.svg")
    assert files(out_dir) == []


def test_metadata_failure_does_not_publish_the_figure(
    orbit_csv: Path, out_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "phasepulse.metadata.Path.write_text",
        lambda self, *a, **k: disk_full_after_some_bytes(self),
    )
    with pytest.raises(OutputError, match="metadata"):
        plot_phase(orbit_csv, trajectory="trajectory", output=out_dir / "orbit.png")
    assert files(out_dir) == []


def test_animation_metadata_failure_does_not_publish_the_gif(
    orbit_csv: Path, out_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "phasepulse.metadata.Path.write_text",
        lambda self, *a, **k: disk_full_after_some_bytes(self),
    )
    with pytest.raises(OutputError):
        animate_phase(
            orbit_csv, trajectory="trajectory", output=out_dir / "o.gif", n_frames=3, dpi=30
        )
    assert files(out_dir) == []


@pytest.mark.skipif(
    sys.platform == "win32" or os.geteuid() == 0, reason="POSIX permissions; root ignores them"
)
@pytest.mark.parametrize(("command", "name"), [("plot", "o.svg"), ("animate", "o.gif")])
def test_cli_unwritable_output_directory_exits_2(
    orbit_csv: Path, out_dir: Path, capsys: pytest.CaptureFixture[str], command: str, name: str
) -> None:
    out_dir.chmod(0o500)
    try:
        args = [command, str(orbit_csv), "--trajectory-id", "trajectory", "-o", str(out_dir / name)]
        if command == "animate":
            args += ["--n-frames", "2", "--dpi", "20"]
        assert main(args) == 2
    finally:
        out_dir.chmod(0o700)
    err = capsys.readouterr().err
    assert err.startswith("phasepulse: error: OutputError: could not write")
    assert "Permission denied" in err and "Traceback" not in err
    assert files(out_dir) == []


@pytest.mark.skipif(
    sys.platform == "win32" or os.geteuid() == 0, reason="POSIX permissions; root ignores them"
)
def test_cli_unreadable_input_exits_2(
    write_csv, out_dir: Path, capsys: pytest.CaptureFixture[str]
) -> None:  # type: ignore[no-untyped-def]
    path = write_csv("time,x,y\n0,1,1\n")
    path.chmod(0o000)
    try:
        assert main(["plot", str(path), "-o", str(out_dir / "o.svg")]) == 2
    finally:
        path.chmod(0o600)
    err = capsys.readouterr().err
    assert "Permission denied" in err and "Traceback" not in err


def test_successful_write_leaves_no_partial_files(orbit_csv: Path, out_dir: Path) -> None:
    plot_phase(orbit_csv, trajectory="trajectory", output=out_dir / "ok.pdf")
    assert files(out_dir) == ["ok.pdf", "ok.pdf.metadata.json"]


def test_publish_rolls_back_when_a_later_rename_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from phasepulse import output as output_module

    real_replace = os.replace
    calls = {"n": 0}

    def flaky_replace(src: str | os.PathLike[str], dst: str | os.PathLike[str]) -> None:
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError(5, "Input/output error")
        real_replace(src, dst)

    monkeypatch.setattr(output_module.os, "replace", flaky_replace)
    with (
        pytest.raises(OutputError, match=r"could not write metadata .*b\.json.*Input/output error"),
        output_module.OutputSet() as outs,
    ):
        outs.stage(tmp_path / "a.svg", lambda p: Path(p).write_text("a"), "figure")
        outs.stage(tmp_path / "b.json", lambda p: Path(p).write_text("b"), "metadata")
        outs.publish()
    assert files(tmp_path) == []

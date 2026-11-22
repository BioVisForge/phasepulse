import shutil
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import xarray as xr
from scipy.integrate import solve_ivp

from phasepulse import (
    InputError,
    OptionalDependencyError,
    PhasePulseWarning,
    TimeOrderError,
    TrajectorySet,
    from_jax,
    from_pandas,
    from_scipy,
    from_xarray,
    read_csv,
    read_npz,
)

ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- ragged / dense NumPy


def test_from_trajectories_ragged_lengths_and_grids() -> None:
    ts = TrajectorySet.from_trajectories(
        [
            ("a", [0.0, 0.1, 0.5], np.zeros((3, 2))),
            ("b", [10.0, 10.001], np.ones((2, 2))),
        ],
        states=["x", "y"],
        units={"x": "nM"},
    )
    assert ts.ids == ("a", "b")
    assert ts.offsets.tolist() == [0, 3, 5]
    assert ts.time.tolist() == [0.0, 0.1, 0.5, 10.0, 10.001]
    assert ts.provenance["source"] == "arrays (ragged)"


def test_from_trajectories_shape_error_names_trajectory() -> None:
    with pytest.raises(
        InputError, match=r"trajectory 'b'.*time has 2 samples but values has 3 rows"
    ):
        TrajectorySet.from_trajectories(
            [("a", [0.0], np.zeros((1, 2))), ("b", [0.0, 1.0], np.zeros((3, 2)))], states=["x", "y"]
        )


def test_from_trajectories_empty() -> None:
    with pytest.raises(InputError, match="at least one trajectory"):
        TrajectorySet.from_trajectories([], states=["x"])


def test_from_dense_shared_time() -> None:
    values = np.arange(2 * 3 * 2, dtype=float).reshape(2, 3, 2)
    ts = TrajectorySet.from_dense(values, time=[0.0, 1.0, 3.0], states=["x", "y"], ids=["p", "q"])
    assert ts.ids == ("p", "q")
    assert ts.time.tolist() == [0.0, 1.0, 3.0, 0.0, 1.0, 3.0]
    assert ts.values[3].tolist() == [6.0, 7.0]


def test_from_dense_per_trajectory_time_and_default_ids() -> None:
    values = np.zeros((2, 2, 1))
    ts = TrajectorySet.from_dense(values, time=[[0.0, 1.0], [5.0, 9.0]], states=["x"])
    assert ts.ids == ("0", "1")
    assert ts.time.tolist() == [0.0, 1.0, 5.0, 9.0]


def test_from_dense_shape_errors() -> None:
    with pytest.raises(InputError, match=r"values must be 3D \(n_trajectory, n_time, n_state\)"):
        TrajectorySet.from_dense(np.zeros((2, 2)), time=[0, 1], states=["x", "y"])
    with pytest.raises(InputError, match=r"time must have shape \(3,\) or \(2, 3\)"):
        TrajectorySet.from_dense(np.zeros((2, 3, 1)), time=[0, 1], states=["x"])
    with pytest.raises(InputError, match="2 ids for 1 trajectories"):
        TrajectorySet.from_dense(np.zeros((1, 2, 1)), time=[0, 1], states=["x"], ids=["a", "b"])


# ---------------------------------------------------------------- NPZ


def test_read_npz_concatenated(tmp_path: Path) -> None:
    path = tmp_path / "run.npz"
    np.savez(
        path,
        time=np.array([0.0, 1.0, 0.0]),
        values=np.zeros((3, 2)),
        state_names=np.array(["x", "y"]),
        offsets=np.array([0, 2, 3]),
        trajectory_ids=np.array(["a", "b"]),
        units=np.array(["mM", ""]),
        time_unit=np.array("h"),
    )
    ts = read_npz(path)
    assert ts.ids == ("a", "b")
    assert ts.units == {"x": "mM"}
    assert ts.time_unit == "h"
    assert ts.provenance["source"] == "npz"
    assert len(ts.provenance["sha256"]) == 64


def test_read_npz_single_and_dense(tmp_path: Path) -> None:
    single = tmp_path / "single.npz"
    np.savez(single, time=np.arange(3.0), values=np.zeros((3, 2)), state_names=np.array(["x", "y"]))
    assert read_npz(single).ids == ("single",)
    dense = tmp_path / "dense.npz"
    np.savez(
        dense, time=np.arange(3.0), values=np.zeros((2, 3, 2)), state_names=np.array(["x", "y"])
    )
    assert read_npz(dense).n_trajectories == 2


def test_read_npz_missing_key_lists_present(tmp_path: Path) -> None:
    path = tmp_path / "bad.npz"
    np.savez(path, t=np.arange(3.0), values=np.zeros((3, 2)))
    with pytest.raises(InputError, match=r"missing required key 'time'.*present keys: t, values"):
        read_npz(path)


def test_read_npz_rejects_pickles(tmp_path: Path) -> None:
    path = tmp_path / "obj.npz"
    np.savez(
        path,
        time=np.arange(2.0),
        values=np.zeros((2, 1)),
        state_names=np.array([{"x": 1}], dtype=object),
    )
    with pytest.raises(InputError, match="pickled objects"):
        read_npz(path)


def test_read_npz_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="does not exist"):
        read_npz(tmp_path / "none.npz")


# ---------------------------------------------------------------- pandas


def test_from_pandas_long_form_interleaved_and_missing() -> None:
    df = pd.DataFrame(
        {
            "run": ["b", "a", "b", "a"],
            "t": [0.0, 0.0, 1.0, 2.0],
            "x": [1.0, 5.0, None, 6.0],
            "y": pd.array([1, 2, 3, pd.NA], dtype="Int64"),
        }
    )
    ts = from_pandas(df, time="t", trajectory="run", units={"x": "mM"})
    assert ts.ids == ("b", "a")
    assert ts.values[:, 0].tolist()[0] == 1.0
    assert np.isnan(ts.values[1, 0])  # b at t=1, x missing
    assert np.isnan(ts.values[3, 1])  # pd.NA -> NaN
    assert ts.states == ("x", "y")
    assert ts.provenance["source"] == "pandas"


def test_from_pandas_errors() -> None:
    df = pd.DataFrame({"time": [0.0, 0.0], "x": [1.0, 2.0], "label": ["u", "v"]})
    with pytest.raises(InputError, match=r"no time column 'tt'.*available columns: time, x, label"):
        from_pandas(df, time="tt")
    with pytest.raises(InputError, match=r"column 'label' is not numeric"):
        from_pandas(df)
    with pytest.raises(TimeOrderError, match="repeats"):
        from_pandas(df, states=["x"])
    with pytest.raises(InputError, match=r"pandas.DataFrame"):
        from_pandas({"time": [0]})


def test_from_pandas_missing_trajectory_id() -> None:
    df = pd.DataFrame({"id": ["a", None], "time": [0.0, 1.0], "x": [1.0, 2.0]})
    with pytest.raises(InputError, match="missing trajectory id"):
        from_pandas(df, trajectory="id")


# ---------------------------------------------------------------- xarray


def test_from_xarray_dims_by_name_any_order() -> None:
    data = np.arange(12, dtype=float).reshape(3, 2, 2)  # (state, trajectory, time) on purpose
    da = xr.DataArray(
        data,
        dims=("state", "run", "time"),
        coords={
            "state": ["x", "y", "z"],
            "run": ["r1", "r2"],
            "time": ("time", [0.0, 2.0], {"units": "s"}),
        },
        attrs={"units": "mM"},
    )
    ts = from_xarray(da, trajectory_dim="run")
    assert ts.states == ("x", "y", "z")
    assert ts.ids == ("r1", "r2")
    assert ts.time_unit == "s"
    assert ts.units == {"x": "mM", "y": "mM", "z": "mM"}
    # r1 at t=2: state x,y,z = data[:, 0, 1]
    assert ts.values[1].tolist() == data[:, 0, 1].tolist()
    assert ts.provenance["state_units_from"] == "DataArray.attrs['units']"


def test_from_xarray_single_trajectory_and_user_units_override() -> None:
    da = xr.DataArray(
        np.zeros((3, 2)),
        dims=("time", "state"),
        coords={"time": [0, 1, 2], "state": ["u", "v"]},
        attrs={"units": "m"},
    )
    ts = from_xarray(da, units={"u": "km"}, trajectory_id="sim")
    assert ts.ids == ("sim",)
    assert ts.units == {"u": "km"}
    assert ts.time_unit is None


def test_from_xarray_errors() -> None:
    da = xr.DataArray(
        np.zeros((3, 2)), dims=("t", "state"), coords={"t": [0, 1, 2], "state": ["u", "v"]}
    )
    with pytest.raises(InputError, match=r"no dimension 'time'.*dims are: t, state"):
        from_xarray(da)
    extra = xr.DataArray(np.zeros((3, 2, 2)), dims=("time", "state", "ens"))
    with pytest.raises(InputError, match="unexpected dimension 'ens'"):
        from_xarray(extra)
    nolabels = xr.DataArray(np.zeros((3, 2)), dims=("time", "state"), coords={"time": [0, 1, 2]})
    with pytest.raises(InputError, match=r"no coordinate labels.*assign_coords"):
        from_xarray(nolabels)
    dt = xr.DataArray(
        np.zeros((2, 1)),
        dims=("time", "state"),
        coords={
            "time": np.array(["2026-01-01", "2026-01-02"], dtype="datetime64[ns]"),
            "state": ["u"],
        },
    )
    with pytest.raises(InputError, match="datetime"):
        from_xarray(dt)
    with pytest.raises(InputError, match=r"xarray.DataArray"):
        from_xarray(np.zeros((2, 2)))


# ---------------------------------------------------------------- SciPy


def test_from_scipy_solve_ivp_orientation() -> None:
    # SciPy is used here only to *produce* test data; PhasePulse never calls a solver.
    res = solve_ivp(
        lambda t, y: [y[1], -y[0]], (0.0, 3.0), [1.0, 0.0], t_eval=np.linspace(0, 3, 31)
    )
    ts = from_scipy(res, states=["q", "p"], trajectory_id="harmonic")
    assert ts.n_samples == 31
    np.testing.assert_array_equal(ts.values, res.y.T)
    np.testing.assert_array_equal(ts.time, res.t)
    assert ts.provenance["source"] == "scipy"
    assert ts.provenance["success"] is True


def test_from_scipy_never_evaluates_dense_output() -> None:
    class Sol:
        def __call__(self, t: float) -> None:
            raise AssertionError("sol must not be evaluated")

    res = types.SimpleNamespace(
        t=np.array([0.0, 1.0]), y=np.zeros((2, 2)), sol=Sol(), success=True, message="ok"
    )
    from_scipy(res, states=["a", "b"])


def test_from_scipy_failed_solve_warns() -> None:
    res = types.SimpleNamespace(
        t=np.array([0.0, 1.0]), y=np.zeros((1, 2)), success=False, message="step size too small"
    )
    with pytest.warns(PhasePulseWarning, match="step size too small"):
        ts = from_scipy(res, states=["a"])
    assert ts.provenance["success"] is False


def test_from_scipy_shape_mismatch_explains_orientation() -> None:
    res = types.SimpleNamespace(
        t=np.array([0.0, 1.0, 2.0]), y=np.zeros((3, 2)), success=True, message=""
    )
    with pytest.raises(
        InputError, match=r"y has shape \(3, 2\); expected \(n_states=2, n_time=3\)"
    ):
        from_scipy(res, states=["a", "b"])
    with pytest.raises(InputError, match="needs attributes t and y"):
        from_scipy(object(), states=["a"])


# ---------------------------------------------------------------- JAX (stub module; JAX itself is not installed here)


def test_from_jax_uses_explicit_device_get(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[object] = []

    def device_get(tree: object) -> object:
        calls.append(tree)
        return tree

    monkeypatch.setitem(sys.modules, "jax", types.SimpleNamespace(device_get=device_get))
    ts = from_jax(np.eye(2), time=[0.0, 1.0], states=["x", "y"])
    assert len(calls) == 1
    assert ts.provenance["source"] == "jax"
    assert "device-to-host copy" in ts.provenance["transfer"]


def test_from_jax_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "jax", None)
    with pytest.raises(OptionalDependencyError, match=r"pip install 'phasepulse\[jax\]'"):
        from_jax(np.eye(2), time=[0.0, 1.0], states=["x", "y"])


def test_pandas_and_xarray_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "pandas", None)
    with pytest.raises(OptionalDependencyError, match=r"phasepulse\[pandas\]"):
        from_pandas(object())
    monkeypatch.setitem(sys.modules, "xarray", None)
    with pytest.raises(OptionalDependencyError, match=r"phasepulse\[xarray\]"):
        from_xarray(object())


def test_core_import_does_not_import_optional_libraries() -> None:
    code = (
        "import sys, phasepulse; "
        "bad = [m for m in ('pandas', 'xarray', 'scipy', 'jax') if m in sys.modules]; "
        "print(','.join(bad))"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == ""


# ---------------------------------------------------------------- Julia / Rust file exchange (executed for real)


@pytest.mark.skipif(shutil.which("julia") is None, reason="Julia runtime not installed")
def test_julia_export_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "julia.csv"
    subprocess.run(
        ["julia", "--startup-file=no", str(ROOT / "examples/julia/export_trajectory.jl"), str(out)],
        check=True,
        timeout=300,
    )
    ts = read_csv(out, trajectory="trajectory", units={"x": "a.u.", "v": "a.u."})
    assert ts.ids == ("julia_damped",)
    assert ts.states == ("x", "v")
    assert ts.values[0].tolist() == pytest.approx([1.0, -0.1])  # x(0)=1, v(0)=-0.1


@pytest.mark.skipif(shutil.which("cargo") is None, reason="cargo not installed")
def test_rust_export_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "rust.csv"
    subprocess.run(
        ["cargo", "run", "--quiet", "--example", "export_trajectory", "--", str(out)],
        cwd=ROOT,
        check=True,
        timeout=600,
    )
    ts = read_csv(out, trajectory="trajectory")
    assert ts.ids == ("rust_damped",)
    assert ts.values[0].tolist() == pytest.approx([1.0, -0.1])  # x(0)=1, v(0)=-0.1
    assert np.isnan(ts.values[:, 0]).sum() == 2  # the example writes a deliberate 2-sample gap

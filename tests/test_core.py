import numpy as np
import pytest

from phasepulse import _core


def f64(*values: float) -> np.ndarray:
    return np.array(values, dtype=np.float64)


def offs(*values: int) -> np.ndarray:
    return np.array(values, dtype=np.int64)


def test_validate_time_ok() -> None:
    assert _core.validate_time(f64(0, 0.5, 3), offs(0, 3)) is None


def test_validate_time_reports_first_violation() -> None:
    issue = _core.validate_time(f64(0, 1, 1, 0.5), offs(0, 4))
    assert issue == _core.TimeIssue(
        "not_increasing", trajectory=0, sample=2, previous=1.0, value=1.0
    )


def test_validate_time_nonfinite_has_nan_previous_for_first_sample() -> None:
    issue = _core.validate_time(f64(np.nan, 1), offs(0, 2))
    assert issue is not None
    assert issue.kind == "non_finite"
    assert issue.sample == 0
    assert np.isnan(issue.previous)


def test_validate_time_bad_offsets() -> None:
    issue = _core.validate_time(f64(0, 1), offs(0, 1))
    assert issue is not None and issue.kind == "bad_offsets"


def test_validate_time_rejects_wrong_dtype() -> None:
    with pytest.raises(TypeError):
        _core.validate_time(np.array([0, 1], dtype=np.int32), offs(0, 2))  # type: ignore[arg-type]


def test_prepare_geometry_gap_fixture() -> None:
    # Same shape as examples/phase_with_gaps.csv: x is NaN in rows 8-10.
    x = np.arange(21, dtype=np.float64)
    x[8:11] = np.nan
    values = np.column_stack([x, np.ones(21)])
    raw = _core.prepare_geometry(values, offs(0, 21), [0, 1])
    assert raw.start.tolist() == [0, 11]
    assert raw.stop.tolist() == [8, 21]
    assert raw.trajectory.tolist() == [0, 0]
    assert raw.nan_samples.tolist() == [3]
    assert raw.inf_samples.tolist() == [0]
    assert raw.bounds.tolist() == [[0.0, 20.0], [1.0, 1.0]]


def test_prepare_geometry_column_out_of_range() -> None:
    with pytest.raises(ValueError, match="column 5"):
        _core.prepare_geometry(np.zeros((2, 2)), offs(0, 2), [0, 5])


def test_prepare_geometry_requires_2d_contiguous() -> None:
    with pytest.raises(ValueError, match="C-contiguous"):
        _core.prepare_geometry(np.zeros((3, 4))[:, ::2], offs(0, 3), [0, 1])


def test_clip_segments_wrapper() -> None:
    start, stop, traj = offs(0, 11), offs(8, 21), offs(0, 0)
    clipped = _core.clip_segments(start, stop, traj, offs(5), offs(16))
    assert clipped.start.tolist() == [5, 11]
    assert clipped.stop.tolist() == [8, 16]
    assert clipped.trajectory.tolist() == [0, 0]


def test_clip_segments_shape_error() -> None:
    with pytest.raises(ValueError, match="inconsistent"):
        _core.clip_segments(offs(0), offs(1, 2), offs(0), offs(0), offs(1))


def test_kernels_borrow_numpy_buffers_without_copying() -> None:
    # Every kernel reads its inputs through the same borrowing helper; this proves that helper
    # sees NumPy's own buffer (same address), i.e. no copy is made at the FFI boundary.
    from phasepulse import TrajectorySet

    t = np.arange(10.0)
    assert _core.borrowed_address(t) == t.ctypes.data
    caller_time = np.linspace(0.0, 1.0, 5)
    ts = TrajectorySet(
        time=caller_time, values=np.zeros((5, 2)), offsets=offs(0, 5), ids=("a",), states=("x", "y")
    )
    assert np.shares_memory(ts.time, caller_time)  # TrajectorySet kept a view, no copy
    assert _core.borrowed_address(ts.time) == caller_time.ctypes.data  # and Rust reads that memory
    with pytest.raises(ValueError, match="C-contiguous"):
        _core.borrowed_address(np.arange(10.0)[::2])  # refused, never silently copied natively

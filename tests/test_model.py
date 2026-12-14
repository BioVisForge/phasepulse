import numpy as np
import pytest

from phasepulse import StateSelectionError, TimeOrderError, TrajectorySet
from phasepulse.errors import InputError


def make(time, values, offsets, ids=("a",), states=("x", "y"), **kw) -> TrajectorySet:  # type: ignore[no-untyped-def]
    return TrajectorySet(
        time=np.asarray(time, dtype=float),
        values=np.asarray(values, dtype=float),
        offsets=np.asarray(offsets, dtype=np.int64),
        ids=ids,
        states=states,
        **kw,
    )


def test_basic_properties() -> None:
    ts = make([0, 1, 0, 2, 3], np.zeros((5, 2)), [0, 2, 5], ids=("a", "b"))
    assert (ts.n_trajectories, ts.n_samples, ts.n_states) == (2, 5, 2)
    assert ts.trajectory_slice(1) == slice(2, 5)
    assert not ts.values.flags.writeable


def test_ragged_trajectories_keep_independent_time() -> None:
    ts = make([0.0, 0.1, 5.0, 0.3, 0.31], np.zeros((5, 2)), [0, 3, 5], ids=("a", "b"))
    assert ts.time[ts.trajectory_slice(1)].tolist() == [0.3, 0.31]


def test_duplicate_time_error_names_trajectory_and_sample() -> None:
    with pytest.raises(TimeOrderError, match=r"trajectory 'b'.*sample 1.*t=2 repeats"):
        make([0, 1, 2, 2], np.zeros((4, 2)), [0, 2, 4], ids=("a", "b"))


def test_decreasing_time_error_mentions_no_reordering() -> None:
    with pytest.raises(TimeOrderError, match=r"t=1 follows t=3.*never reorders"):
        make([0, 3, 1], np.zeros((3, 2)), [0, 3])


def test_nonfinite_time_is_error() -> None:
    with pytest.raises(TimeOrderError, match="not finite"):
        make([0, np.nan], np.zeros((2, 2)), [0, 2])


def test_source_rows_appear_in_time_errors() -> None:
    with pytest.raises(TimeOrderError, match="file line 7"):
        make([0, 0], np.zeros((2, 2)), [0, 2], source_rows=np.array([6, 7]))


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"ids": ("a", "a")}, "trajectory ids must be unique"),
        ({"states": ("x", "x")}, "state names must be unique"),
        ({"states": ("x",)}, "values has 2 columns but 1 state names"),
        ({"units": {"q": "mM"}}, "units given for unknown state 'q'"),
    ],
)
def test_structure_errors(kwargs: dict[str, object], message: str) -> None:
    base: dict[str, object] = {"ids": ("a", "b")} if "ids" not in kwargs else {}
    with pytest.raises(InputError, match=message):
        make([0, 1, 0, 1], np.zeros((4, 2)), [0, 2, 4], **{**base, **kwargs})  # type: ignore[arg-type]


def test_offsets_must_match_ids() -> None:
    with pytest.raises(InputError, match="2 trajectory ids but offsets describe 1"):
        make([0, 1], np.zeros((2, 2)), [0, 2], ids=("a", "b"))


def test_empty_trajectory_rejected() -> None:
    with pytest.raises(InputError, match="offsets"):
        make([0, 1], np.zeros((2, 2)), [0, 0, 2], ids=("a", "b"))


def test_time_length_mismatch() -> None:
    with pytest.raises(InputError, match="time has 3 samples but values has 2 rows"):
        make([0, 1, 2], np.zeros((2, 2)), [0, 2])


def test_state_index_by_name_and_int() -> None:
    ts = make([0, 1], np.zeros((2, 2)), [0, 2])
    assert ts.state_index("y") == 1
    assert ts.state_index(0) == 0
    with pytest.raises(StateSelectionError, match=r"unknown state 'q'.*available: x, y"):
        ts.state_index("q")
    with pytest.raises(StateSelectionError, match="state index 2 is out of range"):
        ts.state_index(2)


def test_from_arrays_single_trajectory_copies() -> None:
    t = np.array([0.0, 1.0, 2.0])
    y = np.array([[0.0, 1.0], [1.0, 0.0], [0.0, -1.0]])
    ts = TrajectorySet.from_arrays(y, time=t, states=["x", "y"], units={"x": "mM"}, time_unit="s")
    y[0, 0] = 99.0
    assert ts.values[0, 0] == 0.0
    assert ts.ids == ("trajectory",)
    assert ts.units == {"x": "mM"}
    assert ts.time_unit == "s"
    assert ts.provenance["source"] == "arrays"


def test_from_arrays_transposed_hint() -> None:
    t = np.linspace(0, 1, 5)
    y = np.zeros((2, 5))
    with pytest.raises(InputError, match=r"transposed.*values\.T"):
        TrajectorySet.from_arrays(y, time=t, states=["x", "y"])


def test_from_arrays_requires_2d() -> None:
    with pytest.raises(InputError, match="2D"):
        TrajectorySet.from_arrays(np.zeros(3), time=np.arange(3.0), states=["x"])


def test_from_arrays_requires_numeric() -> None:
    with pytest.raises(InputError, match="numeric"):
        TrajectorySet.from_arrays(np.array([["a", "b"]]), time=np.arange(1.0), states=["x", "y"])


@pytest.mark.parametrize("dtype", [np.float32, np.int64])
def test_from_arrays_without_copy_still_converts_dtype(dtype: type) -> None:
    # copy=False means "avoid copying when possible", not NumPy 2's "never copy" (which raises
    # whenever a float32/int input must be widened to float64, e.g. every default JAX array).
    t = np.arange(3, dtype=dtype)
    ts = TrajectorySet.from_arrays(np.stack([t, t], axis=1), time=t, states=["a", "b"], copy=False)
    assert ts.values.dtype == np.float64 and ts.time.dtype == np.float64
    assert ts.values[:, 0].tolist() == [0.0, 1.0, 2.0]

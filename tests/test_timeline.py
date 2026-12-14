from pathlib import Path

import numpy as np
import pytest

from phasepulse import InputError, TrajectorySet, read_csv
from phasepulse.timeline import sample_cursor


def ragged() -> TrajectorySet:
    return TrajectorySet.from_trajectories(
        [
            ("a", [0.0, 1.0, 2.0], np.zeros((3, 1))),
            ("b", [10.0, 10.5], np.zeros((2, 1))),
            ("c", [1.5], np.zeros((1, 1))),
        ],
        states=["x"],
    )


def test_sample_cursor_golden_ragged() -> None:
    cur = sample_cursor(ragged(), [-1.0, 1.5, 2.0, 10.25, 11.0])
    assert cur.dtype == np.int64
    assert cur.tolist() == [[-1, -1, -1], [1, -1, 0], [2, -1, 0], [2, 0, 0], [2, 1, 0]]


def test_sample_cursor_matches_searchsorted_oracle(orbit_csv: Path) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    rng = np.random.default_rng(7)
    taus = np.concatenate([rng.uniform(-1.0, 15.0, 200), ts.time[::5], [ts.time[0], ts.time[-1]]])
    cur = sample_cursor(ts, taus)
    for j in range(ts.n_trajectories):
        t = ts.time[ts.trajectory_slice(j)]
        np.testing.assert_array_equal(cur[:, j], np.searchsorted(t, taus, side="right") - 1)


def test_sample_cursor_scalar_and_empty() -> None:
    assert sample_cursor(ragged(), 2.0).tolist() == [[2, -1, 0]]
    assert sample_cursor(ragged(), []).shape == (0, 3)


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
def test_sample_cursor_rejects_nonfinite_time(bad: float) -> None:
    with pytest.raises(InputError, match=r"requested time 1 is not finite"):
        sample_cursor(ragged(), [0.0, bad])


def test_sample_cursor_rejects_non_numeric() -> None:
    with pytest.raises(InputError, match="numeric"):
        sample_cursor(ragged(), ["soon"])  # type: ignore[list-item]

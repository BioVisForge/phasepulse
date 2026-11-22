from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from phasepulse import InputError, TimeOrderError, read_csv

WriteCsv = Callable[..., Path]


def test_reads_orbit_fixture(orbit_csv: Path) -> None:
    ts = read_csv(orbit_csv, trajectory="trajectory")
    assert ts.ids == ("orbit", "spiral")
    assert ts.states == ("x", "y", "z")
    assert [ts.trajectory_slice(j).stop - ts.trajectory_slice(j).start for j in range(2)] == [
        121,
        93,
    ]
    assert ts.time[0] == 0.0
    assert ts.values[1].tolist() == pytest.approx(
        [0.999543599257, 0.0302091573071, 0.00377657559595]
    )


def test_gap_fixture(gaps_csv: Path) -> None:
    ts = read_csv(gaps_csv, trajectory="trajectory")
    assert ts.states == ("x", "y")
    assert np.flatnonzero(np.isnan(ts.values[:, 0])).tolist() == [8, 9, 10]


def test_crlf_line_endings(write_csv: WriteCsv) -> None:
    ts = read_csv(write_csv("time,x,y\r\n0,1,2\r\n1,3,4\r\n"))
    assert ts.states == ("x", "y")
    assert ts.values.tolist() == [[1.0, 2.0], [3.0, 4.0]]


def test_interleaved_rows_grouped_in_file_order(write_csv: WriteCsv) -> None:
    path = write_csv("id,time,x,y\nb,0,1,1\na,0,5,5\nb,1,2,2\na,2,6,6\nb,2,0,3\n")
    ts = read_csv(path, trajectory="id")
    assert ts.ids == ("b", "a")
    assert ts.values[:, 0].tolist() == [1, 2, 0, 5, 6]
    assert ts.source_rows is not None
    assert ts.source_rows.tolist() == [2, 4, 6, 3, 5]


@pytest.mark.parametrize("token", ["", "NA", "nan", "NaN", "null", "N/A", " na "])
def test_missing_tokens_are_nan(write_csv: WriteCsv, token: str) -> None:
    ts = read_csv(write_csv(f"time,x,y\n0,1,1\n1,{token},2\n"))
    assert np.isnan(ts.values[1, 0])


def test_inf_tokens(write_csv: WriteCsv) -> None:
    ts = read_csv(write_csv("time,x,y\n0,inf,-inf\n1,+Infinity,0\n"))
    assert ts.values[:, 0].tolist() == [np.inf, np.inf]
    assert ts.values[0, 1] == -np.inf


def test_bad_token_names_line_and_column(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match=r"line 3, column 'y': 'abc' is not a number"):
        read_csv(write_csv("time,x,y\n0,1,1\n1,2,abc\n"))


def test_underscore_numbers_rejected(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match="'1_0' is not a number"):
        read_csv(write_csv("time,x,y\n0,1_0,1\n"))


def test_non_numeric_hint_suggests_trajectory_column(orbit_csv: Path) -> None:
    with pytest.raises(InputError, match=r"column 'trajectory'.*trajectory='trajectory'"):
        read_csv(orbit_csv)


def test_missing_time_column_lists_columns(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match=r"no time column 't'.*available columns: time, x, y"):
        read_csv(write_csv("time,x,y\n0,1,1\n"), time="t")


def test_unknown_state_column(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match=r"no state column 'q'"):
        read_csv(write_csv("time,x,y\n0,1,1\n"), states=["x", "q"])


def test_unknown_trajectory_column(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match=r"no trajectory column 'id'"):
        read_csv(write_csv("time,x,y\n0,1,1\n"), trajectory="id")


def test_explicit_states_subset_and_order(write_csv: WriteCsv) -> None:
    ts = read_csv(write_csv("time,x,y,z\n0,1,2,3\n"), states=["z", "x"])
    assert ts.states == ("z", "x")
    assert ts.values.tolist() == [[3.0, 1.0]]


def test_no_trajectory_column_uses_file_stem(write_csv: WriteCsv) -> None:
    ts = read_csv(write_csv("time,x,y\n0,1,1\n", name="run_7.csv"))
    assert ts.ids == ("run_7",)


def test_duplicate_time_error_names_line(write_csv: WriteCsv) -> None:
    with pytest.raises(TimeOrderError, match=r"trajectory 'a'.*file line 4"):
        read_csv(write_csv("id,time,x\na,0,1\na,1,1\na,1,2\n"), trajectory="id")


def test_missing_time_value_is_error(write_csv: WriteCsv) -> None:
    with pytest.raises(TimeOrderError, match="file line 3"):
        read_csv(write_csv("time,x\n0,1\n,2\n"))


def test_tsv_by_suffix(write_csv: WriteCsv) -> None:
    ts = read_csv(write_csv("time\tx\ty\n0\t1\t2\n", name="d.tsv"))
    assert ts.values.tolist() == [[1.0, 2.0]]
    assert ts.provenance["delimiter"] == "\t"


def test_explicit_delimiter(write_csv: WriteCsv) -> None:
    ts = read_csv(write_csv("time;x\n0;1\n"), delimiter=";")
    assert ts.states == ("x",)


def test_empty_file(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match="empty"):
        read_csv(write_csv(""))


def test_header_only(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match="no data rows"):
        read_csv(write_csv("time,x\n"))


def test_blank_lines_skipped(write_csv: WriteCsv) -> None:
    ts = read_csv(write_csv("time,x\n0,1\n\n1,2\n"))
    assert ts.n_samples == 2


def test_duplicate_header(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match="duplicate column name 'x'"):
        read_csv(write_csv("time,x,x\n0,1,1\n"))


def test_ragged_row(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match="line 3 has 2 fields, expected 3"):
        read_csv(write_csv("time,x,y\n0,1,1\n1,2\n"))


def test_empty_trajectory_id(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match="line 2: empty trajectory id"):
        read_csv(write_csv("id,time,x\n,0,1\n"), trajectory="id")


def test_no_state_columns(write_csv: WriteCsv) -> None:
    with pytest.raises(InputError, match="no state columns"):
        read_csv(write_csv("time\n0\n"))


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InputError, match="does not exist"):
        read_csv(tmp_path / "nope.csv")


def test_units_and_provenance(write_csv: WriteCsv) -> None:
    path = write_csv("time,x,y\n0,1,1\n")
    ts = read_csv(path, units={"x": "mM"}, time_unit="min")
    assert ts.units == {"x": "mM"}
    assert ts.time_unit == "min"
    assert ts.provenance["source"] == "csv"
    assert ts.provenance["path"] == str(path)
    assert len(ts.provenance["sha256"]) == 64

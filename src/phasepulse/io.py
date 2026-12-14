"""File readers producing :class:`~phasepulse.model.TrajectorySet`.

Reading never reorders samples: rows of one trajectory keep their file order, and trajectories
appear in order of their first row. Interleaved trajectory rows are legal.
"""

from __future__ import annotations

import csv
import hashlib
import io
import operator
import os
from collections.abc import Mapping, Sequence
from dataclasses import replace
from itertools import repeat
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from .errors import InputError
from .model import TrajectorySet, group_codes

#: Cell values (case-insensitive, surrounding whitespace ignored) read as NaN.
MISSING_TOKENS = frozenset({"", "nan", "na", "n/a", "null"})

_TSV_SUFFIXES = {".tsv", ".tab"}
#: Rows converted per chunk (bounds the text held in memory while reading).
CSV_CHUNK_ROWS = 65_536


def _parse(token: str, line: int, column: str) -> float:
    text = token.strip()
    if text.lower() in MISSING_TOKENS:
        return float("nan")
    try:
        if "_" in text:
            raise ValueError(text)
        return float(text)
    except ValueError:
        raise InputError(
            f"line {line}, column {column!r}: {token!r} is not a number. Use a decimal number, "
            f"inf/-inf, or a missing-value token ({', '.join(sorted(repr(t) for t in MISSING_TOKENS))})"
            + (
                f". If column {column!r} identifies trajectories, pass trajectory={column!r} "
                f"(CLI: --trajectory-id {column})"
                if not _looks_numeric(token)
                else ""
            )
        ) from None


_NAN = float("nan")


def _cell(token: str) -> float:
    """float() with the missing-value tokens; raises ValueError for anything else."""
    try:
        return float(token)
    except ValueError:
        if token.strip().lower() in MISSING_TOKENS:
            return _NAN
        raise


def _parse_column(cells: list[str]) -> NDArray[np.float64]:
    """Convert one column; raises ValueError on any invalid cell (callers locate it exactly)."""
    if any(map(operator.contains, cells, repeat("_"))):
        raise ValueError("underscore")  # float() would accept '1_000'; PhasePulse does not
    try:
        return np.fromiter(map(float, cells), dtype=np.float64, count=len(cells))
    except ValueError:
        return np.fromiter(map(_cell, cells), dtype=np.float64, count=len(cells))


def _raise_first_error(
    records: list[list[str]], lines: list[int], columns: list[tuple[int, str]]
) -> None:
    """Re-scan row by row and raise the first invalid cell's InputError (file order)."""
    for record, line in zip(records, lines, strict=True):
        for c, name in columns:
            _parse(record[c], line, name)
    raise AssertionError("a column failed to parse but no invalid cell was found")


def _looks_numeric(token: str) -> bool:
    return any(ch.isdigit() for ch in token)


def _column(header: list[str], name: str, role: str) -> int:
    if name not in header:
        raise InputError(f"no {role} column {name!r}; available columns: {', '.join(header)}")
    return header.index(name)


def read_csv(
    path: str | os.PathLike[str],
    *,
    time: str = "time",
    trajectory: str | None = None,
    states: Sequence[str] | None = None,
    units: Mapping[str, str] | None = None,
    time_unit: str | None = None,
    delimiter: str | None = None,
) -> TrajectorySet:
    """Read long-form CSV/TSV trajectories.

    Args:
        path: File with a header row. ``.tsv``/``.tab`` files default to tab-separated.
        time: Name of the time column (required; must be finite and strictly increasing per
            trajectory).
        trajectory: Name of the column identifying trajectories. ``None`` treats the whole file as
            one trajectory named after the file stem.
        states: State columns to read, in the order given. ``None`` reads every column except the
            time and trajectory columns, in file order.
        units: Unit label per state name; never inferred from headers.
        time_unit: Unit label of the time column.
        delimiter: Field separator; defaults to tab for ``.tsv``/``.tab`` and comma otherwise.

    Returns:
        The validated trajectories.

    Raises:
        InputError: The file is missing, malformed, or a cell is not numeric.
        TimeOrderError: A time value is missing, nonfinite, or not strictly increasing.
    """
    file = Path(path)
    if not file.is_file():
        raise InputError(f"input file {str(file)!r} does not exist or is not a file")
    sep = delimiter or ("\t" if file.suffix.lower() in _TSV_SUFFIXES else ",")
    with file.open(encoding="utf-8-sig", newline="") as handle:
        # Streamed: the file is never held in memory as one string.
        try:
            return _read_csv_stream(
                file,
                csv.reader(handle, delimiter=sep),
                sep,
                time,
                trajectory,
                states,
                units,
                time_unit,
            )
        except UnicodeDecodeError as error:
            bad = error.object[error.start : error.start + 1].hex()
            raise InputError(
                f"{str(file)!r} is not valid UTF-8 text (byte 0x{bad} near byte offset "
                f"{error.start} of a read block); re-save the file as UTF-8"
            ) from None


def _sha256(file: Path) -> str:
    digest = hashlib.sha256()
    with file.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _read_csv_stream(
    file: Path,
    reader: Any,
    sep: str,
    time: str,
    trajectory: str | None,
    states: Sequence[str] | None,
    units: Mapping[str, str] | None,
    time_unit: str | None,
) -> TrajectorySet:

    header = next(reader, None)
    if header is None:
        raise InputError(f"{str(file)!r} is empty; expected a header row such as 'time,x,y'")
    header = [h.strip() for h in header]
    for name in header:
        if header.count(name) > 1:
            raise InputError(f"duplicate column name {name!r} in the header of {str(file)!r}")

    time_col = _column(header, time, "time")
    traj_col = None if trajectory is None else _column(header, trajectory, "trajectory")
    if states is None:
        state_names = [h for i, h in enumerate(header) if i not in (time_col, traj_col)]
    else:
        state_names = list(states)
    state_cols = [_column(header, s, "state") for s in state_names]
    if not state_cols:
        raise InputError(
            f"no state columns in {str(file)!r}; expected at least one column besides time"
        )

    # Rows are read in chunks: each chunk's numbers are converted column-wise with C-level
    # float() and its strings dropped, so memory holds arrays rather than text. Any problem
    # falls back to an exact row-major scan of the chunk; pending rows are always converted
    # before a structural error is raised, so the first bad cell *in file order* is reported.
    columns = [(time_col, time), *((c, header[c]) for c in state_cols)]
    width = len(header)
    time_parts: list[NDArray[np.float64]] = []
    value_parts: list[NDArray[np.float64]] = []
    all_lines: list[int] = []
    codes: list[int] = []
    first_seen: dict[str, int] = {}
    pending: list[list[str]] = []
    pending_lines: list[int] = []

    def flush() -> None:
        if not pending:
            return
        try:
            parsed = [_parse_column([r[c] for r in pending]) for c, _ in columns]
        except ValueError:
            _raise_first_error(pending, pending_lines, columns)
            raise  # pragma: no cover - _raise_first_error always raises
        time_parts.append(parsed[0])
        value_parts.append(np.column_stack(parsed[1:]))
        all_lines.extend(pending_lines)
        pending.clear()
        pending_lines.clear()

    for record in reader:
        if not record or not "".join(record).strip():
            continue
        line = reader.line_num
        if len(record) != width:
            flush()
            raise InputError(
                f"line {line} has {len(record)} fields, expected {width} ({sep!r}-separated)"
            )
        if traj_col is not None:
            label = record[traj_col].strip()
            if not label:
                flush()
                raise InputError(f"line {line}: empty trajectory id in column {trajectory!r}")
            codes.append(first_seen.setdefault(label, len(first_seen)))
        pending.append(record)
        pending_lines.append(line)
        if len(pending) >= CSV_CHUNK_ROWS:
            flush()
    flush()
    if not time_parts:
        raise InputError(f"{str(file)!r} has a header but no data rows")
    time_arr = np.concatenate(time_parts)
    values = np.concatenate(value_parts)
    source_rows = np.asarray(all_lines, dtype=np.int64)
    if traj_col is None:
        ids: tuple[str, ...] = (file.stem,)
        offsets = np.array([0, len(time_arr)], dtype=np.int64)
    else:
        ids = tuple(first_seen)
        perm, offsets = group_codes(np.asarray(codes, dtype=np.int64), len(ids))
        time_arr, values, source_rows = time_arr[perm], values[perm], source_rows[perm]

    return TrajectorySet(
        time=time_arr,
        values=values,
        offsets=offsets,
        ids=ids,
        states=tuple(state_names),
        units=dict(units or {}),
        time_unit=time_unit,
        source_rows=source_rows,
        provenance={
            "source": "csv",
            "path": str(file),
            "sha256": _sha256(file),
            "delimiter": sep,
            "time_column": time,
            "trajectory_column": trajectory,
            "missing_tokens": sorted(MISSING_TOKENS),
        },
    )


def _strings(array: np.ndarray, key: str) -> list[str]:
    if array.dtype.kind not in "UST":
        raise InputError(f"NPZ key {key!r} must hold strings, got dtype {array.dtype}")
    return [str(v) for v in np.atleast_1d(array).tolist()]


def read_npz(path: str | os.PathLike[str]) -> TrajectorySet:
    """Read trajectories from a NumPy ``.npz`` archive (no pickles are loaded).

    Required keys: ``time``, ``values`` and ``state_names``. Layouts:

    * ``values[N, S]`` with ``offsets[T + 1]`` (+ optional ``trajectory_ids[T]``): concatenated ragged;
    * ``values[N, S]`` without ``offsets``: one trajectory named after the file stem;
    * ``values[T, n, S]`` with ``time[n]`` or ``time[T, n]``: dense.

    Optional: ``units[S]`` (empty string = unknown) and ``time_unit`` (0-d string).
    """
    file = Path(path)
    if not file.is_file():
        raise InputError(f"input file {str(file)!r} does not exist or is not a file")
    raw = file.read_bytes()
    try:
        archive = np.load(io.BytesIO(raw), allow_pickle=False)
        data = {key: archive[key] for key in archive.files}
    except ValueError as error:
        raise InputError(
            f"{str(file)!r} contains pickled objects, which PhasePulse never loads; store strings "
            "as fixed-width text arrays (e.g. np.array(['x', 'y']))"
        ) from error
    for key in ("time", "values", "state_names"):
        if key not in data:
            raise InputError(
                f"{str(file)!r} is missing required key {key!r}; present keys: "
                f"{', '.join(sorted(data))}"
            )
    states = _strings(data["state_names"], "state_names")
    unit_list = _strings(data["units"], "units") if "units" in data else [""] * len(states)
    units = {s: u for s, u in zip(states, unit_list, strict=False) if u}
    time_unit = _strings(data["time_unit"], "time_unit")[0] if "time_unit" in data else None
    values = data["values"]
    ids = _strings(data["trajectory_ids"], "trajectory_ids") if "trajectory_ids" in data else None
    if values.ndim == 3:
        ts = TrajectorySet.from_dense(
            values, time=data["time"], states=states, ids=ids, units=units, time_unit=time_unit
        )
    else:
        offsets = data.get("offsets", np.array([0, len(values)]))
        n_traj = len(offsets) - 1
        ts = TrajectorySet(
            time=data["time"],
            values=values,
            offsets=offsets,
            ids=tuple(ids)
            if ids is not None
            else ((file.stem,) if n_traj == 1 else tuple(map(str, range(n_traj)))),
            states=tuple(states),
            units=units,
            time_unit=time_unit,
        )
    return replace(
        ts,
        provenance={
            "source": "npz",
            "path": str(file),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "layout": "dense" if values.ndim == 3 else "concatenated",
        },
    )

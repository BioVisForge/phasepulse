import numpy as np
from numpy.typing import NDArray

__version__: str

def validate_time(
    time: NDArray[np.float64], offsets: NDArray[np.int64]
) -> tuple[str, int, int, float, float] | None: ...
def prepare_geometry(
    values: NDArray[np.float64], offsets: NDArray[np.int64], columns: list[int]
) -> tuple[
    NDArray[np.int64],
    NDArray[np.int64],
    NDArray[np.int64],
    NDArray[np.int64],
    NDArray[np.int64],
    NDArray[np.float64],
]: ...
def time_cursor(
    time: NDArray[np.float64], offsets: NDArray[np.int64], taus: NDArray[np.float64]
) -> NDArray[np.int64]: ...
def clip_segments(
    start: NDArray[np.int64],
    stop: NDArray[np.int64],
    trajectory: NDArray[np.int64],
    lo: NDArray[np.int64],
    hi: NDArray[np.int64],
) -> tuple[NDArray[np.int64], NDArray[np.int64], NDArray[np.int64]]: ...
def decimate(
    values: NDArray[np.float64],
    seg_start: NDArray[np.int64],
    seg_stop: NDArray[np.int64],
    columns: tuple[int, int],
    affine: list[float],
    tolerance_px: float,
) -> tuple[NDArray[np.int64], int, int, float]: ...
def _borrowed_address(array: NDArray[np.float64]) -> int: ...

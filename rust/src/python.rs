//! PyO3/numpy boundary. The only module that knows about Python.
//!
//! Each function crosses the FFI once per operation: inputs are borrowed, read-only, contiguous
//! NumPy slices (no copy); the GIL is released while Rust scans them; outputs are small owned
//! vectors (O(segments) or O(trajectories), never O(samples)).

use numpy::{IntoPyArray, PyArray1, PyArray2, PyReadonlyArray1, PyReadonlyArray2};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

use crate::geometry::{self, GeometryError};
use crate::lod::{self, LodError};
use crate::temporal::{self, CursorError};
use crate::trajectory::{self, TimeErrorKind};

fn contiguous<'a, T: numpy::Element>(
    array: &'a PyReadonlyArray1<'_, T>,
    name: &str,
) -> PyResult<&'a [T]> {
    array
        .as_slice()
        .map_err(|_| PyValueError::new_err(format!("{name} must be a C-contiguous array")))
}

type TimeIssue = (&'static str, usize, usize, f64, f64);

/// Validate per-trajectory time. Returns `None` or the first issue as
/// `(kind, trajectory, sample, previous, value)`.
#[pyfunction]
fn validate_time(
    py: Python<'_>,
    time: PyReadonlyArray1<'_, f64>,
    offsets: PyReadonlyArray1<'_, i64>,
) -> PyResult<Option<TimeIssue>> {
    let time = contiguous(&time, "time")?;
    let offsets = contiguous(&offsets, "offsets")?;
    let result = py.detach(|| trajectory::validate_time(time, offsets));
    Ok(result.err().map(|e| {
        let kind = match e.kind {
            TimeErrorKind::NonFinite => "non_finite",
            TimeErrorKind::NotIncreasing => "not_increasing",
            TimeErrorKind::BadOffsets => "bad_offsets",
        };
        (kind, e.trajectory, e.sample, e.previous, e.value)
    }))
}

type Geometry<'py> = (
    Bound<'py, PyArray1<i64>>,
    Bound<'py, PyArray1<i64>>,
    Bound<'py, PyArray1<i64>>,
    Bound<'py, PyArray1<i64>>,
    Bound<'py, PyArray1<i64>>,
    Bound<'py, PyArray2<f64>>,
);

/// Gap-aware segments and finite bounds for the selected columns, in one call.
///
/// Returns `(start, stop, trajectory, nan_samples, inf_samples, bounds[k, 2])`.
/// `offsets` must already have been validated by `validate_time`.
#[pyfunction]
fn prepare_geometry<'py>(
    py: Python<'py>,
    values: PyReadonlyArray2<'py, f64>,
    offsets: PyReadonlyArray1<'py, i64>,
    columns: Vec<usize>,
) -> PyResult<Geometry<'py>> {
    let n_states = values.as_array().ncols();
    let data = values
        .as_slice()
        .map_err(|_| PyValueError::new_err("values must be a C-contiguous 2D array"))?;
    let offsets = contiguous(&offsets, "offsets")?;
    let result = py.detach(|| {
        let segs = geometry::segments(data, n_states, offsets, &columns)?;
        let bounds = geometry::finite_bounds(data, n_states, &columns)?;
        Ok::<_, GeometryError>((segs, bounds))
    });
    let (segs, bounds) = result.map_err(|e| match e {
        GeometryError::Column(c) => {
            PyValueError::new_err(format!("column {c} is out of range for {n_states} states"))
        }
        GeometryError::Shape => {
            PyValueError::new_err("values shape does not match the trajectory offsets")
        }
    })?;
    let flat: Vec<f64> = bounds.iter().flat_map(|&(lo, hi)| [lo, hi]).collect();
    let bounds = numpy::ndarray::Array2::from_shape_vec((columns.len(), 2), flat)
        .map_err(|e| PyValueError::new_err(e.to_string()))?;
    Ok((
        segs.start.into_pyarray(py),
        segs.stop.into_pyarray(py),
        segs.trajectory.into_pyarray(py),
        segs.nan_samples.into_pyarray(py),
        segs.inf_samples.into_pyarray(py),
        bounds.into_pyarray(py),
    ))
}

/// Time cursor for every `(tau, trajectory)` pair, shape `[len(taus), n_trajectories]`.
///
/// Entry = local index of the last sample with `t <= tau`, or -1 before the first sample.
#[pyfunction]
fn time_cursor<'py>(
    py: Python<'py>,
    time: PyReadonlyArray1<'py, f64>,
    offsets: PyReadonlyArray1<'py, i64>,
    taus: PyReadonlyArray1<'py, f64>,
) -> PyResult<Bound<'py, PyArray2<i64>>> {
    let time = contiguous(&time, "time")?;
    let offsets_slice = contiguous(&offsets, "offsets")?;
    let taus_slice = contiguous(&taus, "taus")?;
    let n_traj = offsets_slice.len().saturating_sub(1);
    let n_taus = taus_slice.len();
    let result = py.detach(|| temporal::time_cursor(time, offsets_slice, taus_slice));
    let flat = result.map_err(|e| match e {
        CursorError::BadOffsets => {
            PyValueError::new_err("offsets do not partition time into non-empty trajectories")
        }
        CursorError::NonFiniteTime { index, value } => {
            PyValueError::new_err(format!("requested time {index} is not finite ({value})"))
        }
    })?;
    let array = numpy::ndarray::Array2::from_shape_vec((n_taus, n_traj), flat)
        .map_err(|e| PyValueError::new_err(e.to_string()))?;
    Ok(array.into_pyarray(py))
}

type Clipped<'py> = (
    Bound<'py, PyArray1<i64>>,
    Bound<'py, PyArray1<i64>>,
    Bound<'py, PyArray1<i64>>,
);

/// Clip segments to per-trajectory row windows `[lo[j], hi[j])` (one call per frame).
#[pyfunction]
fn clip_segments<'py>(
    py: Python<'py>,
    start: PyReadonlyArray1<'py, i64>,
    stop: PyReadonlyArray1<'py, i64>,
    trajectory: PyReadonlyArray1<'py, i64>,
    lo: PyReadonlyArray1<'py, i64>,
    hi: PyReadonlyArray1<'py, i64>,
) -> PyResult<Clipped<'py>> {
    let (start, stop) = (contiguous(&start, "start")?, contiguous(&stop, "stop")?);
    let trajectory = contiguous(&trajectory, "trajectory")?;
    let (lo, hi) = (contiguous(&lo, "lo")?, contiguous(&hi, "hi")?);
    let clipped = py
        .detach(|| geometry::clip_segments(start, stop, trajectory, lo, hi))
        .map_err(|_| PyValueError::new_err("inconsistent segment or window arrays"))?;
    Ok((
        clipped.start.into_pyarray(py),
        clipped.stop.into_pyarray(py),
        clipped.trajectory.into_pyarray(py),
    ))
}

/// Fidelity-bounded RDP decimation of the given runs in display pixels.
///
/// Returns `(kept_rows, vertices_before, vertices_after, max_deviation_px)`.
#[pyfunction]
#[allow(clippy::too_many_arguments)]
fn decimate<'py>(
    py: Python<'py>,
    values: PyReadonlyArray2<'py, f64>,
    seg_start: PyReadonlyArray1<'py, i64>,
    seg_stop: PyReadonlyArray1<'py, i64>,
    columns: (usize, usize),
    affine: [f64; 6],
    tolerance_px: f64,
) -> PyResult<(Bound<'py, PyArray1<i64>>, usize, usize, f64)> {
    let n_states = values.as_array().ncols();
    let data = values
        .as_slice()
        .map_err(|_| PyValueError::new_err("values must be a C-contiguous 2D array"))?;
    let (start, stop) = (
        contiguous(&seg_start, "seg_start")?,
        contiguous(&seg_stop, "seg_stop")?,
    );
    let cols = [columns.0, columns.1];
    let result = py
        .detach(|| lod::decimate(data, n_states, start, stop, cols, &affine, tolerance_px))
        .map_err(|e| match e {
            LodError::Tolerance => {
                PyValueError::new_err("tolerance_px must be a finite number > 0")
            }
            LodError::Shape => PyValueError::new_err("inconsistent decimation inputs"),
        })?;
    Ok((
        result.kept.into_pyarray(py),
        result.vertices_before,
        result.vertices_after,
        result.max_deviation_px,
    ))
}

/// Address of the first element as seen by Rust (borrowed slice). Test hook proving zero-copy.
#[pyfunction]
fn _borrowed_address(array: PyReadonlyArray1<'_, f64>) -> PyResult<usize> {
    Ok(contiguous(&array, "array")?.as_ptr() as usize)
}

#[pymodule]
fn _rust(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("__version__", env!("CARGO_PKG_VERSION"))?;
    module.add_function(wrap_pyfunction!(validate_time, module)?)?;
    module.add_function(wrap_pyfunction!(prepare_geometry, module)?)?;
    module.add_function(wrap_pyfunction!(time_cursor, module)?)?;
    module.add_function(wrap_pyfunction!(clip_segments, module)?)?;
    module.add_function(wrap_pyfunction!(decimate, module)?)?;
    module.add_function(wrap_pyfunction!(_borrowed_address, module)?)?;
    Ok(())
}

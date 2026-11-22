//! PyO3/numpy boundary. The only module that knows about Python.
//!
//! Each function crosses the FFI once per operation: inputs are borrowed, read-only, contiguous
//! NumPy slices (no copy); the GIL is released while Rust scans them; outputs are small owned
//! vectors (O(segments) or O(trajectories), never O(samples)).

use numpy::PyReadonlyArray1;
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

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

#[pymodule]
fn _rust(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("__version__", env!("CARGO_PKG_VERSION"))?;
    module.add_function(wrap_pyfunction!(validate_time, module)?)?;
    Ok(())
}

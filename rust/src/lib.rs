//! PhasePulse native core: validation and geometry kernels for **precomputed** trajectories.
//!
//! **The public interface of PhasePulse is the Python API** (`phasepulse` on the Python side). This
//! crate is the native core behind it, built as the extension module `phasepulse._rust`; it is
//! documented here for contributors, and its Rust API carries no stability promise.
//!
//! # What it does
//!
//! - [`trajectory`]: checks the concatenated layout (`offsets`) and that time is finite and strictly
//!   increasing within each trajectory.
//! - [`geometry`]: gap-aware segmentation (NaN/±inf samples end a run; runs never cross trajectories),
//!   bounds over drawable samples, and per-frame clipping of segments to a row window.
//! - [`temporal`]: the time cursor, i.e. the last sample with `t <= tau` for a physical time `tau`.
//! - [`lod`]: opt-in, measured, pixel-space decimation of the drawn path.
//!
//! Each kernel works on borrowed, contiguous buffers and is called once per operation (not once per
//! sample); the GIL is released while it runs.
//!
//! # What it does not do
//!
//! It never integrates or solves a model, never interpolates, resamples or reorders samples, never
//! infers vector fields, stability or attractors, and never renders: drawing and encoding are done
//! by Matplotlib and ffmpeg on the Python side. Units are carried by the Python layer; the kernels
//! only compare numbers.
//!
//! Pure-Rust modules have no PyO3 types; a private `python` module is the only boundary.

pub mod geometry;
pub mod lod;
pub mod temporal;
pub mod trajectory;

#[cfg(not(test))]
mod python;

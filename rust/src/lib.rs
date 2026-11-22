//! PhasePulse native core: trajectory validation and geometry kernels.
//!
//! Pure-Rust modules (`trajectory`, `geometry`) have no PyO3 types; `python` is the only
//! boundary module.

pub mod geometry;
pub mod lod;
pub mod temporal;
pub mod trajectory;

#[cfg(not(test))]
mod python;

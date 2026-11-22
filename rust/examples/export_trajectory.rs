//! Export a trajectory from Rust for PhasePulse using only `std`.
//!
//! Any Rust simulator can write the same long-form CSV: one row per sample with a trajectory id,
//! time and state columns. Missing values are written as `nan` and stay gaps in PhasePulse.
//! The samples below are a closed-form damped oscillation (no solver involved), with a deliberate
//! two-sample gap in `x`.
//!
//! Usage: `cargo run --example export_trajectory -- output.csv`

use std::fs::File;
use std::io::{BufWriter, Write};

fn main() -> std::io::Result<()> {
    let path = std::env::args()
        .nth(1)
        .unwrap_or_else(|| "rust_trajectory.csv".into());
    let mut out = BufWriter::new(File::create(&path)?);
    writeln!(out, "trajectory,time,x,v")?;
    for k in 0..81 {
        let t = 0.25 * f64::from(k);
        let decay = (-0.1 * t).exp();
        let x = decay * t.cos();
        let v = -0.1 * decay * t.cos() - decay * t.sin();
        let x_cell = if (30..32).contains(&k) {
            "nan".to_string()
        } else {
            format!("{x:?}")
        };
        writeln!(out, "rust_damped,{t:?},{x_cell},{v:?}")?;
    }
    out.flush()?;
    println!("{path}");
    Ok(())
}

# Milestone 1 — scientific contract + Rust geometry

With the approved design and Superpowers test-driven workflow, implement the real package scaffold (`uv`, PyO3, maturin, typed Python facade, Cargo) and a tested Rust geometry core. Make it load CSV, pandas/NumPy and xarray optional inputs. Implement explicit SciPy and JAX convenience adapters with lazy dependencies and truthful device-copy documentation. Document Julia/Rust export paths using files, not runtime dependencies.

Scientific correctness targets: irregular per-trajectory time; mixed-length trajectories; integer/float state identifiers; exact named axes; 2D and 3D; stable global axes bounds; mask/gap segmentation; duplicate/unsorted time errors; precise first/last time cursor; numeric limits; raw/full-fidelity option. Provide error types/messages and test fixtures.

End this milestone with working single-command `phasepulse plot data.csv --x ... --y ... --output out.svg`, and genuine artifact inspection. Run actual Cargo/Python checks, record results, commit after verified success (unless user policy prohibits).

Do not build 3D interactivity or CI before basic geometry correctness passes.

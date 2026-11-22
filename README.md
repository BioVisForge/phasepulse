# PhasePulse

Reproducible 2D/3D phase-space figures and movies from precomputed, labelled dynamical trajectories.

> **Status: pre-release (0.1.0.dev0), not on PyPI.** Implemented and tested so far: 2D and 3D static
> phase portraits (SVG/PNG/PDF) and growing-trajectory animations in physical time (GIF via Pillow, up
> to 300 frames; MP4 when ffmpeg is installed) from CSV/TSV, NPZ, NumPy, pandas, xarray and SciPy `solve_ivp`
> results (JAX input: experimental), with ragged irregular time, gap-aware lines and a metadata
> sidecar. Docs site and releases are planned (`docs/decisions/0004-roadmap-and-milestones.md`).
> PhasePulse is visualization-only: it never integrates, interpolates, reorders or analyses
> trajectories.

## Install from source

```bash
uv sync && uv run maturin develop --uv
```

Requires a Rust toolchain and Python ≥ 3.11.

## Use

```bash
phasepulse plot examples/phase_orbit.csv --x x --y y --trajectory-id trajectory -o orbit.svg
phasepulse plot examples/phase_orbit.csv --x x --y y --z z --trajectory-id trajectory -o orbit3d.png
phasepulse animate examples/phase_orbit.csv --x x --y y --trajectory-id trajectory --fps 10 --duration 4 -o orbit.gif
phasepulse validate examples/phase_with_gaps.csv --trajectory-id trajectory
```

```python
from phasepulse import plot_phase

plot_phase("examples/phase_orbit.csv", axes=("x", "y"), trajectory="trajectory", output="orbit.svg")
```

Each figure is written with `<figure>.metadata.json` stating the input hash, selected axes, units, gap
counts per trajectory and that no interpolation, decimation or resampling was applied.

See [`docs/file-exchange.md`](docs/file-exchange.md) for every supported input.

## License

MIT, see [`LICENSE`](LICENSE).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/logo-dark.svg">
    <img src="docs/assets/logo.svg" alt="PhasePulse logo" width="160">
  </picture>
</p>

# PhasePulse

Reproducible 2D/3D phase-space figures and movies from precomputed, labelled dynamical trajectories.

![Phase portrait of examples/phase_orbit.csv](docs/assets/preview-orbit-light.png)

> **Pre-release (0.1.0.dev0), not on PyPI.** Implemented and tested: 2D/3D
> static portraits (SVG/PNG/PDF) and physical-time animations (GIF and MP4 streamed through ffmpeg;
> without ffmpeg, GIF falls back to Pillow capped at 300 frames) from CSV/TSV, NPZ, NumPy, pandas, xarray and SciPy `solve_ivp` results
> (JAX: tested on CPU), with ragged irregular time, gap-aware lines, opt-in decimation, light/dark
> themes and a metadata sidecar. PhasePulse never integrates, interpolates, reorders or analyses
> trajectories. Known limits: [`docs/limits.md`](docs/limits.md).

## Install (from source)

```bash
uv sync && uv run maturin develop --release --uv
```

Requires Python ≥ 3.11 and a Rust toolchain; MP4 output also needs `ffmpeg`.

## Use

```bash
phasepulse plot examples/phase_orbit.csv --x x --y y --trajectory-id trajectory -o orbit.svg
phasepulse animate examples/phase_orbit.csv --trajectory-id trajectory --fps 10 --duration 4 -o orbit.gif
```

```python
from phasepulse import plot_phase

plot_phase("examples/phase_orbit.csv", axes=("x", "y"), trajectory="trajectory", output="orbit.svg")
```

Every output gets a `<file>.metadata.json` stating the input hash, selected axes, units, gap counts
and whether any decimation was applied.

## Documentation

`docs/` (Zensical): `zensical build` builds the site locally. Input formats are described in
[`docs/file-exchange.md`](docs/file-exchange.md).

## License and citation

MIT, see [`LICENSE`](LICENSE). Cite with [`CITATION.cff`](CITATION.cff).

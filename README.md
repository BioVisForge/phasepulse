<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/BioVisForge/phasepulse/v0.1.0/docs/assets/logo-dark.svg">
    <img src="https://raw.githubusercontent.com/BioVisForge/phasepulse/v0.1.0/docs/assets/logo.svg" alt="PhasePulse logo" width="160">
  </picture>
</p>

# PhasePulse

Reproducible 2D/3D phase-space figures and movies from precomputed, labelled dynamical trajectories.

![Phase portrait of examples/phase_orbit.csv](https://raw.githubusercontent.com/BioVisForge/phasepulse/v0.1.0/docs/assets/preview-orbit-light.png)

> **Early release (0.1.0).** Implemented and tested: 2D/3D
> static portraits (SVG/PNG/PDF) and physical-time animations (GIF and MP4 streamed through ffmpeg;
> without ffmpeg, GIF falls back to Pillow capped at 300 frames) from CSV/TSV, NPZ, NumPy, pandas, xarray and SciPy `solve_ivp` results
> (JAX: tested on CPU), with ragged irregular time, gap-aware lines, opt-in decimation, light/dark
> themes and a metadata sidecar. PhasePulse never integrates, interpolates, reorders or analyses
> trajectories. Known limits: [limits](https://biovisforge.github.io/phasepulse/limits/).

## Install

```bash
pip install phasepulse
```

Requires Python ≥ 3.11; MP4 output also needs `ffmpeg`. From a source checkout (needs a Rust
toolchain):

```bash
uv sync && uv run maturin develop --release --uv
```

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

<https://biovisforge.github.io/phasepulse/>. Input formats are described in [file exchange](https://biovisforge.github.io/phasepulse/file-exchange/).

## License and citation

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25200205.svg)](https://doi.org/10.5281/zenodo.25200205)

MIT, see [`LICENSE`](https://github.com/BioVisForge/phasepulse/blob/main/LICENSE). Cite with [`CITATION.cff`](https://github.com/BioVisForge/phasepulse/blob/main/CITATION.cff).

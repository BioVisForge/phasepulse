# Installation

PhasePulse is not on PyPI yet. Install it from a source checkout; this needs Python ≥ 3.11 and a
Rust toolchain.

```bash
uv sync
uv run maturin develop --release --uv
uv run phasepulse --version
```

Core runtime dependencies: NumPy and Matplotlib. Optional extras are imported only when used:

| Extra | Enables |
|---|---|
| `pandas` | `from_pandas` |
| `xarray` | `from_xarray` |
| `jax` | `from_jax` (**experimental**) |

**MP4** output needs the `ffmpeg` executable on `PATH`. Without it, PhasePulse stops with an error
and does not fall back to another format. GIF and static figures need no ffmpeg.

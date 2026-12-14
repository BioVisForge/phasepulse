# Installation

Install with `pip install phasepulse` (Python ≥ 3.11). To build from a source checkout you also need a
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
| `jax` | `from_jax` (tested on CPU) |

**MP4** output needs the `ffmpeg` executable on `PATH`. Without it, PhasePulse stops with an error
and does not fall back to another format. GIF and static figures need no ffmpeg.

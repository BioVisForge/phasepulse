"""JAX adapter against a real JAX installation (CPU). Skipped when JAX is not installed.

Run by the optional `.github/workflows/jax-optional.yml` job. The default test environment does not
install JAX; `tests/test_adapters.py` covers the adapter logic with a stub module.
"""

import numpy as np
import pytest

jax = pytest.importorskip("jax")
jnp = pytest.importorskip("jax.numpy")

from phasepulse import from_jax, plot_phase  # noqa: E402

pytestmark = pytest.mark.jax


def test_real_jax_arrays_copied_to_host_unchanged() -> None:
    t = jnp.linspace(0.0, 2.0, 50)
    values = jnp.stack([jnp.cos(t), jnp.sin(t)], axis=1)
    ts = from_jax(values, time=t, states=["x", "y"])
    assert isinstance(ts.values, np.ndarray) and isinstance(ts.time, np.ndarray)
    np.testing.assert_array_equal(ts.values, np.asarray(values, dtype=np.float64))
    np.testing.assert_array_equal(ts.time, np.asarray(t, dtype=np.float64))
    assert ts.provenance["source"] == "jax"


def test_real_jax_nan_is_a_gap(tmp_path) -> None:  # type: ignore[no-untyped-def]
    t = jnp.arange(10.0)
    values = jnp.stack([t, t**2], axis=1).at[4, 0].set(jnp.nan)
    result = plot_phase(
        from_jax(values, time=t, states=["x", "y"]), axes=("x", "y"), output=tmp_path / "j.svg"
    )
    assert result.metadata["trajectories"][0]["n_segments"] == 2


def test_real_jax_float32_default_is_widened_exactly() -> None:
    # JAX defaults to float32; widening to float64 is exact, never a rounding step.
    t = jnp.array([0.0, 0.1, 0.2], dtype=jnp.float32)
    ts = from_jax(jnp.stack([t, t], axis=1), time=t, states=["a", "b"])
    np.testing.assert_array_equal(ts.time, np.asarray(t).astype(np.float64))

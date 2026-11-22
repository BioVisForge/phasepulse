"""Deterministic benchmark datasets (references/PERFORMANCE_PROTOCOL.md "Dataset axes").

Every generator is seeded and solver-free (closed-form curves plus seeded noise/gaps). Each returns
``(ids, times, values)`` lists for ``TrajectorySet.from_trajectories`` with states x, y, z
(small: x, y).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

Dataset = tuple[list[str], list[np.ndarray], list[np.ndarray]]


def _orbit(t: np.ndarray, rng: np.random.Generator, n_states: int) -> np.ndarray:
    r = 1.0 + 0.3 * np.exp(-t / (t[-1] + 1e-12) * 3)
    phase = rng.uniform(0, 2 * np.pi)
    cols = [r * np.cos(t + phase), r * np.sin(t + phase), 0.25 * np.sin(0.5 * t)]
    return np.column_stack(cols[:n_states])


def small(seed: int = 1) -> Dataset:
    """3 trajectories x 100 points x 2 states."""
    rng = np.random.default_rng(seed)
    ts = [np.linspace(0, 10, 100) for _ in range(3)]
    return [f"s{j}" for j in range(3)], ts, [_orbit(t, rng, 2) for t in ts]


def medium(seed: int = 2) -> Dataset:
    """100 x 10,000 x 3: smooth orbits, a sharp turn, and gaps (3 million coordinates)."""
    rng = np.random.default_rng(seed)
    ids, times, values = [], [], []
    for j in range(100):
        t = np.linspace(0, 60, 10_000)
        v = _orbit(t, rng, 3)
        v[5_000:, 0] *= -1.0  # sharp turn (reflection) at the midpoint
        gap = rng.integers(100, 9_800)
        v[gap : gap + rng.integers(1, 50), 1] = np.nan
        ids.append(f"m{j}")
        times.append(t)
        values.append(v)
    return ids, times, values


def large(seed: int = 3) -> Dataset:
    """1,000 x 10,000 x 3 (30 million coordinates)."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 60, 10_000)
    return [f"l{j}" for j in range(1_000)], [t] * 1_000, [_orbit(t, rng, 3) for _ in range(1_000)]


def ragged(seed: int = 4) -> Dataset:
    """200 trajectories, lengths 10..20,000, irregular unaligned time grids."""
    rng = np.random.default_rng(seed)
    ids, times, values = [], [], []
    for j in range(200):
        n = int(rng.integers(10, 20_000))
        t = np.cumsum(rng.exponential(0.01, n)) + rng.uniform(0, 50)
        ids.append(f"r{j}")
        times.append(t)
        values.append(_orbit(t - t[0], rng, 3))
    return ids, times, values


def worst(seed: int = 5) -> Dataset:
    """10 x 100,000: high frequency, loops/crossings, sharp spikes, ~1 % gaps, huge ranges."""
    rng = np.random.default_rng(seed)
    ids, times, values = [], [], []
    for j in range(10):
        n = 100_000
        t = np.cumsum(rng.uniform(1e-6, 2e-3, n))
        x = np.cos(400 * t) + 0.3 * np.cos(2_000 * t)  # many loops and self-crossings
        y = np.sin(400 * t) + 0.3 * np.sin(1_700 * t)
        z = 1e9 * np.sin(3 * t) + 1e-6 * rng.standard_normal(n)  # huge range with tiny noise
        spikes = rng.choice(n, 50, replace=False)
        y[spikes] += rng.choice([-50.0, 50.0], 50)
        holes = rng.choice(n, n // 100, replace=False)
        x[holes] = np.nan
        ids.append(f"w{j}")
        times.append(t)
        values.append(np.column_stack([x, y, z]))
    return ids, times, values


def huge_native(seed: int = 6) -> Dataset:
    """>= 1e8 scalars in memory (3,000 x 11,112 x 3 = 1.0e8), for native stages only."""
    rng = np.random.default_rng(seed)
    t = np.linspace(0, 60, 11_112)
    return [f"h{j}" for j in range(3_000)], [t] * 3_000, [_orbit(t, rng, 3) for _ in range(3_000)]


DATASETS: dict[str, Callable[[], Dataset]] = {
    "small": small,
    "medium": medium,
    "large": large,
    "ragged": ragged,
    "worst": worst,
}
SEEDS = {"small": 1, "medium": 2, "large": 3, "ragged": 4, "worst": 5, "huge_native": 6}

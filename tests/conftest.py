from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


@pytest.fixture
def orbit_csv() -> Path:
    return EXAMPLES / "phase_orbit.csv"


@pytest.fixture
def gaps_csv() -> Path:
    return EXAMPLES / "phase_with_gaps.csv"


@pytest.fixture
def write_csv(tmp_path: Path) -> Callable[..., Path]:
    def write(text: str, name: str = "data.csv") -> Path:
        path = tmp_path / name
        path.write_text(text, encoding="utf-8")
        return path

    return write

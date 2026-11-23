"""Regenerate the README/docs preview images from examples/phase_orbit.csv.

uv run python scripts/generate_previews.py
"""

from pathlib import Path

from phasepulse import animate_phase, plot_phase

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples" / "phase_orbit.csv"
ASSETS = ROOT / "docs" / "assets"


def main() -> None:
    for theme in ("light", "dark"):
        plot_phase(
            DATA, axes=("x", "y"), trajectory="trajectory", units={"x": "a.u.", "y": "a.u."},
            title="examples/phase_orbit.csv", equal_aspect=True, theme=theme, dpi=100,
            output=ASSETS / f"preview-orbit-{theme}.png", metadata=False,
        )  # fmt: skip
        animate_phase(
            DATA, trajectory="trajectory", time_unit="s", n_frames=40, fps=10, dpi=60, theme=theme,
            output=ASSETS / f"preview-orbit-{theme}.gif", metadata=False,
        )  # fmt: skip


if __name__ == "__main__":
    main()

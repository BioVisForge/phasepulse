"""Create solver-free deterministic phase-space fixture CSVs. Python stdlib only."""
from __future__ import annotations

import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent

with (HERE / "phase_orbit.csv").open("w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["trajectory", "time", "x", "y", "z"])
    for ident, n, end_time, decay in (("orbit", 121, 12.0, 0.0), ("spiral", 93, 14.0, 0.13)):
        for k in range(n):
            # Deliberately irregular sample times. No ODE integration performed.
            t = end_time * (k / (n - 1)) ** 1.25
            r = math.exp(-decay * t)
            writer.writerow([ident, f"{t:.12g}", f"{r*math.cos(t):.12g}", f"{r*math.sin(t):.12g}", f"{0.25*math.sin(t/2):.12g}"])

with (HERE / "phase_with_gaps.csv").open("w", newline="", encoding="utf-8") as handle:
    writer = csv.writer(handle)
    writer.writerow(["trajectory", "time", "x", "y"])
    for k in range(21):
        t = 0.5 * k
        x = "nan" if k in (8, 9, 10) else f"{math.cos(t):.12g}"
        writer.writerow(["gapped", f"{t:.12g}", x, f"{math.sin(t):.12g}"])

print("Generated phase_orbit.csv and phase_with_gaps.csv")

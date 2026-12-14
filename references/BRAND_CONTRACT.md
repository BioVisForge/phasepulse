# BioVisForge brand contract — evidence required

**Status:** evidence table filled 2026-11-23 from local, read-only sibling checkouts (MatriPulse `609073e` at `/home/abhinav/git/matripulse`, TopoPulse `4aef637` at `/home/abhinav/git/topopulse`). Full audit: `docs/decisions/brand-audit.md`. Where the siblings disagree, the cell says **INCONSISTENT** and PhasePulse makes no claim of parity on that property.

Known from BioVisForge organization profile: organization name **BioVisForge**; descriptive slogan **Vis## Source evidence table (filled; paths relative to each sibling repo)

| Property | MatriPulse source/path | TopoPulse source/path | Agreement | PhasePulse convention (status) |
|---|---|---|---|---|
| Repo/version examined | `609073e`, `pyproject.toml` (version dynamic; Cargo `0.1.0`) | `4aef637`, `pyproject.toml` `version = "0.1.0"` | — | `0.1.0.dev0` |
| Logo SVG/PNG master | `docs/assets/logo.svg` (hand SVG) + `logo.png` 1024², `logo-small.png` 256² via `scripts/generate_logo.py` | **no SVG master**; `docs/assets/logo.png`, `logo-light.png`, `logo-dark.png` (1254², raster only) | **INCONSISTENT** (vector vs raster; flat vs glossy) | original SVG masters `docs/assets/logo.svg`, `logo-dark.svg` + PNG exports via `scripts/generate_logo.py`, **flat** (user decision) — **PROVISIONAL** until #28 |
| Light/dark palettes | logo: viridis cells + navy/teal gradient; docs: no palette block in `zensical.toml` | docs: indigo/teal light+dark palette in `zensical.toml`; logo: blue/cyan/red | **INCONSISTENT** — no shared palette | **UNKNOWN / pending user choice**; logo monochrome meanwhile; data palette Okabe–Ito kept separate (user decision) |
| Wordmark/font family | no wordmark in the logo; README `# MatriPulse` | no wordmark in the logo; README `# TopoPulse` | agree: no wordmark | no wordmark; name in the README heading |
| GitHub README header | `README.md`: centred `<img src="docs/assets/logo-small.png" width="160">`, then `# MatriPulse` | `README.md`: centred `<img src="docs/assets/logo.png" width="180">`, then `# TopoPulse` | **INCONSISTENT** width (160 vs 180) | centred logo, then `# PhasePulse`; width: **UNKNOWN suite standard**; logo not shown in the README until #28 |
| Badges | `README.md`: CI/Docs/Coverage point at `bibymaths/matripulse`; PyPI badges for an unpublished project | `README.md`: CI/PyPI/Python/License; PyPI badges for an unpublished project | agree on kinds; both show badges for targets that do not exist | **no badges until each target exists** (`.claude/rules/brand-and-docs.md`) |
| Docs engine/config | Zensical `zensical.toml`, `variant = "modern"`, flat nav | Zensical `zensical.toml`, sectioned nav, palette toggle | agree: Zensical; **INCONSISTENT** nav style | Zensical, TopoPulse-style sectioned nav (`zensical.toml`) |
| Navigation hierarchy | `zensical.toml` flat list of 22 pages | `zensical.toml` sections: Data / Visualization / Scale / Reference / Development | **INCONSISTENT** | sections like TopoPulse, only pages that exist |
| Figure typography | `src/matripulse/config.py:68` font_size 10, Matplotlib default family | Matplotlib defaults (`src/topopulse/rendering.py`) | agree: Matplotlib default family | Matplotlib default (resolved and recorded in metadata: DejaVu Sans 10 pt here) |
| CLI help conventions | `src/matripulse/cli.py` argparse, lower-case help strings, `--output/-o`, exit 2 on errors | `src/topopulse/cli.py` typer, `--output/-o` | agree on `--output/-o`; **INCONSISTENT** framework and error handling | argparse, lower-case help, `--output/-o`, one-line error and exit 2 (MatriPulse style) |
| CI and release layout | `.github/workflows/{ci,docs,release,security,benchmarks}.yml`; tag `v*.*.*`, wheels for 5 targets + sdist | same file names; tag `v*`, wheels for 3 OS, no sdist job | agree on file names; **INCONSISTENT** release details | MatriPulse release shape planned (Milestone 4); only `jax-optional.yml` exists so far |

nsical intended |
| Navigation hierarchy | UNKNOWN | UNKNOWN | pending audit |
| Figure typography | UNKNOWN | UNKNOWN | pending audit |
| CLI help conventions | UNKNOWN | UNKNOWN | pending audit |
| CI and release layout | UNKNOWN | UNKNOWN | compare and harmonize |

## Logo brief

PhasePulse's distinguishing visual grammar is **time-ordered trajectories in projected state space**. Use an elegant orbit/spiral/phase curve, optionally a faint 2D/3D axis frame or progressing endpoint. Do not reuse a MatriPulse heatmap grid or a TopoPulse node-edge graph as the dominant motif. Same family feel via audited palettes, strokes, negative space, radius/wordmark, not duplication.

Deliver original `logo.svg`, light/dark high-resolution transparent PNGs and square icons/favicons, named consistently with the sibling packages once inspected. Generate vector source with editable shapes; do not copy third-party protected marks or share proprietary fonts.

Test light and dark page contexts, large and 32px icon sizes, visual accessibility, transparent alpha and proper viewBox. Avoid logo text too small for an icon. Maintain file size constraints in line with sibling conventions.

## Docs and figures

Use Zensical layout consistent with observed sibling package setup. Do not fabricate website URLs, PyPI badges or published docs. Canonical fig style should have stable typography, sensible background, distinct state-axis names/units, time legend and unobstructed trajectories.

After audit, save actual paths and image screenshots to `docs/decisions/brand-audit.md` and only then finalize the visual system.

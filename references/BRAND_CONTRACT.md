# BioVisForge brand contract — evidence required

**Status:** incomplete until genuine MatriPulse and TopoPulse source/assets are inspected.

Known from BioVisForge organization profile: organization name **BioVisForge**; descriptive slogan **Visualization tools for computational biology**; focus on open-source scientific visualizations, Python interface, Rust where justified, reproducibility and minimal glue code. This does NOT establish colors, fonts, exact logo shape, documentation sidebar or page layout.

## Source evidence table to fill (do not invent)

| Property | MatriPulse source/path | TopoPulse source/path | Chosen PhasePulse convention |
|---|---|---|---|
| Repo/version examined | UNKNOWN | UNKNOWN | pending |
| Logo SVG/PNG master | UNKNOWN | UNKNOWN | original PhasePulse SVG |
| Light/dark palettes | UNKNOWN | UNKNOWN | pending audit |
| Wordmark/font family | UNKNOWN | UNKNOWN | pending audit |
| GitHub README header | UNKNOWN | UNKNOWN | pending audit |
| Docs engine/config | UNKNOWN | UNKNOWN | Zensical intended |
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

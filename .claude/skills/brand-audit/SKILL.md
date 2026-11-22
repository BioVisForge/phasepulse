---
name: brand-audit
description: Inspect real MatriPulse and TopoPulse source, logos, READMEs, docs and workflows before defining PhasePulse visual identity or documentation layout.
---
# BioVisForge brand audit

Use **before** modifying PhasePulse branding, site nav, README or generated demo figures.

1. Discover actual sibling repo paths (adjacent directories, user-provided paths or accessible remote repos). Do **not** assume repositories are public or guess file locations.
2. Read `README.md`, `zensical.toml`, `docs/`, `assets/`, CI and project metadata; inspect SVG and PNG files visually. Record source paths, versions and screenshot/asset filenames.
3. Extract shared conventions with evidence: palettes/light-dark variants, logo dimensions, wordmark style, title weight, sidebar organization, codeblock style, figure legends and defaults, version badges, CLI phrasing, publishing workflow.
4. Flag inconsistency between existing siblings instead of choosing one arbitrarily; propose a conservative suite-wide convention for the new package only.
5. Save `docs/decisions/brand-audit.md`, using `references/BRAND_CONTRACT.md`. Unknowns must be recorded as UNKNOWN. Confirm logo-name collision checks before generating final assets.
6. New PhasePulse icon must use **phase curves, orbit trajectories, temporal sweep or perspective geometry**. Do not trace, modify or simply recolor sibling marks.
7. Manually inspect exports at 32, 64, 128 and 512 pixels and on light/dark backgrounds. Check transparency, non-clipped glyphs, SVG validity and legibility.

Never let missing sibling assets block core numerical development, but **block a claim of brand parity** until audited evidence exists.

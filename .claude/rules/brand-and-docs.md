---
description: BioVisForge branding, documentation and public-interface consistency
paths:
  - "docs/**/*"
  - "README.md"
  - "zensical.toml"
  - "assets/**/*"
  - "src/**/cli.py"
---
# Brand and docs

- Audit real MatriPulse and TopoPulse assets before declaring colors, typography, icon style, margins, logo dimensions, navigation or README conventions.
- Match shared standards (documentation hierarchy, logo placement, heading hierarchy, spacing, README economy and CLI behavior). Keep PhasePulse imagery conceptually distinct: trajectories, paths, orbits and time, never a MatriPulse matrix or TopoPulse graph clone.
- Preserve sibling logos; never copy another package logo and change only the wordmark.
- Build the SVG master yourself using supported vector shapes; provide transparent light and dark variants, square logo and favicon. Do not redistribute font binaries.
- Use consistent figure themes with light/dark colors chosen from audited references; scientific colormaps remain accessible and legible.
- Show actual generated artifacts and evidence. Never put fake screenshots, invented install badges, demo claims or external links in docs.
- Core README: one-sentence product, verified install, one minimal example, real preview, docs, license, citation.
- Zensical docs: concepts, quickstart, Python API, CLI, time semantics, 2D/3D examples, performance, file formats, limits, reproducibility and troubleshooting.

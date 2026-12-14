---
name: visual-quality
description: Review 2D/3D PhasePulse figures, movies, legends, axes, timestamps, styling, accessibility, and light/dark appearance against audited BioVisForge references.
---
# Visual output validation

1. Render golden artifacts: 2D periodic orbit, damped spiral, 3D trajectory, crossing paths, ragged time, data gap, multiple trajectories and very long dense trajectory.
2. Inspect frames at beginning, middle and end—not only successful encoder exit status. Check static axes and camera across frames.
3. Verify traces progress monotonically in physical/model time, labels follow state selections, and units are displayed if available.
4. Compare decimated and full-resolution geometry at the target viewport. Check endpoints, loops, sharp turns, crossings and mask boundaries; no artificial straight jump across gaps.
5. Check legibility at publication size and normal video playback, all text against both backgrounds, consistent legend placement and color palettes. Avoid rainbow default; select accessible colors and annotate continuous color scales.
6. Check that SVG/PDF contain vector paths when advertised, and that GIF/MP4 have exact verified dimensions/frame count/timing metadata.
7. Match actual MatriPulse/TopoPulse site and asset conventions **only after source inspection**; otherwise report pending brand audit.
8. Save a concise output artifact inventory and visual-QA report with links, dimensions, test commands and unresolved issues in `docs/reports/`.

---
name: release-gate
description: Audit PhasePulse packaging, platform wheels, CI, tests, docs, scientific claims, examples, branding and long-term maintenance readiness before release.
---
# Release readiness audit

Read `references/RELEASE_GATES.md`. Do not publish without user approval.

Verify: `uv sync`/locked setup, maturin wheel and sdist, Python import from clean wheel, CLI help and real render from installed wheel, type check, Ruff, Cargo fmt/Clippy/test, Python coverage >=90%, actual Zensical build, Linux/macOS/Windows CI strategy, release metadata, CITATION and licenses.

Inspect examples without relying on local editable installation. Test missing FFmpeg error/help, headless plotting and optional interactive dependencies. Produce real PNG/SVG/GIF/MP4 and validate with file inspection, not filenames alone.

For benchmark claims require hardware, versions, datasets, baseline, median latency, peak RAM, runtime, input/output shapes, actual figures and methodology.

Confirm original phase-curve logo, transparency, square favicons, light/dark styling, and brand-audit citations to sibling assets. Do not copy shared asset binaries without license/permission.

Final report has **PASS / FAIL / NOT RUN / BLOCKED** for each gate with evidence paths; never transform blocked into passed. Offer release steps, but don't execute publication unless asked.

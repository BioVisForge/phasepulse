# Release audit matrix

Mark every item PASS, FAIL, NOT RUN or BLOCKED with command/output evidence. Do not overwrite historical evidence. User approval is required for publication.

## Science
- Time coordinates, axes units, missing gap policy, exact selected state mapping.
- Correct ragged trajectory and SciPy adapter orientation.
- Correct JAX host transfer warning, no implicit compute dependencies.
- Explicit interpolation/decimation/transform provenance.
- Fixed axes and camera across frames unless user opts out.
- 2D/3D golden geometry tests and manual visual inspection.

## Engineering
- Rust tests; Cargo fmt, Clippy strict.
- Python pytest with coverage >=90% and nontrivial edge cases.
- Ruff, strict type checking or explicitly documented exceptions.
- Clean wheel import with no editable path; CLI renders real PNG/SVG and MP4/GIF with dependency availability checks.
- Functional examples, benchmarks and no TODO/stub in advertised workflows.
- Peak RSS and runtime measured for small/medium/large datasets; no OOM or invented speedup.

## Documentation/UX
- Zensical builds with no broken local links.
- README install+minimal Python+CLI examples match tested behavior.
- Docs cover irregular time, missing data, decimation risks, 2D/3D differences, large files, headless rendering, FFmpeg errors and optional dependencies.
- Public errors actionable; install matrix for Linux/macOS/Windows (CI checked).

## Design/brand
- Genuine MatriPulse/TopoPulse style audit with path evidence.
- Original PhasePulse logo SVG, transparent light/dark PNG variants, square favicon and tested legibility.
- Real visualization previews only, no fake UI/demo assets.

## Release
- Python package name and crate name verified, legal licenses, CITATION.cff, changelog/version, metadata, sdist/wheels, trusted publisher workflow configured for the actual repository.
- GitHub and PyPI release steps documented; user explicitly authorizes any publishing.
- Handoff: maintain MatriPulse, TopoPulse and PhasePulse. No new-suite proposal scope creep.

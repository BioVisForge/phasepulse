# Milestone 4 — documentation, release audit and long-term maintenance handoff

Build complete Zensical docs from verified code: installation, quickstart, CLI, Python API, input types, SciPy/JAX/Julia/Rust examples, irregular time, missing data, interpolations, LOD, 2D/3D visualization, headless use, performance, benchmarking, output formats and troubleshooting. Every example must run.

Add CI for Linux/macOS/Windows, Cargo fmt/Clippy/test, Ruff, type checks, pytest coverage >=90%, wheel/sdist checks, docs build, clean install, real render smoke tests and release workflows using trusted publishing. Verify identifiers and compatibility; do not hallucinate docs, badges or PyPI versions.

Perform the `release-gate` skill. Write an evidence-based release report (PASS/FAIL/NOT RUN/BLOCKED), exact commands and any limitation. Do not publish GitHub release or PyPI without approval.

Create a **3-tool maintenance handoff** document: dependency pin/update strategy, CVE monitoring, reproducible benchmarks, backward-compatibility, issue templates, release cadence and minimal support policy for MatriPulse, TopoPulse and PhasePulse. Do not propose any new BioVisForge visualization packages.

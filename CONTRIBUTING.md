# Contributing

## Scope

PhasePulse **visualizes precomputed trajectories**. Contributions that add solvers, interpolation
by default, sample reordering, or inferred dynamics (vector fields, stability, attractors) are out
of scope. See `CLAUDE.md` and `docs/decisions/0001-scientific-specification.md`.

## Setup

```bash
uv sync
uv run maturin develop --release --uv
```

Optional: `uvx pre-commit install` runs the formatting and lint hooks on every commit. Participation is
covered by the [code of conduct](CODE_OF_CONDUCT.md).

## Before opening a pull request

Write the test first and watch it fail. Then run:

```bash
set -o pipefail
cargo fmt --check
cargo clippy --all-targets --all-features -- -D warnings
cargo test
uv run ruff check .
uv run ruff format --check src tests
uv run mypy src
uv run pytest --cov=phasepulse --cov-fail-under=90
```

`scripts/ci_local.sh` runs these steps plus the documentation build and the wheel, sdist and
clean-install checks.

Claims about speed or memory need measurements made with `benchmarks/run_benchmarks.py` (release
build, warm-up, at least 3 runs, machine and versions recorded).

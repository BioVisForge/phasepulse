#!/usr/bin/env bash
# Local equivalent of .github/workflows/{ci,docs,release}.yml (Linux host only).
#
#   scripts/ci_local.sh [OUTDIR]          # default: a fresh temporary directory
#
# Runs every CI/release step that can run on this machine and stops at the first failure.
# macOS and Windows jobs cannot be reproduced here; publishing steps are never run.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$(mktemp -d)}"
mkdir -p "$OUT"
cd "$ROOT"
step() { printf '\n=== %s\n$ %s\n' "$1" "$2"; }

step "environment" "uname -srm; rustc/cargo/uv/python/ffmpeg versions"
uname -srm; rustc --version; cargo --version; uv --version; python3 --version
ffmpeg -version | head -1 || echo "ffmpeg: not installed"

step "lock is current" "uv lock --check"
uv lock --check

step "sync + release build" "uv sync --locked && uv run maturin develop --release --uv"
uv sync --locked -q
uv run --no-sync maturin develop --release --uv -q 2>&1 | tail -1

step "rust" "cargo fmt --check && cargo clippy ... -D warnings && cargo test"
cargo fmt --check
cargo clippy -q --all-targets --all-features -- -D warnings
cargo test -q 2>&1 | grep "test result" | head -1

step "rust docs" "RUSTDOCFLAGS='-D warnings' cargo doc --no-deps && cargo test --doc"
RUSTDOCFLAGS="-D warnings" cargo doc --no-deps -q
cargo test --doc -q 2>&1 | grep "test result" | tail -1

step "python quality" "ruff check . && ruff format --check && mypy src"
uv run --no-sync ruff check .
uv run --no-sync ruff format --check src tests benchmarks scripts docs
uv run --no-sync mypy src

step "tests + coverage" "pytest --cov=phasepulse --cov-fail-under=90"
uv run --no-sync pytest -q --cov=phasepulse --cov-fail-under=90 2>&1 | grep -E "passed|failed|Total coverage|SKIPPED|XFAIL"

step "docs site (Zensical + rustdoc)" "scripts/build_docs.sh"
scripts/build_docs.sh 2>&1 | grep -E "No issues|issue|docs site check"
rm -rf site

step "workflow lint" "actionlint .github/workflows/*.yml"
uv tool run --from actionlint-py actionlint .github/workflows/*.yml && echo "actionlint: no findings"

step "wheel + sdist" "maturin build --release --out \$OUT/dist && maturin sdist --out \$OUT/dist"
rm -rf "$OUT/dist"
uv run --no-sync maturin build --release --out "$OUT/dist" -q 2>&1 | tail -1
uv run --no-sync maturin sdist --out "$OUT/dist" 2>&1 | tail -1
ls -l "$OUT/dist"
uv run --no-sync python - "$OUT/dist" <<'PY'
import sys, zipfile, pathlib
whl = next(pathlib.Path(sys.argv[1]).glob("*.whl"))
names = zipfile.ZipFile(whl).namelist()
for needed in ("phasepulse/py.typed", "phasepulse/_rust.abi3.so", "phasepulse/__init__.py"):
    assert needed in names, needed
assert any(n.endswith("licenses/LICENSE") or n.endswith("/LICENSE") for n in names), "LICENSE missing"
print(whl.name, len(names), "files; contains py.typed, _rust.abi3.so, LICENSE")
PY
uv tool run twine check "$OUT"/dist/*

smoke() {  # $1 = venv dir, $2 = label
  local py="$1/bin/python" bin="$1/bin"
  (cd "$OUT" && "$py" -c "import phasepulse, sys; assert 'site-packages' in phasepulse.__file__, phasepulse.__file__; print('imported from', phasepulse.__file__)")
  (cd "$OUT" && "$bin/phasepulse" --version)
  (cd "$OUT" && "$bin/phasepulse" plot "$ROOT/examples/phase_orbit.csv" --trajectory-id trajectory -o "$2.svg" > /dev/null)
  (cd "$OUT" && "$bin/phasepulse" plot "$ROOT/examples/phase_orbit.csv" --z z --trajectory-id trajectory --theme dark -o "$2-3d.png" > /dev/null)
  (cd "$OUT" && "$bin/phasepulse" animate "$ROOT/examples/phase_orbit.csv" --trajectory-id trajectory --n-frames 8 -o "$2.gif" > /dev/null)
  (cd "$OUT" && "$bin/phasepulse" animate "$ROOT/examples/phase_orbit.csv" --trajectory-id trajectory --n-frames 8 -o "$2.mp4" > /dev/null)
  # No ffmpeg on PATH: GIF must fall back to Pillow; MP4 must fail with exit 2 and write nothing.
  (cd "$OUT" && PATH="$bin" "$bin/phasepulse" animate "$ROOT/examples/phase_orbit.csv" --trajectory-id trajectory --n-frames 8 -o "$2-fallback.gif" > /dev/null)
  set +e; (cd "$OUT" && PATH="$bin" "$bin/phasepulse" animate "$ROOT/examples/phase_orbit.csv" --trajectory-id trajectory -o "$2-noffmpeg.mp4" 2> "$2-noffmpeg.err"); code=$?; set -e
  test "$code" = 2 && test ! -e "$OUT/$2-noffmpeg.mp4" || { echo "expected exit 2 without ffmpeg, got $code"; exit 1; }
  "$py" - "$OUT" "$2" <<'PY'
import json, sys, pathlib
out, label = pathlib.Path(sys.argv[1]), sys.argv[2]
enc = lambda f: json.loads((out / f"{f}.metadata.json").read_text())["animation"]["encoder"]
assert enc(f"{label}.gif")["encoder"] == "ffmpeg", enc(f"{label}.gif")
assert enc(f"{label}-fallback.gif")["encoder"] == "pillow"
assert enc(f"{label}.mp4")["codec"] == "libx264"
for f in (f"{label}.svg", f"{label}-3d.png", f"{label}.gif", f"{label}.mp4", f"{label}-fallback.gif"):
    assert (out / f).stat().st_size > 0 and (out / f"{f}.metadata.json").is_file(), f
print(label, "smoke OK: svg, 3d dark png, gif (ffmpeg), gif (pillow fallback), mp4; no-ffmpeg mp4 -> exit 2, no file")
PY
}

step "clean venv from wheel" "python -m venv; pip install <wheel>; render outside the source tree"
rm -rf "$OUT/venv-wheel"; uv venv -q --python 3.12 "$OUT/venv-wheel"
VIRTUAL_ENV="$OUT/venv-wheel" uv pip install -q "$OUT"/dist/*.whl
smoke "$OUT/venv-wheel" wheel

step "clean venv from sdist (compiles the Rust extension)" "pip install <sdist>; render"
rm -rf "$OUT/venv-sdist"; uv venv -q --python 3.12 "$OUT/venv-sdist"
VIRTUAL_ENV="$OUT/venv-sdist" uv pip install -q "$OUT"/dist/*.tar.gz
smoke "$OUT/venv-sdist" sdist

printf '\n=== ALL LOCAL CI STEPS PASSED (Linux only; macOS/Windows and publishing NOT RUN)\n'

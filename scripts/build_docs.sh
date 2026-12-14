#!/usr/bin/env bash
# One command for the whole docs site: Zensical (+ mkdocstrings Python API) and rustdoc.
#   scripts/build_docs.sh            -> ./site (git-ignored; nothing generated is committed)
set -euo pipefail
cd "$(dirname "$0")/.."
RUSTDOCFLAGS="-D warnings" cargo doc --no-deps
uv run --no-project --with "zensical>=0.1" --with "mkdocstrings[python]>=1.0" zensical build --clean
rm -rf site/rust-api
cp -r target/doc site/rust-api
python3 scripts/check_docs_site.py site

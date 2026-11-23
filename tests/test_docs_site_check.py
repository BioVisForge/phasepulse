"""The docs-site check fails when rustdoc or the Rust API link is missing, and passes otherwise."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_docs_site.py"
spec = importlib.util.spec_from_file_location("check_docs_site", SCRIPT)
assert spec is not None and spec.loader is not None
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def make_site(
    root: Path,
    *,
    rustdoc: bool = True,
    link: str = "../rust-api/_rust/index.html",
    nav: bool = True,
) -> Path:
    (root / "rust").mkdir(parents=True)
    (root / "rust" / "index.html").write_text(f'<a href="{link}">Rust API</a>')
    (root / "index.html").write_text('<a href="rust/">Rust API</a>' if nav else "<p>home</p>")
    if rustdoc:
        (root / "rust-api" / "_rust").mkdir(parents=True)
        (root / "rust-api" / "_rust" / "index.html").write_text("rustdoc")
    return root


def test_complete_site_passes(tmp_path: Path) -> None:
    assert check.problems(make_site(tmp_path)) == []


def test_missing_rustdoc_fails(tmp_path: Path) -> None:
    found = check.problems(make_site(tmp_path, rustdoc=False))
    assert any("rustdoc index missing" in p for p in found)
    assert any("does not resolve" in p for p in found)


def test_broken_link_and_missing_nav_fail(tmp_path: Path) -> None:
    found = check.problems(make_site(tmp_path, link="../rust-api/_rust/nope.html", nav=False))
    assert any("does not resolve" in p for p in found)
    assert any("navigation" in p for p in found)

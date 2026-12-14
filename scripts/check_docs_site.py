"""Check a built docs site: the rustdoc index exists and the Rust API page links to it.

python3 scripts/check_docs_site.py site
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


def problems(site: Path) -> list[str]:
    found = []
    rustdoc = site / "rust-api" / "_rust" / "index.html"
    if not rustdoc.is_file():
        found.append(f"rustdoc index missing: {rustdoc}")
    page = site / "rust" / "index.html"
    if not page.is_file():
        found.append(f"Rust API page missing: {page}")
        return found
    links = [
        h
        for h in re.findall(r'href="([^"]+)"', page.read_text(encoding="utf-8"))
        if "rust-api/" in h
    ]
    if not links:
        found.append("the Rust API page has no link to the rustdoc reference")
    for href in links:
        target = (page.parent / href.split("#")[0]).resolve()
        if not target.is_file():
            found.append(f"link {href!r} on the Rust API page does not resolve ({target})")
    home = (
        (site / "index.html").read_text(encoding="utf-8") if (site / "index.html").is_file() else ""
    )
    if not re.search(r'href="(\./)?rust/"', home):
        found.append("the site navigation has no 'Rust API' entry linking to rust/")
    return found


def main() -> None:
    site = Path(sys.argv[1] if len(sys.argv) > 1 else "site")
    found = problems(site)
    for problem in found:
        print("docs site check:", problem, file=sys.stderr)
    if found:
        raise SystemExit(1)
    print("docs site check: rustdoc index present; Rust API nav entry and link resolve")


if __name__ == "__main__":
    main()

"""docs/api.md documents every public name, and only public names."""

import inspect
import re
from pathlib import Path

import phasepulse

API_PAGE = Path(__file__).resolve().parents[1] / "docs" / "api.md"
DIRECTIVE = re.compile(r"^::: phasepulse\.(\w+)\s*$", re.M)


def documented() -> list[str]:
    return DIRECTIVE.findall(API_PAGE.read_text(encoding="utf-8"))


def test_every_public_name_is_in_the_api_reference() -> None:
    public = {name for name in phasepulse.__all__ if name != "__version__"}
    missing = sorted(public - set(documented()))
    assert not missing, f"public names missing from docs/api.md: {missing}"
    assert "phasepulse.__version__" in API_PAGE.read_text(encoding="utf-8")


def test_api_reference_documents_only_existing_public_names_once() -> None:
    names = documented()
    assert len(names) == len(set(names)), "a name is documented twice"
    unknown = sorted(set(names) - set(phasepulse.__all__))
    assert not unknown, f"docs/api.md documents names that are not public: {unknown}"


def test_every_public_name_has_a_docstring() -> None:
    for name in phasepulse.__all__:
        obj = getattr(phasepulse, name)
        if isinstance(obj, str):
            continue
        assert inspect.getdoc(obj), f"phasepulse.{name} has no docstring"

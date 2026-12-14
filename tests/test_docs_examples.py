"""Every example in README.md and the user docs (docs/*.md) runs, and docs/cli.md matches --help.

Decision records and reports under docs/decisions/ and docs/reports/ are records, not examples, and
are not executed. Install/build commands are listed in INSTALL_COMMANDS; they are exercised by the
local CI run (docs/reports/round-06/), not here.
"""

from __future__ import annotations

import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOC_FILES = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
FENCE = re.compile(r"^```(\w+)\n(.*?)^```", re.S | re.M)
INSTALL_COMMANDS = {
    "pip install phasepulse",  # checked against PyPI after publishing
    "uv sync",
    "uv run maturin develop --release --uv",
    "uv sync && uv run maturin develop --release --uv",
}


def blocks(language: str) -> list[tuple[str, int, str]]:
    found = []
    for path in DOC_FILES:
        text = path.read_text(encoding="utf-8")
        for match in FENCE.finditer(text):
            if match.group(1) == language:
                line = text[: match.start()].count("\n") + 1
                found.append((path.relative_to(ROOT).as_posix(), line, match.group(2)))
    return found


def shell_commands() -> list[tuple[str, int, str]]:
    commands = []
    for name, line, body in blocks("bash"):
        joined = re.sub(r"\\\n\s*", " ", body)
        commands.extend((name, line, cmd.strip()) for cmd in joined.splitlines() if cmd.strip())
    return commands


@pytest.fixture
def workdir(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    return tmp_path


PYTHON_BLOCKS = blocks("python")
SHELL = shell_commands()


def test_docs_contain_examples() -> None:
    assert len(PYTHON_BLOCKS) >= 4 and len(SHELL) >= 6


@pytest.mark.parametrize(
    ("doc", "line", "code"), PYTHON_BLOCKS, ids=[f"{d}:{n}" for d, n, _ in PYTHON_BLOCKS]
)
def test_python_example_runs(doc: str, line: int, code: str, workdir: Path) -> None:
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=workdir, capture_output=True, text=True, timeout=600
    )
    assert proc.returncode == 0, f"{doc}:{line}\n{proc.stderr[-2000:]}"


@pytest.mark.parametrize(
    ("doc", "line", "command"), SHELL, ids=[f"{d}:{n}:{c[:40]}" for d, n, c in SHELL]
)
def test_shell_example_runs(doc: str, line: int, command: str, workdir: Path) -> None:
    if command in INSTALL_COMMANDS:
        pytest.skip("install/build command: verified by the local CI run, not by pytest")
    argv = shlex.split(command)
    if argv[:2] == ["uv", "run"]:
        argv = argv[2:]
    assert argv[0] == "phasepulse", f"{doc}:{line}: untested command in docs: {command!r}"
    proc = subprocess.run(
        [sys.executable, "-m", "phasepulse", *argv[1:]],
        cwd=workdir,
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert proc.returncode == 0, f"{doc}:{line}: {command}\n{proc.stderr[-2000:]}"


def normalise_help(text: str) -> str:
    """Make ``--help`` text comparable across Python versions.

    Python 3.13 prints ``-o, --output OUTPUT`` as one metavar (``--output, -o OUTPUT``) where 3.12
    repeats it (``--output OUTPUT, -o OUTPUT``), and wraps lines differently as a result.
    """
    joined = " ".join(text.split())
    return re.sub(r"(--[\w-]+) ([A-Z_]+), (-\w) \2", r"\1, \3 \2", joined)


def test_cli_reference_matches_help_output() -> None:
    text = (ROOT / "docs" / "cli.md").read_text(encoding="utf-8")
    sections = re.findall(
        r"^## `phasepulse ?(\w*) --help`\n\n```text\n(.*?)\n```", text, re.S | re.M
    )
    assert {name for name, _ in sections} == {"", "plot", "animate", "validate"}
    for name, documented in sections:
        argv = [sys.executable, "-m", "phasepulse", *([name] if name else []), "--help"]
        live = subprocess.run(
            argv, capture_output=True, text=True, check=True, env={"COLUMNS": "80", "PATH": ""}
        ).stdout
        live = live.replace("usage: __main__.py", "usage: phasepulse")
        assert normalise_help(documented) == normalise_help(live), (
            f"docs/cli.md is stale for 'phasepulse {name} --help'"
        )

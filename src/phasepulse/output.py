"""All-or-nothing output: stage every file under a temporary name, then publish them together.

A failure while writing any output (figure, animation or metadata) removes every staged file, so
no partial or orphaned file is left behind. ``OSError`` becomes :class:`OutputError` with the path
and the operating system's reason.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path
from types import TracebackType

from .errors import OutputError


def staged_path(final: Path) -> Path:
    """Temporary name next to ``final`` (same directory, so publishing is a rename)."""
    return final.with_name(f".{final.name}.partial")


def output_error(what: str, final: Path, error: OSError) -> OutputError:
    """Wrap an ``OSError`` raised while writing ``final``."""
    reason = error.strerror or str(error)
    return OutputError(f"could not write {what} {str(final)!r}: {reason}")


class OutputSet:
    """Files staged for publication; use as a context manager."""

    def __init__(self) -> None:
        self._staged: list[tuple[Path, Path, str]] = []

    def stage(self, final: Path, write: Callable[[Path], object], what: str) -> None:
        """Write ``final``'s content to its staged path now; publish it later."""
        tmp = staged_path(final)
        try:
            write(tmp)
        except OSError as error:
            tmp.unlink(missing_ok=True)
            raise output_error(what, final, error) from error
        self._staged.append((tmp, final, what))

    def adopt(self, tmp: Path, final: Path, what: str) -> None:
        """Take over a file already written to ``tmp`` (e.g. by an encoder)."""
        self._staged.append((tmp, final, what))

    def publish(self) -> None:
        """Rename every staged file into place; on failure remove what this call published."""
        published: list[Path] = []
        try:
            for tmp, final, what in self._staged:
                try:
                    os.replace(tmp, final)
                except OSError as error:
                    raise output_error(what, final, error) from error
                published.append(final)
        except OutputError:
            for path in published:
                path.unlink(missing_ok=True)
            raise
        finally:
            self.discard()

    def discard(self) -> None:
        """Delete staged files that were not published."""
        for tmp, _, _ in self._staged:
            tmp.unlink(missing_ok=True)
        self._staged.clear()

    def __enter__(self) -> OutputSet:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.discard()

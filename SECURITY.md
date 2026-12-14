# Security policy

PhasePulse is pre-release (0.1.0.dev0) and not published on PyPI. Please report vulnerabilities through
[GitHub's private vulnerability reporting](https://github.com/BioVisForge/phasepulse/security/advisories/new)
rather than in a public issue.

Relevant surfaces: file readers (CSV/TSV, NPZ — pickles are never loaded), the `ffmpeg` subprocess
(arguments are passed as a list, never through a shell), and output writing (staged files are
published atomically).

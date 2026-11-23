# Security policy

PhasePulse is pre-release (0.1.0.dev0) and not published. Once the repository is public, please
report vulnerabilities through GitHub's private vulnerability reporting for this repository rather
than in a public issue.

Relevant surfaces: file readers (CSV/TSV, NPZ — pickles are never loaded), the `ffmpeg` subprocess
(arguments are passed as a list, never through a shell), and output writing (staged files are
published atomically).

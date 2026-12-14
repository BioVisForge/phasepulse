# Security policy

Security fixes are made for the latest 0.1.x release. Please report vulnerabilities through
[GitHub's private vulnerability reporting](https://github.com/BioVisForge/phasepulse/security/advisories/new)
rather than in a public issue.

Relevant surfaces: file readers (CSV/TSV, NPZ — pickles are never loaded), the `ffmpeg` subprocess
(arguments are passed as a list, never through a shell), and output writing (staged files are
published atomically).

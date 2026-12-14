# What needs Abhinav

**State (2026-12-14):** 0.1.0 is prepared for tag `v0.1.0`. The release workflow waits for your
approval of the `pypi` environment before it publishes and creates the GitHub release.

## Open

1. **Approve the `pypi` deployment** on the release run (Actions → Release → *Review deployments*).
2. **Add the Zenodo DOI** to `CITATION.cff` once Zenodo has archived the GitHub release.
3. Later: the `metadata_version` sidecar key (`docs/maintenance-handoff.md` §5) and the Pillow GIF
   fallback deviation (`docs/decisions/0005-gif-memory-deviation.md`), which ships in 0.1.0 as a
   documented limitation.

No trademark register was searched for the name.

## Needs your permission (sibling repositories, not release blockers)

MatriPulse and TopoPulse: README badge fixes (`docs/reports/round-07/release-gate-report.md`), the
suite palette, and MatriPulse `release.yml` runner labels (`macos-13` is retired; `macos-14` arm64 was
rejected by GitHub on 2026-12-14, use `macos-15`).

The Plotly interactive viewer is deferred by your decision.

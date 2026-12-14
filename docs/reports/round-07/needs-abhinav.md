# What needs Abhinav (everything left before a release)

**State (updated 2026-12-14):** `BioVisForge/phasepulse` is **public** with GitHub Actions enabled. CI is
green on Linux, macOS and Windows on `feat/v0.1-core`. Nothing is published to PyPI and there is no
GitHub release. `main` still holds only the initial commit. No sibling repository was modified.

**Done:** name kept (no trademark register was searched) · indigo/teal suite palette and final logo ·
repository public, Actions enabled · release dry run (5 wheels + sdist, publish skipped) · you added
the PyPI publishing details and turned on the Zenodo switch (neither can be checked from here) ·
ORCID in `CITATION.cff`.

## Open, in order

1. **Create the `pypi` GitHub environment with yourself as required reviewer.** It does not exist. If a
   `v*` tag is pushed first, GitHub creates it **without** a reviewer and publishes with no approval
   step. *Settings → Environments → New environment* `pypi` → *Required reviewers*. The PyPI publisher
   must say: owner `BioVisForge`, repository `phasepulse`, workflow `release.yml`, environment `pypi`.
2. **Enable Pages** (*Settings → Pages → Source: GitHub Actions*), before merging: `docs.yml` deploys on
   every push to `main` and fails without it.
3. **Merge `feat/v0.1-core` into `main`** through a pull request.
4. **Release, only when you say so:**

   ```bash
   # bump 0.1.0.dev0 -> 0.1.0 in pyproject.toml, CITATION.cff (+ date-released) and CHANGELOG.md
   uv run pytest tests/test_release_metadata.py && scripts/ci_local.sh
   git commit -am "release: 0.1.0" && git tag v0.1.0
   git push origin main v0.1.0      # verify -> wheels + sdist -> approve `pypi` -> publish -> GitHub release
   ```

   Zenodo archives the GitHub release and issues a DOI; add the DOI to `CITATION.cff` afterwards.
   Accepting the Pillow GIF fallback deviation (`docs/decisions/0005-gif-memory-deviation.md`) and
   deciding on the `metadata_version` key (`docs/maintenance-handoff.md` §5) are part of this step.

## Needs your permission (sibling repositories, not release blockers)

MatriPulse and TopoPulse: README badge fixes (`docs/reports/round-07/release-gate-report.md`), the
suite palette, and MatriPulse `release.yml` runner labels (`macos-13` is retired; `macos-14` arm64 was
rejected by GitHub on 2026-12-14, use `macos-15`).

The Plotly interactive viewer is deferred by your decision.

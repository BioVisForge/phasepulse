# What needs Abhinav (everything left before a release)

**State (updated 2026-12-14):** `main` and `feat/v0.1-core` are pushed to the **private** repository
`BioVisForge/phasepulse` (backup). GitHub Actions is disabled and has no runs. Nothing is published,
and no sibling repository was modified. Five items are open. Each says what it blocks and the exact
decision or commands it needs.

Suggested order: 1 → 2 → 3 → 4 → 5.

---

## 1. Name and trademark check (#28)

**Blocks:** using the name publicly (repository, docs site, PyPI), finalising the provisional logo
assets (`docs/assets/README.md`), adding `[project.urls]` to `pyproject.toml`, and the release.

**Already checked (2026-11-22, `docs/decisions/brand-audit.md` §6):** PyPI `phasepulse`,
`phase-pulse` and `phase_pulse` → no project; crates.io → no crate; GitHub `BioVisForge/phasepulse`
→ not public; GitHub search → 3 unrelated repos. **Not checked:** trademarks.

**Decision required:** search "PhasePulse" in the trademark registers that matter to you (for
example USPTO, EUIPO and the WIPO Global Brand Database; Nice classes 9 and 42, software) and decide
to **keep** the name or **rename**.

**Commands to re-verify the registries just before publishing** (absence is not a guarantee):

```bash
for u in https://pypi.org/pypi/phasepulse/json https://crates.io/api/v1/crates/phasepulse \
         https://api.github.com/repos/BioVisForge/phasepulse; do
  printf '%s ' "$u"; curl -s -o /dev/null -w '%{http_code}\n' "$u"   # 404 = free / not public
done
```

**Also part of #28, needs your permission to edit the siblings** (not done):

| Repository | File | Change |
|---|---|---|
| MatriPulse | `README.md` | CI/Docs/Coverage badges point at `bibymaths/matripulse` → `BioVisForge/matripulse`; remove the PyPI badges until the package is published |
| MatriPulse | `.github/workflows/release.yml:38` | `os: macos-13` (retired runner label, unknown to actionlint) → `os: macos-15-intel` |
| TopoPulse | `README.md` | remove the PyPI badges until the package is published |

If you rename: tell me the new name, and I will rename the package, module, CLI, crate, docs and
assets on a branch, with all gates re-run.

## 2. Brand palette

**Blocks:** the final logo (currently monochrome and provisional) and the docs site colours (the
`zensical.toml` palette is neutral). It does **not** block figures: the data colours are Okabe–Ito,
which you decided to keep separate.

**Decision required:** a palette for the suite, or for PhasePulse alone. For example two ink colours
(on light / on dark backgrounds) plus a Zensical `primary`/`accent` pair. TopoPulse already uses
`primary = "indigo"`, `accent = "teal"`; MatriPulse sets no palette (`brand-audit.md` §1).

**After you choose:** I set `DARK_INK`/`LIGHT_INK` (or add an accent) in `scripts/generate_logo.py`,
regenerate and re-inspect at 32/64/128/512 px on light and dark backgrounds, and add `primary`/
`accent` to both `[[project.theme.palette]]` blocks:

```bash
python3 scripts/generate_logo.py     # regenerates docs/assets/logo*.svg/png and favicons
```

## 3. Enable GitHub Actions (CI on Linux, macOS, Windows)

**Blocks:** the CI gate on all three OSes (only Linux x86_64 has been verified, locally); the
optional real-JAX job `jax-cpu` (`.github/workflows/jax-optional.yml`), which is what moves JAX out
of "experimental"; the unverified Windows test guards; the docs deployment; and items 4 and 5.

**Done: backup push.** The private repository exists and `main` and `feat/v0.1-core` are on `origin`.
On 2026-12-14, `gh api repos/BioVisForge/phasepulse/actions/permissions --jq .enabled` printed
`false` and `gh run list -R BioVisForge/phasepulse` showed no runs.

**Decisions required:** (a) when to enable Actions; (b) whether to merge `feat/v0.1-core` into `main`
through a pull request. `main` holds only the initial commit.

**Commands** (enabling does not replay the earlier push, so opening the pull request is what starts
the runs):

```bash
gh api -X PUT repos/BioVisForge/phasepulse/actions/permissions -F enabled=true -f allowed_actions=all
gh pr create --base main --head feat/v0.1-core --title "PhasePulse v0.1 core" --body "See docs/reports/round-07/"
gh run list --branch feat/v0.1-core          # ci.yml, docs.yml, jax-optional.yml
gh run watch                                 # follow a run; it must be green on all 9 OS x Python jobs
```

**Then tell me the run URLs.** I will update the release-gate report (CI: NOT RUN → PASS/FAIL), fix
whatever macOS/Windows reveal, and move JAX from experimental to supported if `jax-cpu` passes.
GitHub Pages deployment (`docs.yml`) also needs Settings → Pages → Source: "GitHub Actions" on a
public repository.

## 4. Wheels for every platform

**Blocks:** any support claim beyond Linux x86_64, and the release (item 5).

**What exists:** `.github/workflows/release.yml`, job `wheels`, builds Linux x86_64 and aarch64,
macOS x86_64 (`macos-15-intel`) and arm64 (`macos-14`), and Windows x64, plus an `sdist` job. Locally
only the Linux x86_64 wheel and the sdist were built and smoke-tested (`ci_local.log`). This host
cannot build macOS or Windows wheels.

**Decision required:** how to run the wheel matrix the first time:

- **(a) As part of the real release** (item 5): the `publish` job waits for the `pypi` environment's
  required reviewer, so you can inspect the wheel artifacts and reject publication if anything is
  wrong.
- **(b) As a dry run first** (my recommendation): allow me to add a `workflow_dispatch` trigger to
  `release.yml` that runs `verify`, `wheels` and `sdist` but skips `publish` and `github-release` when
  not triggered by a tag. Then:

```bash
gh workflow run release.yml --ref feat/v0.1-core
gh run download <run-id> --dir dist-check && ls dist-check    # expect 5 wheels + 1 sdist
```

## 5. Trusted publishing (PyPI) and the release itself

**Blocks:** publishing to PyPI and the GitHub release. Needs items 1–4 first, and **your explicit
authorization** at the moment of release.

**Settle as part of the release decision:** the `metadata_version` key in the sidecars before 0.1.0
(proposal in `docs/maintenance-handoff.md` §5), and accepting the Pillow GIF fallback deviation
(`docs/decisions/0005-gif-memory-deviation.md`).

**One-time setup (web UI, your accounts):**

1. PyPI → *Your account* → *Publishing* → **Add a new pending publisher**: PyPI project name
   `phasepulse`, owner `BioVisForge`, repository `phasepulse`, workflow `release.yml`, environment
   `pypi`.
2. GitHub → `BioVisForge/phasepulse` → *Settings* → *Environments* → **New environment** `pypi` →
   add yourself under *Required reviewers*. Optionally restrict deployments to tags `v*.*.*`.

**Release commands (only after you say "release"):**

```bash
# bump 0.1.0.dev0 -> 0.1.0 in pyproject.toml, CITATION.cff (version + date-released) and CHANGELOG.md
uv run pytest tests/test_release_metadata.py      # versions must agree
scripts/ci_local.sh                               # all local gates
git commit -am "release: 0.1.0" && git tag v0.1.0
git push origin main v0.1.0                       # release.yml: verify -> wheels + sdist -> waits for you
# GitHub -> Actions -> the run -> "Review deployments" -> approve `pypi` to publish
```

The workflow refuses a tag that does not equal `v<pyproject version>`, publishes through OIDC (no
API token is stored), and then creates the GitHub release with the wheels and sdist attached.

---

The Plotly interactive viewer is not an open item: you deferred it. It is recorded as deferred, not
complete.

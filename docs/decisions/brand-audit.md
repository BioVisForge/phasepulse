# Brand, docs, CI and API audit of MatriPulse and TopoPulse

**Status:** sibling audit COMPLETE for local checkouts (read-only); brand parity NOT yet claimed.
**Audited:** 2026-11-22, by Claude Code (Opus 5.5) in this repository's first session.
**Method:** read-only `cat`/`grep`/`file`/PIL alpha inspection plus visual inspection of PNG logos. No
file in either sibling was modified. Both had pre-existing uncommitted IDE changes (`.idea/*.iml`),
left untouched.

| Sibling | Local path | Commit inspected | Remote |
|---|---|---|---|
| MatriPulse | `/home/abhinav/git/matripulse` | `609073e` (main) | `git@github.com:BioVisForge/matripulse.git` |
| TopoPulse | `/home/abhinav/git/topopulse` | `4aef637` (main) | `git@github.com:BioVisForge/topopulse.git` |

Public visibility check (2026-11-22, unauthenticated GitHub REST API): `BioVisForge/matripulse`,
`BioVisForge/topopulse` and `BioVisForge/phasepulse` all return **404**, i.e. not public (private or
absent). The organization lists 2 public repos: `.github`, `community`. Neither sibling is on PyPI
(`pypi.org/pypi/{matripulse,topopulse}/json` → 404).

Organization profile (public, fetched from
`https://raw.githubusercontent.com/BioVisForge/.github/main/profile/README.md`): title **BioVisForge**,
tagline **"Visualization tools for computational biology"**, sub-line "Open-source software for
exploring biological data, models, networks and simulations at scale.", closing line *"Make the
computation visible."* Organization API description: "Open-source, high-performance visualization tools
for biology." These are the only wordings PhasePulse may reuse verbatim.

## 1. Evidence table (fills `references/BRAND_CONTRACT.md`)

| Property | MatriPulse (path) | TopoPulse (path) | PhasePulse convention chosen |
|---|---|---|---|
| Logo master | Hand-authored SVG `docs/assets/logo.svg` (1024×1024 viewBox; rounded square `rx=176`, gradient `#241255→#0b7793`, 4×4 viridis cells, white pulse polyline + play triangle, drop shadow). Regenerated to PNG by `scripts/generate_logo.py` (PIL). | **No SVG master.** Raster-only `docs/assets/logo.png`, `logo-light.png`, `logo-dark.png` (1254×1254 RGBA, mostly semi-transparent pixels; glossy 3D-shaded node spheres and arrows). Visually inspected. | Original SVG master authored by hand (MatriPulse precedent), scripted PNG export. Flat vector, no raster-only master. |
| Logo files | `logo.svg`, `logo.png` (1024², RGBA), `logo-small.png` (256², RGBA) | `logo.png`, `logo-light.png`, `logo-dark.png` (all 1254², RGBA) | `logo.svg`, `logo-light.png`, `logo-dark.png`, `logo-small.png`, `favicon.svg`, `favicon-32.png` — superset of both, so either sibling naming has a counterpart. |
| Logo motif | Heatmap grid + pulse + play | Signed network (nodes, arrows, inhibition bar) + travelling pulse dot | Phase-space orbit/spiral with travelling time marker. Must not use grid or node-graph. |
| Logo palette | viridis cells (`#440154…#fde725`), navy/teal frame | blue `~#2a3bd0`, cyan `~#1fa9b8`, red `~#e8433f` (sampled visually, approximate) | No shared palette exists between siblings → **no palette parity possible**. PhasePulse uses its own (see §3). |
| Wordmark / font | None in logo; README `# MatriPulse` heading | None in logo; README `# TopoPulse` heading | No wordmark in mark (icon legibility at 32 px). Name in README heading. |
| README header | `<p align="center"><img src="docs/assets/logo-small.png" width="160">` then `# MatriPulse` | `<p align="center"><img src="docs/assets/logo.png" width="180">` then `# TopoPulse` | Centered logo `width="160"` + `# PhasePulse` (shared pattern; width is a sibling inconsistency). |
| README badges | CI, Docs, PyPI, Python, Coverage, License, Rust — **CI/Docs/Coverage badges point at `bibymaths/matripulse`**, while metadata uses `BioVisForge/matripulse`; PyPI badges point at a nonexistent project. | CI, PyPI, Python, License; PyPI badges point at a nonexistent project. | **No badges until the targets exist** (`.claude/rules/brand-and-docs.md`: no invented badges). |
| README body | one-line description, bullets, `pip install`, Python + CLI snippet, docs link, dev command, license/citation | one-line description, `pip install` + CLI, Python snippet, real GIF (`artifacts/mapk.gif`), sibling cross-link, docs/examples/citation links | one-line description, verified install, minimal Python + CLI, real generated preview, docs, license, citation (rule set). |
| Docs engine | Zensical, `zensical.toml`, `variant = "modern"`, flat 22-item nav, logo/favicon `assets/logo-small.png`, no palette block | Zensical, `zensical.toml`, sectioned nav (Data / Visualization / Scale / Reference / Development), palette indigo/teal with light/dark toggle (`lucide/sun`, `lucide/moon`), features `content.code.copy`, `navigation.sections`, … | Zensical with **TopoPulse-style sectioned nav** and light/dark toggle (the more complete config). Palette primary/accent: pending decision (§4). |
| Docs pages common to both | index, installation, quickstart, concepts, python-api, cli, configuration, examples, performance, rust-backend, architecture, troubleshooting, faq, contributing | same set | PhasePulse docs include all common pages + time-semantics, input-formats, missing-data, 2D/3D, file exchange (SciPy/JAX/Julia/Rust), limits. |
| `site_url` casing | `https://BioVisForge.github.io/matripulse/` | `https://biovisforge.github.io/topopulse/` | lowercase `https://biovisforge.github.io/phasepulse/` — **not live; not to be linked from README until published.** |
| Build | maturin, `manifest-path = "rust/Cargo.toml"`, `python-source = "src"`, `module-name = "matripulse._rust"`, workspace root `Cargo.toml` with `members=["rust"]` | identical layout, `topopulse._rust` | identical layout, `phasepulse._rust`. |
| PyO3 / numpy crate | `0.29` / `0.29`, `abi3-py310` | `0.23` / `0.23`, `abi3-py311` | Current `0.30` / `0.30` (crates.io, 2026-10), `abi3-py311`, after smoke build. |
| Rust toolchain | pinned `1.88.0` | `stable` | `stable` + `rust-version` MSRV recorded after build. |
| requires-python | `>=3.10` | `>=3.11` | `>=3.11` (Matplotlib 3.11 / xarray require ≥3.11). |
| Python deps (core) | matplotlib, numpy, pydantic, pyyaml (+pandas/scipy/xarray as extra `labeled`) | imageio, imageio-ffmpeg, matplotlib, networkx, numpy, pandas, pydantic, pyyaml, scipy, typer, xarray (all core) | **numpy + matplotlib only** in core; pandas/xarray/scipy/jax as lazy optional extras (CLAUDE.md "no arbitrary solver dependency in core"). Follows MatriPulse's lighter model. |
| CLI framework | `argparse`, subcommands `animate`, `validate`, …, `--output/-o`, `--version`, `-v/--quiet` | `typer`, subcommands `animate`, `plot`, `validate`, `inspect`, `--output/-o`, JSON report to stdout | `argparse` (no extra dependency), subcommands `plot`, `validate` (later `animate`, `inspect`), `--output/-o`, `--version`. JSON report printing follows TopoPulse. |
| Public API style | `animate_heatmap(data, "out.mp4", fps=…)`, class `HeatmapAnimator`, pydantic config classes | `plot_network(...)`, `animate_network(...)`, `validate_network(...)`, class `DynamicNetwork`, `AnimationResult` | verb_noun functions `plot_phase`, `animate_phase`, `validate_trajectories`; result object `PlotResult` (TopoPulse `AnimationResult` precedent). |
| Error hierarchy | `MatriPulseError` → `InputError` → specific | `TopoPulseError` → `AlignmentError` → specific | `PhasePulseError` → `InputError` → `TimeOrderError`, `StateSelectionError`, …; `RenderError`, `EncoderNotFoundError`, `OptionalDependencyError`. |
| Metadata sidecar | `<file>.<ext>.metadata.json` (e.g. `artifacts/example.gif.metadata.json`) | `<stem>.metadata.json` (e.g. `artifacts/mapk.metadata.json`) | **Inconsistent.** PhasePulse uses MatriPulse form `<file>.<ext>.metadata.json` (unambiguous when `orbit.svg` and `orbit.png` coexist). Both siblings include `package` + `version`; PhasePulse does too. |
| Figure defaults | `dpi=120`, `font_size=10`, `colormap="viridis"`, `missing_color="#d0d0d0"` (`src/matripulse/config.py`) | `dpi=120`, node cmap `viridis`, `missing_color="#b8bec7"`, `edgecolor="#20242a"` (`src/topopulse/config.py`) | `dpi=120` (shared), base font 10 pt (MatriPulse), sequential cmap `viridis` for time-colouring (shared). |
| CI | `.github/workflows/ci.yml`: 3 OS × py 3.10/3.12/3.13, `uv sync --all-extras`, `maturin develop`, pytest `--cov-fail-under=90`; separate quality job (ruff, mypy, cargo fmt/clippy/test) | same matrix shape (3.11/3.12/3.13), all checks in one job incl. `uv build`, `maturin build --release` | Follow MatriPulse split (test matrix + quality job) with TopoPulse's `--locked` and build step. CI is Milestone 4 per `PROMPTS/01`. |
| Release | tag `v*.*.*`, verify job, maturin-action wheels (5 targets), sdist, trusted publishing + GitHub release | tag `v*`, wheels 3 OS, trusted publishing (no sdist job) | MatriPulse shape (sdist + wheels + verify). Requires user authorization before any run. |
| Docs CI | `docs.yml`: zensical build → Pages | same | same. |
| Other repo files | CHANGELOG, CITATION.cff, CODE_OF_CONDUCT, CODEOWNERS, CONTRIBUTING, SECURITY, `.editorconfig`, `.pre-commit-config.yaml`, dependabot, issue/PR templates | CHANGELOG, CITATION.cff, CODE_OF_CONDUCT, CONTRIBUTING, SECURITY, issue templates, ENGINEERING_REPORT.md | Same set, added by Milestone 4. |
| License | MIT, © 2026 Abhinav Mishra | MIT, © 2026 Abhinav Mishra | Existing PhasePulse `LICENSE` — kept as is. |

## 2. Sibling inconsistencies (flagged, not resolved here)

1. Logo master: SVG (MatriPulse) vs raster-only (TopoPulse); visual style flat vs glossy 3D.
2. README badges point at `bibymaths/…` (MatriPulse) vs `BioVisForge/…`; PyPI badges in both point at
   unpublished projects.
3. `site_url` casing `BioVisForge` vs `biovisforge`.
4. Metadata sidecar naming (`file.ext.metadata.json` vs `stem.metadata.json`).
5. CLI framework argparse vs typer; Python floor 3.10 vs 3.11; PyO3 0.29 vs 0.23.
6. Zensical theme: flat nav without palette vs sectioned nav with indigo/teal palette.

7. MatriPulse `.github/workflows/release.yml:38` uses the retired runner label `macos-13`
   (actionlint: unknown label); added 2026-11-23. Cleanup item 2 in `docs/maintenance-handoff.md`.

None of these are fixed in the siblings (no permission). PhasePulse chooses per row above.

## 3. Neutral temporary appearance (explicitly NOT a brand claim)

Because the siblings share **no** common palette, font or logo grammar, there is nothing to "match"
beyond structure. Until the user decides suite colours, PhasePulse figures use:

- trajectory colours: Okabe–Ito colour-blind-safe qualitative palette (published, public domain
  colour set), first colour skipped for black;
- continuous time colouring (later milestone): `viridis` (shared by both siblings' configs);
- light theme: white background, `#1f2328` text; dark theme (later): `#0d1117` background.

## 4. Brand decisions (user, 2026-11-22)

- **Logo style: flat** (MatriPulse precedent; no glossy shading).
- **Data colours stay separate from the brand palette.** Okabe–Ito is the data palette for trajectory
  lines and is not a brand colour. Figures do not change when the brand palette is chosen.
- **Brand palette: decided later.** It does not block functional work.
- **Before anything goes public:** fix or report the sibling badge inconsistencies (§2, item 2), with
  permission to touch the sibling repos, and run a trademark check on the name (§6).

**Update, 2026-12-14 (user decisions):** the name PhasePulse is kept and the suite palette is indigo and
teal (logo inks `#3949ab`/`#00796b` on light, `#9fa8da`/`#4db6ac` on dark). PyPI, crates.io and npm
returned 404 for `phasepulse`; a web search showed no conflicting scientific or visualization product.
**No trademark register was searched.** The siblings were not modified.

## 5. Original logo brief

- **Motif:** a single phase-space trajectory — an inward spiral that settles toward (not onto) a closed
  orbit — drawn as one continuous stroke, with a small filled "now" marker at the trajectory head and a
  fading trail behind it (time direction without arrows, so no vector-field implication). Optional faint
  pair of orthogonal axis ticks in one corner to signal "state space".
- **Not allowed:** grids/heatmap cells (MatriPulse), nodes+edges/arrows (TopoPulse), play triangle,
  attractor-like butterfly that implies a specific named system.
- **Container:** rounded square, corner radius ≈ 17 % of the side (MatriPulse uses 176/804 ≈ 0.22 of the
  frame; keep in the same family but not identical), so icons sit together in a suite row.
- **Construction:** hand-written SVG, `viewBox="0 0 1024 1024"`, ≤ 4 KB, strokes ≥ 48 units so the
  32-px favicon remains legible; `<title>`/`<desc>` for accessibility (MatriPulse precedent).
- **Exports:** `logo-light.png` and `logo-dark.png` (1024², transparent), `logo-small.png` (256²),
  `favicon.svg`, `favicon-32.png`; inspect at 32/64/128/512 px on light and dark backgrounds.
- **Style:** flat vector, no gradients-as-shading, no drop shadow.
- **Colour:** brand palette pending (§4); independent of the Okabe–Ito data palette.

Logo production is Milestone 3 (`PROMPTS/03_PERFORMANCE_AND_BRAND.md`).

## 6. Name availability (2026-11-22, unauthenticated public APIs; absence ≠ availability guarantee)

| Registry | Query | Result |
|---|---|---|
| PyPI | `phasepulse`, `phase-pulse`, `phase_pulse` | 404 (no project) |
| crates.io | `phasepulse`, `phase-pulse`, `phase_pulse` | 404 "crate does not exist" |
| GitHub | `BioVisForge/phasepulse` | 404 (not public) |
| GitHub search | `phasepulse in:name` | 3 unrelated repos: `Wearentdevspp/PhasePulse`, `Wearentdevspp/PhasePulse12`, `arianotten-source/phasepulse-light` ("Crypto App") — 0 stars, different domain |
| Trademark | — | NOT RUN (no trademark database query performed) |

The name remains **provisional**. Rust crate is `publish = false` (MatriPulse precedent), so only the
PyPI name matters for release.

## 7. Badge, README and CLI-wording policy (2026-11-23)

- **Badges:** none until each target exists (CI workflow run, published docs, PyPI release). Then
  CI, Docs, PyPI, Python, License, in that order: the set the two siblings share. Badges point at
  `BioVisForge/phasepulse` only. MatriPulse's `bibymaths/...` targets are a sibling inconsistency.
- **README:** one-sentence product, status, verified install, minimal CLI + Python example, a real
  generated preview, docs, license, citation. The **logo is not shown in the README** while it is
  provisional (#28).
- **CLI wording:** MatriPulse style. Short lower-case help strings ("validate input and print a JSON
  report"), `--output/-o`, `--version`, one-line `phasepulse: error: <Type>: <message>`, exit 2.
- **Docs navigation:** TopoPulse-style sections, listing only pages that exist with real content.
  `site_url`/`repo_url` are left out until the site and repository are public.

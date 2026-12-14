# First Claude Code prompt — paste into an interactive session

Read `CLAUDE.md`, `START_HERE.md`, all `.claude/rules/`, and the `references/` directory. I am building PhasePulse as the **last** planned new standalone BioVisForge package. MatriPulse and TopoPulse are already implemented. I will not use Codex or a separate coding agent; use Claude Code and its installed Superpowers skills.

First **inspect the actual MatriPulse/TopoPulse sibling code/assets**, if accessible, without modifying them. Produce a written, path-cited brand/docs/CI/API comparison. If repositories are absent, record exactly what is unknown; functional work may continue with neutral placeholder styling, but never invent brand details. Verify provisional project/package names against current public registries.

Then benchmark what Matplotlib/Plotly, DynamicalSystems.jl and pynamicalsys already do, and identify the smallest genuinely useful, solver-independent PhasePulse feature set. Do not implement solvers or duplicate scientific-analysis packages.

Use Superpowers' brainstorming/plan skill where relevant. Produce:
1. A concise scientific specification and non-goals;
2. input contracts covering ragged irregular times, gaps, units, NumPy/pandas/xarray, SciPy/JAX, Julia/Rust file exchange;
3. architecture for a high-performance Rust core using PyO3/maturin and a small Python plotting API;
4. vertical-slice implementation plan with testable acceptance gates;
5. brand parity evidence and an original logo brief;
6. a repo issue/milestone matrix; and
7. initial actual implementation of the smallest end-to-end CSV → SVG phase portrait workflow, with tests.

**Do not stop after planning**. Complete the first verified vertical slice, show files and test output, then continue with `PROMPTS/01_CORE_AND_INPUTS.md` in the same session if capacity permits. Ask permission only for destructive changes, unapproved external publication, or genuinely unresolvable scientific ambiguity.

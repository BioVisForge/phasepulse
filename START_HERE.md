# PhasePulse: Claude Code starter kit

**Purpose:** bootstrap the *final planned new BioVisForge visualization engine* alongside MatriPulse and TopoPulse. This kit is an agent workflow and design contract, **not an implemented library**. Nothing in it claims package functionality, completed tests, benchmarks, a registered package name, or a working logo.

## 1. Prepare the workspace

Keep the real MatriPulse/TopoPulse checkouts and branding assets nearby; the agent must **inspect them**, not copy their API or invent their theme:

```text
work/
  matripulse/         # actual source checkout, if available
  topopulse/          # actual source checkout, if available
  phasepulse/         # this starter kit, unpacked here
```

Unpack this archive into a fresh `phasepulse/` directory. Do not overwrite an existing repository. Example:

```bash
mkdir -p phasepulse
unzip phasepulse_claude_starter.zip -d phasepulse
cd phasepulse
```

If you have existing PhasePulse code, review/diff the archive before merging it. If sibling checkouts are in unusual locations, give Claude their paths in the first prompt. Do not edit sibling repositories during the brand audit.

## 2. Install Superpowers in **Claude Code**

Open Claude Code (`claude`) in the PhasePulse directory, then type **inside the Claude Code session**:

```text
/plugin install superpowers@claude-plugins-official
```

Alternative if not exposed in that marketplace:

```text
/plugin marketplace add obra/superpowers-marketplace
/plugin install superpowers@superpowers-marketplace
```

This is an **external plugin**. Do not vendor/copy its files into the repo, and do not install both copies. Use `/plugin` to inspect installed plugins. Never run Claude slash commands in your normal shell.

Sources:
- https://github.com/obra/superpowers
- https://code.claude.com/docs/en/skills
- https://code.claude.com/docs/en/memory

## 3. Begin implementation

In your Claude Code session, paste `PROMPTS/00_KICKOFF.md` (or ask Claude to read it, the root `CLAUDE.md`, the skills and the reference files).

Suggested workflow: project audit → Superpowers brainstorming/plan → implementation with TDD → runtime evidence → scientific validation → docs/brand → cross-platform release readiness. Run one milestone per context if the session becomes long. Use git commits as checkpoints; do not equate a plan document with implementation.

## 4. What's included

- `CLAUDE.md`: always-on repo rules, architecture and completion gates.
- `.claude/rules/`: scientific correctness, Rust/performance, branding and maintainability constraints.
- `.claude/skills/`: project-specific skills (different from Superpowers itself).
- `references/`: input semantics, branding contract, benchmark protocol, architecture decisions and competitor boundary.
- `PROMPTS/`: directly usable prompts for each milestone.
- `examples/`: compact, solver-free, synthetic input and deterministic generator.
- `tools/verify_starter.py`: checks kit structure and example-data consistency.

## 5. Final scope

PhasePulse **consumes** trajectories from JAX/SciPy/Julia/Rust/experiments, visualizes selected state dimensions in 2D/3D, and exports static, animated and optionally interactive views. It **never** owns integration, continuation, bifurcation analysis, vector-field reconstruction or dynamical-system inference.

Once validated and released, the planned BioVisForge suite is **MatriPulse + TopoPulse + PhasePulse**, maintained rather than expanded.

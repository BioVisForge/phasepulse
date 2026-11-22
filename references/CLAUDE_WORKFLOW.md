# Claude Code operating notes

## CLAUDE.md, rules, skills, Superpowers

- `CLAUDE.md`: repo-wide persistent context and non-negotiable scope; keep concise.
- `.claude/rules/*.md`: file-scoped rules; YAML `paths` restrict activation as supported by Claude Code.
- `.claude/skills/<name>/SKILL.md`: on-demand project-specific procedures; Claude Code can select them by their description or users can invoke `/brand-audit`, `/trajectory-contract`, etc.
- Superpowers: externally installed development workflow. Never vendor it into this repo; do not duplicate its brainstorming/planning/TDD instructions inside every project skill.
- `PROMPTS/`: milestone requests to run in Claude sessions, not magic commands.

Sources:
- https://code.claude.com/docs/en/memory
- https://code.claude.com/docs/en/skills
- https://github.com/obra/superpowers

Do not create automation hooks or broad permission settings until needed; hooks can execute arbitrary shell commands and are not necessary to start. All external releases/deletions must require user approval. Keep a fresh evidence log in `docs/reports/` and review it before making completion claims.

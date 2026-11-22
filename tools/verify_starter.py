"""Basic stdlib self-check for this Claude Code kit (not an implementation test)."""
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
NEEDED = [
    "CLAUDE.md", "START_HERE.md",
    ".claude/skills/brand-audit/SKILL.md",
    ".claude/skills/trajectory-contract/SKILL.md",
    ".claude/skills/rust-geometry/SKILL.md",
    ".claude/skills/visual-quality/SKILL.md",
    ".claude/skills/release-gate/SKILL.md",
    "references/INPUT_CONTRACT.md", "references/ARCHITECTURE.md",
    "references/BRAND_CONTRACT.md", "references/PERFORMANCE_PROTOCOL.md",
    "references/RELEASE_GATES.md", "references/COMPETITIVE_BOUNDARY.md",
    "PROMPTS/00_KICKOFF.md", "PROMPTS/04_DOCS_RELEASE_AND_HANDOFF.md",
    "examples/phase_orbit.csv", "examples/phase_with_gaps.csv",
]
for p in NEEDED:
    assert (ROOT / p).is_file(), f"Missing kit file: {p}"
for skill in (ROOT / ".claude/skills").glob("*/SKILL.md"):
    content = skill.read_text()
    assert content.startswith("---\n"), skill
    assert "\nname:" in content and "\ndescription:" in content, skill
for file in ["phase_orbit.csv", "phase_with_gaps.csv"]:
    with (ROOT / "examples" / file).open() as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) >= 3
    assert "trajectory" in rows[0] and "time" in rows[0]
    per_trajectory = {}
    for row in rows:
        prev = per_trajectory.get(row["trajectory"], float("-inf"))
        t = float(row["time"])
        assert t > prev, f"Nonincreasing {row['trajectory']} time in {file}"
        per_trajectory[row["trajectory"]] = t
print(f"PASS: kit files, skills, and reference CSV time semantics ({len(NEEDED)} required paths)")

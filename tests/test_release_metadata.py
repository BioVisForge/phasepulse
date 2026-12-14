"""Version and release metadata agree across pyproject, Cargo, CITATION and CHANGELOG."""

import json
import re
import tomllib
from pathlib import Path

import phasepulse

ROOT = Path(__file__).resolve().parents[1]


def pyproject_version() -> str:
    return tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]


def test_python_and_cargo_versions_agree() -> None:
    cargo = tomllib.loads((ROOT / "Cargo.toml").read_text())["workspace"]["package"]["version"]
    release = re.match(r"\d+\.\d+\.\d+", pyproject_version())
    assert release is not None and release.group(0) == cargo


def test_citation_and_changelog_name_the_package_version() -> None:
    version = pyproject_version()
    citation = (ROOT / "CITATION.cff").read_text()
    assert re.search(rf"^version: {re.escape(version)}$", citation, re.M)
    assert version in (ROOT / "CHANGELOG.md").read_text()


def test_installed_version_matches_pyproject() -> None:
    assert phasepulse.__version__ == pyproject_version()


def test_package_metadata_has_no_links_to_unpublished_places() -> None:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text())
    repo = "https://github.com/BioVisForge/phasepulse"
    assert data["project"]["urls"] == {
        "Documentation": "https://biovisforge.github.io/phasepulse/",
        "Changelog": f"{repo}/blob/main/CHANGELOG.md",
        "Repository": repo,
        "Issues": f"{repo}/issues",
    }


def test_release_workflow_publishes_only_from_version_tags() -> None:
    text = (ROOT / ".github" / "workflows" / "release.yml").read_text()
    jobs = dict(
        re.findall(r"^  ([\w-]+):\n((?:    .*\n|\n)+)", text.split("\njobs:\n")[1] + "\n", re.M)
    )
    for name in ("publish", "github-release"):
        assert "    if: startsWith(github.ref, 'refs/tags/v')\n" in jobs[name], name


def test_license_holder_matches_citation_author() -> None:
    license_text = (ROOT / "LICENSE").read_text()
    citation = (ROOT / "CITATION.cff").read_text()
    given = re.search(r"given-names: (.+)", citation)
    family = re.search(r"family-names: (.+)", citation)
    assert given and family
    holder = f"{given.group(1).strip()} {family.group(1).strip()}"
    assert re.search(rf"^Copyright \(c\) \d{{4}} {re.escape(holder)}$", license_text, re.M), holder


def test_ruleset_required_checks_are_real_job_names() -> None:
    ruleset = json.loads((ROOT / ".github" / "rulesets" / "main-review.json").read_text())
    checks = next(r for r in ruleset["rules"] if r["type"] == "required_status_checks")
    workflows = "".join(p.read_text() for p in (ROOT / ".github" / "workflows").glob("*.yml"))
    for check in checks["parameters"]["required_status_checks"]:
        assert re.search(rf"^  {re.escape(check['context'])}:$", workflows, re.M), check


def test_dependabot_does_not_trigger_workflow_jobs() -> None:
    guard = "github.actor != 'dependabot[bot]'"
    for name in ("ci", "jax-optional", "docs", "codeql", "security"):
        text = (ROOT / ".github" / "workflows" / f"{name}.yml").read_text()
        jobs = re.split(r"^  ([\w-]+):\n", text.split("\njobs:\n")[1], flags=re.M)[1:]
        for job, body in zip(jobs[::2], jobs[1::2], strict=True):
            # deploy only runs for pushes to main, after the guarded build job.
            assert job == "deploy" or re.search(rf"^    if: .*{re.escape(guard)}", body, re.M), job


def test_zenodo_metadata_agrees_with_citation() -> None:
    zenodo = json.loads((ROOT / ".zenodo.json").read_text())
    citation = (ROOT / "CITATION.cff").read_text()
    (creator,) = zenodo["creators"]
    assert creator["name"] == "Mishra, Abhinav"
    assert f"https://orcid.org/{creator['orcid']}" in citation
    assert f"license: {zenodo['license']}" in citation
    assert "version" not in zenodo  # Zenodo takes it from the release tag

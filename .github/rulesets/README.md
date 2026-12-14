# Repository rulesets

GitHub does not read these files by itself. They record the rulesets applied to the repository:

```bash
gh api -X POST repos/BioVisForge/phasepulse/rulesets --input .github/rulesets/<file>.json
```

Administrators can bypass the pull-request and tag rules (a single maintainer cannot approve their
own pull request, and releases push to `main`), but not the deletion and force-push rule.

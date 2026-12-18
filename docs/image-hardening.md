# Image hardening

| Measure | Naive image | Hardened image |
|---|---|---|
| Image size | 1.97 GB disk usage (513 MB content size) | |
| User running the API | uid=0(root) gid=0(root) groups=0(root) | |
| Files copied that should not be there | .git, .venv, .pytest_cache, .ruff_cache, .coverage, .github/, docs/, tests/, .env.example | |
| Secret visible with docker inspect or history | Yes: TASKBOARD_API_KEY=dev-key-not-for-prod appears in image config and history | |
| HIGH + CRITICAL vulnerabilities (Trivy) | Step 3 - Student A | |
| Of which with a fix available | Step 3 - Student A | |
| Hadolint warnings | Step 2 - Student B | |
| Trivy config findings (HIGH, CRITICAL) | Step 2 - Student B | |

## Questions

1. `/app` contains `.coverage`, `.env.example`, `.git/`, `.github/`, `.gitignore`, `.gitleaks.toml`, `.gitleaksignore`, `.pytest_cache/`, `.ruff_cache/`, `.venv/`, `Dockerfile`, `README.md`, `app/`, `docs/`, `requirements.txt`, and `tests/`. `.git` and `.venv` are present; `.env` is absent. `.git` retains history where deleted secrets can remain. A copied `.env` could expose local settings or secrets. `.venv`, test and lint tools, caches, docs, and tests are not needed to run the API and make the image larger.

2. The image config exposes the key with `docker inspect taskboard:naive --format '{{json .Config.Env}}'`. `docker history --no-trunc taskboard:naive` also shows the ENV layer. Session 4 records in `docs/threat-model.md` (T7) that a committed secret stays in Git history after it is deleted from the current files. A real exposed key must be revoked or rotated.

3. If an attacker gets code execution, root can read or change root-owned files in the container, change permissions, and install or replace software. An unprivileged user cannot make those root-only changes. Container root does not automatically mean root on the host.

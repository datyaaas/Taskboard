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

/app contains .coverage, .env.example, .git/, .github/, .gitignore, .gitleaks.toml, .gitleaksignore, .pytest_cache/, .ruff_cache/, .venv/, Dockerfile, README.md, app/, docs/, requirements.txt, and tests/. .git and .venv are there; .env is not. .git keeps old commits, so deleted secrets can remain. A real .env could expose secrets. .venv, tests, docs, caches, and CI files make the image bigger and are not needed to run the API.

Run docker inspect taskboard:naive --format '{{json .Config.Env}}' to see TASKBOARD_API_KEY=dev-key-not-for-prod. docker history --no-trunc taskboard:naive shows it too. Session 4, T7 in docs/threat-model.md, says a deleted secret can stay in Git history. Revoke or rotate a real exposed key.

Root can read, change, or delete files in the container, change permissions, and install programs. A normal user cannot do those things. Container root does not automatically mean root on the host.

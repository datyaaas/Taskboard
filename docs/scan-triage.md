# Scan triage

Every finding from today's scanners, with the decision taken and why.
Decisions: **Fix** (real problem, code changed or feature removed), **False positive** (pattern present but not dangerous here, made explicit in the code), **Accept** (real but low risk for now, with owner and review date).

Bandit command: `bandit -r app` (application code only). CI gate: `bandit -r app -ll -ii` (medium severity or higher, medium confidence or higher).

| ID | Tool | Rule | Location | Severity / confidence | Decision | Reason | Fixed in |
|----|------|------|----------|-----------------------|----------|--------|----------|
| F1 | Bandit | B602 `subprocess` with `shell=True` | app/routers/debug.py:17 | High / High | Fix (eliminate) | `host` goes straight into a shell: `/debug/ping?host=example.com;cat /etc/passwd` runs `cat /etc/passwd` on the server (command injection). A list of arguments without a shell would stop the injection, but a public API has no reason to run commands on its server at all, so we chose **eliminate**: the `/debug/ping` endpoint is removed. | PR #11, commit `fix(security): address Bandit findings in debug router` |
| F2 | Bandit | B307 `eval` | app/routers/debug.py:25 | Medium / High | Fix (eliminate) | `eval(expression)` runs any Python an attacker sends, e.g. `__import__('os').system('id')`: remote code execution. A calculator is not a TaskBoard feature, so `/debug/calc` is removed instead of being patched with `ast.literal_eval`. | PR #11, same commit |
| F3 | Bandit | B324 weak MD5 hash | app/routers/debug.py:31 | High / High | False positive | MD5 here only builds a cache key (ETag) for the front end; it never protects a password, a token or a signature, so collisions have no security impact. Made explicit in the code with `hashlib.md5(..., usedforsecurity=False)` instead of silencing Bandit with `# nosec`. | PR #11, same commit |
| F4 | Bandit | B105 hardcoded password string | app/routers/debug.py:10 | Low / Medium | Fix (eliminate) | A secret must live outside the code, in an environment variable read at run time, as done in session 3 for `TASKBOARD_API_KEY`. Worse, `/debug/admin` answered "is this the admin token?" to anyone, which is an oracle for guessing it. The constant and the endpoint are removed. The token stays in the Git history: see the gitleaks row (Step 4). | PR #11, same commit |
| F5 | Bandit | B404 `import subprocess` | app/routers/debug.py:4 | Low / High | Fix | Only a "be careful" warning. It disappears once F1 is fixed, because `subprocess` is no longer imported anywhere in `app/`. | PR #11, same commit |
| F6 | Bandit | B101 `assert` used (27 findings) | tests/*.py | Low / High | False positive | `assert` is how pytest checks results; tests are never run with `python -O`. They are excluded by scanning only `app/` (`bandit -r app`), not by `# nosec`. | Not applicable (scan scope) |
| S1 | gitleaks | `taskboard-admin-token` (custom rule in `.gitleaks.toml`) | app/routers/debug.py:10, commit `d9b2de8` (Git history only) | Secret in history | Accept (ignored by fingerprint) | Fake token from the lab, never valid anywhere, so there is nothing to revoke; a real one would have been revoked and replaced first, then cleaned up. Only this one finding is ignored, by its fingerprint in `.gitleaksignore`. | PR #11, commit `chore(security): record fake lab token as revoked` |
| D1 | pip-audit | PYSEC-2026-1471, PYSEC-2026-1472, PYSEC-2026-1473, PYSEC-2026-1474, PYSEC-2026-1475 | requirements.txt:7 | Medium | Fix (remove) | `jinja2==3.1.2` is unused in `app/` and `tests/`. [PYSEC-2026-1473](https://osv.dev/vulnerability/PYSEC-2026-1473) allows HTML attribute injection through `xmlattr` when an attacker controls attribute keys in rendered templates, which can lead to XSS. TaskBoard has no Jinja templates, so it is not exposed. The unused dependency is removed. | fix(deps): remove or upgrade vulnerable dependencies |

Extra hardening done with the fix: the remaining `/debug` router now requires the `X-API-Key` header like `/tasks` (SR-1), and `tests/test_debug.py` checks that `/debug/etag` works, needs the key, and that `/debug/ping`, `/debug/calc` and `/debug/admin` return 404.

Result after the fix: `bandit -r app` reports no issue, `bandit -r app -ll -ii` exits with 0, and the 22 tests pass with 100 % coverage.

## Answers (Step 2, SAST)

- **Why is `assert` (B101) a problem in application code but normal in tests?** Python removes every `assert` when run with `-O`, so a security check written as `assert` silently disappears in an optimised production run, whereas in pytest `assert` is only the test's own check and tests are never run optimised.
- **Does B404 disappear once B602 is dealt with?** Yes: B404 only flags the `import subprocess`; removing `/debug/ping` removes the last use of `subprocess`, so the import goes and so does B404.
- **B105 is low severity: would the `-ll` gate have stopped the hardcoded token?** No. `-ll` only fails on medium severity or higher, so a Low B105 passes the gate (and its confidence is only Medium). The tool better placed to catch it is the secret scanner, **gitleaks**, which looks for secrets by pattern and entropy in the files and in the whole Git history, and runs as its own gate in CI.

## Answers (Step 4, secrets)

Commands: `gitleaks dir -v .` (files as they are now) and `gitleaks git -v .` (every commit of the history), gitleaks 8.30.

**What we found first.** With the default rules, gitleaks reported **no leak at all**, not even in the history. The default `generic-api-key` rule skips any value that contains a common word, and `admin` is one of them, so `tb_admin_...` was never reported. A scanner can only find what its rules describe. We added `.gitleaks.toml`, which keeps all the default rules and adds one for our own `tb_admin_` format. With it, the files scan finds nothing and the history scan finds the token in commit `d9b2de8`, `app/routers/debug.py` line 10 (author Yassir Essakhi, the teammate's pull request).

1. **Why does the history scan find the token while the files scan does not?** The files scan only reads the files as they are now, and Step 2 removed the token from `debug.py`. The history scan reads every commit, and commit `d9b2de8` still contains the line: removing a line in a new commit does not change older commits.
2. **Your branch is pushed. Who can read that commit today?** Anyone who can see the repository: it is public on GitHub, so the whole Internet, plus every existing clone and fork, and any tool or cache that already copied it. We cannot take it back from them.
3. **If this token were real, why would deleting the line, or even rewriting the history, not be enough?** Because copies already exist outside our control (clones, forks, caches, CI logs), so the secret must be treated as known by attackers. The token itself must be **revoked** (made invalid where it is checked) and **replaced** by a new one stored outside the code (an environment variable or the repository's secrets store); only then do we clean up the history if needed.

**Test fake key.** The key used by the tests since session 3 (`tests/conftest.py`) is not reported: its value contains no high-entropy secret, and `.env.example` only holds the placeholder `change-me`.

**4.3 Would GitHub have recognised `tb_admin_...`?** No. GitHub secret scanning and push protection recognise the formats of known providers (AWS, Stripe, GitHub tokens...), and our invented format is not one of them. gitleaks with its default rules missed it too. Lesson: one tool is not enough, each tool only sees the patterns it knows; for in-house secrets we must write our own rule (as in `.gitleaks.toml`) and combine several layers: secret scanning in CI, push protection, and review.

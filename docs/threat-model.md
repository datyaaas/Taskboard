# TaskBoard threat model

## 1. Data flow diagram

```mermaid
flowchart LR
  subgraph internet["Internet, untrusted"]
    client["API client"]
  end

  subgraph runtime["TaskBoard runtime"]
    api(["TaskBoard API"])
    db[("Tasks database")]
    logs[("Central application logs")]
  end

  subgraph delivery["Delivery chain"]
    developer["Developer"]
    repo["GitHub repository"]
    runner(["GitHub Actions CI runner"])
  end

  client -->|"F1 HTTPS JSON request + X-API-Key header"| api
  api -->|"F2 HTTPS JSON response"| client
  api -->|"F3 SQL queries and task writes"| db
  db -->|"F4 task records"| api
  api -->|"F5 log lines"| logs
  developer -->|"F6 source code and workflow changes"| repo
  repo -->|"F7 workflow definition and source checkout"| runner
  runner -.->|"F8 deployment artifact and configuration (target)"| api
```

| Flow | From -> To | What moves | Crosses a trust boundary? |
| --- | --- | --- | --- |
| F1 | API client -> TaskBoard API | HTTPS JSON task requests, path parameters and the `X-API-Key` header (required on `/tasks` since PR #9; `/health` stays public) | Yes: Internet to runtime |
| F2 | TaskBoard API -> API client | HTTPS status codes, task data, and error responses | Yes: runtime to Internet |
| F3 | TaskBoard API -> Tasks database | SQL queries and task create, update, or delete operations | No: within runtime |
| F4 | Tasks database -> TaskBoard API | Task records returned by database queries | No: within runtime |
| F5 | TaskBoard API -> Central application logs | Request, error, and operational log lines | No: within runtime |
| F6 | Developer -> GitHub repository | Application source code and CI workflow changes | No: within delivery chain |
| F7 | GitHub repository -> GitHub Actions CI runner | Workflow definition, commit metadata, and checked-out source | No: within delivery chain |
| F8 | GitHub Actions CI runner -> TaskBoard API | Deployment artifact and runtime configuration | Yes: delivery chain to runtime |

**Student A — step 3:** This diagram follows the lab's target deployment, which includes a database, centralized logs, and a deployment path. In the current repository, tasks are still stored in memory, the API does not send logs to a central service, and `.github/workflows/ci.yml` runs linting and tests but has no deployment job. F3-F5 describe the target runtime flows; F8 is shown as a dashed target flow because deployment is not configured in the current workflow.

## 2. Threats

Scores: L = likelihood, I = impact (1 to 3), Risk = L × I. Sorted by risk, highest first.

| ID | Element | STRIDE | Threat | L | I | Risk | Response |
|----|---------|--------|--------|---|---|------|----------|
| T1 | F1 API client → TaskBoard API | S | Anyone on the Internet can call every `/tasks` endpoint as if they were a legitimate user: there is no authentication. | 3 | 3 | 9 | Mitigate: SR-1 (implemented in PR #9, verified by `tests/test_auth.py`) |
| T2 | F2 TaskBoard API → API client | I | An anonymous caller sends `GET /tasks` and reads the title and description of every task of every user. | 3 | 3 | 9 | Mitigate: SR-1 for anonymous access; SR-2 for per-user filtering once accounts exist |
| T3 | TaskBoard API | D | An attacker scripts thousands of `POST /tasks`; the store grows without limit until the API becomes slow or runs out of memory (no rate limit, no quota). | 3 | 2 | 6 | Mitigate: SR-3 |
| T4 | TaskBoard API | E | Every caller holding the API key can update or delete any task, including tasks created by someone else: there is no per-task ownership check (OWASP API1:2023, broken object level authorization). | 2 | 3 | 6 | Mitigate: SR-4 |
| T5 | Central application logs | R | A caller deletes a task and nobody can prove who did it or when: the API writes no audit log line on `DELETE /tasks/{id}`. | 3 | 2 | 6 | Mitigate: SR-5 |
| T6 | Developer (F6) | S | An attacker who steals a developer's GitHub password or token pushes a branch and opens a pull request in that developer's name. | 2 | 3 | 6 | Mitigate: 2FA on both GitHub accounts; `main` protected by 1 approval and 4 required checks |
| T7 | GitHub repository | I | A developer commits a real API key or database password (for example a filled `.env`); the repository is public, so the secret is readable by anyone and stays in Git history. | 2 | 3 | 6 | Mitigate: `.env` in `.gitignore`, placeholders only in `.env.example`, secrets in the GitHub secrets store, secret scanning |
| T8 | GitHub Actions CI runner (F7) | T | A pull request edits `.github/workflows/ci.yml` to run arbitrary commands on the runner, for example to skip the tests or exfiltrate data. | 2 | 3 | 6 | Mitigate: workflow changes go through a reviewed PR; `permissions: contents: read`, `persist-credentials: false`, timeouts |
| T16 | Developer (F6) → GitHub repository | E | A pull request adds code that runs user input on the server (shell command with `shell=True`, `eval`), so any caller can execute commands on the API host. Found by Bandit in session 4 (`/debug/ping`, `/debug/calc`). | 2 | 3 | 6 | Mitigate: endpoints removed (PR #11); SAST gate `bandit -r app -ll -ii` required on `main` |
| T17 | TaskBoard API (third-party Python packages) | E | A dependency, or a dependency of a dependency, has a known vulnerability (for example `jinja2==3.1.2`, PYSEC-2026-1473) that an attacker can exploit through our API. Found by pip-audit in session 4. | 2 | 3 | 6 | Mitigate: unused `jinja2` removed (PR #11); SCA gate `pip-audit` required on `main`; Dependabot alerts and weekly update PRs |
| T9 | F1 API client → TaskBoard API | D | A client sends a 10 MB JSON body; the API reads and parses it entirely before validation rejects the title, so a few parallel requests exhaust memory. | 2 | 2 | 4 | Mitigate: set a request body size limit at the reverse proxy or hosting platform |
| T10 | Central application logs | I | Request headers, including `X-API-Key`, are written to the logs, so anyone with log access can reuse the key. | 2 | 2 | 4 | Mitigate: never log the `X-API-Key` header or its value |
| T11 | GitHub repository → CI runner (F7) | T | The maintainer of a third-party action (or an attacker who compromised it) moves the `v6` tag to malicious code, which then runs in our pipeline without any change to `ci.yml`. | 1 | 3 | 3 | Mitigate: every action pinned by full commit SHA (session 2) |
| T12 | GitHub Actions CI runner | E | A job uses the default `GITHUB_TOKEN` with write access to push code to the repository from the pipeline. | 1 | 3 | 3 | Mitigate: `permissions: contents: read` at workflow level (session 2) |
| T13 | F8 CI runner → TaskBoard API | T | An attacker who controls the deployment step replaces the deployed artifact or its runtime configuration. | 1 | 3 | 3 | Accept (see section 3) |
| T14 | Tasks database (F3) | T | With leaked `DATABASE_URL` credentials, an attacker writes tasks directly in the database, bypassing the API validation. | 1 | 3 | 3 | Accept (see section 3) |
| T15 | F2 TaskBoard API → API client | I | A malformed request returns an error that reveals internal details (field names, stack trace). | 2 | 1 | 2 | Accept (see section 3) |

STRIDE coverage: S (T1, T6), T (T8, T11, T13, T14), R (T5), I (T2, T7, T10, T15), D (T3, T9), E (T4, T12, T16, T17). Delivery chain: T6, T7, T8, T11, T12, T13, T16.

## 3. Accepted risks

- **T13 (risk 3):** there is no deployment job in the pipeline yet, so the deployment step cannot be tampered with today. To review when a deployment step is added (session 5).
- **T14 (risk 3):** tasks are still stored in memory and no database exists yet. To review when the database is introduced, with a least-privilege database user and credentials in the secrets store.
- **T15 (risk 2):** FastAPI's default 422 response only lists the failed validation rules and no stack trace is returned. To review if custom exception handlers are added, or during the "safe errors" bonus task.

## 4. Review

| Question | Answer |
| --- | --- |
| Does the diagram match the code after this PR is merged? | Student A — step 3 and Student B — step 4: After the merge, F1 carries the `X-API-Key` header on `/tasks`, and `/health` stays public. The database, central logs, and deployment flow are still planned. |
| Did we cover every STRIDE letter, and every element of the diagram at least once? | Yes. All six letters appear (S: T1, T6; T: T8, T11, T13, T14; R: T5; I: T2, T7, T10, T15; D: T3, T9; E: T4, T12). Every element has at least one threat: API client (T1), TaskBoard API (T3, T4), Tasks database (T14), Central logs (T5, T10), Developer (T6), GitHub repository (T7, T11), CI runner (T8, T12), and the boundary flows F1, F2 and F8. |
| Is every threat with a risk of 6 or more mitigated, planned, or explicitly accepted with a reason? | Yes. T1 is mitigated by SR-1 (done) and T2 is mitigated for anonymous callers by SR-1, with SR-2 planned. T3, T4 and T5 are planned as SR-3, SR-4 and SR-5. T6, T7 and T8 are mitigated by protected `main`, required review, `.gitignore` and placeholder-only `.env.example`, and the hardened workflow. No risk of 6 or more is accepted. |
| Is at least one mitigation now verified by a test that runs in CI? | Yes. SR-1 is verified by the 5 tests of `tests/test_auth.py`, run on every pull request. The temporary fail-open commit in PR #9 turned the pipeline red (`assert 200 == 503`), which proves the gate. |
| What would make us update this model? | 1. Adding user accounts and task owners (SR-2 and SR-4, threats T2 and T4). 2. Adding a real database or a deployment step to the pipeline (session 5), which turns F3 to F5 and F8 from target into real flows (T13, T14). |
| Which threat did your partner find that you had missed? | Student A — step 3: the diagram added the central log store and deployment flow F8, which led to T5, T10, and T13. Student B — step 2: the threat review added pipeline risks for a moved action tag (T11) and a write-capable `GITHUB_TOKEN` (T12). |
| Which scanner findings were missing from this model? | Session 4: Bandit found code that runs user input on the server, and pip-audit found a vulnerable dependency. Neither was in the model, so they were added as T16 and T17. |

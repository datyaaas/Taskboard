# TaskBoard initial security notes

| Question | Our answer |
| --- | --- |
| What data does the application handle? | Task `id` (integer), `title`, `description`, and `status` (`todo`, `in_progress`, `done`); later: user accounts, task owners, and database credentials. |
| Who should be able to create, update or delete a task? | Not defined yet: there is no authentication or authorization, so any caller who can reach the API can read, create, update, or delete any task. |
| Which inputs come from users? | JSON request bodies (`title`, `description`, `status`) on `POST /tasks` and `PATCH /tasks/{task_id}`, and the `task_id` path parameter on `GET`, `PATCH`, and `DELETE`. |
| What abuses are possible today? | Unauthorized creation, modification, or deletion of tasks; sequential ID enumeration; flooding the in-memory `_tasks` store (memory exhaustion / DoS); and mass-assignment attempts (sending `id` or unknown fields). |
| What secrets could appear in this project later? | `DATABASE_URL` credentials (PostgreSQL password), `SECRET_KEY` for token/session signing, external API keys, and CI/CD deployment tokens. |
| Which controls already exist, and which test proves each? | Strict Pydantic validation (`extra="forbid"`, `str_strip_whitespace=True`, `Literal` status, length bounds `1-200` and `<=2000`, non-null validator) and `Path(ge=1)` on `task_id` — proven by `test_invalid_status_is_rejected`, `test_blank_title_is_rejected`, `test_non_positive_id_is_rejected`, `test_client_cannot_set_id`, and `test_patch_null_title_is_rejected` — alongside `.gitignore`, `.env.example`, protected `main`, and peer-reviewed PRs. |
| What automated control should we add next? | A CI pipeline running `pytest` on every pull request, secret scanning (e.g., Gitleaks), dependency vulnerability scanning (SCA), static code analysis (SAST), and security gates blocking merges on failure. |
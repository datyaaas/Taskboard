# TaskBoard security requirements

These requirements cover the five highest risks in the threat table. T1 and T2 have a score of 9. T3, T4 and T5 are the first three threats with a score of 6.

## SR-1: Require a key for task routes

Threat: T1 (spoofing, risk 9)

Requirement: The server reads its key from the `TASKBOARD_API_KEY` environment variable, not from the source code. Every request to `/tasks` must include the matching `X-API-Key` header. The API returns 401 when the header is missing or wrong. If no server key is configured, `/tasks` returns 503. `GET /health` stays public and returns 200.

ASVS 5.0: V6 Authentication

Verified by: `tests/test_auth.py` (5 tests, run in CI on every pull request)

Abuse story: As an anonymous caller, I send `GET /tasks` without a key so I can read the tasks. Expected result: 401 and no task data.

## SR-2: Return only the caller's tasks

Threat: T2 (information disclosure, risk 9)

Requirement: After accounts are added, every task has an owner. `GET /tasks` returns only tasks owned by the signed-in user. `GET /tasks/{task_id}` returns 404 and no task data when the task belongs to someone else.

ASVS 5.0: V8 Authorization

Verified by: not yet (planned when user accounts are added)

Abuse story: As user A, I request a task owned by user B so I can read its title and description. Expected result: 404 and no task data.

## SR-3: Limit task creation

Threat: T3 (denial of service, risk 6)

Requirement: The API accepts at most 1,000 tasks in total. It allows up to 60 `POST /tasks` requests per API key in any 60-second period. A request over the rate limit returns 429. Once the task limit is reached, a new task request returns 503. Rejected requests do not add a task. The settings are `TASKBOARD_MAX_TASKS` and `TASKBOARD_POSTS_PER_MINUTE`; the starting values can change when deployment capacity is known.

ASVS 5.0: V2 Validation and Business Logic

Verified by: not yet (planned for a later step with resource limit tests)

Abuse story: As an attacker with a valid key, I send many `POST /tasks` requests to fill the task store. Expected result: requests over the limit are rejected, and the task count does not go above 1,000.

## SR-4: Check task ownership

Threat: T4 (elevation of privilege, risk 6)

Requirement: When user accounts are added, the API sets each task's owner from the signed-in user's account. It does not trust an owner value in the request body. A user can read, update, or delete only their own tasks. Requests for another user's task return 404 and do not change it.

ASVS 5.0: V8 Authorization

Verified by: not yet (planned when user accounts are added)

Abuse story: As user A, I send `PATCH /tasks/{task_id}` for a task owned by user B so I can change it. Expected result: 404 and the task stays unchanged.

## SR-5: Keep an audit record for deletes

Threat: T5 (repudiation, risk 6)

Requirement: Every `DELETE /tasks/{task_id}` request writes one audit record with the time in UTC, task ID, caller ID, and result. The record never contains the `X-API-Key` value or the task title or description.

ASVS 5.0: V16 Security Logging and Error Handling

Verified by: not yet (planned for a later step with audit log tests)

Abuse story: As a caller, I delete a task and later deny doing it. Expected result: the audit record shows the task ID, time, caller ID, and result, but not the API key.

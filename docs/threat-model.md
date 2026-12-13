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

  client -->|"F1 HTTPS JSON request"| api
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
| F1 | API client -> TaskBoard API | HTTPS JSON task requests and path parameters | Yes: Internet to runtime |
| F2 | TaskBoard API -> API client | HTTPS status codes, task data, and error responses | Yes: runtime to Internet |
| F3 | TaskBoard API -> Tasks database | SQL queries and task create, update, or delete operations | No: within runtime |
| F4 | Tasks database -> TaskBoard API | Task records returned by database queries | No: within runtime |
| F5 | TaskBoard API -> Central application logs | Request, error, and operational log lines | No: within runtime |
| F6 | Developer -> GitHub repository | Application source code and CI workflow changes | No: within delivery chain |
| F7 | GitHub repository -> GitHub Actions CI runner | Workflow definition, commit metadata, and checked-out source | No: within delivery chain |
| F8 | GitHub Actions CI runner -> TaskBoard API | Deployment artifact and runtime configuration | Yes: delivery chain to runtime |

**Scope note:** This diagram follows the lab's target deployment, which includes a database, centralized logs, and a deployment path. In the current repository, tasks are still stored in memory, the API does not send logs to a central service, and `.github/workflows/ci.yml` runs linting and tests but has no deployment job. F3-F5 describe the target runtime flows; F8 is shown as a dashed target flow because deployment is not configured in the current workflow.

## 2. Threats

_To be completed in Step 2._

## 3. Accepted risks

_To be completed in a later step._

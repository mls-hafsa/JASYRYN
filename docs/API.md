# HTTP API overview

Reference for the original Django implementation; the application can be run locally using the instructions in RUNNING.md.

Begin with GET /api/state?lang=ru or lang=kk. Subsequent operations use POST /api/{operation}?lang=ru with JSON, session cookies and X-CSRFToken. Refresh the CSRF cookie after login.

| Operation | Purpose | Access |
|---|---|---|
| state (GET) | Role-scoped state | Guest or authenticated |
| match | Career recommendations | Guest |
| check | Educational self-check | Guest or student |
| register / login / logout | Account session | As applicable |
| draft | Save a draft | Student |
| submit | Submit or revise work | Student |
| start-review / review | Mentor feedback | Assigned mentor |
| org / task / accept | Organization and trial management | Authorized mentor |

Submission takes taskId, solution, reason, check, key and optional baseNumber. Retrying the same request with the same key must not create a duplicate version. A changed request with an existing key can return 409. Responses use localized error messages and machine-readable codes. Typical HTTP statuses: 200, 400, 401, 403, 404, 409, 429 and 503.

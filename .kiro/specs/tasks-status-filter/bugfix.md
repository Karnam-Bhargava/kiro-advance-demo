# Bugfix: Task Status Filter Ignored

## Introduction

The `GET /tasks` endpoint accepts an optional `status` query parameter that is intended to filter the returned tasks. The endpoint currently ignores this parameter and always returns every task regardless of the requested status. This bugfix restores filtering so that a status-scoped request returns only matching tasks, while an unfiltered request continues to return all tasks.

## Bug Analysis

### Current Behavior (Defect)

When a client requests `GET /tasks?status=<value>`, the handler discards the `status` argument and returns the full task collection.

1.1 WHEN a client sends `GET /tasks?status=done` THEN the system returns all tasks instead of only tasks whose status is `done`.
1.2 WHEN a client sends `GET /tasks?status=<value>` for any status value THEN the system returns the full task collection, so tasks that do not match the requested status are incorrectly included.

### Expected Behavior (Correct)

When a `status` value is supplied, the response must contain only the tasks whose status equals that value.

2.1 WHEN a client sends `GET /tasks?status=done` THEN the system SHALL return only tasks whose status equals `done`.
2.2 WHEN a client sends `GET /tasks?status=<value>` and no task has that status THEN the system SHALL return an empty list.
2.3 WHEN a client sends `GET /tasks?status=<value>` THEN the system SHALL exclude every task whose status does not equal `<value>`.

### Unchanged Behavior (Regression Prevention)

Requests that do not scope by status, and all unrelated endpoints, must keep working as before.

3.1 WHEN a client sends `GET /tasks` with no `status` query parameter THEN the system SHALL CONTINUE TO return all tasks.
3.2 WHEN a client sends `GET /tasks` (filtered or unfiltered) THEN the system SHALL CONTINUE TO return each task with its existing `id`, `title`, and `status` fields unchanged.
3.3 WHEN a client uses the create, complete, rename, delete, or health endpoints THEN the system SHALL CONTINUE TO behave exactly as before this fix.

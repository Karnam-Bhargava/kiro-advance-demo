# Design: Task Status Filter Fix

## Overview

`GET /tasks` exposes an optional `status` query parameter whose handler currently ignores it, returning the entire task collection. The fix applies the filter inside `list_tasks`: when `status` is provided, return only tasks whose `status` field equals the requested value; when it is omitted, return all tasks unchanged.

### Key Decisions

- **Filter in the handler, not the data store.** `TASKS` stays a plain in-memory `dict[int, dict]`. The handler builds the filtered view on each request, matching the existing style and avoiding structural change.
- **Exact string match.** A task matches when `task['status'] == status`. No normalization (case, whitespace) is introduced because task statuses are produced internally (`todo`, `done`) and the bug report does not call for fuzzy matching.
- **Unmatched status returns an empty list, not an error.** Filtering semantics: a valid request that matches nothing yields `[]`. No new validation or error path is added, which keeps the blast radius to a single expression and preserves the current response contract.
- **Preserve insertion order.** Iterating `TASKS.values()` keeps the existing ordering guarantee for both filtered and unfiltered responses.

## Glossary

- **Task**: An in-memory record `{"id": int, "title": str, "status": str}`.
- **Status**: A task's lifecycle label; internally one of `todo` or `done`.
- **Filtered request**: `GET /tasks?status=<value>`, scoping results to a single status.
- **Unfiltered request**: `GET /tasks` with no `status` query parameter, returning all tasks.

## Bug Details

The route handler `list_tasks` in `app/main.py` declares `status: str | None = None` but never uses it. Its body unconditionally returns `list(TASKS.values())`, so the query parameter has no effect.

- **Observed:** `GET /tasks?status=done` returns every task (both `todo` and `done`).
- **Location:** `app/main.py`, `list_tasks` handler (route `@app.get('/tasks')`).
- **Scope:** Only the read/list path is affected. Create, complete, rename, delete, and health endpoints behave correctly.

Mapped to bugfix clauses 1.1 and 1.2.

## Expected Behavior

- When `status` is supplied, the response contains only tasks whose `status` equals that value (bugfix 2.1, 2.3).
- When `status` matches no task, the response is an empty list (bugfix 2.2).
- When `status` is omitted, the response contains all tasks (bugfix 3.1).
- Every returned task keeps its stored `id`, `title`, and `status` (bugfix 3.2).
- All other endpoints behave exactly as before (bugfix 3.3).

```mermaid
flowchart TD
    A[GET /tasks] --> B{status provided?}
    B -- no --> C[return all TASKS.values in insertion order]
    B -- yes --> D[return tasks where task.status == status]
```

## Hypothesized Root Cause

The handler was written as a placeholder that returns the whole collection, and the filtering logic for the `status` parameter was never implemented (the inline comment marks it as a seeded defect). The parameter is parsed by FastAPI but discarded in the function body. Root cause: missing conditional filter on `status` before returning the list.

## Fix Implementation

Replace the unconditional return in `list_tasks` with a status-aware filter.

```python
@app.get('/tasks')
def list_tasks(status: str | None = None):
    tasks = TASKS.values()
    if status is not None:
        return [t for t in tasks if t['status'] == status]
    return list(tasks)
```

- Signature and route are unchanged.
- When `status is None`, behavior is identical to today (all tasks, insertion order).
- When `status` is provided, only exact-match tasks are returned, in insertion order.
- No new dependencies, modules, data stores, or error paths.

### Components and Interfaces

`list_tasks(status: str | None = None)` — `app/main.py`:
- Input: optional `status` query parameter.
- Output: JSON array of task objects, each with `id`, `title`, `status`.

### Data Models

Unchanged. Each task remains `{"id": int, "title": str, "status": str}` with `status ∈ {"todo", "done"}`.

### Error Handling

No new error paths. A `status` value that matches no task returns `200` with `[]`. The `complete`, `rename`, and `delete` handlers retain their existing `404` / `422` behavior.

## Testing Strategy

Tests use `pytest` with FastAPI's `TestClient` (already in the suite). Property-based tests use `hypothesis` (add to `requirements.txt`), configured for at least 100 examples. Because the in-memory store is module-global, each property example resets `app.main.TASKS` and `app.main._next_id` before seeding, so examples stay independent.

Order of work (bugfix discipline):

1. **Exploration test (fails on unfixed code).** Seed one `done` task and one `todo` task, call `GET /tasks?status=done`, assert only the `done` task is returned. Fails on current code because both tasks come back.
2. **Preservation properties (pass on unfixed code).** Establish the unfiltered-returns-all and field-integrity properties, which already hold, so a regression in the fix is caught.
3. **Implement the fix** in `list_tasks`.
4. **Regression + integration run.** Execute the full existing suite (`test_tasks.py`, `test_rename.py`, `test_delete.py`, `test_delete_task.py`, `test_health.py`) plus the new tests.

**Fix checking:** the exploration example (step 1), property P1, and the unmatched-status edge case confirm the defect is resolved.

**Regression / preservation checking:** properties P2 and P3 must pass before and after the fix; the existing endpoint tests run unchanged as the integration smoke check for clause 3.3.

## Correctness Properties

### Property 1: Filter correctness (status scoping)

For every finite set of created tasks and every status value `s`, the result of `GET /tasks?status=s` equals exactly the sublist of stored tasks whose `status` field equals `s`, in insertion order. Equivalently, every returned task has `status == s` and no stored task with `status == s` is omitted. The unmatched case (`s` present on no task) is the empty-list boundary of this property.

**Validates: Requirements 2.1, 2.2, 2.3**

### Property 2: Unfiltered completeness (preservation)

For every finite set of created tasks, the result of `GET /tasks` with no `status` parameter equals the full list of stored tasks in insertion order. Holds on both unfixed and fixed code.

**Validates: Requirements 3.1**

### Property 3: Field integrity and status partition (preservation / metamorphic)

For every finite set of created tasks, each task object returned by any `GET /tasks` response carries the same `id`, `title`, and `status` as stored (no mutation), and concatenating the filtered results over every distinct present status value reproduces exactly the unfiltered result. Holds on both unfixed and fixed code.

**Validates: Requirements 3.2**

Clause 3.3 is covered by the existing endpoint test suite (integration/smoke), not by a property.

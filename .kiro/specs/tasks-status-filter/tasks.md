# Implementation Plan: Task Status Filter Fix

## Overview

A linear bugfix sequence: stand up the test scaffolding, prove the defect with a failing exploration test and establish preservation properties that already pass, apply the one-conditional fix in `list_tasks`, then add the filter-correctness property and run the full regression suite.

## Tasks

- [x] 1. Add the property-testing dependency and test scaffolding
  - Add `hypothesis` to `requirements.txt` and install it into the environment
  - Create `tests/test_status_filter.py` with a helper that resets `app.main.TASKS` and `app.main._next_id` and seeds tasks via the `TestClient`
  - _Requirements: 2.1, 3.1_

- [x] 2. Write the failing exploration test (fails on unfixed code)
  - In `tests/test_status_filter.py`, seed one `done` task and one `todo` task, call `GET /tasks?status=done`, and assert the response contains only the `done` task
  - Run it and confirm it FAILS against the current `list_tasks` implementation, reproducing bugfix clause 1.1
  - _Requirements: 2.1, 2.3_

- [x] 3. Write preservation property tests (pass on unfixed code)
  - [x] 3.1 Property P2 — unfiltered completeness: for a hypothesis-generated set of created tasks, assert `GET /tasks` (no status) returns all stored tasks in insertion order; run at least 100 examples; confirm it PASSES on unfixed code
    - _Requirements: 3.1_
  - [x] 3.2 Property P3 — field integrity and status partition: for a generated set of tasks, assert returned objects keep stored `id`/`title`/`status`, and that concatenating filtered results over every present status reproduces the unfiltered list; run at least 100 examples; confirm it PASSES on unfixed code
    - _Requirements: 3.2_

- [x] 4. Checkpoint: confirm test baseline
  - Run the full suite; verify the exploration test (task 2) fails and the preservation properties (tasks 3.1, 3.2) pass, proving the tests discriminate the bug correctly
  - _Requirements: 2.1, 3.1, 3.2_

- [x] 5. Implement the fix in `list_tasks`
  - In `app/main.py`, filter `TASKS.values()` by `task['status'] == status` when `status is not None`, otherwise return all tasks; preserve insertion order and the existing signature/route
  - _Requirements: 2.1, 2.2, 2.3, 3.1, 3.2_

- [x] 6. Write the filter-correctness property and edge case (pass on fixed code)
  - [x] 6.1 Property P1 — filter correctness: for a generated set of tasks and a chosen status, assert `GET /tasks?status=s` equals exactly the stored tasks whose status is `s`, in insertion order; run at least 100 examples
    - _Requirements: 2.1, 2.3_
  - [x] 6.2 Edge case: request a status matched by no seeded task and assert the response is an empty list
    - _Requirements: 2.2_

- [x] 7. Checkpoint: regression and integration verification
  - Run the full test suite including existing endpoint tests (`test_tasks.py`, `test_rename.py`, `test_delete.py`, `test_delete_task.py`, `test_health.py`) and the new `test_status_filter.py`; confirm all tests pass and no unrelated endpoint behavior changed (clause 3.3)
  - _Requirements: 2.1, 2.2, 2.3, 3.1, 3.2, 3.3_

## Notes

- Tasks run top to bottom as a single sequence; each builds on the previous.
- Tasks 2 and 3 must be authored and observed against the unfixed code before task 5 applies the fix. This ordering is what proves the tests actually catch the bug and protect existing behavior.
- Property tests map one-to-one to the design: P1 → task 6.1, P2 → task 3.1, P3 → task 3.2. Each runs at least 100 examples with the store reset between examples.

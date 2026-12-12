from fastapi.testclient import TestClient

import app.main as app_main

client = TestClient(app_main.app)


def reset_store() -> None:
    """Reset the module-global in-memory store so each example is independent."""
    app_main.TASKS.clear()
    app_main._next_id = 1


def seed_tasks(statuses: list[str]) -> list[dict]:
    """Create one task per entry in ``statuses`` via the TestClient.

    Each task is created with ``POST /tasks`` (which starts it as ``todo``) and
    then driven to ``done`` via ``POST /tasks/{id}/complete`` when the requested
    status is ``done``. Returns the created task objects in insertion order.
    """
    reset_store()
    created: list[dict] = []
    for index, status in enumerate(statuses):
        task = client.post('/tasks', json={'title': f'task-{index}'}).json()
        if status == 'done':
            task = client.post(f"/tasks/{task['id']}/complete").json()
        created.append(task)
    return created


def test_status_filter_returns_only_matching_tasks() -> None:
    """Exploration test reproducing bugfix clause 1.1.

    Seed one ``done`` task and one ``todo`` task, then request only the
    ``done`` tasks. The response must contain exactly the ``done`` task.

    Fails on the current (unfixed) ``list_tasks`` because the ``status``
    query parameter is ignored and both tasks are returned.

    Validates: Requirements 2.1, 2.3
    """
    seed_tasks(['done', 'todo'])

    response = client.get('/tasks', params={'status': 'done'})

    assert response.status_code == 200
    body = response.json()
    assert [t['status'] for t in body] == ['done']
    assert len(body) == 1
    assert body[0]['status'] == 'done'


from hypothesis import given, settings
from hypothesis import strategies as st


@settings(max_examples=100, deadline=None)
@given(statuses=st.lists(st.sampled_from(['todo', 'done']), max_size=12))
def test_unfiltered_returns_all_tasks_in_insertion_order(statuses: list[str]) -> None:
    """Property P2 — unfiltered completeness (preservation).

    For any generated set of created tasks, ``GET /tasks`` with no ``status``
    parameter returns the full list of stored tasks in insertion order. Holds
    on both unfixed and fixed code.

    The store is reset per example (via ``seed_tasks``) so examples stay
    independent.

    Validates: Requirements 3.1
    """
    created = seed_tasks(statuses)

    response = client.get('/tasks')

    assert response.status_code == 200
    body = response.json()
    assert body == created
    assert [t['id'] for t in body] == [t['id'] for t in created]

@settings(max_examples=100, deadline=None)
@given(statuses=st.lists(st.sampled_from(['todo', 'done']), max_size=12))
def test_field_integrity_and_status_partition(statuses: list[str]) -> None:
    """Property P3 — field integrity and status partition (preservation / metamorphic).

    For any generated set of created tasks:

    * Field integrity: every task object returned by ``GET /tasks`` carries the
      same ``id``, ``title`` and ``status`` as stored (no mutation).
    * Status partition: concatenating the filtered results over every distinct
      present status value reproduces exactly the unfiltered result (compared as
      a partition, i.e. ignoring ordering across statuses).

    The store is reset per example (via ``seed_tasks``) so examples stay
    independent.

    Validates: Requirements 3.2
    """
    created = seed_tasks(statuses)

    unfiltered = client.get('/tasks')
    assert unfiltered.status_code == 200
    unfiltered_body = unfiltered.json()

    # Field integrity: each returned task keeps its stored id/title/status.
    stored_by_id = {t['id']: t for t in created}
    for task in unfiltered_body:
        assert task['id'] in stored_by_id
        stored = stored_by_id[task['id']]
        assert task['title'] == stored['title']
        assert task['status'] == stored['status']

    # Status partition: the filtered views over every distinct present status
    # must together reproduce the unfiltered collection, with each task appearing
    # exactly once (a true partition).
    present_statuses = {t['status'] for t in created}
    partitioned: list[dict] = []
    for status in present_statuses:
        resp = client.get('/tasks', params={'status': status})
        assert resp.status_code == 200
        partitioned.extend(resp.json())

    by_id = lambda t: t['id']
    assert sorted(partitioned, key=by_id) == sorted(unfiltered_body, key=by_id)


@settings(max_examples=100, deadline=None)
@given(
    statuses=st.lists(st.sampled_from(['todo', 'done']), max_size=12),
    chosen=st.sampled_from(['todo', 'done']),
)
def test_filter_correctness(statuses: list[str], chosen: str) -> None:
    """Property P1 — filter correctness (status scoping).

    For any generated set of created tasks and any chosen status ``s``,
    ``GET /tasks?status=s`` returns exactly the stored tasks whose ``status``
    equals ``s``, in insertion order. Passes on the fixed ``list_tasks``.

    The store is reset per example (via ``seed_tasks``) so examples stay
    independent.

    Validates: Requirements 2.1, 2.3
    """
    created = seed_tasks(statuses)
    expected = [t for t in created if t['status'] == chosen]

    response = client.get('/tasks', params={'status': chosen})

    assert response.status_code == 200
    body = response.json()
    # Exactly the matching tasks, in insertion order.
    assert body == expected
    # Every returned task matches the chosen status and nothing is omitted.
    assert all(t['status'] == chosen for t in body)
    assert [t['id'] for t in body] == [t['id'] for t in created if t['status'] == chosen]


def test_unmatched_status_returns_empty_list() -> None:
    """Edge case — a status no seeded task has yields an empty list.

    Seed a mix of ``todo`` and ``done`` tasks, then request a status value
    (``archived``) that none of them carry. The response must be ``200`` with
    an empty JSON array, not an error.

    Validates: Requirements 2.2
    """
    seed_tasks(['todo', 'done', 'todo'])

    response = client.get('/tasks', params={'status': 'archived'})

    assert response.status_code == 200
    assert response.json() == []

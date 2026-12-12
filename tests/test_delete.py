from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_delete_task() -> None:
    tid = client.post('/tasks', json={'title': 'a'}).json()['id']

    r = client.delete(f'/tasks/{tid}')
    assert r.status_code == 204

    # Task is gone, so a repeat delete is a 404.
    assert client.delete(f'/tasks/{tid}').status_code == 404


def test_delete_missing_task() -> None:
    assert client.delete('/tasks/999999').status_code == 404

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_rename_task() -> None:
    tid = client.post('/tasks', json={'title': 'old'}).json()['id']

    r = client.patch(f'/tasks/{tid}', json={'title': 'new'})
    assert r.status_code == 200
    assert r.json()['title'] == 'new'


def test_rename_rejects_empty_title() -> None:
    tid = client.post('/tasks', json={'title': 'old'}).json()['id']

    assert client.patch(f'/tasks/{tid}', json={'title': ''}).status_code == 422
    assert client.patch(f'/tasks/{tid}', json={'title': '   '}).status_code == 422
    # Title is unchanged after rejected renames.
    assert client.get('/tasks').json()[-1]['title'] == 'old'


def test_rename_missing_task() -> None:
    assert client.patch('/tasks/999999', json={'title': 'x'}).status_code == 404

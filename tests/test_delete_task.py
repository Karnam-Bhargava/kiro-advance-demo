from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_delete_task_removes_it() -> None:
    created = client.post("/tasks", json={"title": "temp"}).json()
    task_id = created["id"]

    resp = client.delete(f"/tasks/{task_id}")
    assert resp.status_code == 204

    listed = client.get("/tasks").json()
    assert all(task["id"] != task_id for task in listed)


def test_delete_missing_task_returns_404() -> None:
    resp = client.delete("/tasks/999999")
    assert resp.status_code == 404

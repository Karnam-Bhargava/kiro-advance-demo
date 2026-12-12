from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_and_complete():
    t = client.post('/tasks', json={'title': 'a'}).json()
    tid = t['id']
    assert client.post(f'/tasks/{tid}/complete').json()['status'] == 'done'

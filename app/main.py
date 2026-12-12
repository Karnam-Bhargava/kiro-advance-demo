from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()
TASKS: dict[int, dict] = {}
_next_id = 1

class TaskIn(BaseModel):
    title: str

@app.get('/health')
def health() -> dict[str, str]:
    return {'status': 'ok'}

@app.post('/tasks', status_code=201)
def create_task(body: TaskIn):
    global _next_id
    task = {'id': _next_id, 'title': body.title, 'status': 'todo'}
    TASKS[_next_id] = task
    _next_id += 1
    return task

@app.get('/tasks')
def list_tasks(status: str | None = None):
    # SEEDED BUG for Topic 2: the status filter is ignored
    return list(TASKS.values())

@app.post('/tasks/{task_id}/complete')
def complete_task(task_id: int):
    task = TASKS.get(task_id)
    if not task:
        raise HTTPException(404, 'not found')
    task['status'] = 'done'
    return task

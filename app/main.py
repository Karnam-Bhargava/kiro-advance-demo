from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()
TASKS: dict[int, dict] = {}
_next_id = 1

class TaskIn(BaseModel):
    title: str

class TaskPatch(BaseModel):
    title: str = Field(min_length=1)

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
    tasks = TASKS.values()
    if status is not None:
        return [t for t in tasks if t['status'] == status]
    return list(tasks)

@app.post('/tasks/{task_id}/complete')
def complete_task(task_id: int):
    task = TASKS.get(task_id)
    if not task:
        raise HTTPException(404, 'not found')
    task['status'] = 'done'
    return task

@app.patch('/tasks/{task_id}')
def rename_task(task_id: int, body: TaskPatch) -> dict:
    task = TASKS.get(task_id)
    if not task:
        raise HTTPException(404, 'not found')
    title = body.title.strip()
    if not title:
        raise HTTPException(422, 'title must not be empty')
    task['title'] = title
    return task

@app.delete('/tasks/{task_id}', status_code=204)
def delete_task(task_id: int) -> None:
    if task_id not in TASKS:
        raise HTTPException(404, 'not found')
    del TASKS[task_id]

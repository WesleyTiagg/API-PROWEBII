from fastapi import FastAPI

from app.routes import tarefas

app = FastAPI(
    title='Lista de tarefas',
    description='Crie e consulte tarefas por situação, tag, título e período.',
    version='1.0.0',
)
app.include_router(tarefas.router)

from typing import Annotated

from fastapi import FastAPI, Query

from app.routes import auth, usuarios
from schemas import Mensagem

import asyncio
import sys

if sys.platform == 'win32':
    asyncio.set_event_loop_policy(
        asyncio.WindowsSelectorEventLoopPolicy()
    )

app = FastAPI()

app.include_router(usuarios.router)
app.include_router(auth.router)

banco = [
    # UsuarioBD('id': 1, 'nome': 'Alice', 'email': 'alice@example.com'),
    # {'id': 2, 'nome': 'Bob', 'email': 'bob@example.com'},
    # {'id': 3, 'nome': 'Charlie', 'email': 'charlie@example.com'},
]


@app.get('/', response_model=Mensagem)
def home():
    return {'mensagem': 'Hello, World!!!!'}


@app.get(
    '/teste/',
    summary='Endpoint de teste',
    description='Endpoint para testar a rota com parâmetro',
)
def teste(
    numero: Annotated[
        int,
        Query(title='Número', description='Um número inteiro', ge=1, le=10),
    ],
):
    return {'msg': str(type(numero))}

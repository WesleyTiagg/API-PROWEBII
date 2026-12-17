import asyncio
import secrets
import socket
import subprocess

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient


@pytest.fixture(scope='session')
def banco(tmp_path_factory):
    """Inicia um PostgreSQL descartável, sem usar as credenciais do .env."""
    pasta = tmp_path_factory.mktemp('postgres')
    dados = pasta / 'dados'
    senha = secrets.token_hex(16)
    arquivo = pasta / 'senha'
    arquivo.write_text(senha, encoding='ascii')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        porta = sock.getsockname()[1]
    subprocess.run(
        [
            'initdb',
            '-D',
            dados,
            '-U',
            'teste',
            '-A',
            'scram-sha-256',
            '--pwfile',
            arquivo,
            '-E',
            'UTF8',
            '--locale=C',
            '--no-sync',
        ],
        check=True,
    )
    controle = ['pg_ctl', '-D', dados, '-w']
    subprocess.run(
        [
            *controle,
            '-l',
            pasta / 'log',
            '-o',
            f'-h 127.0.0.1 -p {porta}',
            'start',
        ],
        check=True,
    )
    try:
        url = f'postgresql://teste:{senha}@127.0.0.1:{porta}/postgres'
        with pytest.MonkeyPatch.context() as ajustes:
            ajustes.setenv(
                'DATABASE_URL',
                url.replace('postgresql:', 'postgresql+psycopg:'),
            )
            command.upgrade(Config('alembic.ini'), 'head')
            yield url
    finally:
        subprocess.run([*controle, '-m', 'fast', 'stop'], check=True)


@pytest.fixture(scope='session')
def api(banco):
    # Importar somente depois de configurar o banco temporario.
    from app.main import app  # noqa: PLC0415

    with TestClient(
        app, backend_options={'loop_factory': asyncio.SelectorEventLoop}
    ) as cliente:
        yield cliente


@pytest.fixture
def conexao(banco):
    with psycopg.connect(banco, autocommit=True) as conn:
        conn.execute('TRUNCATE tarefas RESTART IDENTITY')
        yield conn


@pytest.fixture
def client(api, conexao):
    return api

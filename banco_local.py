"""Inicializa ou reinicia o PostgreSQL local da atividade no Windows."""

import os
import secrets
import socket
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import psycopg
from dotenv import dotenv_values

pasta = Path(os.environ['LOCALAPPDATA']) / 'Apiv2Tarefas'
dados = pasta / 'dados'
env = Path(__file__).with_name('.env')
controle = ['pg_ctl', '-D', dados, '-w']
base = 'postgresql+psycopg://tarefas:{}@127.0.0.1:5433/tarefas'


def iniciar():
    if subprocess.run(
        [*controle, 'status'], capture_output=True, check=False
    ).returncode:
        subprocess.run(
            [
                *controle,
                '-l',
                pasta / 'postgres.log',
                '-o',
                '-h 127.0.0.1 -p 5433',
                'start',
            ],
            check=True,
        )


def configurar():
    if (dados / 'PG_VERSION').exists():
        iniciar()
        return

    with socket.socket() as teste:
        teste.bind(('127.0.0.1', 5433))

    exemplo = dotenv_values(env.with_name('.env.example'))
    if env.exists() and dotenv_values(env) != exemplo:
        raise SystemExit('O .env foi personalizado. Configuração preservada.')

    pasta.mkdir(parents=True, exist_ok=True)
    senha = secrets.token_hex(24)
    with TemporaryDirectory() as tmp:
        arquivo = Path(tmp) / 'senha'
        arquivo.write_text(senha, encoding='ascii')
        subprocess.run(
            [
                'initdb',
                '-D',
                dados,
                '-U',
                'admin_local',
                '-E',
                'UTF8',
                '-A',
                'scram-sha-256',
                '--pwfile',
                arquivo,
            ],
            check=True,
        )
    (pasta / 'admin.env').write_text(f'PGPASSWORD={senha}\n', encoding='ascii')
    iniciar()

    with psycopg.connect(
        host='127.0.0.1',
        port=5433,
        dbname='postgres',
        user='admin_local',
        password=senha,
        autocommit=True,
    ) as conn:
        senha_api = secrets.token_hex(24)
        conn.execute(
            psycopg.sql.SQL('CREATE ROLE tarefas LOGIN PASSWORD {}').format(
                psycopg.sql.Literal(senha_api)
            )
        )
        conn.execute('CREATE DATABASE tarefas OWNER tarefas')

    env.write_text(
        f'POSTGRES_PASSWORD={senha_api}\nDATABASE_URL={base.format(senha_api)}\n',
        encoding='ascii',
    )


if __name__ == '__main__':
    configurar()

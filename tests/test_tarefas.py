# ruff: noqa: PLR2004
from datetime import datetime

import pytest

DADOS = {
    'titulo': 'Estudar Python',
    'descricao': 'Revisar classes',
    'tags': ['python', 'estudos'],
}
PUT = {**DADOS, 'concluida': True}


def criar(client, **campos):
    resposta = client.post('/tarefas', json=DADOS | campos)
    assert resposta.status_code == 201
    return resposta.json()


def test_criar_e_consultar(client):
    tarefa = criar(client)
    data = tarefa['data_criacao']
    assert datetime.fromisoformat(data).tzinfo
    assert tarefa == {
        **DADOS,
        'concluida': False,
        'id': 1,
        'data_criacao': data,
        'data_atualizacao': data,
    }
    resposta = client.get('/tarefas/1')
    assert resposta.status_code == 200
    assert resposta.json() == tarefa


def test_atualizar(client):
    antes = criar(client)
    dados = dict(
        titulo='Novo', descricao='Outra', tags=['api'], concluida=True
    )
    resposta = client.put('/tarefas/1', json=dados)
    assert resposta.status_code == 200
    depois = resposta.json()
    atualizado = depois['data_atualizacao']
    assert datetime.fromisoformat(atualizado) > datetime.fromisoformat(
        antes['data_criacao']
    )
    assert depois == antes | dados | {'data_atualizacao': atualizado}
    assert client.get('/tarefas/1').json() == depois


def test_excluir(client):
    criar(client)
    resposta = client.delete('/tarefas/1')
    assert resposta.status_code == 204
    assert resposta.content == b''
    assert client.get('/tarefas/1').status_code == 404


@pytest.mark.parametrize('metodo', ['GET', 'PUT', 'DELETE'])
def test_inexistente(client, metodo):
    assert (
        client.request(
            metodo, '/tarefas/1', json=PUT if metodo == 'PUT' else None
        ).status_code
        == 404
    )


@pytest.mark.parametrize(
    'campo',
    [
        {'titulo': ' '},
        {'descricao': ''},
        {'tags': [' ']},
        {'tags': 'python'},
        {'id': 2},
        {'data_atualizacao': '2026-01-01'},
        {'data_criacao': '2026-01-01'},
        {'concluida': True},
    ],
)
def test_criacao_invalida(client, campo):
    assert client.post('/tarefas', json=DADOS | campo).status_code == 422


@pytest.mark.parametrize(
    'campo',
    [
        {'id': 3},
        {'data_criacao': '2026-01-01'},
        {'data_atualizacao': '2026-01-01'},
        {'concluida': 'sim'},
    ],
)
def test_put_invalido(client, campo):
    criar(client)
    assert client.put('/tarefas/1', json=PUT | campo).status_code == 422


@pytest.mark.parametrize(
    'consulta',
    [
        'pagina=0',
        'pagina=-2',
        'limite=0',
        'limite=-1',
        'ordem=x',
        'ordenar_por=tags',
        'concluida=x',
        'data_inicio=2026-02-30',
        'data_inicio=2026-09-10&data_fim=2026-09-09',
    ],
)
def test_consulta_invalida(client, consulta):
    assert client.get('/tarefas?' + consulta).status_code == 422


@pytest.fixture
def lista(client, conexao):
    criar(client)
    criar(client, titulo='API 100%', tags=['python3'])
    criar(client, titulo='Usar PYTHON')
    client.put('/tarefas/1', json=PUT)
    criar(client, titulo='Testar Python')
    for indice, data in enumerate(
        [
            '2026-08-31 23:59',
            '2026-09-01 00:00',
            '2026-09-09 23:59:59.999999',
            '2026-09-10 00:00',
        ],
        1,
    ):
        conexao.execute(
            'UPDATE tarefas SET '
            'data_criacao=%s, data_atualizacao=%s WHERE id=%s',
            (data + '+00', data + '+00', indice),
        )
    conexao.execute(
        "UPDATE tarefas SET data_atualizacao='2026-10-01 00:00+00' WHERE id=1"
    )
    return client


@pytest.mark.parametrize(
    ('consulta', 'ids'),
    [
        ('', [1, 2, 3, 4]),
        ('concluida=true', [1]),
        ('concluida=false', [2, 3, 4]),
        ('tag=python', [1, 3, 4]),
        ('tag=estudos', [1, 3, 4]),
        ('titulo=pyTh', [1, 3, 4]),
        ('titulo=%25', [2]),
        ('ordem=desc', [4, 3, 2, 1]),
        ('ordenar_por=titulo&ordem=asc', [2, 1, 4, 3]),
        ('ordenar_por=titulo&ordem=desc', [3, 4, 1, 2]),
        ('ordenar_por=data_atualizacao', [2, 3, 4, 1]),
        ('data_inicio=2026-09-01&data_fim=2026-09-09', [2, 3]),
        ('data_inicio=2026-09-09&data_fim=2026-09-09', [3]),
        ('data_inicio=2026-09-10', [4]),
        ('data_fim=2026-08-31', [1]),
        (
            'concluida=false&tag=python&ordenar_por=data_criacao&ordem=desc',
            [4, 3],
        ),
    ],
)
def test_lista(lista, consulta, ids):
    resposta = lista.get('/tarefas?' + consulta)
    assert resposta.status_code == 200
    dados = resposta.json()
    assert dados['pagina'] == 1
    assert dados['limite'] == 10
    assert dados['total'] == len(ids)
    assert [t['id'] for t in dados['tarefas']] == ids


@pytest.mark.parametrize(('pagina', 'ids'), [(1, [4]), (2, [3]), (3, [])])
def test_paginacao(lista, pagina, ids):
    params = dict(
        pagina=pagina,
        limite=1,
        tag='python',
        titulo='python',
        concluida=False,
        data_inicio='2026-09-01',
        data_fim='2026-09-10',
        ordenar_por='data_criacao',
        ordem='desc',
    )
    dados = lista.get('/tarefas', params=params).json()
    assert dados['total'] == 2
    assert dados['pagina'] == pagina
    assert dados['limite'] == 1
    assert [t['id'] for t in dados['tarefas']] == ids


def test_documentacao(client):
    for caminho in ['/docs', '/redoc', '/openapi.json']:
        assert client.get(caminho).status_code == 200
    assert set(client.get('/openapi.json').json()['paths']) == {
        '/tarefas',
        '/tarefas/{id}',
    }

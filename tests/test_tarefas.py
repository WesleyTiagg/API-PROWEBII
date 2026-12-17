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


CAMPOS = {
    'id',
    'titulo',
    'descricao',
    'concluida',
    'tags',
    'data_criacao',
    'data_atualizacao',
}


def listar(client, **params):
    resposta = client.get('/tarefas', params=params)
    assert resposta.status_code == 200
    return resposta.json()


def verificar_erro(resposta, origem, campo):
    assert resposta.status_code == 422
    erros = resposta.json()['detail']
    assert isinstance(erros, list)
    assert erros
    erro = erros[0]
    assert erro['loc'][:2] == [origem, campo]
    assert erro['msg'].strip()
    assert erro['type'].strip()
    return erro


def test_criar_tarefa_com_dados_validos(client):
    resposta = client.post('/tarefas', json=DADOS)
    assert resposta.status_code == 201
    tarefa = resposta.json()
    assert set(tarefa) == CAMPOS
    assert tarefa['titulo'] == DADOS['titulo']
    assert tarefa['descricao'] == DADOS['descricao']


def test_criar_tarefas_gera_ids_distintos(client):
    ids = [criar(client)['id'] for _ in range(2)]
    assert all(isinstance(i, int) and i > 0 for i in ids)
    assert ids[0] != ids[1]


def test_criar_tarefa_inicia_pendente(client):
    assert criar(client)['concluida'] is False


@pytest.mark.parametrize('campo', ['data_criacao', 'data_atualizacao'])
def test_criar_tarefa_preenche_data(client, campo):
    instante = datetime.fromisoformat(criar(client)[campo])
    assert instante.utcoffset() is not None


def test_criar_tarefa_com_varias_tags(client):
    tags = ['python', 'api', 'pytest']
    assert criar(client, tags=tags)['tags'] == tags


def test_criar_tarefa_sem_titulo(client):
    resposta = client.post(
        '/tarefas', json={'descricao': 'Revisar', 'tags': []}
    )
    assert verificar_erro(resposta, 'body', 'titulo')['type'] == 'missing'
    assert listar(client)['total'] == 0


def test_listar_tarefas_sem_registros(client):
    assert listar(client) == {
        'pagina': 1,
        'limite': 10,
        'total': 0,
        'tarefas': [],
    }


@pytest.mark.parametrize('quantidade', [1, 12])
def test_listar_todas_as_tarefas(client, quantidade):
    tarefas = [criar(client, titulo=f'Tarefa {i}') for i in range(quantidade)]
    dados = listar(client, limite=quantidade)
    assert dados['total'] == len(dados['tarefas']) == quantidade
    assert all(set(t) == CAMPOS for t in dados['tarefas'])
    assert dados['tarefas'] == tarefas


def test_consultar_tarefa_existente(client):
    criar(client)
    tarefa = criar(client, titulo='Segunda tarefa')
    resposta = client.get(f'/tarefas/{tarefa["id"]}')
    assert resposta.status_code == 200
    assert resposta.json()['id'] == tarefa['id']
    assert resposta.json() == tarefa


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


@pytest.mark.parametrize(
    ('campo', 'valor'),
    [
        ('titulo', 'Novo título'),
        ('descricao', 'Nova descrição'),
        ('concluida', True),
        ('tags', ['api', 'web']),
    ],
)
def test_atualizar_campo_da_tarefa(client, campo, valor):
    antes = criar(client)
    assert antes[campo] != valor
    dados = {**DADOS, 'concluida': False, campo: valor}
    resposta = client.put('/tarefas/1', json=dados)
    assert resposta.status_code == 200
    assert resposta.json()[campo] == valor
    assert client.get('/tarefas/1').json() == resposta.json()


def test_atualizar_tarefa_preserva_criacao_e_altera_atualizacao(
    client, conexao
):
    criar(client)
    # Fixar o estado anterior evita depender da resolução do relógio.
    conexao.execute(
        "UPDATE tarefas SET data_criacao='2020-01-01 00:00+00', "
        "data_atualizacao='2020-02-01 00:00+00' WHERE id=1"
    )
    antes = client.get('/tarefas/1').json()
    dados = dict(
        titulo='Novo', descricao='Outra', tags=['api'], concluida=True
    )
    resposta = client.put('/tarefas/1', json=dados)
    assert resposta.status_code == 200
    depois = resposta.json()
    atualizado = depois['data_atualizacao']
    assert datetime.fromisoformat(atualizado) > datetime.fromisoformat(
        antes['data_atualizacao']
    )
    assert depois == antes | dados | {'data_atualizacao': atualizado}
    assert client.get('/tarefas/1').json() == depois


def test_excluir_tarefa_remove_da_listagem(client):
    criar(client)
    restante = criar(client, titulo='Manter')
    assert client.delete('/tarefas/1').status_code == 204
    dados = listar(client)
    assert dados['total'] == 1
    assert dados['tarefas'] == [restante]


def test_excluir(client):
    criar(client)
    resposta = client.delete('/tarefas/1')
    assert resposta.status_code == 204
    assert resposta.content == b''
    assert client.get('/tarefas/1').status_code == 404


@pytest.mark.parametrize('metodo', ['GET', 'PUT', 'DELETE'])
def test_tarefa_inexistente(client, metodo):
    resposta = client.request(
        metodo, '/tarefas/1', json=PUT if metodo == 'PUT' else None
    )
    assert resposta.status_code == 404
    assert resposta.json() == {'detail': 'Tarefa não encontrada'}


@pytest.mark.parametrize(
    'campo',
    [
        {'titulo': ''},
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
    verificar_erro(
        client.post('/tarefas', json=DADOS | campo), 'body', next(iter(campo))
    )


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
    verificar_erro(
        client.put('/tarefas/1', json=PUT | campo), 'body', next(iter(campo))
    )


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
    ],
)
def test_consulta_invalida(client, consulta):
    resposta = client.get('/tarefas?' + consulta)
    verificar_erro(resposta, 'query', consulta.split('=')[0])


def test_rejeitar_intervalo_invertido(client):
    resposta = client.get(
        '/tarefas?data_inicio=2026-09-10&data_fim=2026-09-09'
    )
    assert resposta.status_code == 422
    assert resposta.json() == {
        'detail': 'data_inicio deve ser anterior ou igual a data_fim'
    }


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
def test_listar_com_filtros_e_parametros_padrao(lista, consulta, ids):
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


@pytest.mark.parametrize(
    'params',
    [
        {'concluida': True},
        {'concluida': False},
        {'tag': 'java'},
        {'titulo': 'inexistente'},
        {'data_inicio': '2026-10-01'},
        {'data_fim': '2026-08-01'},
    ],
)
def test_filtrar_sem_correspondencias(client, conexao, params):
    criar(client)
    if params.get('concluida') is False:
        assert client.put('/tarefas/1', json=PUT).status_code == 200
    conexao.execute("UPDATE tarefas SET data_criacao='2026-09-01 00:00+00'")
    dados = listar(client, **params)
    assert dados['tarefas'] == []
    assert dados['total'] == 0


@pytest.mark.parametrize(
    ('ordenacao', 'ids'),
    [({}, [3, 4]), ({'ordenar_por': 'data_criacao', 'ordem': 'desc'}, [4, 3])],
)
def test_combinar_pendentes_e_tag_python(lista, ordenacao, ids):
    dados = listar(lista, concluida=False, tag='python', **ordenacao)
    tarefas = dados['tarefas']
    assert dados['total'] == 2
    assert [t['id'] for t in tarefas] == ids
    assert all(
        t['concluida'] is False and 'python' in t['tags'] for t in tarefas
    )
    if ordenacao:
        assert datetime.fromisoformat(
            tarefas[0]['data_criacao']
        ) > datetime.fromisoformat(tarefas[1]['data_criacao'])


@pytest.fixture
def tarefas_para_ordenar(lista, conexao):
    # As quatro colunas devem produzir sequências diferentes.
    conexao.execute(
        "UPDATE tarefas SET data_criacao='2026-08-01 00:00+00' WHERE id=3"
    )
    return lista


@pytest.mark.parametrize(
    ('campo', 'ordem', 'ids'),
    [
        ('id', 'asc', [1, 2, 3, 4]),
        ('id', 'desc', [4, 3, 2, 1]),
        ('titulo', 'asc', [2, 1, 4, 3]),
        ('titulo', 'desc', [3, 4, 1, 2]),
        ('data_criacao', 'asc', [3, 1, 2, 4]),
        ('data_criacao', 'desc', [4, 2, 1, 3]),
        ('data_atualizacao', 'asc', [2, 3, 4, 1]),
        ('data_atualizacao', 'desc', [1, 4, 3, 2]),
    ],
)
def test_ordenar_tarefas(tarefas_para_ordenar, campo, ordem, ids):
    dados = listar(tarefas_para_ordenar, ordenar_por=campo, ordem=ordem)
    assert dados['total'] == len(ids)
    assert [t['id'] for t in dados['tarefas']] == ids


@pytest.mark.parametrize(
    'campo', ['titulo', 'data_criacao', 'data_atualizacao']
)
@pytest.mark.parametrize('ordem', ['asc', 'desc'])
def test_desempatar_por_id_crescente(lista, conexao, campo, ordem):
    conexao.execute(
        "UPDATE tarefas SET titulo='Mesmo título', "
        "data_criacao='2026-09-01 00:00+00', "
        "data_atualizacao='2026-09-02 00:00+00'"
    )
    ids = []
    for pagina in (1, 2):
        dados = listar(
            lista, ordenar_por=campo, ordem=ordem, pagina=pagina, limite=2
        )
        assert dados['total'] == 4
        ids.extend(t['id'] for t in dados['tarefas'])
    assert ids == [1, 2, 3, 4]

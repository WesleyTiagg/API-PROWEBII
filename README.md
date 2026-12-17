# API REST de lista de tarefas

Atividade prática de **Programação para Internet II** do IFPI, Campus Piripiri, com o professor Jonathas Jivago. O objetivo é praticar métodos HTTP, parâmetros de rota e consulta, persistência e validação por meio de uma lista de tarefas.

O projeto adapta o [repositório da disciplina](https://github.com/JonathasJivago/programacao-para-internet-ii). Usa Python 3.14, FastAPI, Pydantic, SQLAlchemy assíncrono, psycopg, PostgreSQL, Alembic, UV, Pytest e Ruff.

## Execução local no PowerShell

Instale o UV e o PostgreSQL com as ferramentas de linha de comando no PATH. Execute os comandos na pasta que contém `pyproject.toml`. O UV pode instalar a versão de Python indicada em `.python-version`.

```powershell
uv sync --locked
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

### Banco exclusivo do projeto no Windows

Com o PostgreSQL instalado e os comandos initdb e pg_ctl no PATH, execute como usuário comum. Esta opção dispensa a senha do servidor da porta 5432.

```powershell
uv run python banco_local.py
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

O primeiro comando cria ou inicia uma instância persistente em 127.0.0.1 na porta 5433. Na primeira execução, a porta deve estar livre e o arquivo `.env` deve estar ausente ou igual ao exemplo. A senha da aplicação fica no `.env`. Os dados e o arquivo administrativo `admin.env` ficam em `%LOCALAPPDATA%\Apiv2Tarefas`. Mantenha esses arquivos privados. Preserve o `.env` após a criação.

Depois de reiniciar o Windows, repita os comandos acima. Para parar o banco antes de usar o Compose, execute `pg_ctl -D "$env:LOCALAPPDATA\Apiv2Tarefas\dados" stop` após encerrar a API.

### Alternativa com servidor existente na porta 5432

Para um servidor local na porta 5432, crie o usuário e o banco uma única vez. Os comandos pressupõem um administrador chamado `postgres`.

```powershell
createuser -U postgres -P tarefas
createdb -U postgres -O tarefas tarefas
```

No arquivo `.env`, substitua `troque_esta_senha` pela senha escolhida e ajuste a porta para **5432** no caso local. Use letras e números para evitar caracteres reservados na URL. Mantenha o arquivo fora do Git.

| Variável | Uso |
|---|---|
| DATABASE_URL | Conexão da aplicação e do Alembic no formato `postgresql+psycopg://tarefas:SENHA@127.0.0.1:5432/tarefas` |
| POSTGRES_PASSWORD | Senha do usuário criado pelo Compose. Para uso local sem Docker, basta DATABASE_URL. |

```powershell
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

No Windows, mantenha `--reload` para o Uvicorn usar um loop de eventos compatível com o psycopg assíncrono. O histórico do Alembic preserva a tabela de usuários da aula. A API expõe somente tarefas e dispensa autenticação.

## Alternativa com Docker Compose

Com o Docker em execução, copie `.env.example` para `.env` e substitua as duas ocorrências da senha de exemplo. Mantenha a porta **5433** para conexões do computador ao banco do contêiner. Os serviços usam a porta 5432 internamente.

```powershell
docker compose up --build
```

A inicialização executa as migrations. Para parar os serviços e manter o volume do banco, use `docker compose down`.

## Documentação e rotas

Acesse [Swagger UI](http://127.0.0.1:8000/docs), [ReDoc](http://127.0.0.1:8000/redoc) ou [OpenAPI JSON](http://127.0.0.1:8000/openapi.json).

| Método | Caminho | Operação | Sucesso |
|---|---|---|---|
| POST | /tarefas | Criar tarefa pendente | 201 |
| GET | /tarefas | Consultar uma página | 200 |
| GET | /tarefas/{id} | Buscar pelo identificador | 200 |
| PUT | /tarefas/{id} | Substituir os campos editáveis | 200 |
| DELETE | /tarefas/{id} | Excluir sem corpo de resposta | 204 |

Um ID válido inexistente retorna 404. Dados inválidos retornam 422. O servidor controla o ID e as datas.

### Demonstração

No Swagger, envie este JSON em `POST /tarefas`. Título e descrição são obrigatórios. Se omitidas, as tags começam como uma lista vazia.

```json
{
  "titulo": "Estudar Python",
  "descricao": "Revisar funções e classes",
  "tags": ["python", "estudos"]
}
```

Copie o ID da resposta para consultar, atualizar e excluir a tarefa. Em `PUT /tarefas/{id}`, envie o mesmo objeto com o campo adicional `"concluida": true`. A data de criação permanece fixa e a de atualização muda quando os dados são alterados.

### Filtros e paginação

```http
GET /tarefas?concluida=true
GET /tarefas?tag=estudos&titulo=PYTH
GET /tarefas?ordenar_por=titulo&ordem=asc
GET /tarefas?concluida=false&tag=python&ordenar_por=data_criacao&ordem=desc
GET /tarefas?pagina=2&limite=10
GET /tarefas?data_inicio=2026-09-01&data_fim=2026-09-09&tag=python
```

A tag deve coincidir integralmente. O título aceita um trecho sem distinguir maiúsculas. O intervalo considera a criação em UTC e inclui os dois dias completos. É possível passar apenas uma das datas.

A consulta aplica todos os filtros, ordena por `id`, `titulo`, `data_criacao` ou `data_atualizacao` em ordem `asc` ou `desc` e então seleciona a página. O padrão é ID crescente, página 1 e limite 10. Página e limite devem ser positivos. O total conta todos os resultados filtrados, inclusive quando a página está vazia.

```json
{"pagina": 2, "limite": 10, "total": 1, "tarefas": []}
```

## Testes e qualidade

```powershell
uv run pytest -q
uv run ruff check
```

A suíte precisa de `initdb` e `pg_ctl` no PATH. Execute como usuário comum. O Pytest inicia um PostgreSQL temporário em porta local livre, aplica as migrations, limpa a tabela entre casos e encerra a instância ao final. Os testes independem do banco principal e do Docker.

## Organização

| Caminho | Responsabilidade |
|---|---|
| app/main.py e app/routes/tarefas.py | Aplicação FastAPI e operações HTTP |
| app/models.py e schemas.py | Mapeamento ORM e contratos Pydantic |
| app/settings.py e database.py | Configuração e sessões assíncronas |
| migrations/ e alembic.ini | Histórico e configuração das migrations |
| tests/ | Preparação do PostgreSQL isolado e testes da API |
| exemplos/aula/ | Aplicação e testes anteriores da disciplina, fora da suíte de tarefas |
| pyproject.toml e uv.lock | Dependências e ferramentas |
| compose.yaml e Dockerfile | Serviços do banco e da API |

## Segunda Atividade — Testes Automatizados com Pytest

A suíte verifica as respostas HTTP e a persistência das tarefas. O TestClient do FastAPI chama a aplicação no próprio processo. Não é preciso iniciar o Uvicorn, o Docker ou o banco de desenvolvimento.

### Preparação e execução no Windows

Use o PowerShell como usuário comum na pasta que contém o arquivo `pyproject.toml`. Instale o UV e inclua a pasta de binários do PostgreSQL no PATH, por exemplo `C:\Program Files\PostgreSQL\18\bin`. A conta precisa de acesso de escrita à pasta temporária e ao cache do Pytest.

```powershell
Get-Command initdb, pg_ctl
uv sync --locked
uv run pytest -v
uv run pytest --cov=app --cov-report=term-missing
uv run ruff check
```

O UV instala as versões do `uv.lock`, incluindo Pytest, pytest-cov, FastAPI, Starlette, AnyIO, httpx2, psycopg e Alembic. Para demonstrar apenas as oito ordenações, execute `uv run pytest -v -k test_ordenar_tarefas`.

### Fixtures e isolamento

Em `tests/conftest.py`, a fixture `banco` cria uma instância temporária com senha aleatória e porta local livre, define DATABASE_URL apenas no processo de testes e aplica as migrations. A fixture `api` importa a aplicação depois dessa configuração e abre o TestClient. Ao final da sessão, o Pytest encerra o banco temporário.

Antes de cada caso, `conexao` limpa a tabela e reinicia os IDs. A fixture `client` depende dessa limpeza. Mantenha a importação da aplicação dentro de `api` e nunca execute a limpeza no banco principal. Não é necessário editar o arquivo `.env`.

Em `tests/test_tarefas.py`, a fixture `lista` cadastra tarefas por HTTP e fixa datas no banco isolado. A fixture `tarefas_para_ordenar` diferencia a sequência de criação da sequência de IDs. Isso permite verificar as datas sem pausas artificiais.

### Cenários e resultados

| Grupo | Verificações |
|---|---|
| Criação e consulta | Campos obrigatórios, IDs distintos, situação inicial, datas, tags e busca por ID |
| Listagem | Banco vazio, uma tarefa e várias tarefas acima do limite padrão |
| Atualização e exclusão | PUT completo, preservação da criação, mudança da atualização e DELETE sem corpo |
| Filtros | Situação, tag, título parcial, combinações e ausência de resultados |
| Ordenação | Quatro campos em duas direções e desempate por ID entre páginas |
| Validação | Mensagens de recurso inexistente e erros de corpo, parâmetros e período |
| Paginação e período | Total antes da paginação, página vazia e limites inclusivos em UTC |

Em modo verboso, cada linha identifica o teste e seus parâmetros. `PASSED` indica sucesso, `FAILED` aponta uma verificação que falhou e `ERROR` pode indicar falha na preparação ou encerramento das fixtures. Se o banco não iniciar, confira o PATH e as permissões antes de investigar as rotas.

No relatório de cobertura, `Cover` representa o percentual de instruções executadas e `Missing` indica as linhas não exercitadas. O total de `--cov=app` inclui módulos da aula dentro de `app`, mesmo que a API de tarefas não os importe. Arquivos na raiz, como `schemas.py`, ficam fora dessa medição.

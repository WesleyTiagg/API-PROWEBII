from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StrictBool,
    StringConstraints,
)


class Mensagem(BaseModel):
    mensagem: str


class UsuarioSchema(BaseModel):
    nome: Annotated[
        str,
        Field(
            min_length=3,
            title='Nome completo',
            description=('Como aparece no diploma'),
            examples=['Ana Souza'],
        ),
    ]
    email: EmailStr
    senha: str
    # avaliacao: tuple[str, int]
    # notas: list[dict[str, float]]


class UsuarioBD(UsuarioSchema):
    id: int


class UsuarioPublic(BaseModel):
    id: int
    nome: str
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str


# usuario = {
#     'nome': 'Bob',
#     'email': 'bob@example.com',
#     'senha': '1236',
#     'avaliacao': ('Bom', 'texto'),
#     'notas': [{'nota1': 8.5}, {'nota2': 9.0}],
# }

# try:
#     u = UsuarioSchema(**usuario)
#     print('Usuário válido')
# except ValidationError as e:
#     print(e.errors())


Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class TarefaSchema(BaseModel):
    model_config = ConfigDict(extra='forbid')

    titulo: Texto = Field(examples=['Estudar Python'])
    descricao: Texto = Field(examples=['Revisar funções e classes'])
    tags: list[Texto] = Field(
        default_factory=list, examples=[['python', 'estudos']]
    )


class TarefaAtualizacao(TarefaSchema):
    concluida: StrictBool = Field(examples=[True])
    tags: list[Texto] = Field(examples=[['python']])


class TarefaPublic(TarefaAtualizacao):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(examples=[1])
    data_criacao: datetime = Field(examples=['2026-09-09T08:30:00Z'])
    data_atualizacao: datetime = Field(examples=['2026-09-09T09:00:00Z'])


class TarefasPaginadas(BaseModel):
    pagina: int
    limite: int
    total: int
    tarefas: list[TarefaPublic]


Campo = Literal['id', 'titulo', 'data_criacao', 'data_atualizacao']


class FiltrosTarefas(BaseModel):
    concluida: Annotated[
        bool | None, Field(description='Situação da tarefa', examples=[False])
    ] = None
    tag: Annotated[
        str | None,
        Field(min_length=1, description='Etiqueta exata', examples=['python']),
    ] = None
    titulo: Annotated[
        str | None,
        Field(
            min_length=1,
            description='Trecho do título, sem distinguir maiúsculas',
            examples=['estudar'],
        ),
    ] = None
    ordenar_por: Annotated[Campo, Field(description='Campo de ordenação')] = (
        'id'
    )
    ordem: Annotated[
        Literal['asc', 'desc'], Field(description='Crescente ou decrescente')
    ] = 'asc'
    pagina: Annotated[
        int, Field(ge=1, le=2147483647, description='Página solicitada')
    ] = 1
    limite: Annotated[
        int, Field(ge=1, le=2147483647, description='Registros por página')
    ] = 10
    data_inicio: Annotated[
        date | None,
        Field(description='Primeiro dia em UTC', examples=['2026-09-01']),
    ] = None
    data_fim: Annotated[
        date | None,
        Field(
            description='Último dia em UTC, inclusive', examples=['2026-09-09']
        ),
    ] = None

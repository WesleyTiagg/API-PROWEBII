from datetime import UTC, datetime, time
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Tarefa
from database import get_session
from schemas import (
    FiltrosTarefas,
    TarefaAtualizacao,
    TarefaPublic,
    TarefaSchema,
    TarefasPaginadas,
)

router = APIRouter(prefix='/tarefas', tags=['Tarefas'])
T_Session = Annotated[AsyncSession, Depends(get_session)]
Id = Annotated[
    int, Path(gt=0, le=2147483647, description='ID da tarefa', examples=[1])
]
NAO_ENCONTRADA = {
    404: {
        'description': 'Tarefa não encontrada',
        'content': {
            'application/json': {
                'example': {'detail': 'Tarefa não encontrada'}
            }
        },
    }
}


async def buscar_tarefa(id: Id, session: T_Session):
    tarefa = await session.get(Tarefa, id)
    if tarefa is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, 'Tarefa não encontrada')
    return tarefa


@router.post('', status_code=HTTPStatus.CREATED, response_model=TarefaPublic)
async def criar_tarefa(dados: TarefaSchema, session: T_Session):
    """Cria uma tarefa pendente e registra as duas datas automaticamente."""
    tarefa = Tarefa(**dados.model_dump())
    session.add(tarefa)
    await session.commit()
    await session.refresh(tarefa)
    return tarefa


@router.get('', response_model=TarefasPaginadas)
async def listar_tarefas(
    session: T_Session,
    filtros: Annotated[FiltrosTarefas, Query()],
):
    """Combina os filtros e informa o total antes da paginação."""
    if (
        filtros.data_inicio
        and filtros.data_fim
        and filtros.data_inicio > filtros.data_fim
    ):
        raise HTTPException(
            422, 'data_inicio deve ser anterior ou igual a data_fim'
        )

    consulta = select(Tarefa)
    if filtros.concluida is not None:
        consulta = consulta.where(Tarefa.concluida == filtros.concluida)
    if filtros.tag:
        consulta = consulta.where(Tarefa.tags.contains([filtros.tag]))
    if filtros.titulo:
        consulta = consulta.where(
            Tarefa.titulo.icontains(filtros.titulo, autoescape=True)
        )
    if filtros.data_inicio:
        inicio = datetime.combine(filtros.data_inicio, time.min, UTC)
        consulta = consulta.where(Tarefa.data_criacao >= inicio)
    if filtros.data_fim:
        fim = datetime.combine(filtros.data_fim, time.max, UTC)
        consulta = consulta.where(Tarefa.data_criacao <= fim)

    total = await session.scalar(
        select(func.count()).select_from(consulta.subquery())
    )
    campo = getattr(Tarefa, filtros.ordenar_por)
    criterio = campo.desc() if filtros.ordem == 'desc' else campo.asc()
    consulta = (
        consulta
        .order_by(criterio, Tarefa.id)
        .offset((filtros.pagina - 1) * filtros.limite)
        .limit(filtros.limite)
    )
    tarefas = await session.scalars(consulta)
    return {
        'pagina': filtros.pagina,
        'limite': filtros.limite,
        'total': total,
        'tarefas': tarefas.all(),
    }


@router.get('/{id}', response_model=TarefaPublic, responses=NAO_ENCONTRADA)
async def consultar_tarefa(id: Id, session: T_Session):
    """Retorna os dados da tarefa identificada pelo ID."""
    return await buscar_tarefa(id, session)


@router.put('/{id}', response_model=TarefaPublic, responses=NAO_ENCONTRADA)
async def atualizar_tarefa(
    dados: TarefaAtualizacao, id: Id, session: T_Session
):
    """Substitui todos os campos editáveis e preserva a data de criação."""
    tarefa = await buscar_tarefa(id, session)
    for campo, valor in dados.model_dump().items():
        setattr(tarefa, campo, valor)
    await session.commit()
    await session.refresh(tarefa)
    return tarefa


@router.delete(
    '/{id}', status_code=HTTPStatus.NO_CONTENT, responses=NAO_ENCONTRADA
)
async def excluir_tarefa(id: Id, session: T_Session):
    """Exclui a tarefa e responde sem corpo."""
    tarefa = await buscar_tarefa(id, session)
    await session.delete(tarefa)
    await session.commit()

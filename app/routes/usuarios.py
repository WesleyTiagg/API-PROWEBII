from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Usuario
from database import get_session
from schemas import Mensagem, UsuarioPublic, UsuarioSchema
from security import get_current_user, get_password_hash

router = APIRouter(prefix='/usuarios', tags=['Usuários'])

T_Session = Annotated[AsyncSession, Depends(get_session)]
CurrentUser = Annotated[Usuario, Depends(get_current_user)]


@router.post('', status_code=HTTPStatus.CREATED, response_model=UsuarioPublic)
async def criar_usuario(usuario: UsuarioSchema, session: T_Session):

    usuario_bd = await session.scalar(
        select(Usuario).where(Usuario.email == usuario.email)
    )

    if usuario_bd:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT, detail='Email já existe!!!'
        )
    else:
        usuario_bd = Usuario(
            nome=usuario.nome,
            email=usuario.email,
            senha=get_password_hash(usuario.senha),
        )

        session.add(usuario_bd)
        await session.commit()
        await session.refresh(usuario_bd)

        return usuario_bd


@router.get('', response_model=list[UsuarioPublic])
async def listar_usuarios(session: T_Session, current_user: CurrentUser):
    usuarios = (await session.scalars(select(Usuario))).all()
    return usuarios


@router.get('/{id}', status_code=HTTPStatus.OK, response_model=UsuarioPublic)
async def buscar_usuario_pelo_id(id: int, session: T_Session):
    usuario = await session.scalar(select(Usuario).where(Usuario.id == id))
    if usuario:
        return usuario

    raise HTTPException(
        status_code=HTTPStatus.NOT_FOUND, detail='Usuário não encontrado'
    )


@router.put('/{id}', response_model=UsuarioPublic)
async def atualizar_usuario(
    id: int,
    usuario: UsuarioSchema,
    session: T_Session,
    current_user: CurrentUser,
):
    if current_user.id != id:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN, detail='Você não tem permissões!'
        )

    current_user.nome = usuario.nome
    current_user.email = usuario.email
    current_user.senha = get_password_hash(usuario.senha)

    try:
        session.add(current_user)
        await session.commit()
        await session.refresh(current_user)
    except IntegrityError:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT, detail='Email já cadastrado!'
        )
    return current_user


@router.delete('/{id}', response_model=Mensagem)
def deletar_usuario(
    id: int,
    session: T_Session,
    current_user: CurrentUser,
):

    if current_user.id != id:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail='Você não tem permissões!!!',
        )

    session.delete(current_user)
    session.commit()

    return Mensagem(mensagem='Usuário Excluido!')

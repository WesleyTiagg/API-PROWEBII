from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Usuario
from database import get_session
from schemas import Token
from security import create_access_token, get_current_user, verify_password

router = APIRouter(prefix='/auth', tags=['Autenticação'])
T_Session = Annotated[Session, Depends(get_session)]
OAuth2Form = Annotated[OAuth2PasswordRequestForm, Depends()]
CurrentUser = Annotated[Usuario, Depends(get_current_user)]


@router.post('/token', response_model=Token)
async def get_token(
    formulario: OAuth2Form,
    session: T_Session,
):
    usuario_bd = await session.scalar(
        select(Usuario).where(Usuario.email == formulario.username)
    )

    if not usuario_bd:
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail='Usuário ou senha incorreta!',
        )

    if not verify_password(formulario.password, usuario_bd.senha):
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail='Usuário ou senha incorreta!',
        )

    access_token = create_access_token(data={'sub': usuario_bd.email})

    return {'access_token': access_token, 'token_type': 'Bearer'}


@router.post('/refresh_token', response_model=Token)
async def refresh_token(usuario: CurrentUser):
    new_token = create_access_token(data={'sub': usuario.email})

    return {'access_token': new_token, 'token_type': 'Bearer'}

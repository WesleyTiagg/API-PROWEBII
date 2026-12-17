from datetime import datetime, timedelta
from http import HTTPStatus
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jwt import DecodeError, ExpiredSignatureError, decode, encode
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Usuario
from app.settings import SettingsAula as Settings
from database import get_session

pwd_context = PasswordHash.recommended()
oauth2_schema = OAuth2PasswordBearer(tokenUrl='/auth/token')
settings = Settings()


def get_password_hash(senha: str):
    return pwd_context.hash(senha)


def verify_password(senha_texto: str, senha_hash: str):
    return pwd_context.verify(senha_texto, senha_hash)


def create_access_token(data: dict):
    payload = data.copy()
    expire = datetime.now(tz=ZoneInfo('UTC')) + timedelta(
        minutes=settings.TIME_IN_MINUTES
    )

    payload.update({'exp': expire})

    encode_jwt = encode(
        payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encode_jwt


async def get_current_user(
    session: AsyncSession = Depends(get_session),
    token: str = Depends(oauth2_schema),
):

    credentials_exception = HTTPException(
        status_code=HTTPStatus.UNAUTHORIZED,
        detail='Não pode validar as credenciais!',
        headers={'WWW-Authenticate': 'Bearer'},
    )

    try:
        payload = decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        email = payload.get('sub')

        if not email:
            raise credentials_exception

    except DecodeError:
        raise credentials_exception

    except ExpiredSignatureError:
        raise credentials_exception

    usuario_bd = await session.scalar(
        select(Usuario).where(Usuario.email == email)
    )

    if not usuario_bd:
        raise credentials_exception

    return usuario_bd

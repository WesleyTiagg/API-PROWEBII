import pytest
from sqlalchemy import select

from app.models import Usuario


@pytest.mark.asyncio
async def test_criar_usuario(session):
    usuario = Usuario(nome='Bob', email='bob@email.com', senha='12345')
    session.add(usuario)

    usuario2 = Usuario(
        nome='Clarice', email='clarice@email.com', senha='54321'
    )
    session.add(usuario2)
    await session.commit()

    usuarioBD = await session.scalar(
        select(Usuario).where(Usuario.nome == 'Clarice')
    )

    USUARIO_ID = 2

    assert usuarioBD.id == USUARIO_ID

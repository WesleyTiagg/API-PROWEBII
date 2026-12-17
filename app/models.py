from datetime import UTC, datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_as_dataclass, mapped_column, registry

table_registry = registry()


@mapped_as_dataclass(table_registry)
class Usuario:
    __tablename__ = 'usuarios'

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    nome: Mapped[str]
    senha: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    created_at: Mapped[datetime] = mapped_column(
        init=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        init=False, server_default=func.now(), onupdate=func.now()
    )


@mapped_as_dataclass(table_registry)
class Tarefa:
    __tablename__ = 'tarefas'

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    titulo: Mapped[str]
    descricao: Mapped[str]
    tags: Mapped[list[str]] = mapped_column(ARRAY(String))
    concluida: Mapped[bool] = mapped_column(init=False, default=False)
    data_criacao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        init=False,
        default_factory=lambda: datetime.now(UTC),
    )
    data_atualizacao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), init=False, onupdate=lambda: datetime.now(UTC)
    )

    def __post_init__(self):
        self.data_atualizacao = self.data_criacao

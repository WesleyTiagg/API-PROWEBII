"""Cria a tabela de tarefas."""

import sqlalchemy as sa
from alembic import op

revision = 'ab01cde23456'
down_revision = 'fbeddfb3a908'


def upgrade():
    op.create_table(
        'tarefas',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('titulo', sa.String, nullable=False),
        sa.Column('descricao', sa.String, nullable=False),
        sa.Column('tags', sa.ARRAY(sa.String), nullable=False),
        sa.Column('concluida', sa.Boolean, nullable=False),
        sa.Column('data_criacao', sa.DateTime(timezone=True), nullable=False),
        sa.Column('data_atualizacao', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table('tarefas')

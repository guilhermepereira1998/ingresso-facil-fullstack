"""Fecha as tabelas para a API publica do Supabase (somente PostgreSQL).

Com RLS ligado e sem nenhuma politica, as chaves publicas do Supabase nao leem nem gravam.
A nossa API conecta como dona das tabelas, por isso continua funcionando. No SQLite nao faz nada.
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TABELAS = ("eventos", "participantes", "ingressos", "usuarios", "alembic_version")


def _aplicar(acao: str) -> None:
    if op.get_bind().dialect.name != "postgresql":
        return
    for tabela in TABELAS:
        op.execute(f"ALTER TABLE {tabela} {acao} ROW LEVEL SECURITY")


def upgrade() -> None:
    _aplicar("ENABLE")


def downgrade() -> None:
    _aplicar("DISABLE")

"""Cria as tabelas iniciais."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def data_hora(nome, obrigatoria=True):
    return sa.Column(nome, sa.DateTime(timezone=True), nullable=not obrigatoria)


def upgrade():
    op.create_table(
        "eventos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("data", sa.Date, nullable=False),
        sa.Column("capacidade", sa.Integer, nullable=False),
        sa.Column("descricao", sa.Text),
        sa.Column("local", sa.String(200)),
        sa.Column("preco", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("ativo", sa.Boolean, nullable=False),
        sa.Column("vendidos", sa.Integer, nullable=False, server_default="0"),
        data_hora("criado_em"),
        data_hora("atualizado_em"),
        sa.CheckConstraint("capacidade > 0", name="ck_eventos_capacidade"),
        sa.CheckConstraint("preco >= 0", name="ck_eventos_preco"),
        sa.CheckConstraint("vendidos >= 0 AND vendidos <= capacidade", name="ck_eventos_vendidos"),
    )
    op.create_table(
        "participantes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("telefone", sa.String(30)),
        sa.Column("ativo", sa.Boolean, nullable=False),
        data_hora("criado_em"),
        data_hora("atualizado_em"),
    )
    op.create_table(
        "ingressos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("evento_id", sa.Integer, sa.ForeignKey("eventos.id"), nullable=False),
        sa.Column("participante_id", sa.Integer, sa.ForeignKey("participantes.id"), nullable=False),
        sa.Column("codigo", sa.String(32), nullable=False, unique=True),
        sa.Column("utilizado", sa.Boolean, nullable=False),
        sa.Column("valor", sa.Numeric(10, 2), nullable=False),
        data_hora("data_compra"),
        data_hora("data_utilizacao", obrigatoria=False),
        data_hora("data_cancelamento", obrigatoria=False),
    )
    # Índice único parcial: vale só para ingressos não cancelados
    op.create_index("uq_ingresso_ativo", "ingressos", ["evento_id", "participante_id"], unique=True,
                    sqlite_where=sa.text("data_cancelamento IS NULL"),
                    postgresql_where=sa.text("data_cancelamento IS NULL"))
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("senha_hash", sa.String(100), nullable=False),
        sa.Column("ativo", sa.Boolean, nullable=False),
        sa.Column("admin", sa.Boolean, nullable=False),
        sa.Column("participante_id", sa.Integer, sa.ForeignKey("participantes.id"), unique=True),
        data_hora("criado_em"),
    )


def downgrade():
    op.drop_table("usuarios")
    op.drop_table("ingressos")
    op.drop_table("participantes")
    op.drop_table("eventos")

"""Liga o Alembic ao mesmo banco da aplicação (DATABASE_URL)."""
from alembic import context

import models  # noqa: F401  (registra as tabelas em Base.metadata)
from database import Base, engine

with engine.connect() as conexao:
    # render_as_batch: o SQLite não altera tabela direto; o Alembic recria
    context.configure(connection=conexao, target_metadata=Base.metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()

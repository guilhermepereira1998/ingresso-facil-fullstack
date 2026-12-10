"""Conexão com o banco (SQLite no computador, PostgreSQL online)."""
from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from config import DATABASE_URL

SQLITE = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    # SQLite: o FastAPI atende em várias threads
    connect_args={"check_same_thread": False} if SQLITE else {},
    pool_pre_ping=True,
)

if SQLITE:
    # O SQLite só confere chave estrangeira se for ligado em cada conexão
    @event.listens_for(engine, "connect")
    def ligar_chaves_estrangeiras(conexao, registro):
        conexao.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

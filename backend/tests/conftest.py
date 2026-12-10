"""Banco temporário criado pelo Alembic. TEST_DATABASE_URL permite usar PostgreSQL."""
import os
import secrets
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

# Definido ANTES de importar a aplicação. Os testes nunca usam o banco do .env.
banco_temporario = Path(tempfile.mkdtemp()) / "teste.db"
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{banco_temporario.as_posix()}"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["CORS_ORIGINS"] = "http://localhost:8000"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from config import hoje  # noqa: E402
from database import SessionLocal, engine  # noqa: E402
from main import app  # noqa: E402
from models import Evento, Ingresso, Participante, Usuario  # noqa: E402
from security import bcrypt_context  # noqa: E402

SENHA = "senha-de-teste-123"


@pytest.fixture(scope="session", autouse=True)
def banco():
    # Os testes APAGAM os dados: só aceitamos banco com "test" no nome
    assert "test" in (engine.url.database or ""), "use um banco de teste"
    config = Config(str(BACKEND / "alembic.ini"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")


@pytest.fixture(autouse=True)
def limpar():
    with SessionLocal() as session:
        for modelo in (Usuario, Ingresso, Evento, Participante):
            session.query(modelo).delete()
        session.commit()


@pytest.fixture
def cliente():
    with TestClient(app) as c:
        yield c


def entrar(cliente, email, senha=SENHA):
    resposta = cliente.post("/auth/login", json={"email": email, "senha": senha})
    assert resposta.status_code == 200, resposta.text
    return {"Authorization": f"Bearer {resposta.json()['access_token']}"}


@pytest.fixture
def admin(cliente):
    with SessionLocal() as session:
        session.add(Usuario("Admin", "admin@example.test", bcrypt_context.hash(SENHA), admin=True))
        session.commit()
    return entrar(cliente, "admin@example.test")


def novo_usuario(cliente, nome="Ana"):
    """Cria uma conta comum; devolve (cabeçalho com token, dados do /auth/me)."""
    email = f"{nome.lower()}@example.test"
    resposta = cliente.post("/auth/criar_conta", json={"nome": nome, "email": email, "senha": SENHA})
    assert resposta.status_code == 201, resposta.text
    return entrar(cliente, email), resposta.json()


def novo_evento(cliente, admin, **campos):
    dados = {"nome": "Show", "data": str(hoje() + timedelta(days=10)), "capacidade": 10,
             "preco": "30.00", **campos}
    resposta = cliente.post("/eventos", json=dados, headers=admin)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def comprar(cliente, evento, cabecalho, **corpo):
    return cliente.post(f"/eventos/{evento['id']}/ingressos", json=corpo, headers=cabecalho)

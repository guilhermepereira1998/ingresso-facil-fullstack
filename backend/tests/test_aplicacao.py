import importlib
import os
import subprocess
import sys

from fastapi.testclient import TestClient

import main
import seed
from conftest import BACKEND, comprar, entrar, novo_evento, novo_usuario
from config import normalizar_url
from database import SessionLocal, engine
from models import Evento, Participante, Usuario


def test_saude_docs_e_tags(cliente):
    assert cliente.get("/saude").json() == {"status": "ok"}
    assert cliente.get("/docs").status_code == 200
    tags = {t for rota in cliente.get("/openapi.json").json()["paths"].values()
            for op in rota.values() for t in op["tags"]}
    assert {"Autenticação", "Eventos", "Participantes", "Ingressos"} <= tags


def test_cors_so_para_origem_permitida(cliente):
    ok = cliente.get("/eventos", headers={"Origin": "http://localhost:8000"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:8000"
    fora = cliente.get("/eventos", headers={"Origin": "http://malicioso.example"})
    assert "access-control-allow-origin" not in fora.headers


def test_dados_permanecem_apos_recriar_o_app(cliente, admin):
    evento = novo_evento(cliente, admin)
    token, _ = novo_usuario(cliente)
    ingresso = comprar(cliente, evento, token).json()
    engine.dispose()  # fecha as conexões com o banco
    with TestClient(importlib.reload(main).app) as novo:
        assert novo.get(f"/ingressos/{ingresso['id']}", headers=token).json() == ingresso


def test_seed_idempotente_e_admin(cliente, monkeypatch):
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    seed.executar()
    with SessionLocal() as session:
        assert session.query(Usuario).count() == 0  # sem variáveis não há admin

    monkeypatch.setenv("ADMIN_EMAIL", "chefe@example.test")
    monkeypatch.setenv("ADMIN_PASSWORD", "senha-do-seed-teste")
    seed.executar()
    seed.executar()
    with SessionLocal() as session:
        assert session.query(Evento).count() == len(seed.EVENTOS)
        assert session.query(Participante).count() == len(seed.PARTICIPANTES)
        assert session.query(Usuario).filter(Usuario.admin).count() == 1
    token = entrar(cliente, "chefe@example.test", "senha-do-seed-teste")
    assert cliente.get("/participantes", headers=token).status_code == 200


def test_url_do_postgres():
    for url in ("postgres://u:s@h/b", "postgresql://u:s@h/b"):
        assert normalizar_url(url) == "postgresql+psycopg://u:s@h/b"
    assert normalizar_url("sqlite:///./banco.db") == "sqlite:///./banco.db"


def test_sem_secret_key_nao_inicia():
    for chave in ("", "curta"):
        r = subprocess.run([sys.executable, "-c", "import main"], cwd=BACKEND, capture_output=True,
                           text=True, env={**os.environ, "SECRET_KEY": chave})
        assert r.returncode != 0 and "SECRET_KEY" in r.stderr

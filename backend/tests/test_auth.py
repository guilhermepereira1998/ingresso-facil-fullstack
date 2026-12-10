from datetime import timedelta

from conftest import SENHA, novo_usuario
from database import SessionLocal
from models import Usuario
from security import criar_token


def test_criar_conta_login_e_me(cliente):
    token, conta = novo_usuario(cliente)
    me = cliente.get("/auth/me", headers=token)
    assert me.status_code == 200
    assert me.json() == conta
    assert conta["admin"] is False and conta["participante_id"]
    with SessionLocal() as session:
        assert session.query(Usuario).one().senha_hash.startswith("$2")  # hash, não a senha


def test_conta_repetida_409_inclusive_com_maiusculas(cliente):
    novo_usuario(cliente)
    r = cliente.post("/auth/criar_conta",
                     json={"nome": "Outra", "email": "ANA@example.test", "senha": SENHA})
    assert r.status_code == 409


def test_conta_nao_assume_participante_existente(cliente, admin):
    p = cliente.post("/participantes", headers=admin,
                     json={"nome": "Ana", "email": "ana@example.test"}).json()
    r = cliente.post("/auth/criar_conta", json={"nome": "Outra pessoa", "email": p["email"], "senha": SENHA})
    assert r.status_code == 409


def test_ninguem_vira_admin_pela_api(cliente):
    r = cliente.post("/auth/criar_conta", json={
        "nome": "X", "email": "x@example.test", "senha": SENHA, "admin": True})
    assert r.status_code == 422
    assert "admin" in r.json()["detail"]


def test_validacao_de_conta(cliente):
    base = {"nome": "X", "email": "x@example.test", "senha": SENHA}
    for errado in ({"senha": "curta"}, {"senha": "a" * 73}, {"senha": "é" * 40},
                   {"email": "sem-arroba"}, {"nome": "   "}, {"nome": "a\x00b"}):
        r = cliente.post("/auth/criar_conta", json={**base, **errado})
        assert r.status_code == 422, errado
        assert isinstance(r.json()["detail"], str)


def test_login_errado_tem_mensagem_unica(cliente):
    novo_usuario(cliente)
    a = cliente.post("/auth/login", json={"email": "ana@example.test", "senha": "errada-123"})
    b = cliente.post("/auth/login", json={"email": "nao@example.test", "senha": "errada-123"})
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


def test_sem_token_adulterado_ou_vencido_401(cliente):
    token, conta = novo_usuario(cliente)
    valido = token["Authorization"].split()[1]
    adulterado = valido[:-5] + ("aaaaa" if valido[-5:] != "aaaaa" else "bbbbb")
    vencido = criar_token(conta["id"], timedelta(seconds=-1))
    for cabecalho in ({}, {"Authorization": f"Bearer {adulterado}"},
                      {"Authorization": f"Bearer {vencido}"}, {"Authorization": "Bearer lixo"}):
        assert cliente.get("/auth/me", headers=cabecalho).status_code == 401


def test_usuario_desativado_perde_acesso(cliente):
    token, conta = novo_usuario(cliente)
    with SessionLocal() as session:
        session.get(Usuario, conta["id"]).ativo = False
        session.commit()
    assert cliente.get("/auth/me", headers=token).status_code == 401
    r = cliente.post("/auth/login", json={"email": conta["email"], "senha": SENHA})
    assert r.status_code == 401

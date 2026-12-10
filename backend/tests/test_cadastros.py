from conftest import comprar, novo_evento, novo_usuario


def test_evento_publico_e_disponibilidade(cliente, admin):
    evento = novo_evento(cliente, admin, capacidade=1)
    assert evento["preco"] == "30.00"
    assert evento["disponiveis"] == 1
    assert cliente.get("/eventos").json() == [evento]
    assert cliente.get(f"/eventos/{evento['id']}").json() == evento
    d = cliente.get(f"/eventos/{evento['id']}/disponibilidade").json()
    assert d == {"evento_id": evento["id"], "capacidade": 1, "vendidos": 0,
                 "disponiveis": 1, "esgotado": False}
    assert cliente.get("/eventos/999").status_code == 404
    assert cliente.get("/eventos/99999999999999999999").status_code == 422


def test_permissoes_de_admin(cliente, admin):
    token, _ = novo_usuario(cliente)
    evento = novo_evento(cliente, admin)
    corpo = {"nome": "Y", "data": evento["data"], "capacidade": 1}
    assert cliente.post("/eventos", json=corpo).status_code == 401
    assert cliente.post("/eventos", json=corpo, headers=token).status_code == 403
    assert cliente.patch(f"/eventos/{evento['id']}", json={}, headers=token).status_code == 403
    assert cliente.delete(f"/eventos/{evento['id']}", headers=token).status_code == 403
    assert cliente.get("/participantes", headers=token).status_code == 403
    assert cliente.get(f"/eventos/{evento['id']}/ingressos", headers=token).status_code == 403


def test_validacao_e_alteracao_de_evento(cliente, admin):
    evento = novo_evento(cliente, admin, capacidade=2)
    base = {"nome": "Y", "data": evento["data"], "capacidade": 1}
    for errado in ({"capacidade": 0}, {"preco": "-1"}, {"preco": "1.999"}, {"data": "ontem"},
                   {"vendidos": 5}):
        assert cliente.post("/eventos", json={**base, **errado}, headers=admin).status_code == 422

    url = f"/eventos/{evento['id']}"
    token, _ = novo_usuario(cliente)
    assert comprar(cliente, evento, token).status_code == 201
    token2, _ = novo_usuario(cliente, "Bia")
    assert comprar(cliente, evento, token2).status_code == 201
    assert cliente.patch(url, json={"capacidade": 1}, headers=admin).status_code == 400
    assert cliente.patch(url, json={"nome": None}, headers=admin).status_code == 422
    r = cliente.patch(url, json={"capacidade": 5, "local": "Praça"}, headers=admin)
    assert (r.status_code, r.json()["capacidade"], r.json()["disponiveis"]) == (200, 5, 3)
    assert cliente.patch("/eventos/999", json={}, headers=admin).status_code == 404


def test_excluir_evento(cliente, admin):
    vazio = novo_evento(cliente, admin)
    assert cliente.delete(f"/eventos/{vazio['id']}", headers=admin).status_code == 204
    assert cliente.get(f"/eventos/{vazio['id']}").status_code == 404

    vendido = novo_evento(cliente, admin)
    token, _ = novo_usuario(cliente)
    comprar(cliente, vendido, token)
    assert cliente.delete(f"/eventos/{vendido['id']}", headers=admin).status_code == 204
    assert cliente.get(f"/eventos/{vendido['id']}").json()["ativo"] is False


def test_participantes(cliente, admin):
    dados = {"nome": "Caio", "email": "caio@example.test"}
    p = cliente.post("/participantes", json=dados, headers=admin)
    assert p.status_code == 201
    assert cliente.post("/participantes", json=dados, headers=admin).status_code == 409

    token, conta = novo_usuario(cliente)
    meu, outro = f"/participantes/{conta['participante_id']}", f"/participantes/{p.json()['id']}"
    assert cliente.get(meu, headers=token).status_code == 200
    assert cliente.get(outro, headers=token).status_code == 403
    assert cliente.get(outro + "/ingressos", headers=token).status_code == 403
    assert cliente.patch(outro, json={"nome": "Z"}, headers=token).status_code == 403
    assert cliente.patch(meu, json={"nome": "Ana Maria", "telefone": "62 0000"},
                         headers=token).status_code == 200
    for proibido in ({"email": "z@example.test"}, {"ativo": False}):
        assert cliente.patch(meu, json=proibido, headers=token).status_code == 403
    r = cliente.patch(outro, json={"email": conta["email"]}, headers=admin)
    assert r.status_code == 409
    assert len(cliente.get("/participantes", headers=admin).json()) == 2

    # sem conta e sem ingresso: apaga; com conta: só desativa
    assert cliente.delete(outro, headers=admin).status_code == 204
    assert cliente.get(outro, headers=admin).status_code == 404
    assert cliente.delete(meu, headers=admin).status_code == 204
    assert cliente.get(meu, headers=admin).json()["ativo"] is False

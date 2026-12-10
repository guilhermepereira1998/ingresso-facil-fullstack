from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from conftest import comprar, novo_evento, novo_usuario
from config import hoje


def juntos(*chamadas):
    """Dispara as chamadas ao mesmo tempo (threads) e devolve os códigos HTTP."""
    largada = Barrier(len(chamadas))

    def rodar(chamada):
        largada.wait()
        return chamada().status_code

    with ThreadPoolExecutor(len(chamadas)) as executor:
        return sorted(executor.map(rodar, chamadas))


def vendidos(cliente, evento):
    return cliente.get(f"/eventos/{evento['id']}").json()["vendidos"]


def test_compra_para_si(cliente, admin):
    evento = novo_evento(cliente, admin)
    token, conta = novo_usuario(cliente)
    r = cliente.post(f"/eventos/{evento['id']}/ingressos", headers=token)  # sem corpo
    assert r.status_code == 201, r.text
    i = r.json()
    assert (i["status"], i["valor"], i["participante_id"]) == ("VALIDO", "30.00", conta["participante_id"])
    assert i["evento_nome"] == "Show" and i["participante_email"] == conta["email"]
    assert len(i["codigo"]) >= 20 and i["data_compra"].endswith(("Z", "+00:00"))
    assert vendidos(cliente, evento) == 1
    assert comprar(cliente, evento, token).status_code == 409
    assert vendidos(cliente, evento) == 1  # a vaga da tentativa repetida voltou


def test_recusas_de_compra(cliente, admin):
    token, conta = novo_usuario(cliente)
    _, outra = novo_usuario(cliente, "Bia")
    evento = novo_evento(cliente, admin, capacidade=1)
    assert comprar(cliente, evento, {}).status_code == 401
    assert comprar(cliente, evento, token, participante_id=outra["participante_id"]).status_code == 403
    assert comprar(cliente, {"id": 999}, token).status_code == 404
    assert comprar(cliente, evento, admin, participante_id=999).status_code == 404
    assert comprar(cliente, evento, admin).status_code == 400  # admin sem participante
    assert comprar(cliente, evento, admin, participante_id=outra["participante_id"]).status_code == 201
    r = comprar(cliente, evento, token)
    assert (r.status_code, r.json()) == (400, {"detail": "Ingressos esgotados"})
    for campos in ({"data": str(hoje() - timedelta(days=1))}, {"ativo": False}):
        assert comprar(cliente, novo_evento(cliente, admin, **campos), token).status_code == 400
    assert comprar(cliente, novo_evento(cliente, admin, data=str(hoje())), token).status_code == 201


def test_cada_um_ve_so_os_seus(cliente, admin):
    evento = novo_evento(cliente, admin)
    ana, _ = novo_usuario(cliente)
    bia, _ = novo_usuario(cliente, "Bia")
    ingresso = comprar(cliente, evento, ana).json()
    url = f"/ingressos/{ingresso['id']}"
    assert cliente.get(url, headers=ana).status_code == 200
    assert cliente.get(url, headers=bia).status_code == 404
    assert cliente.patch(url + "/cancelar", headers=bia).status_code == 404
    assert cliente.get("/ingressos", headers=bia).json() == []
    assert len(cliente.get("/ingressos", headers=ana).json()) == 1
    assert len(cliente.get("/ingressos", headers=admin).json()) == 1
    assert cliente.patch(url + "/usar", headers=ana).status_code == 403
    assert cliente.delete(url, headers=ana).status_code == 403


def test_checkin_cancelamento_e_exclusao(cliente, admin):
    evento = novo_evento(cliente, admin)
    ana, _ = novo_usuario(cliente)
    bia, _ = novo_usuario(cliente, "Bia")
    usado = f"/ingressos/{comprar(cliente, evento, ana).json()['id']}"
    cancelado = f"/ingressos/{comprar(cliente, evento, bia).json()['id']}"

    r = cliente.patch(usado + "/usar", headers=admin)
    assert (r.status_code, r.json()["status"]) == (200, "UTILIZADO")
    assert r.json()["data_utilizacao"]
    assert cliente.patch(usado + "/usar", headers=admin).status_code == 400
    assert cliente.patch(usado + "/cancelar", headers=ana).status_code == 400

    r = cliente.patch(cancelado + "/cancelar", headers=bia)
    assert (r.status_code, r.json()["status"]) == (200, "CANCELADO")
    assert vendidos(cliente, evento) == 1
    assert cliente.patch(cancelado + "/cancelar", headers=bia).status_code == 400
    assert cliente.patch(cancelado + "/usar", headers=admin).status_code == 400
    assert vendidos(cliente, evento) == 1

    assert cliente.delete(usado, headers=admin).status_code == 400
    assert cliente.delete(cancelado, headers=admin).status_code == 204
    assert cliente.get(cancelado, headers=admin).status_code == 404
    assert comprar(cliente, evento, bia).status_code == 201  # pode comprar de novo


def test_transferencia(cliente, admin):
    evento = novo_evento(cliente, admin)
    ana, a = novo_usuario(cliente)
    bia, b = novo_usuario(cliente, "Bia")
    _, c = novo_usuario(cliente, "Caio")
    ingresso = comprar(cliente, evento, ana).json()
    comprar(cliente, evento, bia)
    url = f"/ingressos/{ingresso['id']}"
    assert cliente.patch(url, json={"participante_id": c["participante_id"]}, headers=ana).status_code == 403
    assert cliente.patch(url, json={"participante_id": b["participante_id"]}, headers=admin).status_code == 409
    assert cliente.patch(url, json={"participante_id": 999}, headers=admin).status_code == 404
    r = cliente.patch(url, json={"participante_id": c["participante_id"]}, headers=admin)
    assert (r.status_code, r.json()["participante_id"]) == (200, c["participante_id"])
    assert cliente.get(url, headers=ana).status_code == 404
    cliente.patch(url + "/usar", headers=admin)
    assert cliente.patch(url, json={"participante_id": a["participante_id"]}, headers=admin).status_code == 400
    assert vendidos(cliente, evento) == 2


# ---------- Concorrência (repetida várias vezes, pois a corrida nem sempre acontece) ----------
def test_duas_compras_da_ultima_vaga(cliente, admin):
    ana, _ = novo_usuario(cliente)
    bia, _ = novo_usuario(cliente, "Bia")
    for _ in range(10):
        evento = novo_evento(cliente, admin, capacidade=1)
        codigos = juntos(lambda: comprar(cliente, evento, ana), lambda: comprar(cliente, evento, bia))
        assert codigos == [201, 400]
        assert vendidos(cliente, evento) == 1


def test_clique_duplo_na_compra(cliente, admin):
    ana, _ = novo_usuario(cliente)
    for _ in range(10):
        evento = novo_evento(cliente, admin)
        compra = lambda: comprar(cliente, evento, ana)  # noqa: E731
        assert juntos(compra, compra) == [201, 409]
        assert vendidos(cliente, evento) == 1


def test_checkin_e_cancelamento_simultaneos(cliente, admin):
    ana, _ = novo_usuario(cliente)
    for _ in range(10):
        evento = novo_evento(cliente, admin)
        url = f"/ingressos/{comprar(cliente, evento, ana).json()['id']}"
        usar = lambda: cliente.patch(url + "/usar", headers=admin)  # noqa: E731
        assert juntos(usar, usar) == [200, 400]

        url = f"/ingressos/{comprar(cliente, novo_evento(cliente, admin), ana).json()['id']}"
        cancelar = lambda: cliente.patch(url + "/cancelar", headers=ana)  # noqa: E731
        assert juntos(cancelar, cancelar) == [200, 400]
        ingresso = cliente.get(url, headers=ana).json()
        assert vendidos(cliente, {"id": ingresso["evento_id"]}) == 0

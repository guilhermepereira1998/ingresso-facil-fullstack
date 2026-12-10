"""Rotas de ingressos. As regras de negócio ficam em services/ingresso_service.py."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from dependencies import IdUrl, buscar_ou_404, exigir_admin, get_db, usuario_logado
from models import Evento, Ingresso, Participante, Usuario
from participante_routes import exigir_admin_ou_proprio
from schemas import Compra, IngressoResposta, Transferencia
from services import ingresso_service

ingresso_router = APIRouter(tags=["Ingressos"])


def buscar_do_usuario(session: Session, ingresso_id: int, usuario: Usuario) -> Ingresso:
    ingresso = session.get(Ingresso, ingresso_id)
    # Ingresso de outra pessoa responde igual a inexistente (404)
    if not ingresso or (not usuario.admin and ingresso.participante_id != usuario.participante_id):
        raise HTTPException(404, "Ingresso não encontrado")
    return ingresso


@ingresso_router.post("/eventos/{evento_id}/ingressos", status_code=201,
                      response_model=IngressoResposta)
def comprar(evento_id: IdUrl, session: Annotated[Session, Depends(get_db)],
            usuario: Annotated[Usuario, Depends(usuario_logado)], dados: Compra | None = None):
    buscar_ou_404(session, Evento, evento_id, "Evento não encontrado")
    pedido = dados.participante_id if dados else None
    if not usuario.admin and pedido not in (None, usuario.participante_id):
        raise HTTPException(403, "Você só pode comprar ingresso para si")
    participante_id = pedido or usuario.participante_id
    if not participante_id:
        raise HTTPException(400, "Informe o participante_id")
    participante = buscar_ou_404(session, Participante, participante_id, "Participante não encontrado")
    return ingresso_service.vender(session, evento_id, participante)


@ingresso_router.get("/eventos/{evento_id}/ingressos", response_model=list[IngressoResposta],
                     dependencies=[Depends(exigir_admin)])
def ingressos_do_evento(evento_id: IdUrl, session: Annotated[Session, Depends(get_db)]):
    buscar_ou_404(session, Evento, evento_id, "Evento não encontrado")
    return session.query(Ingresso).filter(Ingresso.evento_id == evento_id).order_by(Ingresso.id).all()


@ingresso_router.get("/participantes/{participante_id}/ingressos",
                     response_model=list[IngressoResposta])
def ingressos_do_participante(participante_id: IdUrl, session: Annotated[Session, Depends(get_db)],
                              usuario: Annotated[Usuario, Depends(usuario_logado)]):
    exigir_admin_ou_proprio(usuario, participante_id)
    buscar_ou_404(session, Participante, participante_id, "Participante não encontrado")
    return session.query(Ingresso).filter(
        Ingresso.participante_id == participante_id).order_by(Ingresso.id).all()


@ingresso_router.get("/ingressos", response_model=list[IngressoResposta])
def listar_ingressos(session: Annotated[Session, Depends(get_db)],
                     usuario: Annotated[Usuario, Depends(usuario_logado)]):
    consulta = session.query(Ingresso)
    if not usuario.admin:
        consulta = consulta.filter(Ingresso.participante_id == usuario.participante_id)
    return consulta.order_by(Ingresso.id).all()


@ingresso_router.get("/ingressos/{ingresso_id}", response_model=IngressoResposta)
def ver_ingresso(ingresso_id: IdUrl, session: Annotated[Session, Depends(get_db)],
                 usuario: Annotated[Usuario, Depends(usuario_logado)]):
    return buscar_do_usuario(session, ingresso_id, usuario)


@ingresso_router.patch("/ingressos/{ingresso_id}", response_model=IngressoResposta)
def transferir(ingresso_id: IdUrl, dados: Transferencia,
               session: Annotated[Session, Depends(get_db)],
               usuario: Annotated[Usuario, Depends(exigir_admin)]):
    ingresso = buscar_do_usuario(session, ingresso_id, usuario)
    participante = buscar_ou_404(session, Participante, dados.participante_id,
                                 "Participante não encontrado")
    return ingresso_service.transferir(session, ingresso, participante)


@ingresso_router.patch("/ingressos/{ingresso_id}/usar", response_model=IngressoResposta)
def usar(ingresso_id: IdUrl, session: Annotated[Session, Depends(get_db)],
         usuario: Annotated[Usuario, Depends(exigir_admin)]):
    return ingresso_service.usar(session, buscar_do_usuario(session, ingresso_id, usuario))


@ingresso_router.patch("/ingressos/{ingresso_id}/cancelar", response_model=IngressoResposta)
def cancelar(ingresso_id: IdUrl, session: Annotated[Session, Depends(get_db)],
             usuario: Annotated[Usuario, Depends(usuario_logado)]):
    return ingresso_service.cancelar(session, buscar_do_usuario(session, ingresso_id, usuario))


@ingresso_router.delete("/ingressos/{ingresso_id}", status_code=204)
def excluir(ingresso_id: IdUrl, session: Annotated[Session, Depends(get_db)],
            usuario: Annotated[Usuario, Depends(exigir_admin)]):
    ingresso = buscar_do_usuario(session, ingresso_id, usuario)
    if ingresso.status != "CANCELADO":  # cancelado não volta atrás, então não há corrida
        raise HTTPException(400, "Só é possível excluir ingresso cancelado")
    session.delete(ingresso)
    session.commit()

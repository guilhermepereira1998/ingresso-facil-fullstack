"""Rotas de eventos. Consultar é público; alterar é só do administrador."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import update
from sqlalchemy.orm import Session

from dependencies import IdUrl, buscar_ou_404, exigir_admin, get_db
from models import Evento, Ingresso
from schemas import Disponibilidade, EventoAlterar, EventoCriar, EventoResposta

evento_router = APIRouter(prefix="/eventos", tags=["Eventos"])

NAO_ENCONTRADO = "Evento não encontrado"


@evento_router.get("", response_model=list[EventoResposta])
def listar_eventos(session: Annotated[Session, Depends(get_db)]):
    return session.query(Evento).order_by(Evento.data, Evento.id).all()


@evento_router.get("/{evento_id}", response_model=EventoResposta)
def ver_evento(evento_id: IdUrl, session: Annotated[Session, Depends(get_db)]):
    return buscar_ou_404(session, Evento, evento_id, NAO_ENCONTRADO)


@evento_router.get("/{evento_id}/disponibilidade", response_model=Disponibilidade)
def disponibilidade(evento_id: IdUrl, session: Annotated[Session, Depends(get_db)]):
    evento = buscar_ou_404(session, Evento, evento_id, NAO_ENCONTRADO)
    return Disponibilidade(evento_id=evento.id, capacidade=evento.capacidade, vendidos=evento.vendidos,
                           disponiveis=evento.disponiveis, esgotado=evento.disponiveis == 0)


@evento_router.post("", status_code=201, response_model=EventoResposta,
                    dependencies=[Depends(exigir_admin)])
def criar_evento(dados: EventoCriar, session: Annotated[Session, Depends(get_db)]):
    evento = Evento(**dados.model_dump())
    session.add(evento)
    session.commit()
    return evento


@evento_router.patch("/{evento_id}", response_model=EventoResposta,
                     dependencies=[Depends(exigir_admin)])
def alterar_evento(evento_id: IdUrl, dados: EventoAlterar,
                   session: Annotated[Session, Depends(get_db)]):
    evento = buscar_ou_404(session, Evento, evento_id, NAO_ENCONTRADO)
    mudancas = dados.model_dump(exclude_unset=True)  # só o que foi enviado
    if not mudancas:
        return evento

    comando = update(Evento).where(Evento.id == evento_id)
    if "capacidade" in mudancas:
        # Condição no próprio UPDATE: uma venda simultânea não escapa
        comando = comando.where(Evento.vendidos <= mudancas["capacidade"])
    if session.execute(comando.values(**mudancas)).rowcount == 0:
        session.rollback()
        raise HTTPException(400, "Capacidade menor que a quantidade de ingressos vendidos")
    session.commit()
    return evento


@evento_router.delete("/{evento_id}", status_code=204, dependencies=[Depends(exigir_admin)])
def excluir_evento(evento_id: IdUrl, session: Annotated[Session, Depends(get_db)]):
    evento = buscar_ou_404(session, Evento, evento_id, NAO_ENCONTRADO)
    # Primeiro desativa: isso trava a linha e impede venda enquanto decidimos
    evento.ativo = False
    session.flush()
    # Com ingressos o histórico é preservado; sem ingressos pode apagar
    if not session.query(Ingresso.id).filter(Ingresso.evento_id == evento_id).first():
        session.delete(evento)
    session.commit()

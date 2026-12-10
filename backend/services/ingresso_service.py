"""Regras de venda, check-in, cancelamento e transferência.

Nunca fazemos "ler, conferir e depois gravar": duas requisições ao mesmo tempo passariam
pela conferência. A condição vai DENTRO do UPDATE, e o banco atende um de cada vez.
rowcount diz quantas linhas mudaram: 0 significa que a condição não foi atendida.
"""
from fastapi import HTTPException
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from config import agora, hoje
from models import Evento, Ingresso, Participante

JA_TEM_INGRESSO = "Este participante já tem ingresso para o evento"


def tem_ingresso_ativo(session: Session, evento_id: int, participante_id: int) -> bool:
    return session.query(Ingresso.id).filter(
        Ingresso.evento_id == evento_id,
        Ingresso.participante_id == participante_id,
        Ingresso.data_cancelamento.is_(None),
    ).first() is not None


def vender(session: Session, evento_id: int, participante: Participante) -> Ingresso:
    if not participante.ativo:
        raise HTTPException(400, "Participante inativo")
    participante_id = participante.id

    # Reserva a vaga só se ainda houver (RN01)
    resultado = session.execute(
        update(Evento)
        .where(Evento.id == evento_id, Evento.ativo == True,  # noqa: E712
               Evento.data >= hoje(), Evento.vendidos < Evento.capacidade)
        .values(vendidos=Evento.vendidos + 1)
    )
    if resultado.rowcount == 0:
        session.rollback()
        evento = session.get(Evento, evento_id)
        if not evento:
            raise HTTPException(404, "Evento não encontrado")
        if not evento.ativo:
            raise HTTPException(400, "Evento inativo")
        if evento.data < hoje():
            raise HTTPException(400, "Evento encerrado")
        if tem_ingresso_ativo(session, evento_id, participante_id):
            raise HTTPException(409, JA_TEM_INGRESSO)
        raise HTTPException(400, "Ingressos esgotados")

    # Mesma transação: se o ingresso falhar, o rollback devolve a vaga
    ingresso = Ingresso(evento_id, participante_id, session.get(Evento, evento_id).preco)
    session.add(ingresso)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        if tem_ingresso_ativo(session, evento_id, participante_id):
            raise HTTPException(409, JA_TEM_INGRESSO)
        raise  # outro problema de integridade não pode ficar escondido
    return ingresso


def alterar_se_valido(session: Session, ingresso_id: int, **valores) -> None:
    """UPDATE que só acontece se o ingresso não foi usado nem cancelado."""
    resultado = session.execute(
        update(Ingresso)
        .where(Ingresso.id == ingresso_id, Ingresso.utilizado == False,  # noqa: E712
               Ingresso.data_cancelamento.is_(None))
        .values(**valores)
    )
    if resultado.rowcount == 0:
        session.rollback()
        status = session.get(Ingresso, ingresso_id).status
        raise HTTPException(400, f"Operação não permitida: ingresso {status}")


def usar(session: Session, ingresso: Ingresso) -> Ingresso:
    alterar_se_valido(session, ingresso.id, utilizado=True, data_utilizacao=agora())
    session.commit()
    return ingresso


def cancelar(session: Session, ingresso: Ingresso) -> Ingresso:
    evento_id = ingresso.evento_id
    alterar_se_valido(session, ingresso.id, data_cancelamento=agora())
    # Libera a vaga na mesma transação do cancelamento
    session.execute(update(Evento).where(Evento.id == evento_id).values(vendidos=Evento.vendidos - 1))
    session.commit()
    return ingresso


def transferir(session: Session, ingresso: Ingresso, participante: Participante) -> Ingresso:
    if not participante.ativo:
        raise HTTPException(400, "Participante inativo")
    try:
        alterar_se_valido(session, ingresso.id, participante_id=participante.id)
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, JA_TEM_INGRESSO)
    return ingresso

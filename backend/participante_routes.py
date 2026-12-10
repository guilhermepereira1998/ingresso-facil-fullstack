"""Rotas de participantes. O usuário comum só enxerga o próprio cadastro."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dependencies import IdUrl, buscar_ou_404, exigir_admin, get_db, usuario_logado
from models import Ingresso, Participante, Usuario
from schemas import ParticipanteAlterar, ParticipanteCriar, ParticipanteResposta

participante_router = APIRouter(prefix="/participantes", tags=["Participantes"])

NAO_ENCONTRADO = "Participante não encontrado"


def exigir_admin_ou_proprio(usuario: Usuario, participante_id: int):
    if not usuario.admin and usuario.participante_id != participante_id:
        raise HTTPException(403, "Você só pode acessar o seu próprio cadastro")


def gravar(session: Session):
    try:
        session.commit()
    except IntegrityError:  # o e-mail é a única regra que pode falhar aqui
        session.rollback()
        raise HTTPException(409, "E-mail já cadastrado")


@participante_router.post("", status_code=201, response_model=ParticipanteResposta,
                          dependencies=[Depends(exigir_admin)])
def criar_participante(dados: ParticipanteCriar, session: Annotated[Session, Depends(get_db)]):
    participante = Participante(**dados.model_dump())
    session.add(participante)
    gravar(session)
    return participante


@participante_router.get("", response_model=list[ParticipanteResposta],
                         dependencies=[Depends(exigir_admin)])
def listar_participantes(session: Annotated[Session, Depends(get_db)]):
    return session.query(Participante).order_by(Participante.nome, Participante.id).all()


@participante_router.get("/{participante_id}", response_model=ParticipanteResposta)
def ver_participante(participante_id: IdUrl, session: Annotated[Session, Depends(get_db)],
                     usuario: Annotated[Usuario, Depends(usuario_logado)]):
    exigir_admin_ou_proprio(usuario, participante_id)
    return buscar_ou_404(session, Participante, participante_id, NAO_ENCONTRADO)


@participante_router.patch("/{participante_id}", response_model=ParticipanteResposta)
def alterar_participante(participante_id: IdUrl, dados: ParticipanteAlterar,
                         session: Annotated[Session, Depends(get_db)],
                         usuario: Annotated[Usuario, Depends(usuario_logado)]):
    exigir_admin_ou_proprio(usuario, participante_id)
    mudancas = dados.model_dump(exclude_unset=True)
    if not usuario.admin and set(mudancas) - {"nome", "telefone"}:
        raise HTTPException(403, "Você só pode alterar nome e telefone")
    participante = buscar_ou_404(session, Participante, participante_id, NAO_ENCONTRADO)
    for campo, valor in mudancas.items():
        setattr(participante, campo, valor)
    gravar(session)
    return participante


@participante_router.delete("/{participante_id}", status_code=204,
                            dependencies=[Depends(exigir_admin)])
def excluir_participante(participante_id: IdUrl, session: Annotated[Session, Depends(get_db)]):
    # with_for_update trava a linha no PostgreSQL (o SQLite trava no flush abaixo)
    participante = session.get(Participante, participante_id, with_for_update=True)
    if not participante:
        raise HTTPException(404, NAO_ENCONTRADO)
    participante.ativo = False
    session.flush()
    tem_ingresso = session.query(Ingresso.id).filter(Ingresso.participante_id == participante_id).first()
    # Com ingressos ou conta só desativa, para não perder o histórico
    if not tem_ingresso and not participante.usuario:
        session.delete(participante)
    session.commit()

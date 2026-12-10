"""Criação de conta, login e dados do usuário logado."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dependencies import get_db, usuario_logado
from models import Participante, Usuario
from schemas import CriarConta, Login, TokenResposta, UsuarioResposta
from security import autenticar_usuario, bcrypt_context, criar_token

auth_router = APIRouter(prefix="/auth", tags=["Autenticação"])

EMAIL_REPETIDO = "E-mail já cadastrado"


@auth_router.post("/criar_conta", status_code=201, response_model=UsuarioResposta)
def criar_conta(dados: CriarConta, session: Annotated[Session, Depends(get_db)]):
    if session.query(Usuario).filter(Usuario.email == dados.email).first():
        raise HTTPException(409, EMAIL_REPETIDO)

    # Sem confirmação de e-mail, não ligamos a conta nova a um participante que já existe:
    # senão qualquer pessoa assumiria os ingressos de quem soubesse o e-mail
    if session.query(Participante).filter(Participante.email == dados.email).first():
        raise HTTPException(409, EMAIL_REPETIDO)
    participante = Participante(dados.nome, dados.email)

    # admin fica sempre False: ninguém vira administrador pela API
    usuario = Usuario(dados.nome, dados.email, bcrypt_context.hash(dados.senha),
                      participante=participante)
    session.add(usuario)
    try:
        session.commit()
    except IntegrityError:  # duas criações ao mesmo tempo com o mesmo e-mail
        session.rollback()
        raise HTTPException(409, EMAIL_REPETIDO)
    return usuario


@auth_router.post("/login", response_model=TokenResposta)
def login(dados: Login, session: Annotated[Session, Depends(get_db)]):
    usuario = autenticar_usuario(dados.email, dados.senha, session)
    if not usuario:
        # Mensagem única: não conta se o erro foi o e-mail ou a senha
        raise HTTPException(401, "E-mail ou senha inválidos")
    return TokenResposta(access_token=criar_token(usuario.id))


@auth_router.get("/me", response_model=UsuarioResposta)
def me(usuario: Annotated[Usuario, Depends(usuario_logado)]):
    return usuario

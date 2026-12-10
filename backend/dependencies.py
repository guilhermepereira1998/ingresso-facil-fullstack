"""Dependências usadas pelas rotas: sessão do banco e usuário logado."""
from typing import Annotated

from fastapi import Depends, HTTPException, Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Usuario
from security import ler_token

# auto_error=False: nós mesmos respondemos 401 quando falta o token
esquema_bearer = HTTPBearer(auto_error=False)

# Id recebido na URL: limitado ao maior inteiro do banco
IdUrl = Annotated[int, Path(gt=0, le=2147483647)]


def get_db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def usuario_logado(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(esquema_bearer)],
    session: Annotated[Session, Depends(get_db)],
) -> Usuario:
    usuario_id = ler_token(credenciais.credentials) if credenciais else None
    usuario = session.get(Usuario, usuario_id) if usuario_id else None
    if not usuario or not usuario.ativo:
        raise HTTPException(401, "Não autenticado", headers={"WWW-Authenticate": "Bearer"})
    return usuario


def exigir_admin(usuario: Annotated[Usuario, Depends(usuario_logado)]) -> Usuario:
    # O perfil é lido do banco, nunca do que o cliente envia
    if not usuario.admin:
        raise HTTPException(403, "Acesso restrito ao administrador")
    return usuario


def buscar_ou_404(session: Session, modelo, id: int, mensagem: str):
    objeto = session.get(modelo, id)
    if not objeto:
        raise HTTPException(404, mensagem)
    return objeto

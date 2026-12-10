"""Senha (bcrypt) e token de acesso (JWT)."""
from datetime import timedelta

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from config import ACCESS_TOKEN_EXPIRE_MINUTES, ALGORITHM, SECRET_KEY, agora
from models import Usuario

# Sem chave forte a aplicação nem inicia
if len(SECRET_KEY) < 32:
    raise RuntimeError("Defina SECRET_KEY no .env com pelo menos 32 caracteres (veja .env.example).")

bcrypt_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def criar_token(usuario_id: int, duracao: timedelta = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)) -> str:
    dados = {"sub": str(usuario_id), "exp": agora() + duracao}
    return jwt.encode(dados, SECRET_KEY, algorithm=ALGORITHM)


def ler_token(token: str) -> int | None:
    """Devolve o id do usuário, ou None se o token for inválido ou estiver vencido."""
    try:
        dados = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM],
                           options={"require_exp": True, "require_sub": True})
        return int(dados["sub"])
    except (JWTError, ValueError):
        return None


def autenticar_usuario(email: str, senha: str, session: Session) -> Usuario | None:
    usuario = session.query(Usuario).filter(Usuario.email == email).first()
    if len(senha.encode()) > 72:
        return None
    if not usuario:
        # Gasta o mesmo tempo, para não revelar se o e-mail existe
        bcrypt_context.dummy_verify()
        return None
    if not bcrypt_context.verify(senha, usuario.senha_hash) or not usuario.ativo:
        return None
    return usuario

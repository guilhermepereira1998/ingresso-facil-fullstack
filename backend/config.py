"""Configurações lidas do ambiente e do arquivo .env."""
import os
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# Variáveis já definidas no sistema têm prioridade sobre o .env
load_dotenv(Path(__file__).parent / ".env")


def normalizar_url(url: str) -> str:
    """Provedores entregam postgres://; o SQLAlchemy precisa saber qual driver usar."""
    for prefixo in ("postgres://", "postgresql://"):
        if url.startswith(prefixo):
            return "postgresql+psycopg://" + url[len(prefixo):]
    return url


def colocar_senha(url: str, senha: str) -> str:
    """A senha vem em variável separada: símbolos como @ e # são codificados aqui."""
    return url.replace("COLE_A_SENHA_AQUI", quote(senha.strip(), safe="")) if senha else url


DATABASE_URL = normalizar_url(colocar_senha(os.getenv("DATABASE_URL") or "sqlite:///./banco.db",
                                            os.getenv("DB_PASSWORD", "")))
SECRET_KEY = os.getenv("SECRET_KEY", "")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

CORS_ORIGINS = [
    origem.strip()
    for origem in os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",")
    if origem.strip()
]
if "*" in CORS_ORIGINS:
    raise RuntimeError("CORS_ORIGINS não pode ser '*': informe os endereços permitidos.")


def agora() -> datetime:
    """Data e hora gravadas no banco, sempre em UTC."""
    return datetime.now(timezone.utc)


def hoje() -> date:
    """A data do evento é comparada com o dia no Brasil, não com o do servidor."""
    return datetime.now(ZoneInfo("America/Sao_Paulo")).date()

"""Formato dos dados que entram e saem da API (Pydantic)."""
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Annotated

from email_validator import validate_email
from pydantic import (AfterValidator, BaseModel, ConfigDict, Field, StringConstraints,
                      field_validator)


def validar_email(valor: str) -> str:
    # test_environment aceita o domínio fictício @example.test usado no seed
    return validate_email(valor, check_deliverability=False, test_environment=True).normalized.lower()


def validar_senha(valor: str) -> str:
    # O bcrypt ignora tudo que passa de 72 BYTES (acento ocupa mais de 1)
    if len(valor.encode()) > 72:
        raise ValueError("senha com mais de 72 bytes")
    return valor


def com_fuso(valor: datetime) -> datetime:
    # O SQLite devolve a data sem fuso; gravamos em UTC, então informamos isso
    return valor if valor.tzinfo else valor.replace(tzinfo=timezone.utc)


Email = Annotated[str, StringConstraints(max_length=255), AfterValidator(validar_email)]
Senha = Annotated[str, StringConstraints(min_length=8, max_length=72), AfterValidator(validar_senha)]
Nome = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Telefone = Annotated[str, StringConstraints(strip_whitespace=True, max_length=30)]
Local = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
Descricao = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
Capacidade = Annotated[int, Field(gt=0, le=100000)]
Preco = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]
IdBanco = Annotated[int, Field(gt=0, le=2147483647)]
DataHora = Annotated[datetime, AfterValidator(com_fuso)]


# ---------- Entradas ----------
class Entrada(BaseModel):
    # Campo desconhecido (por exemplo "admin": true) gera erro 422
    model_config = ConfigDict(extra="forbid")

    @field_validator("*")
    @classmethod
    def sem_caractere_nulo(cls, valor):
        if isinstance(valor, str) and "\x00" in valor:
            raise ValueError("caractere inválido")
        return valor


class CriarConta(Entrada):
    nome: Nome
    email: Email
    senha: Senha


class Login(Entrada):
    email: Email
    senha: Annotated[str, StringConstraints(max_length=72)]


class EventoCriar(Entrada):
    nome: Nome
    data: date
    capacidade: Capacidade
    descricao: Descricao | None = None
    local: Local | None = None
    preco: Preco = Decimal("0")
    ativo: bool = True


class EventoAlterar(Entrada):
    nome: Nome | None = None
    data: date | None = None
    capacidade: Capacidade | None = None
    descricao: Descricao | None = None
    local: Local | None = None
    preco: Preco | None = None
    ativo: bool | None = None

    # Pode omitir o campo, mas não pode enviar null em coluna obrigatória
    @field_validator("nome", "data", "capacidade", "preco", "ativo")
    @classmethod
    def nao_nulo(cls, valor):
        if valor is None:
            raise ValueError("não pode ser nulo")
        return valor


class ParticipanteCriar(Entrada):
    nome: Nome
    email: Email
    telefone: Telefone | None = None


class ParticipanteAlterar(Entrada):
    nome: Nome | None = None
    email: Email | None = None
    telefone: Telefone | None = None
    ativo: bool | None = None

    @field_validator("nome", "email", "ativo")
    @classmethod
    def nao_nulo(cls, valor):
        if valor is None:
            raise ValueError("não pode ser nulo")
        return valor


class Compra(Entrada):
    participante_id: IdBanco | None = None


class Transferencia(Entrada):
    participante_id: IdBanco


# ---------- Saídas ----------
class Saida(BaseModel):
    # Permite montar a resposta direto do objeto do SQLAlchemy
    model_config = ConfigDict(from_attributes=True)


class TokenResposta(BaseModel):
    access_token: str
    token_type: str = "Bearer"


class UsuarioResposta(Saida):
    id: int
    nome: str
    email: str
    admin: bool
    participante_id: int | None


class EventoResposta(Saida):
    id: int
    nome: str
    data: date
    capacidade: int
    descricao: str | None
    local: str | None
    preco: Decimal  # vai no JSON como texto: "30.00"
    ativo: bool
    vendidos: int
    disponiveis: int


class Disponibilidade(BaseModel):
    evento_id: int
    capacidade: int
    vendidos: int
    disponiveis: int
    esgotado: bool


class ParticipanteResposta(Saida):
    id: int
    nome: str
    email: str
    telefone: str | None
    ativo: bool


class IngressoResposta(Saida):
    id: int
    codigo: str
    evento_id: int
    evento_nome: str
    evento_data: date
    participante_id: int
    participante_nome: str
    participante_email: str
    valor: Decimal
    status: str
    utilizado: bool
    data_compra: DataHora
    data_utilizacao: DataHora | None
    data_cancelamento: DataHora | None

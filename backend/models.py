"""Tabelas do sistema. O schema é criado pelo Alembic, não por create_all."""
import secrets

from sqlalchemy import (Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, Index,
                        Integer, Numeric, String, Text, text)
from sqlalchemy.orm import relationship

from config import agora
from database import Base


class Evento(Base):
    __tablename__ = "eventos"
    # O banco também protege as regras, mesmo que o código falhe
    __table_args__ = (
        CheckConstraint("capacidade > 0", name="ck_eventos_capacidade"),
        CheckConstraint("preco >= 0", name="ck_eventos_preco"),
        CheckConstraint("vendidos >= 0 AND vendidos <= capacidade", name="ck_eventos_vendidos"),
    )

    id = Column(Integer, primary_key=True)
    nome = Column(String(120), nullable=False)
    data = Column(Date, nullable=False)
    capacidade = Column(Integer, nullable=False)
    descricao = Column(Text)
    local = Column(String(200))
    preco = Column(Numeric(10, 2), nullable=False, default=0, server_default="0")
    ativo = Column(Boolean, nullable=False, default=True)
    vendidos = Column(Integer, nullable=False, default=0, server_default="0")
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora)
    atualizado_em = Column(DateTime(timezone=True), nullable=False, default=agora, onupdate=agora)

    ingressos = relationship("Ingresso", back_populates="evento")

    def __init__(self, nome, data, capacidade, descricao=None, local=None, preco=0, ativo=True):
        self.nome = nome
        self.data = data
        self.capacidade = capacidade
        self.descricao = descricao
        self.local = local
        self.preco = preco
        self.ativo = ativo

    @property
    def disponiveis(self):
        return self.capacidade - self.vendidos


class Participante(Base):
    __tablename__ = "participantes"

    id = Column(Integer, primary_key=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    telefone = Column(String(30))
    ativo = Column(Boolean, nullable=False, default=True)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora)
    atualizado_em = Column(DateTime(timezone=True), nullable=False, default=agora, onupdate=agora)

    ingressos = relationship("Ingresso", back_populates="participante")
    # uselist=False: no máximo uma conta por participante
    usuario = relationship("Usuario", back_populates="participante", uselist=False)

    def __init__(self, nome, email, telefone=None, ativo=True):
        self.nome = nome
        self.email = email
        self.telefone = telefone
        self.ativo = ativo


class Ingresso(Base):
    __tablename__ = "ingressos"
    # Um ingresso ativo por pessoa por evento. Cancelados ficam fora do índice.
    __table_args__ = (
        Index("uq_ingresso_ativo", "evento_id", "participante_id", unique=True,
              sqlite_where=text("data_cancelamento IS NULL"),
              postgresql_where=text("data_cancelamento IS NULL")),
    )

    id = Column(Integer, primary_key=True)
    evento_id = Column(Integer, ForeignKey("eventos.id"), nullable=False)
    participante_id = Column(Integer, ForeignKey("participantes.id"), nullable=False)
    codigo = Column(String(32), nullable=False, unique=True)
    utilizado = Column(Boolean, nullable=False, default=False)
    valor = Column(Numeric(10, 2), nullable=False)
    data_compra = Column(DateTime(timezone=True), nullable=False, default=agora)
    data_utilizacao = Column(DateTime(timezone=True))
    data_cancelamento = Column(DateTime(timezone=True))

    evento = relationship("Evento", back_populates="ingressos")
    participante = relationship("Participante", back_populates="ingressos")

    def __init__(self, evento_id, participante_id, valor):
        self.evento_id = evento_id
        self.participante_id = participante_id
        self.valor = valor
        # Código aleatório e difícil de adivinhar
        self.codigo = secrets.token_urlsafe(16)

    @property
    def status(self):
        if self.data_cancelamento:
            return "CANCELADO"
        return "UTILIZADO" if self.utilizado else "VALIDO"

    # Atalhos usados na resposta da API
    @property
    def evento_nome(self):
        return self.evento.nome

    @property
    def evento_data(self):
        return self.evento.data

    @property
    def participante_nome(self):
        return self.participante.nome

    @property
    def participante_email(self):
        return self.participante.email


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True)
    nome = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False, unique=True)
    senha_hash = Column(String(100), nullable=False)
    ativo = Column(Boolean, nullable=False, default=True)
    admin = Column(Boolean, nullable=False, default=False)
    participante_id = Column(Integer, ForeignKey("participantes.id"), unique=True)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora)

    participante = relationship("Participante", back_populates="usuario")

    def __init__(self, nome, email, senha_hash, admin=False, participante=None, ativo=True):
        self.nome = nome
        self.email = email
        self.senha_hash = senha_hash
        self.admin = admin
        self.participante = participante
        self.ativo = ativo

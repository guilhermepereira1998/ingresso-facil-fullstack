"""Dados fictícios para demonstração. Pode rodar várias vezes: não duplica.

Uso (depois de "alembic upgrade head"): python seed.py
"""
import os
from datetime import timedelta
from decimal import Decimal

from config import hoje
from database import SessionLocal
from models import Evento, Participante, Usuario
from security import bcrypt_context

# nome, dias a partir de hoje, capacidade, local, preço
EVENTOS = [
    ("Show Acústico", 30, 100, "Teatro Central", "40.00"),
    ("Palestra de Tecnologia", 45, 60, "Auditório do Campus", "0.00"),
    ("Torneio Esportivo", 60, 200, "Ginásio Municipal", "15.50"),
    ("Encontro de Estudantes", 75, 2, "Sala 12", "10.00"),
]
PARTICIPANTES = [
    ("Ana Exemplo", "ana@example.test"),
    ("Bruno Exemplo", "bruno@example.test"),
    ("Carla Exemplo", "carla@example.test"),
]


def criar_admin(session):
    email = os.getenv("ADMIN_EMAIL", "").strip().lower()
    senha = os.getenv("ADMIN_PASSWORD", "")
    if not email or not 8 <= len(senha.encode()) <= 72:
        print("Admin não criado: defina ADMIN_EMAIL e ADMIN_PASSWORD (8 a 72 caracteres).")
        return
    existente = session.query(Usuario).filter(Usuario.email == email).first()
    if existente:
        # Não promovemos uma conta existente: pode ter sido criada por outra pessoa
        if not existente.admin:
            print("ATENÇÃO: já existe conta comum com ADMIN_EMAIL; admin não criado.")
        return
    session.add(Usuario("Administrador", email, bcrypt_context.hash(senha), admin=True))
    print("Administrador criado.")


def executar():
    with SessionLocal() as session:
        for nome, dias, capacidade, local, preco in EVENTOS:
            if not session.query(Evento).filter(Evento.nome == nome).first():
                session.add(Evento(nome, hoje() + timedelta(days=dias), capacidade,
                                   descricao="Evento fictício para demonstração.",
                                   local=local, preco=Decimal(preco)))
        for nome, email in PARTICIPANTES:
            if not session.query(Participante).filter(Participante.email == email).first():
                session.add(Participante(nome, email))
        criar_admin(session)
        session.commit()
    print("Seed concluído.")


if __name__ == "__main__":
    executar()

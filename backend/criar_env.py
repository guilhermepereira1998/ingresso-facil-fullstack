"""Cria o .env da primeira execução, conferindo o e-mail e a senha do administrador."""
import secrets
from pathlib import Path

from schemas import validar_email


def pedir_email() -> str:
    while True:
        try:
            return validar_email(input("E-mail do administrador: ").strip())
        except ValueError:
            print("E-mail inválido. Exemplo: admin@exemplo.com")


def pedir_senha() -> str:
    while True:
        senha = input("Senha (mínimo 8 caracteres, sem aspas nem barra invertida): ").strip()
        if 8 <= len(senha.encode()) <= 72 and "'" not in senha and "\\" not in senha:
            return senha
        print("Senha fora do padrão.")


if __name__ == "__main__":
    print("Crie o administrador do sistema (fica salvo só neste computador).")
    email, senha = pedir_email(), pedir_senha()
    (Path(__file__).parent / ".env").write_text(
        "DATABASE_URL=sqlite:///./banco.db\n"
        f"SECRET_KEY={secrets.token_hex(32)}\n"
        "ALGORITHM=HS256\n"
        "ACCESS_TOKEN_EXPIRE_MINUTES=30\n"
        f"ADMIN_EMAIL={email}\n"
        f"ADMIN_PASSWORD='{senha}'\n",
        encoding="utf-8",
    )

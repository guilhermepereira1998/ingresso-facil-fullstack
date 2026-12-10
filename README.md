# Ingresso Fácil

Sistema de venda e gerenciamento de ingressos para eventos.
Trabalho da disciplina de Desenvolvimento Backend, ULBRA Itumbiara, prof. Roger Amandio Luz.

**Equipe:** Anna Luiza Santos de Oliveira, Davi Borges Kruger, Guilherme Henrique Parreira Pereira, Karine Peres de Oliveira.

## Executar (Windows)

Requisito: Python 3.12 ou 3.13. Dê duplo clique em `RODAR.bat`.

- Site: http://127.0.0.1:8000
- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

À mão, dentro de `backend/`: `pip install -r requirements.txt`, copie `.env.example` para `.env`,
`alembic upgrade head`, `python seed.py`, `uvicorn main:app --reload`. Testes: `python -m pytest`.

## Tecnologias
FastAPI, SQLAlchemy, Pydantic, Alembic, bcrypt, JWT, SQLite (local), PostgreSQL (online), HTML/CSS/JavaScript.

## Regra principal
Não é vendido mais ingresso do que a capacidade do evento, nem em compras simultâneas.

## Documentos
- `docs/entrega/` — documentação e estudo para a arguição (Word e PDF)
- `docs/publicacao.md` — publicação no Supabase e no Render
- `docs/contrato-api.md` — rotas e regras
- `legado/` — material do projeto original (`ingresso-facil-v2`), preservado

Projeto acadêmico: não há pagamento real. Use apenas dados fictícios.

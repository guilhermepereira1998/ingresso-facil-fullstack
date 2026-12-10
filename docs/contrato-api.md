# Contrato do backend e da integração

Público: quem implementa `backend/` e `frontend/`. Código simples, em português, explicável por estudantes.
Sem repositórios genéricos, sem classes abstratas, sem async desnecessário.

## Estilo do professor (Delivery Pizzaria)
- `declarative_base`, classes com `Column(...)` e `__init__`; `relationship` + `back_populates`.
- `APIRouter(prefix=..., tags=[...])`, `app.include_router`, `session: Annotated[Session, Depends(get_db)]`.
- `get_db` (em `dependencies.py`) com `sessionmaker`, `try / yield / finally: session.close()`.
- `bcrypt_context = CryptContext(schemes=["bcrypt"])`, `criar_token`, `autenticar_usuario`, `python-jose`, `.env`.
- Colocar `bcrypt_context` e configurações em `security.py` / `config.py` (nada de importar de `main`).
- `requirements.txt`: base fornecida pelo professor, com `bcrypt==4.0.1` (nota da Parte IV) e acréscimo de
  `alembic`, `email-validator`, `psycopg[binary]`, `pytest`, `httpx`.

## Arquivos
`backend/`: `main.py config.py database.py models.py schemas.py dependencies.py security.py auth_routes.py
evento_routes.py participante_routes.py ingresso_routes.py services/ingresso_service.py seed.py
alembic/ alembic.ini requirements.txt .env.example tests/`.
Imports planos (`from models import ...`); comandos rodam dentro de `backend/`.

## Configuração (.env)
- `DATABASE_URL` padrão `sqlite:///./banco.db`; `postgres://` e `postgresql://` viram `postgresql+psycopg://`.
- `SECRET_KEY` obrigatória (sem padrão no código; erro claro se faltar ou tiver menos de 32 caracteres).
- `ALGORITHM=HS256`, `ACCESS_TOKEN_EXPIRE_MINUTES=30`.
- `CORS_ORIGINS` lista separada por vírgula (padrão `http://127.0.0.1:8000,http://localhost:8000`). Nunca `*`.
- SQLite: `check_same_thread=False`, `PRAGMA foreign_keys=ON`.
- O schema nasce só pelo Alembic (`alembic upgrade head`); `env.py` lê a `DATABASE_URL`, `render_as_batch=True`.

## Tabelas
- `eventos`: id, nome(120), data(Date), capacidade(>0), descricao?, local?, preco Numeric(10,2) >=0 padrão 0,
  ativo, vendidos (int, padrão 0; CHECK 0<=vendidos<=capacidade), criado_em, atualizado_em.
- `participantes`: id, nome(120), email(255, único, minúsculo), telefone?, ativo, criado_em, atualizado_em.
- `ingressos`: id, evento_id FK, participante_id FK, codigo (único, `secrets.token_urlsafe(16)`),
  utilizado (bool), valor Numeric(10,2), data_compra, data_utilizacao?, data_cancelamento?.
  `status` é propriedade calculada: CANCELADO se data_cancelamento; senão UTILIZADO se utilizado; senão VALIDO.
  Índice único parcial (evento_id, participante_id) WHERE data_cancelamento IS NULL (SQLite e PostgreSQL):
  um ingresso ativo por pessoa por evento (regra herdada do original).
- `usuarios`: id, nome, email único, senha_hash, ativo, admin, participante_id FK único opcional, criado_em.

## Concorrência (RN01, RN04) – sem ler e depois gravar
- Venda: `UPDATE eventos SET vendidos = vendidos + 1 WHERE id=? AND ativo AND data >= hoje AND vendidos < capacidade`;
  se `rowcount == 0`, descobrir o motivo e responder 400. Inserir o ingresso na MESMA transação; erro → rollback.
- Check-in: `UPDATE ingressos SET utilizado=true ... WHERE id=? AND utilizado=false AND data_cancelamento IS NULL`.
- Cancelamento: UPDATE condicional equivalente (só não usado e não cancelado) e `vendidos - 1` na mesma transação.
- "Hoje" em `America/Sao_Paulo` (incluir `tzdata` no requirements para Windows).

## Rotas (sem barra final, sem prefixo /api)
Público: `GET /saude` (testa o banco), `GET /eventos`, `GET /eventos/{id}`, `GET /eventos/{id}/disponibilidade`
→ `{evento_id, capacidade, vendidos, disponiveis, esgotado}`.

| Rota | Quem | Códigos / regra |
|---|---|---|
| POST /auth/criar_conta {nome,email,senha 8..72} | público | 201; e-mail repetido 409; cria o participante; e-mail de participante já cadastrado 409 (não vincula sem confirmar o e-mail); admin sempre false |
| POST /auth/login {email,senha} | público | 200 {access_token, token_type:"Bearer"}; 401 mensagem única |
| GET /auth/me | logado | 200 {id,nome,email,admin,participante_id}; 401 |
| POST /eventos | admin | 201 |
| PATCH /eventos/{id} | admin | 200; capacidade < vendidos → 400 (condicional no UPDATE) |
| DELETE /eventos/{id} | admin | 204; com ingressos, só desativa |
| POST /participantes | admin | 201; e-mail repetido 409 |
| GET /participantes | admin | 200 |
| GET /participantes/{id} | admin ou próprio | |
| PATCH /participantes/{id} | admin ou próprio | próprio muda só nome e telefone (outro campo → 403) |
| DELETE /participantes/{id} | admin | 204; com ingressos ou conta, só desativa |
| GET /participantes/{id}/ingressos | admin ou próprio | |
| POST /eventos/{id}/ingressos {participante_id?} | logado | 201; usuário comum compra só para si (outro id → 403); admin informa o id; evento inexistente 404, participante inexistente 404, lotado/encerrado/inativo 400, repetido 409 |
| GET /eventos/{id}/ingressos | admin | |
| GET /ingressos | logado | admin todos; comum só os seus |
| GET /ingressos/{id} | dono ou admin | de outro → 404 |
| PATCH /ingressos/{id} {participante_id} | admin | transferência só se VALIDO |
| PATCH /ingressos/{id}/usar | admin | usado ou cancelado → 400 |
| PATCH /ingressos/{id}/cancelar | dono ou admin | usado ou já cancelado → 400; libera a vaga |
| DELETE /ingressos/{id} | admin | 204 só se cancelado; senão 400 |

Sem token ou token inválido/expirado → 401; sem permissão → 403; validação → 422 (`extra="forbid"` nas entradas).
Erros: `{"detail": "mensagem em português"}`.

## Respostas
- Evento: id,nome,data,capacidade,descricao,local,preco(string decimal),ativo,vendidos,disponiveis.
- Participante: id,nome,email,telefone,ativo.
- Ingresso: id,codigo,evento_id,evento_nome,evento_data,participante_id,participante_nome,participante_email,
  valor,status,utilizado,data_compra,data_utilizacao,data_cancelamento.

## main.py
Cria o app, CORS, routers; se `../frontend` existir, monta em `/` (por último) para rodar tudo com um comando.
`/docs`, `/redoc`, `/openapi.json` padrão, com tags Autenticação, Eventos, Participantes, Ingressos.

## seed.py
Idempotente: eventos fictícios futuros e participantes `@example.test`; cria admin SOMENTE se `ADMIN_EMAIL` e
`ADMIN_PASSWORD` (>=8) estiverem no ambiente. Nenhuma senha no código.

## Frontend (HTML/CSS/JS puro, preservar visual)
- `frontend/assets/config.js`: `window.INGRESSO_API_BASE = ''` (mesma origem), carregado antes do app.
- Camada de serviços em um arquivo `assets/api.js` (fetch, token em `sessionStorage`, 401 limpa a sessão).
- Visitante: catálogo (GET /eventos). Entrar / Criar conta / Sair em diálogos com o estilo atual.
- Logado comum: comprar ingresso para si, ver e cancelar os próprios. Admin: central de gestão atual.
- Tratar carregamento, erro de API, falha de conexão, sessão expirada, esgotado, acesso negado, vazio.
- Remover links para `academico.html` (movido). `projeto.html`: citar SQLite (local) e PostgreSQL (online);
  preservar a equipe sem inventar nada. Pagamento: não existe; informar que é demonstração acadêmica.
- Nada de redesign.

## Testes (`backend/tests`, pytest + TestClient)
Banco temporário criado por `alembic upgrade head`; `TEST_DATABASE_URL` permite PostgreSQL.
Cobrir a tabela da seção 16 do enunciado, incluindo duas compras simultâneas da última vaga (threads),
check-in duplo simultâneo, token expirado/adulterado e persistência após recriar o app.

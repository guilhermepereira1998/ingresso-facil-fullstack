# Ingresso Fácil — Sistema de Venda e Gerenciamento de Ingressos para Eventos

## Documentação Técnica e Preparação para Apresentação Acadêmica

**Instituição:** ULBRA Itumbiara

**Disciplina:** Desenvolvimento Backend

**Professor:** Roger Amandio Luz

**Tema 5:** Venda de Ingressos para Eventos

**Equipe:** Anna Luiza Santos de Oliveira, Davi Borges Kruger, Guilherme Henrique Parreira Pereira, Karine Peres de Oliveira

**Itumbiara, 2026**

---

## Sumário

- 1. Introdução e problema
- 2. Justificativa e objetivos
- 3. Requisitos e regras de negócio
- 4. Tecnologias e arquitetura
- 5. Banco de dados
- 6. Models, schemas e sessões
- 7. Rotas
- 8. Autenticação
- 9. Integração e configuração
- 10. Publicação
- 11. Testes e evidências
- 12. Manuais
- 13. Matriz de requisitos
- 14. Conclusão e referências

---

## 1. Introdução e problema

O Ingresso Fácil é uma aplicação full stack para organizar eventos: cadastro de eventos e participantes, venda de ingressos com código exclusivo e controle de entrada.

**Contextualização:** eventos de escola vendem ingressos sem controle de lotação, e o mesmo participante pode ser cadastrado mais de uma vez. O resultado é superlotação, cadastros repetidos e ingressos reutilizados na portaria.

## 2. Justificativa e objetivos

**Justificativa:** o problema exige três tabelas relacionadas e uma regra de negócio clara (não vender acima da capacidade), o que permite aplicar modelagem, ORM, validação, autenticação e API REST.

**Objetivo geral:** desenvolver uma API em FastAPI, com SQLAlchemy, integrada a um site, que controle a venda e o uso de ingressos.

**Objetivos específicos:**

- Modelar eventos, participantes, ingressos e usuários com seus relacionamentos.
- Implementar CRUD com os códigos HTTP corretos.
- Impedir venda acima da capacidade, inclusive com compras simultâneas.
- Autenticar com bcrypt e JWT e separar administrador de usuário comum.
- Executar com SQLite no computador e com PostgreSQL online, usando o mesmo código.

## 3. Requisitos e regras de negócio

**Requisitos funcionais:**

- RF01 Criar conta e entrar.
- RF02 Cadastrar, listar, consultar, alterar e excluir eventos.
- RF03 Cadastrar, listar, consultar, alterar e excluir participantes.
- RF04 Vender, listar, consultar, transferir, cancelar e excluir ingressos.
- RF05 Registrar a entrada pelo ingresso.
- RF06 Consultar vagas de um evento.

**Requisitos não funcionais:**

- Senhas guardadas somente como hash bcrypt; segredos fora do código (.env).
- Entradas validadas com Pydantic; mensagens em português.
- Mesma regra de lotação em SQLite e PostgreSQL.
- Documentação automática em /docs, /redoc e /openapi.json.
- Código simples, para que todos os integrantes consigam explicar.

**Regras de negócio:**

| Regra | Descrição | Onde está |
|---|---|---|
| RN01 | Não vender acima da capacidade | ingresso_service.vender |
| RN02 | E-mail de participante único e em minúsculas | schemas.validar_email, models.Participante |
| RN03 | Código de ingresso único e imprevisível | models.Ingresso |
| RN04 | Ingresso usado não é validado de novo | ingresso_service.alterar_se_valido |
| RN05 | Cancelado não entra e libera a vaga | ingresso_service.cancelar |
| RN06 | Não vender para evento inexistente | ingresso_routes.comprar |
| RN07 | Não vender para participante inexistente | ingresso_routes.comprar |
| RN08 | Não vender para evento encerrado ou inativo | ingresso_service.vender |
| RN09 | Não reduzir capacidade abaixo do vendido | evento_routes.alterar_evento |
| RN10 | O preço vem do banco, nunca do navegador | ingresso_service.vender |
| RN11 | Só o administrador gerencia e valida | dependencies.exigir_admin |
| RN12 | Histórico preservado: com ingressos, o evento só é desativado | evento_routes.excluir_evento |

## 4. Tecnologias e arquitetura

| Tecnologia | Papel |
|---|---|
| FastAPI | Recebe as requisições e organiza as rotas |
| SQLAlchemy | ORM: classes Python viram tabelas |
| Pydantic | Valida entrada e define a saída |
| SQLite | Banco local, um arquivo |
| PostgreSQL (Supabase) | Banco da versão online |
| Alembic | Versiona a estrutura do banco |
| passlib + bcrypt | Hash de senha |
| python-jose | Token JWT |
| Uvicorn | Servidor ASGI |
| HTML, CSS e JavaScript | Site, sem framework |

**Arquitetura:**

```
Navegador (frontend/)
      |  HTTP + JSON  (Authorization: Bearer <token>)
      v
FastAPI (main.py)
  auth_routes | evento_routes | participante_routes | ingresso_routes
      |  Pydantic (schemas.py)        Depends (dependencies.py)
      v
Regras (services/ingresso_service.py)
      v
SQLAlchemy (models.py, database.py)
      v
SQLite (local)  ou  PostgreSQL no Supabase (online)
```

O navegador nunca acessa o banco: toda operação passa pela API, que confere permissão e regras.

## 5. Banco de dados

**Diagrama entidade-relacionamento:**

```
eventos (1) ----< (N) ingressos (N) >---- (1) participantes (1) ---- (0..1) usuarios
```

**Dicionário de dados:**

| Tabela | Campos | Restrições |
|---|---|---|
| eventos | id, nome, data, capacidade, descricao, local, preco, ativo, vendidos, criado_em, atualizado_em | capacidade > 0; preco >= 0; 0 <= vendidos <= capacidade |
| participantes | id, nome, email, telefone, ativo, criado_em, atualizado_em | email único |
| ingressos | id, evento_id, participante_id, codigo, utilizado, valor, data_compra, data_utilizacao, data_cancelamento | chaves estrangeiras; codigo único; um ingresso ativo por pessoa por evento |
| usuarios | id, nome, email, senha_hash, ativo, admin, participante_id, criado_em | email único; participante_id único |

**Por que a tabela usuarios:** o participante é quem vai ao evento; o usuário é quem tem senha. O administrador pode cadastrar participantes que nunca farão login. A ligação participante_id evita duplicar a pessoa.

**Relacionamentos:** um evento tem vários ingressos (1:N) e um participante tem vários ingressos (1:N). ForeignKey cria a ligação no banco; relationship com back_populates permite navegar pelos objetos (evento.ingressos e ingresso.evento).

O campo **status** não é gravado: é calculado a partir de utilizado e data_cancelamento, para não existir informação contraditória.

## 6. Models, schemas e sessões

**Model** é a tabela no banco. **Schema** é o formato do JSON que entra ou sai. Exemplo: o schema de saída do usuário não tem senha_hash.

{{trecho:models.py:Ingresso}}

{{trecho:schemas.py:EventoCriar}}

O schema de entrada não tem id, vendidos nem datas: quem decide é o servidor. Campo desconhecido gera erro 422.

**Dependência de sessão:**

{{trecho:dependencies.py:get_db}}

- A sessão é criada quando a requisição chega.
- yield entrega a sessão para a rota; o código depois dele roda ao final.
- finally garante o fechamento, mesmo com erro.
- commit grava de vez; rollback desfaz; add coloca um objeto novo na sessão.

{{trecho:dependencies.py:usuario_logado}}

## 7. Rotas

| Método e rota | Quem | Resposta |
|---|---|---|
| POST /auth/criar_conta | público | 201, 409 |
| POST /auth/login | público | 200, 401 |
| GET /auth/me | logado | 200, 401 |
| GET /eventos e /eventos/{id} | público | 200, 404 |
| GET /eventos/{id}/disponibilidade | público | 200, 404 |
| POST, PATCH, DELETE /eventos | admin | 201, 200, 204, 400, 403 |
| POST, GET /participantes | admin | 201, 200, 409 |
| GET, PATCH /participantes/{id} | admin ou o próprio | 200, 403, 404 |
| DELETE /participantes/{id} | admin | 204 |
| GET /participantes/{id}/ingressos | admin ou o próprio | 200 |
| POST /eventos/{id}/ingressos | logado | 201, 400, 404, 409 |
| GET /eventos/{id}/ingressos | admin | 200 |
| GET /ingressos e /ingressos/{id} | dono ou admin | 200, 404 |
| PATCH /ingressos/{id} | admin | 200, 400 |
| PATCH /ingressos/{id}/usar | admin | 200, 400 |
| PATCH /ingressos/{id}/cancelar | dono ou admin | 200, 400 |
| DELETE /ingressos/{id} | admin | 204, 400 |

**A regra principal, controle de capacidade:**

{{trecho:ingresso_service.py:vender}}

A condição de lotação vai dentro do UPDATE. Assim, duas compras simultâneas da última vaga não passam: o banco atende uma de cada vez, e a segunda encontra vendidos igual à capacidade.

{{trecho:ingresso_service.py:alterar_se_valido}}

{{trecho:evento_routes.py:alterar_evento}}

## 8. Autenticação

**bcrypt:** a senha vira um hash de mão única. No login, o hash da senha digitada é comparado com o do banco.

{{trecho:auth_routes.py:criar_conta}}

{{trecho:security.py:autenticar_usuario}}

**JWT:** o login devolve um token assinado com a SECRET_KEY, com o id do usuário (sub) e a validade (exp), por padrão 30 minutos. O token não é criptografado: nunca leva senha.

{{trecho:security.py:criar_token}}

{{trecho:security.py:ler_token}}

## 9. Integração e configuração

O site chama a API com fetch, em frontend/assets/api.js. O token fica em sessionStorage; resposta 401 encerra a sessão.

**Fluxo de uma compra:** clique no botão → fetch POST /eventos/{id}/ingressos com o token → FastAPI valida o schema → get_db abre a sessão → usuario_logado confere o token → vender reserva a vaga e grava o ingresso → commit → o schema IngressoResposta monta o JSON → o site mostra o ingresso.

**Configuração SQLite:** padrão, sqlite:///./banco.db. As chaves estrangeiras são ligadas a cada conexão.

**Configuração PostgreSQL e Supabase:** basta definir DATABASE_URL com a linha do Session pooler. O código troca o prefixo para o driver psycopg.

{{trecho:config.py:normalizar_url}}

**CORS:** a variável CORS_ORIGINS lista os endereços de site que podem chamar a API pelo navegador; "*" é recusado.

## 10. Publicação

- **GitHub:** https://github.com/guilhermepereira1998/ingresso-facil-fullstack
- **API e site:** Render, usando o arquivo render.yaml (um serviço entrega os dois).
- **Banco:** Supabase (PostgreSQL).
- **Netlify:** opcional, só para o site; netlify.toml publica a pasta frontend.

**Sistema publicado:** https://ingresso-facil.onrender.com (Swagger em /docs e ReDoc em /redoc). Banco no Supabase. O passo a passo está em docs/publicacao.md.

## 11. Testes e evidências

Execução real em 10/12/2026, em contêiner Docker com Python 3.12:

| Verificação | Resultado |
|---|---|
| Suíte pytest em SQLite | 27 de 27 aprovados |
| Suíte pytest em PostgreSQL 16 | 27 de 27 aprovados |
| Migrations do zero e alembic check | sem diferenças |
| Fluxo completo por HTTP com a aplicação no ar | 17 de 17 aprovados |
| RLS ligado nas tabelas (PostgreSQL) | confirmado |
| Revisão de QA | aprovado com ressalvas, corrigidas |

Cobertura: cadastro válido, e-mail duplicado e inválido, login certo e errado, token vencido ou adulterado, compra, lotação, duas compras simultâneas da última vaga, entrada repetida, ingresso cancelado, redução inválida de capacidade, acesso a ingresso alheio e permissão de administrador.

**Publicação conferida:** site, /docs, /redoc e /eventos responderam 200; rotas privadas responderam 401 sem login.

**Ainda não testado:** login de administrador na versão online, comunicação Netlify, cliques manuais em todas as telas e o RODAR.bat no computador da apresentação.

![Página inicial do sistema](img/site.png)

![Documentação automática (Swagger)](img/swagger.png)

## 12. Manuais

**Instalação (Windows):** instale o Python 3.12 ou 3.13; baixe o repositório; dê duplo clique em RODAR.bat; informe e-mail e senha do administrador na primeira vez. O site abre em http://127.0.0.1:8000 e o Swagger em /docs.

**Uso pelo visitante:** ver o catálogo de eventos e criar conta.

**Uso pelo usuário:** entrar, comprar ingresso, ver o código e cancelar.

**Uso pelo administrador:** cadastrar eventos e participantes, emitir ingressos e registrar a entrada.

## 13. Matriz de requisitos

| Requisito (Projetos Finais) | Pág. | Implementação | Evidência |
|---|---|---|---|
| SQLite com SQLAlchemy | 1 | database.py | testes em SQLite |
| Mínimo 3 tabelas com model | 1 | models.py (4) | migration 0001_inicial |
| Rotas que criam, listam, atualizam ou removem | 1 | *_routes.py | testes de CRUD |
| get_db com Depends | 1 | dependencies.py | todas as rotas |
| Schemas de entrada e saída | 1 | schemas.py | testes 422 |
| Códigos 200, 201, 400, 404, 422 | 1 | rotas | suíte de testes |
| Routers separados com prefixo | 1 | auth, evento, participante, ingresso | main.py |
| Landing page: título, problema, solução, como funciona, tecnologias, equipe, chamada | 5 | frontend/index.html e projeto.html | página aberta |
| Não vender acima da capacidade (Tema 5) | 9 | ingresso_service.vender | teste de compras simultâneas |

{{incluir:equipe.md}}

## 14. Conclusão e referências

O sistema atende à regra central do tema e aos itens técnicos obrigatórios, com um único código para SQLite e PostgreSQL.

**Limitações:** não há pagamento real nem confirmação de e-mail. Por segurança, uma conta nova não é ligada a um participante já cadastrado pelo administrador: sem confirmar o e-mail, qualquer pessoa assumiria os ingressos de outra.

**Referências:**

- LUZ, Roger Amandio. Projetos Finais: Backend com FastAPI, SQLAlchemy e SQLite; Backend Delivery Pizzaria, Partes I a IV. ULBRA Itumbiara, 2026.
- FastAPI: https://fastapi.tiangolo.com
- SQLAlchemy: https://docs.sqlalchemy.org
- Pydantic: https://docs.pydantic.dev
- Alembic: https://alembic.sqlalchemy.org

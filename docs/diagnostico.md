# Diagnóstico inicial (10/12/2026)

## Prazo
O cronograma de `Projetos_Finais` (seção 3) marca a Parte II em **10/12 (turma de quinta)** e **11/12 (turma de
sexta)**. Prioridade: o que é avaliado (SQLite, SQLAlchemy, CRUD, `get_db`, schemas, códigos HTTP, routers).

## Projeto original (`ingresso-facil-v2`)
- **Tecnologias:** FastAPI + `psycopg` (SQL direto), PostgreSQL 16, HTML/CSS/JS puro, Docker, adaptador
  JavaScript para Netlify Functions.
- **Estrutura:** `main.py` único (129 linhas), `init/*.sql`, `netlify/`, `site/`, scripts de banco da disciplina
  de Banco de Dados (11 tabelas, 15 consultas, 2 views, DER, normalização).
- **Funciona:** criar e listar eventos e participantes, emitir ingresso, check-in, indicadores, consultas SQL;
  capacidade protegida por gatilho no PostgreSQL.
- **Simulado:** demonstrações de `projeto.html`; modo de prévia com eventos fictícios; pagamentos só como cadastro.
- **Estado registrado:** sobe no Docker; páginas e `/docs` respondem 200; 18 testes passam com
  `python -m pytest`. O comando do README (`pytest -q`) falha na coleta.
- **Supabase:** não há uso.
- **Segurança:** sem autenticação; qualquer pessoa cadastra, lista e-mails e registra entrada;
  `POST /api/cadastros/{name}` grava em tabelas auxiliares sem controle de acesso.

## Requisitos que faltavam
SQLite, SQLAlchemy (models), `get_db`/`Depends`, schemas de saída, routers em arquivos separados, atualização e
remoção (CRUD), autenticação bcrypt/JWT, Alembic, usuários/permissões.

## Decisões
- Três tabelas do tema + `usuarios` (login). `usuarios.participante_id` liga a conta ao participante.
- Contador `eventos.vendidos` com `UPDATE` condicional: mesma regra de lotação em SQLite e PostgreSQL.
- `utilizado` e `data_cancelamento` guardados; `status` calculado (evita campos contraditórios).
- As 11 tabelas, consultas SQL e a página `academico.html` pertencem ao trabalho de Banco de Dados e foram para
  `legado/` (nada apagado; histórico Git e repositório original preservados).
- Adaptador JavaScript da Netlify saiu da aplicação: o backend exigido é o FastAPI.

## Riscos
- Prazo curto para Supabase, hospedagem e documento Word/PDF.
- Hospedagem gratuita de API costuma “dormir” após inatividade.
- Sem verificação de e-mail: conta nova não é ligada a participante já cadastrado (evita assumir ingressos
  de outra pessoa); por isso quem foi cadastrado só pelo administrador não cria conta com o mesmo e-mail.
- Apresentação: o grupo precisa estudar o código novo; ele é diferente do original.

## Acessos necessários (etapas 05 e 08)
Criar o repositório `ingresso-facil-fullstack` no GitHub; projeto novo no Supabase; conta em Render ou Railway;
conta Netlify. Login e criação de conta são feitos pelo próprio usuário.

## Critérios de validação
Migration do zero e suíte de testes em SQLite e PostgreSQL; Swagger demonstrando o fluxo; nenhum requisito
obrigatório sem evidência.

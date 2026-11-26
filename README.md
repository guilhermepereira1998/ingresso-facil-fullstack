# ingresso-facil-v2
Demonstracao academica com dados ficticios, API FastAPI e PostgreSQL 16.
## Docker
1. Copie .env.example para .env e substitua a senha por valor aleatorio hexadecimal (a copia local ja foi gerada).
2. Execute docker compose up -d --build.
3. Acesse http://localhost:8761 e http://localhost:8761/docs.
4. Execute docker compose exec web pytest -q.
5. Para desligar sem perder dados: docker compose down. Nao use -v a menos que deseje apagar os dados locais.
## DBeaver / pgAdmin
Execute CREATE DATABASE em autocommit conectado a postgres; reconecte ao novo banco e execute o restante de 03_ddl.sql, depois 04_dml.sql e 05_consultas.sql.
Os scripts de init do Docker sao derivados desses arquivos; mantenha-os sincronizados.
## Limites
Aplicacao de demonstracao local, sem autenticacao, dados ficticios e sem pagamento real. Nao exponha na internet com dados pessoais. A publicacao exige backend HTTPS, controle de acesso e configuracao de origem/rota; Netlify sozinho nao executa FastAPI.

## Netlify (adaptador serverless)
O diretório netlify/ contém funções JS, consultas parametrizadas e migrations PostgreSQL. Requer conta autenticada, plano com Netlify Database ou DATABASE_URL de banco autorizado e validação em deploy preview antes de publicar. Use apenas dados fictícios; a API online aceita e-mails de exemplo. Não publicar credenciais. O backend FastAPI continua sendo a versão local.

# Publicação online (Supabase + Render)

## 1. Supabase (banco PostgreSQL)
1. Em supabase.com, crie um projeto novo chamado `ingresso-facil` e guarde a senha do banco.
2. Botão **Connect** → **Session pooler** → copie a linha `postgresql://...`.
3. Troque `[YOUR-PASSWORD]` por `COLE_A_SENHA_AQUI`. A senha vai sozinha na variável `DB_PASSWORD` do Render.
   Não grave a senha em nenhum arquivo do repositório.

## 2. Render (API FastAPI + site)
1. Em render.com, entre com o GitHub.
2. **New** → **Blueprint** → escolha o repositório `ingresso-facil-fullstack` (o arquivo `render.yaml` já está pronto).
3. Preencha `DATABASE_URL` (linha do Supabase), `DB_PASSWORD` (a senha do banco), `ADMIN_EMAIL` e `ADMIN_PASSWORD` (mínimo 8 caracteres).
4. **Apply**. Ao terminar, abra o endereço mostrado: `/` é o site, `/docs` o Swagger, `/redoc` o ReDoc.

As migrations também ligam o RLS no PostgreSQL, o que impede o acesso às tabelas pelas chaves públicas do
Supabase. O Render prepara as tabelas sozinho (`alembic upgrade head`) a cada publicação.
No plano gratuito o serviço "dorme" sem uso: abra o endereço alguns minutos antes de apresentar.

## 3. Netlify (opcional, só o site)
1. Em `frontend/assets/config.js`, coloque o endereço do Render em `window.INGRESSO_API_BASE` e envie ao GitHub.
2. No Netlify: **Add new project** → **Import** → o repositório (o `netlify.toml` publica a pasta `frontend`).
3. No Render, acrescente a variável `CORS_ORIGINS` com o endereço do site no Netlify.

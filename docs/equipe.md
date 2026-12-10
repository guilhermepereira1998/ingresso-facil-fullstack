## Contribuições da equipe

| Integrante | Área | O que apresenta no site e no código |
|---|---|---|
| Karine Peres de Oliveira | Arquitetura de software e visão do produto | Landing page, organização das pastas, main.py e os routers |
| Anna Luiza Santos de Oliveira | Backend, tecnologias e segurança | Criar conta, entrar, sair; schemas, sessão, bcrypt e JWT |
| Davi Borges Kruger | Banco de dados e regras de negócio | Eventos, vagas e lotação; models, relacionamentos e migrations |
| Guilherme Henrique Parreira Pereira | Operações, integração e publicação | Central de gestão, compra, cancelamento, entrada; Render e Supabase |

### Karine Peres de Oliveira: arquitetura de software e visão do produto

**Contribuições:** definiu o problema, o escopo e as funcionalidades; organizou o sistema em frontend, API e banco, com um arquivo de rotas para cada assunto.

**No site:** página inicial, página "Sobre" (problema, solução, como funciona, tecnologias e equipe) e guia.

**Perguntas que o professor pode fazer:**

- **Qual problema o sistema resolve?** Venda de ingressos sem controle de lotação e participantes cadastrados duas vezes.
- **Como o projeto está organizado?** frontend/ é o site; backend/ é a API; docs/ é a documentação. Ver a estrutura de pastas.
- **O que faz o main.py?** Cria o app, configura o CORS, inclui os quatro routers e entrega o site. Ver backend/main.py.
- **Por que um arquivo de rotas por assunto?** Para organizar: cada APIRouter tem prefixo e tag. Ver evento_routes.py.
- **O que acontece se remover um include_router?** As rotas daquele arquivo somem do Swagger e respondem 404.
- **Qual o caminho de uma requisição?** Navegador, rota, schema, sessão do banco, regra, banco e resposta em JSON.
- **Por que o site não acessa o banco direto?** A senha do banco ficaria exposta e as regras poderiam ser burladas.
- **Alteração ao vivo:** criar uma rota GET nova em um router e mostrar no /docs.

### Anna Luiza Santos de Oliveira: backend, tecnologias e segurança

**Contribuições:** selecionou e integrou as tecnologias do backend; validação dos dados, sessão do banco e autenticação.

**No site:** botões "Criar conta", "Entrar" e "Sair"; mensagens de erro de validação; Swagger em /docs.

**Perguntas que o professor pode fazer:**

- **Por que FastAPI?** Valida os tipos, gera a documentação sozinho e é a ferramenta ensinada na disciplina.
- **Diferença entre model e schema?** Model é a tabela; schema é o JSON que entra ou sai. Ver schemas.py.
- **Para que serve Depends(get_db)?** Entrega uma sessão por requisição e garante o fechamento. Ver dependencies.py.
- **Como a senha é guardada?** Só o hash bcrypt, em senha_hash. Ver auth_routes.criar_conta.
- **Como funciona o login?** Confere e-mail e senha e devolve um token JWT; erro responde 401 sem dizer qual campo errou.
- **O que há no token?** O id do usuário e a validade de 30 minutos, assinados com a SECRET_KEY.
- **Alguém consegue se cadastrar como administrador?** Não: o campo admin é recusado (422). Ver schemas.CriarConta.
- **Alteração ao vivo:** exigir nome com 3 letras mudando min_length em schemas.Nome.

### Davi Borges Kruger: banco de dados e regras de negócio

**Contribuições:** modelagem relacional de eventos, participantes e ingressos; regras de emissão, capacidade e duplicidade.

**No site:** catálogo de eventos, número de vagas e bloqueio de venda quando o evento lota.

**Perguntas que o professor pode fazer:**

- **Quais são as tabelas?** eventos, participantes, ingressos e usuarios. Ver models.py.
- **Para que serve o ForeignKey em ingressos?** Garante que o ingresso aponta para um evento e um participante que existem.
- **Que relacionamentos existem?** Evento 1:N ingressos e participante 1:N ingressos.
- **E sem a tabela ingressos?** Não haveria como saber quem vai a qual evento nem controlar a entrada.
- **Como impede vender acima da capacidade?** Um UPDATE que só soma se vendidos for menor que a capacidade. Ver ingresso_service.vender.
- **E duas compras da última vaga ao mesmo tempo?** O banco atende uma de cada vez; a segunda recebe 400.
- **O que é uma migration?** Um passo versionado de mudança no banco. Ver alembic/versions.
- **Alteração ao vivo:** adicionar um campo em eventos no model e nos schemas e gerar a migration.

### Guilherme Henrique Parreira Pereira: operações, integração e publicação

**Contribuições:** operações de cadastro, consulta, atualização e exclusão; integração do site com a API e publicação.

**No site:** central de gestão: cadastrar evento e participante, emitir e cancelar ingresso e registrar a entrada.

**Perguntas que o professor pode fazer:**

- **O que acontece ao clicar em Emitir ingresso?** O site envia POST /eventos/{id}/ingressos com o token; a API confere, grava e devolve 201.
- **Por que o db.commit() é necessário?** Sem ele nada é gravado: a sessão descarta as mudanças ao fechar.
- **O que first() retorna sem registro?** None; por isso a rota responde 404. Ver buscar_ou_404.
- **Como impede usar o ingresso duas vezes?** O UPDATE só marca se utilizado ainda for falso. Ver alterar_se_valido.
- **O que acontece ao cancelar?** O ingresso fica CANCELADO e a vaga volta, na mesma transação.
- **Onde o sistema está publicado?** API e site no Render; banco PostgreSQL no Supabase.
- **O que muda entre SQLite e PostgreSQL no código?** Nada nas rotas: muda só a variável DATABASE_URL.
- **Alteração ao vivo:** trocar o código de evento lotado de 400 para 409 em vender.

# Ingresso Fácil — Estudo para a arguição

Cada pergunta tem: **Falar** (resposta oral), **Entender** (explicação), **Ver** (arquivo e trecho) e **E se** (pergunta seguinte do professor).

---

{{incluir:equipe.md}}

---

## Nível básico

### 1. Qual problema o Ingresso Fácil resolve?
**Falar:** venda de ingressos sem controle de lotação e participantes duplicados.
**Entender:** o sistema registra eventos, pessoas e ingressos e bloqueia a venda quando lota.
**Ver:** services/ingresso_service.py, função vender. **E se:** quem usa? O organizador (admin) e o participante.

### 2. Por que escolheram esse tema?
**Falar:** tem uma regra clara e três tabelas relacionadas.
**Entender:** dá para mostrar ForeignKey, 1:N e regra de negócio num caso real. Complete com a motivação do grupo.
**Ver:** models.py. **E se:** qual a regra principal? Não vender acima da capacidade.

### 3. O que é FastAPI?
**Falar:** framework Python para criar APIs.
**Entender:** liga um endereço e um método HTTP a uma função, valida os tipos e gera o Swagger.
**Ver:** main.py: app = FastAPI(...). **E se:** onde fica o Swagger? Em /docs.

### 4. O que é uma API REST?
**Falar:** comunicação por HTTP usando recursos (URLs) e métodos.
**Entender:** GET lê, POST cria, PATCH altera, DELETE remove; a resposta é JSON.
**Ver:** evento_routes.py. **E se:** o que é JSON? Texto com pares chave e valor.

### 5. Qual é a função do main.py?
**Falar:** é o ponto de partida.
**Entender:** cria o app, configura CORS, inclui os routers e serve o site.
**Ver:** main.py. **E se:** como rodar? uvicorn main:app.

### 6. O que é APIRouter?
**Falar:** um agrupador de rotas.
**Entender:** cada assunto fica em um arquivo, com prefixo e tag próprios.
**Ver:** evento_router = APIRouter(prefix="/eventos", tags=["Eventos"]). **E se:** para que serve o prefix? Evita repetir /eventos em cada rota.

### 7. Para que serve include_router?
**Falar:** para registrar as rotas do arquivo no app.
**Entender:** sem ele as rotas existem no código mas respondem 404.
**Ver:** main.py: app.include_router(evento_router). **E se:** e se remover? As rotas somem do /docs.

### 8. O que é SQLAlchemy?
**Falar:** biblioteca que liga Python ao banco.
**Entender:** escrevemos classes e consultas em Python e ela gera o SQL.
**Ver:** database.py. **E se:** troca de banco muda o código? Quase nada: só a DATABASE_URL.

### 9. O que é ORM?
**Falar:** mapeamento de objetos para tabelas.
**Entender:** uma classe vira tabela, um objeto vira linha.
**Ver:** class Evento(Base). **E se:** o que é Base? A classe mãe que registra as tabelas.

### 10. Qual a função de models.py?
**Falar:** descreve as tabelas.
**Entender:** colunas, tipos, chaves, restrições e relacionamentos.
**Ver:** models.py. **E se:** quem cria as tabelas? O Alembic.

### 11. Qual a função de schemas.py?
**Falar:** define o que entra e o que sai da API.
**Entender:** o Pydantic confere tipos e limites antes de a rota rodar.
**Ver:** schemas.py. **E se:** o que acontece se errar? 422.

### 12. Diferença entre model e schema?
**Falar:** model é o banco; schema é o JSON.
**Entender:** o model Usuario tem senha_hash; o schema UsuarioResposta não tem.
**Ver:** models.py e schemas.py. **E se:** por que separar? Segurança e controle.

### 13. O que é Pydantic?
**Falar:** biblioteca de validação por tipos.
**Entender:** capacidade: int com mínimo 1 recusa "abc" e -5.
**Ver:** schemas.EventoCriar. **E se:** e e-mail? Há um validador próprio.

### 14. Para que serve o BaseModel?
**Falar:** é a base de todo schema.
**Entender:** quem herda dele ganha validação e conversão para JSON.
**Ver:** class Entrada(BaseModel). **E se:** o que é extra="forbid"? Recusa campo desconhecido.

### 15. O que é chave primária?
**Falar:** identificador único de cada linha.
**Entender:** o id é gerado pelo banco.
**Ver:** id = Column(Integer, primary_key=True). **E se:** por que o schema de entrada não tem id? Porque o servidor gera.

### 16. O que é chave estrangeira?
**Falar:** coluna que aponta para a chave primária de outra tabela.
**Entender:** ingressos.evento_id aponta para eventos.id.
**Ver:** models.Ingresso. **E se:** posso gravar um evento_id inexistente? O banco recusa.

### 17. O que é ForeignKey?
**Falar:** a declaração dessa ligação no SQLAlchemy.
**Entender:** ForeignKey("eventos.id") cria a restrição no banco.
**Ver:** evento_id = Column(Integer, ForeignKey("eventos.id")). **E se:** e no SQLite? Ligamos PRAGMA foreign_keys.

### 18. Para que serve relationship?
**Falar:** navegar entre objetos.
**Entender:** ingresso.evento.nome sem escrever JOIN.
**Ver:** relationship("Evento", back_populates="ingressos"). **E se:** o que é back_populates? Mantém os dois lados ligados.

### 19. O que é relacionamento 1:N?
**Falar:** um registro ligado a vários.
**Entender:** um evento tem muitos ingressos; cada ingresso tem um só evento.
**Ver:** models.Evento. **E se:** há N:N? Eventos e participantes se ligam por meio de ingressos.

### 20. Por que existem eventos, participantes e ingressos?
**Falar:** são três coisas diferentes do mundo real.
**Entender:** separadas, não repetimos nome e e-mail a cada compra.
**Ver:** models.py. **E se:** e usuarios? É o login.

### 21. E se a tabela ingressos não existisse?
**Falar:** não saberíamos quem vai a qual evento.
**Entender:** sem código, sem controle de entrada nem histórico.
**Ver:** models.Ingresso. **E se:** daria para pôr um campo no evento? Só guardaria uma pessoa.

---

## Nível intermediário

### 22. O que é get_db?
**Falar:** dependência que abre e fecha a sessão do banco.
**Entender:** uma sessão por requisição.
**Ver:**
{{trecho:dependencies.py:get_db}}
**E se:** o professor chamou de get_db; no exemplo da pizzaria era pegar_sessao: é a mesma ideia.

### 23. Para que serve Depends?
**Falar:** pede ao FastAPI que entregue algo pronto à rota.
**Entender:** usamos para sessão, usuário logado e permissão.
**Ver:** session: Annotated[Session, Depends(get_db)]. **E se:** uma dependência pode usar outra? Sim: exigir_admin usa usuario_logado.

### 24. O que acontece sem Depends(get_db)?
**Falar:** a rota não recebe a sessão.
**Entender:** o FastAPI tentaria tratar session como parâmetro da requisição e a aplicação falharia ao subir.
**Ver:** qualquer rota. **E se:** poderia criar a sessão dentro da rota? Poderia, mas repetiria código e arriscaria não fechar.

### 25. Para que serve yield?
**Falar:** entrega a sessão e volta depois.
**Entender:** o que vem após o yield roda quando a resposta termina.
**Ver:** get_db. **E se:** com return? O finally fecharia antes de a rota usar.

### 26. Por que fechar a sessão?
**Falar:** para devolver a conexão.
**Entender:** conexões abertas se esgotam e a API trava.
**Ver:** session.close() no finally. **E se:** e se der erro na rota? O finally roda mesmo assim.

### 27. O que faz db.add()?
**Falar:** marca um objeto para ser inserido. No projeto a variável chama session.
**Entender:** ainda não gravou de vez.
**Ver:** session.add(ingresso). **E se:** quando grava? No commit.

### 28. O que faz db.commit()?
**Falar:** grava a transação.
**Entender:** tudo o que foi feito passa a valer junto.
**Ver:** ingresso_service.vender. **E se:** o que é transação? Um bloco que vale inteiro ou não vale.

### 29. O que faz db.refresh()?
**Falar:** recarrega o objeto do banco.
**Entender:** aqui quase não precisamos chamar: o SQLAlchemy recarrega sozinho quando lemos o objeto após o commit.
**Ver:** retorno de criar_evento. **E se:** quando seria útil? Se o banco mudasse o valor por conta própria.

### 30. O que faz db.rollback()?
**Falar:** desfaz o que não foi confirmado.
**Entender:** se o ingresso falhar, a vaga reservada volta.
**Ver:** session.rollback() em vender. **E se:** sem rollback? A sessão fica com erro pendente.

### 31. E sem commit?
**Falar:** nada é gravado.
**Entender:** ao fechar a sessão, as mudanças são descartadas.
**Ver:** criar_evento. **E se:** a resposta viria certa? Poderia parecer certa, mas o dado não estaria no banco.

### 32. O que faz db.query()?
**Falar:** monta uma consulta (SELECT).
**Entender:** session.query(Evento) busca na tabela eventos.
**Ver:** listar_eventos. **E se:** quando o SQL roda? No all, first ou ao percorrer.

### 33. Para que serve filter()?
**Falar:** é o WHERE.
**Entender:** filter(Usuario.email == email).
**Ver:** security.autenticar_usuario. **E se:** vários filtros? São unidos com E.

### 34. O que first() retorna sem registro?
**Falar:** None.
**Entender:** por isso testamos if not usuario.
**Ver:** autenticar_usuario. **E se:** e all()? Lista vazia.

### 35. Diferença entre GET e POST?
**Falar:** GET lê; POST cria.
**Entender:** GET não tem corpo e não deve alterar dados.
**Ver:** GET e POST /eventos. **E se:** posso repetir um GET? Sim, sem efeito.

### 36. Diferença entre PUT e PATCH?
**Falar:** PUT troca o registro inteiro; PATCH só parte.
**Entender:** usamos PATCH com exclude_unset: só muda o que veio.
**Ver:** alterar_evento. **E se:** e se não enviar nada? Nada muda.

### 37. O que é CRUD?
**Falar:** criar, ler, atualizar e remover.
**Entender:** POST, GET, PATCH, DELETE.
**Ver:** evento_routes.py. **E se:** nas três tabelas? Sim.

### 38. Diferença entre 200 e 201?
**Falar:** 200 deu certo; 201 criou.
**Entender:** definimos status_code=201 nas rotas de criação.
**Ver:** criar_evento. **E se:** e 204? Deu certo, sem conteúdo.

### 39. Quando retorna 400?
**Falar:** regra de negócio violada.
**Entender:** lotado, encerrado, ingresso já usado.
**Ver:** vender e alterar_se_valido. **E se:** e 409? Conflito: e-mail ou ingresso repetido.

### 40. Quando retorna 404?
**Falar:** registro não encontrado.
**Entender:** também quando o ingresso é de outra pessoa, para não revelar que existe.
**Ver:** buscar_do_usuario. **E se:** e 403? Sem permissão.

### 41. Quando retorna 422?
**Falar:** dados inválidos.
**Entender:** o Pydantic recusa antes da rota.
**Ver:** schemas.py. **E se:** campo "admin": true? 422.

### 42. O que é JWT?
**Falar:** um token assinado que identifica o usuário.
**Entender:** três partes: cabeçalho, dados e assinatura.
**Ver:**
{{trecho:security.py:criar_token}}
**E se:** posso ler o conteúdo? Sim, não é criptografado.

### 43. Como o login funciona?
**Falar:** confere e-mail e senha e devolve o token.
**Entender:** o site envia o token no cabeçalho Authorization.
**Ver:** auth_routes.login. **E se:** erro? 401 com a mesma mensagem para e-mail ou senha.

### 44. Por que não guardar a senha em texto?
**Falar:** se o banco vazar, as senhas não aparecem.
**Entender:** guardamos só o hash.
**Ver:** senha_hash. **E se:** dá para recuperar a senha? Não, só redefinir.

### 45. Qual a função do bcrypt?
**Falar:** gerar e conferir o hash.
**Entender:** é lento de propósito e usa sal, dificultando ataques.
**Ver:** bcrypt_context. **E se:** limite? 72 bytes.

---

## Nível avançado

### 46. Diferença entre hash e criptografia?
**Falar:** hash não volta; criptografia volta com a chave.
**Entender:** senha usa hash.
**Ver:** security.py. **E se:** o JWT é o quê? Assinado.

### 47. Para que serve a SECRET_KEY?
**Falar:** assina os tokens.
**Entender:** sem ela ninguém fabrica um token válido. Fica no .env.
**Ver:** security.py recusa chave curta. **E se:** se trocar? Todos precisam entrar de novo.

### 48. O que acontece quando o token expira?
**Falar:** a API responde 401.
**Entender:** o site limpa a sessão e pede login.
**Ver:** ler_token. **E se:** quanto dura? 30 minutos.

### 49. O que é SQLite?
**Falar:** banco em um arquivo, sem servidor.
**Entender:** ideal para o computador e o trabalho acadêmico.
**Ver:** sqlite:///./banco.db. **E se:** limitação? Uma escrita por vez.

### 50. SQLite e PostgreSQL?
**Falar:** arquivo local contra servidor de banco.
**Entender:** PostgreSQL atende muitos acessos simultâneos pela rede.
**Ver:** config.normalizar_url. **E se:** o código muda? Só a URL.

### 51. Por que Supabase?
**Falar:** oferece PostgreSQL pronto na nuvem.
**Entender:** usamos só o banco; a autenticação é a nossa API.
**Ver:** docs/publicacao.md. **E se:** o site fala com o Supabase? Não.

### 52. Qual a função do Alembic?
**Falar:** controlar a estrutura do banco por versões.
**Entender:** cada mudança vira um arquivo de migração.
**Ver:** alembic/versions/0001_inicial.py. **E se:** por que não create_all? Ele não altera tabela existente.

### 53. O que é uma migration?
**Falar:** um passo de mudança do banco.
**Entender:** upgrade aplica, downgrade desfaz.
**Ver:** alembic upgrade head. **E se:** o que é head? A versão mais nova.

### 54. Como o frontend se comunica com o backend?
**Falar:** com fetch, trocando JSON.
**Entender:** tudo passa por assets/api.js.
**Ver:** frontend/assets/api.js. **E se:** e o token? Vai no cabeçalho.

### 55. Por que o frontend não acessa o banco?
**Falar:** exporia a senha do banco.
**Entender:** qualquer visitante lê o JavaScript; as regras precisam ficar no servidor.
**Ver:** config.py. **E se:** bloquear o botão basta? Não: dá para chamar a API direto.

### 56. O que é CORS?
**Falar:** regra do navegador sobre quem pode chamar a API.
**Entender:** só os endereços listados em CORS_ORIGINS.
**Ver:** main.py. **E se:** CORS protege a API? Não substitui login.

### 57. Como evitam vender acima da capacidade?
**Falar:** um UPDATE que só soma se vendidos for menor que a capacidade.
**Entender:** rowcount 0 significa que lotou ou o evento não vende.
**Ver:** ingresso_service.vender. **E se:** por que não contar antes? Duas pessoas passariam pela contagem.

### 58. Como impedem usar o ingresso duas vezes?
**Falar:** o UPDATE só marca se utilizado ainda for falso.
**Entender:** na segunda vez, rowcount é 0 e vem 400.
**Ver:** alterar_se_valido. **E se:** e cancelado? Mesma condição bloqueia.

### 59. E duas compras simultâneas da última vaga?
**Falar:** só uma passa.
**Entender:** o banco trava a linha do evento durante o UPDATE; a outra reavalia a condição e não encontra vaga.
**Ver:** vender. **E se:** testaram? Sim, com threads nos testes.

### 60. Explique o fluxo completo de uma compra.
**Falar:** clique, fetch, FastAPI, validação, sessão, token, regra, commit, resposta.
**Entender:** api.js envia POST /eventos/{id}/ingressos; get_db abre a sessão; usuario_logado confere o token; comprar escolhe o participante; vender reserva e grava; IngressoResposta devolve o JSON com 201; a sessão fecha.
**Ver:** ingresso_routes.comprar. **E se:** onde entra o preço? Copiado do evento no banco.

### 61. Qual a função do GitHub?
**Falar:** guardar o código e o histórico.
**Entender:** cada commit registra uma mudança.
**Ver:** o repositório. **E se:** o .env vai junto? Não, está no .gitignore.

### 62. Qual a função do Netlify?
**Falar:** hospedar arquivos do site.
**Entender:** não executa FastAPI; é opcional no nosso projeto.
**Ver:** netlify.toml. **E se:** então quem roda a API? O Render.

### 63. Onde o FastAPI está hospedado?
**Falar:** no Render, em https://ingresso-facil.onrender.com; localmente, no próprio computador.
**Entender:** o Render executa o Uvicorn e o banco fica no Supabase.
**Ver:** render.yaml. **E se:** por que não carregou na hora? No plano gratuito o serviço dorme.

### 64. Como diferencia admin de usuário comum?
**Falar:** pelo campo admin, lido do banco.
**Entender:** ninguém se torna admin pela API.
**Ver:**
{{trecho:dependencies.py:exigir_admin}}
**E se:** como nasce o admin? Pelo seed.py, com ADMIN_EMAIL e ADMIN_PASSWORD.

### 65. Como executar usando só SQLite?
**Falar:** duplo clique em RODAR.bat.
**Entender:** ele instala, roda as migrations, carrega os dados e liga o servidor.
**Ver:** RODAR.bat. **E se:** à mão? pip install, alembic upgrade head, python seed.py, uvicorn main:app.

---

## Alterações ao vivo

Os comandos rodam dentro da pasta backend. Para testar: reinicie o servidor e use /docs.

| Pedido | Onde alterar | Migration? | Resultado esperado |
|---|---|---|---|
| Campo novo em eventos (ex.: categoria) | models.Evento (Column e __init__), schemas EventoCriar, EventoAlterar, EventoResposta | Sim | Campo aparece no JSON |
| Telefone obrigatório no participante | schemas.ParticipanteCriar: telefone: Telefone | Não | POST sem telefone dá 422 |
| Validação nova (nome com 3 letras) | schemas.Nome: min_length=3 | Não | "ab" dá 422 |
| Limite máximo de capacidade | schemas.Capacidade: le=500 | Não | 501 dá 422 |
| Rota GET nova | evento_routes: @evento_router.get("/ativos/lista") com filter(Evento.ativo == True) | Não | 200 com lista |
| Rota POST nova | router: função com schema, session.add e commit, status_code=201 | Se houver tabela nova | 201 |
| Mudar resposta HTTP | HTTPException(409, ...) no lugar de 400 em vender (lotado) | Não | 409 ao lotar |
| Relacionamento novo | ForeignKey na tabela filha e relationship nos dois models | Sim | Objeto navegável |
| Criar migration | alembic revision --autogenerate -m "categoria"; alembic upgrade head | É a própria | Arquivo em alembic/versions |
| Tempo do token | .env: ACCESS_TOKEN_EXPIRE_MINUTES=60 | Não | Token dura 1 hora |
| Filtrar eventos por nome | listar_eventos(nome: str = ""), filter(Evento.nome.contains(nome)) | Não | /eventos?nome=show |
| Não permitir cancelar no dia do evento | ingresso_service.cancelar: se ingresso.evento.data <= hoje(), HTTPException(400) | Não | 400 no dia |

**Atenção:** em campo novo obrigatório numa tabela com dados, use nullable=True ou server_default, ou a migration falha.

---

## Roteiro de 10 a 15 minutos

| Min | Quem | Mostrar |
|---|---|---|
| 0-2 | Karine | Tema, problema, solução, tecnologias e arquitetura |
| 2-5 | Davi | Tabelas, chaves, relacionamentos e models.py |
| 5-8 | Anna Luiza | main.py, routers, schemas, get_db, login com bcrypt e JWT |
| 8-12 | Guilherme | Demonstração: login admin, criar evento, comprar, lotar, validar entrada, Swagger |
| 12-14 | Todos | Banco, testes e conclusão |

**Demonstração do evento lotado:** use "Encontro de Estudantes" (2 vagas): emita para Ana e Bruno; para Carla o sistema recusa.

**Validar entrada:** marque o ingresso como usado e tente de novo: o sistema recusa.

## Roteiro de 5 minutos

| Min | Mostrar |
|---|---|
| 0-1 | Problema e solução |
| 1-2 | Quatro tabelas e relacionamentos |
| 2-4 | Compra, lotação e entrada no site |
| 4-5 | Swagger e a função vender |

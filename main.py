from datetime import date
from decimal import Decimal
from pathlib import Path
import os,re
import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI,HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field,field_validator
from typing import Literal
app=FastAPI(title=os.environ.get("APP_TITLE","Banco academico"),version="2.0")
BASE=Path(__file__).resolve().parent
def conn():
    return psycopg.connect(os.environ["DATABASE_URL"],row_factory=dict_row,connect_timeout=5)
def query(statement,params=(),one=False):
    try:
        with conn() as c:
            with c.cursor() as cur:
                cur.execute(statement,params or None)
                if not cur.description:return None
                return cur.fetchone() if one else cur.fetchall()
    except (psycopg.errors.SerializationFailure, psycopg.errors.DeadlockDetected):
        raise HTTPException(409,"Conflito temporario; tente novamente")
    except psycopg.errors.UniqueViolation:
        raise HTTPException(409,"Registro duplicado ou ingresso ja utilizado")
    except psycopg.errors.ForeignKeyViolation:
        raise HTTPException(409,"Referencia inexistente ou registro vinculado")
    except psycopg.errors.CheckViolation:
        raise HTTPException(409,"Regra de integridade violada (capacidade, valor ou formato)")
    except psycopg.OperationalError:
        raise HTTPException(503,"Banco temporariamente indisponivel")
    except psycopg.Error:
        raise HTTPException(400,"Operacao invalida")
def required(row):
    if row is None:raise HTTPException(404,"Registro nao encontrado")
    return row
class Person(BaseModel):
    nome:str=Field(min_length=2,max_length=120)
    email:str=Field(min_length=3,max_length=255)
    @field_validator("nome")
    @classmethod
    def valid_name(cls,v):
        v=v.strip()
        if len(v)<2:raise ValueError("Nome muito curto")
        return v
    @field_validator("email")
    @classmethod
    def valid_email(cls,v):
        v=v.strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",v):raise ValueError("Email invalido")
        return v
@app.get("/api/status")
def status():
    return {"status":"ok","database":query("SELECT version() AS versao",one=True)["versao"]}
# Only predefined SELECT statements, no SQL received from the client.
queries=[]
for part in (BASE/"05_consultas.sql").read_text(encoding="utf-8").split(";"):
    part=part.strip()
    if not part:continue
    lines=part.splitlines()
    title=next((x[2:].strip() for x in lines if x.strip().startswith("--")),"Consulta complementar")
    stmt="\n".join(x for x in lines if not x.strip().startswith("--")).strip()
    if stmt:queries.append((title,stmt))
@app.get("/api/consultas")
def list_queries():return [{"id":i+1,"pergunta":q[0],"sql":q[1]} for i,q in enumerate(queries)]
@app.get("/api/consultas/{qid}")
def execute_query(qid:int):
    if not 1<=qid<=len(queries):raise HTTPException(404,"Consulta inexistente")
    return {"pergunta":queries[qid-1][0],"sql":queries[qid-1][1],"resultado":query(queries[qid-1][1])}

class Event(BaseModel):
    nome:str=Field(min_length=2,max_length=120)
    data:date
    capacidade:int=Field(gt=0,le=100000)
    categoria_id:int=Field(default=1,gt=0)
    local_id:int=Field(default=1,gt=0)
class Ticket(BaseModel):
    participante_id:int=Field(gt=0)
    lote_id:int|None=Field(default=None,gt=0)
@app.get("/api/eventos/")
def events():return query("SELECT * FROM eventos ORDER BY id")
@app.post("/api/eventos/",status_code=201)
def create_event(x:Event):
    return query("INSERT INTO eventos(nome,data,capacidade,categoria_id,local_id) VALUES(%s,%s,%s,%s,%s) RETURNING *",(x.nome.strip(),x.data,x.capacidade,x.categoria_id,x.local_id),True)
@app.get("/api/participantes/")
def participants():return query("SELECT * FROM participantes ORDER BY id")
@app.post("/api/participantes/",status_code=201)
def create_person(x:Person):
    return query("INSERT INTO participantes(nome,email) VALUES(%s,%s) RETURNING *",(x.nome,x.email),True)
@app.get("/api/ingressos/")
def tickets():return query("SELECT * FROM vw_ingressos ORDER BY id")
@app.post("/api/ingressos/evento/{event_id}",status_code=201)
def issue(event_id:int,x:Ticket):
    # One INSERT and price read in one transaction; database trigger protects capacity.
    row=query("""INSERT INTO ingressos(evento_id,participante_id,lote_id,valor)
      SELECT %s,%s,l.id,l.preco FROM lotes l WHERE l.evento_id=%s AND
      ((%s::int IS NULL AND l.nome='Geral') OR l.id=%s)
      RETURNING *,false AS utilizado""",(event_id,x.participante_id,event_id,x.lote_id,x.lote_id),True)
    return required(row)
@app.patch("/api/ingressos/{ticket_id}/usar")
def checkin(ticket_id:int):
    return query("INSERT INTO checkins(ingresso_id) VALUES(%s) RETURNING ingresso_id,registrado_em,true AS utilizado",(ticket_id,),True)
@app.get("/api/indicadores")
def metrics():return query("SELECT * FROM vw_eventos ORDER BY id")
# Whitelist: identifiers are fixed in code; values always parameterized.
resources={
 "categorias_evento":("nome","pai_id"),
 "locais":("nome","rua","numero","bairro","cidade","capacidade"),
 "organizadores":("nome","email"),
 "evento_organizador":("evento_id","organizador_id","papel"),
 "lotes":("evento_id","id","nome","preco"),
 "telefones":("participante_id","telefone"),
 "pagamentos":("ingresso_id","forma","valor"),
 "parcelas":("pagamento_id","numero","valor","vencimento","pago")
}
@app.get("/api/cadastros/{name}")
def records(name:str):
    if name not in resources:raise HTTPException(404,"Cadastro inexistente")
    return query("SELECT * FROM "+name+" LIMIT 500")
@app.post("/api/cadastros/{name}",status_code=201)
def add_record(name:str,body:dict):
    if name not in resources:raise HTTPException(404,"Cadastro inexistente")
    cols=resources[name]
    if set(body)-set(cols) or not body:raise HTTPException(422,"Campos invalidos")
    cols=[c for c in cols if c in body]
    if any(isinstance(body[c],(dict,list)) for c in cols):raise HTTPException(422,"Valor invalido")
    return query("INSERT INTO "+name+"("+",".join(cols)+") VALUES("+",".join(["%s"]*len(cols))+") RETURNING *",tuple(body[c] for c in cols),True)

app.mount("/",StaticFiles(directory=BASE/"site",html=True),name="site")

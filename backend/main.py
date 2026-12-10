"""Ponto de partida: uvicorn main:app --reload"""
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from auth_routes import auth_router
from config import CORS_ORIGINS
from dependencies import get_db
from evento_routes import evento_router
from ingresso_routes import ingresso_router
from participante_routes import participante_router

app = FastAPI(title="Ingresso Fácil", description="Projeto acadêmico: venda de ingressos (sem pagamento).")

# Só os endereços listados podem chamar a API pelo navegador
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"],
                   allow_headers=["Authorization", "Content-Type"])

app.include_router(auth_router)
app.include_router(evento_router)
app.include_router(participante_router)
app.include_router(ingresso_router)


@app.exception_handler(RequestValidationError)
def erro_de_validacao(request: Request, erro: RequestValidationError):
    # Informa os campos com problema, sem devolver o que foi digitado
    campos = sorted({".".join(str(p) for p in e["loc"][1:]) or "corpo" for e in erro.errors()})
    return JSONResponse(status_code=422, content={"detail": "Dados inválidos: " + ", ".join(campos)})


@app.get("/saude", tags=["Saúde"])
def saude(session: Annotated[Session, Depends(get_db)]):
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Banco de dados indisponível")
    return {"status": "ok"}


# Por último, para não esconder as rotas da API: serve o site na raiz
FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")

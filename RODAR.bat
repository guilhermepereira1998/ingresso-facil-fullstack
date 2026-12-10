@echo off
rem Ingresso Facil: prepara e executa o projeto com SQLite. Requisito: Python 3.12 ou 3.13.
cd /d "%~dp0backend"

if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv 2>nul || py -3.13 -m venv .venv 2>nul || python -m venv .venv || goto falha
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -q -r requirements.txt || goto falha

if exist ".env" goto banco
echo.
"%PY%" criar_env.py || goto falha

:banco
"%PY%" -m alembic upgrade head || goto falha
"%PY%" seed.py || goto falha

echo.
echo Site:    http://127.0.0.1:8000
echo Swagger: http://127.0.0.1:8000/docs
echo Para encerrar, feche esta janela.
start "" /min cmd /c "timeout /t 3 >nul & start http://127.0.0.1:8000"
"%PY%" -m uvicorn main:app --host 127.0.0.1 --port 8000
goto fim

:falha
echo.
echo FALHOU. Copie a mensagem acima e envie para analise.
:fim
pause

from fastapi.testclient import TestClient
from main import app
c=TestClient(app)
def test_status():assert c.get("/api/status").status_code==200
def test_invalid_query():assert c.get("/api/consultas/999").status_code==404
def test_all_queries():
    qs=c.get("/api/consultas").json()
    for q in qs:
        r=c.get("/api/consultas/"+str(q["id"]))
        assert r.status_code==200,(q,r.text)
def test_html():assert c.get("/").status_code==200
def test_metrics():assert c.get("/api/indicadores").status_code==200

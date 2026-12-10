import pytest
from pydantic import ValidationError
from main import Person, queries
@pytest.mark.parametrize("email",["a","a@","@b.com","a b@c.com","a@b","a@b."])
def test_invalid_email(email):
    with pytest.raises(ValidationError):Person(nome="Teste",email=email)
@pytest.mark.parametrize("name",[""," ","a","  a  ","x"*121])
def test_invalid_name(name):
    with pytest.raises(ValidationError):Person(nome=name,email="qa@example.test")
def test_normalization():
    p=Person(nome="  Teste  ",email=" QA@EXAMPLE.TEST ")
    assert p.nome=="Teste" and p.email=="qa@example.test"
def test_only_predefined_queries():
    assert len(queries)>=15 and all(s.upper().startswith("SELECT") for _,s in queries)

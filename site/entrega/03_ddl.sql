CREATE DATABASE ingresso_facil;
-- Reconecte ao banco ingresso_facil no DBeaver.
CREATE TABLE categorias_evento(id SERIAL PRIMARY KEY,nome VARCHAR(100) NOT NULL UNIQUE,pai_id INT REFERENCES categorias_evento(id) ON DELETE SET NULL,CHECK(pai_id IS DISTINCT FROM id));
CREATE TABLE locais(id SERIAL PRIMARY KEY,nome VARCHAR(120) NOT NULL UNIQUE,rua VARCHAR(120) NOT NULL,numero VARCHAR(10) NOT NULL,bairro VARCHAR(80) NOT NULL,cidade VARCHAR(80) NOT NULL,capacidade INT NOT NULL CHECK(capacidade>0));
CREATE TABLE eventos(id SERIAL PRIMARY KEY,nome VARCHAR(120) NOT NULL CHECK(length(btrim(nome))>=2),data DATE NOT NULL,capacidade INT NOT NULL CHECK(capacidade>0),categoria_id INT NOT NULL DEFAULT 1 REFERENCES categorias_evento(id) ON DELETE RESTRICT,local_id INT NOT NULL DEFAULT 1 REFERENCES locais(id) ON DELETE RESTRICT);
CREATE TABLE participantes(id SERIAL PRIMARY KEY,nome VARCHAR(120) NOT NULL CHECK(length(btrim(nome))>=2),email VARCHAR(255) NOT NULL UNIQUE);
CREATE TABLE telefones(participante_id INT REFERENCES participantes(id) ON DELETE CASCADE,telefone VARCHAR(20),PRIMARY KEY(participante_id,telefone));
CREATE TABLE organizadores(id SERIAL PRIMARY KEY,nome VARCHAR(120) NOT NULL,email VARCHAR(255) NOT NULL UNIQUE);
CREATE TABLE evento_organizador(evento_id INT REFERENCES eventos(id) ON DELETE CASCADE,organizador_id INT REFERENCES organizadores(id) ON DELETE RESTRICT,papel VARCHAR(80) NOT NULL DEFAULT 'Organizador',PRIMARY KEY(evento_id,organizador_id));
CREATE TABLE lotes(id INT NOT NULL CHECK(id>0),evento_id INT NOT NULL REFERENCES eventos(id) ON DELETE CASCADE,nome VARCHAR(100) NOT NULL,preco DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK(preco>=0),PRIMARY KEY(evento_id,id),UNIQUE(evento_id,nome));
CREATE TABLE ingressos(id SERIAL PRIMARY KEY,evento_id INT NOT NULL REFERENCES eventos(id) ON DELETE RESTRICT,participante_id INT NOT NULL REFERENCES participantes(id) ON DELETE RESTRICT,lote_id INT NOT NULL,codigo UUID NOT NULL UNIQUE DEFAULT gen_random_uuid(),valor DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK(valor>=0),UNIQUE(evento_id,participante_id),FOREIGN KEY(evento_id,lote_id) REFERENCES lotes(evento_id,id) ON DELETE RESTRICT);
CREATE TABLE checkins(ingresso_id INT PRIMARY KEY REFERENCES ingressos(id) ON DELETE CASCADE,registrado_em TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE pagamentos(id SERIAL PRIMARY KEY,ingresso_id INT NOT NULL UNIQUE REFERENCES ingressos(id) ON DELETE RESTRICT,forma VARCHAR(20) NOT NULL CHECK(forma IN ('PIX','CARTAO','DINHEIRO','GRATUITO')),valor DECIMAL(10,2) NOT NULL CHECK(valor>=0),pago_em TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE parcelas(pagamento_id INT REFERENCES pagamentos(id) ON DELETE CASCADE,numero INT CHECK(numero>0),valor DECIMAL(10,2) NOT NULL CHECK(valor>=0),vencimento DATE NOT NULL,pago BOOLEAN NOT NULL DEFAULT false,PRIMARY KEY(pagamento_id,numero));
ALTER TABLE participantes ADD CONSTRAINT ck_email CHECK(email=lower(email) AND position('@' in email)>1);
CREATE INDEX idx_eventos_data ON eventos(data);
CREATE INDEX idx_ingressos_participante ON ingressos(participante_id);
CREATE FUNCTION lote_inicial() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN INSERT INTO lotes(evento_id,id,nome) VALUES(NEW.id,1,'Geral'); RETURN NEW; END $$;
CREATE TRIGGER trg_lote_inicial AFTER INSERT ON eventos FOR EACH ROW EXECUTE FUNCTION lote_inicial();
CREATE FUNCTION validar_evento() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF NEW.capacidade>(SELECT capacidade FROM locais WHERE id=NEW.local_id) THEN RAISE EXCEPTION 'Capacidade supera local' USING ERRCODE='23514'; END IF;
 IF TG_OP='UPDATE' AND NEW.capacidade<(SELECT count(*) FROM ingressos WHERE evento_id=NEW.id) THEN RAISE EXCEPTION 'Capacidade menor que vendas' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_evento BEFORE INSERT OR UPDATE ON eventos FOR EACH ROW EXECUTE FUNCTION validar_evento();
CREATE FUNCTION validar_ingresso() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE limite INT;
BEGIN
 IF TG_OP='UPDATE' AND NEW.evento_id<>OLD.evento_id THEN RAISE EXCEPTION 'Evento imutavel' USING ERRCODE='23514'; END IF;
 UPDATE eventos SET capacidade=capacidade WHERE id=NEW.evento_id RETURNING capacidade INTO limite;
 IF NOT FOUND THEN RETURN NEW; END IF;
 IF (SELECT count(*) FROM ingressos WHERE evento_id=NEW.evento_id AND (TG_OP='INSERT' OR id<>NEW.id))>=limite THEN RAISE EXCEPTION 'Evento lotado' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_ingresso BEFORE INSERT OR UPDATE ON ingressos FOR EACH ROW EXECUTE FUNCTION validar_ingresso();
CREATE VIEW vw_ingressos AS SELECT i.*, c.ingresso_id IS NOT NULL utilizado FROM ingressos i LEFT JOIN checkins c ON c.ingresso_id=i.id;
CREATE VIEW vw_eventos AS SELECT e.id,e.nome,e.data,e.capacidade,count(i.id) vendidos,e.capacidade-count(i.id) disponiveis,count(c.ingresso_id) utilizados,coalesce(sum(i.valor),0) faturamento FROM eventos e LEFT JOIN ingressos i ON i.evento_id=e.id LEFT JOIN checkins c ON c.ingresso_id=i.id GROUP BY e.id;

-- 0003 - protecao de capacidade
-- Keep event capacity consistent with the venue even under concurrent writes.
CREATE FUNCTION proteger_capacidade_local() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF EXISTS(SELECT 1 FROM eventos WHERE local_id=NEW.id AND capacidade>NEW.capacidade) THEN
 RAISE EXCEPTION 'Capacidade menor que evento vinculado' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER trg_capacidade_local BEFORE UPDATE OF capacidade ON locais
 FOR EACH ROW WHEN (OLD.capacidade IS DISTINCT FROM NEW.capacidade) EXECUTE FUNCTION proteger_capacidade_local();
CREATE OR REPLACE FUNCTION validar_evento() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE limite INT;
BEGIN
 UPDATE locais SET capacidade=capacidade WHERE id=NEW.local_id RETURNING capacidade INTO limite;
 IF NEW.capacidade>limite THEN RAISE EXCEPTION 'Capacidade supera local' USING ERRCODE='23514'; END IF;
 IF TG_OP='UPDATE' AND NEW.capacidade<(SELECT count(*) FROM ingressos WHERE evento_id=NEW.id) THEN RAISE EXCEPTION 'Capacidade menor que vendas' USING ERRCODE='23514'; END IF;
 RETURN NEW;
END $$;
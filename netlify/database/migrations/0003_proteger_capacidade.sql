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
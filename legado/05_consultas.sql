-- 01 Eventos proximos?
SELECT DISTINCT nome,data FROM eventos WHERE data BETWEEN current_date AND current_date+90 ORDER BY data LIMIT 10;
-- 02 Categorias raiz?
SELECT nome FROM categorias_evento WHERE nome LIKE 'Categoria%' AND pai_id IS NULL AND id IN (1,3,4,5) ORDER BY nome;
-- 03 Quem comprou ingressos?
SELECT p.nome participante,e.nome evento,i.valor FROM ingressos i JOIN participantes p ON p.id=i.participante_id JOIN eventos e ON e.id=i.evento_id;
-- 04 Organizadores e locais?
SELECT e.nome,o.nome organizador,l.nome local,eo.papel FROM evento_organizador eo JOIN eventos e ON e.id=eo.evento_id JOIN organizadores o ON o.id=eo.organizador_id JOIN locais l ON l.id=e.local_id;
-- 05 Participantes sem ingresso?
SELECT p.nome FROM participantes p LEFT JOIN ingressos i ON i.participante_id=p.id WHERE i.id IS NULL;
-- 06 Ingressos e checkins?
SELECT i.id,c.registrado_em FROM ingressos i FULL OUTER JOIN checkins c ON c.ingresso_id=i.id;
-- 07 Categoria e pai?
SELECT a.nome,b.nome pai FROM categorias_evento a LEFT JOIN categorias_evento b ON b.id=a.pai_id;
-- 08 Eventos com vendas?
SELECT nome FROM eventos WHERE id IN(SELECT evento_id FROM ingressos);
-- 09 Eventos sem vendas?
SELECT nome FROM eventos e WHERE NOT EXISTS(SELECT 1 FROM ingressos i WHERE i.evento_id=e.id);
-- 10 Lote acima da media?
SELECT l.nome,l.preco FROM lotes l WHERE preco>(SELECT AVG(x.preco) FROM lotes x WHERE x.evento_id=l.evento_id);
-- 11 Media de vendas?
SELECT AVG(t.vendidos) FROM (SELECT evento_id,COUNT(*) vendidos FROM ingressos GROUP BY evento_id)t;
-- 12 Agregados financeiros?
SELECT evento_id,COUNT(*),SUM(valor),AVG(valor),MIN(valor),MAX(valor) FROM ingressos GROUP BY evento_id;
-- 13 Eventos com pelo menos dois ingressos?
SELECT evento_id,COUNT(*) FROM ingressos GROUP BY evento_id HAVING COUNT(*)>=2;
-- 14 Contatos?
SELECT email FROM participantes UNION SELECT email FROM organizadores;
-- 15 Ingressos e disponibilidade?
SELECT * FROM vw_ingressos WHERE NOT utilizado;
SELECT * FROM vw_eventos ORDER BY data;

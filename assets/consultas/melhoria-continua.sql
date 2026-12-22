-- Melhoria contínua: consultas do estudo "O chamado que volta todo mês"
-- Fabrício Futagawa · dados fictícios · somente leitura
-- Testadas em SQLite com a base do estudo (assets/dados/melhoria-continua-chamados.csv).
--
-- Tabela esperada, uma linha por chamado:
--   chamado (id, abertura, modulo, causa_id, causa, minutos, no_prazo)
--
-- No SQL Server, troque
--   datetime(c.abertura, '-30 days')   por  DATEADD(day, -30, c.abertura)
--   strftime('%Y-%m', r.abertura)      por  CONVERT(char(7), r.abertura, 126)
-- Essa versão não foi executada em SQL Server.

-- === 1. Quais chamados são repetidos?
-- Regra: a mesma causa já foi atendida nos 30 dias anteriores, em qualquer loja.
SELECT c.id
FROM chamado c
WHERE EXISTS (
    SELECT 1
    FROM chamado a
    WHERE a.causa_id = c.causa_id
      AND a.abertura <  c.abertura
      AND a.abertura >= datetime(c.abertura, '-30 days')
);

-- === 2. Quanto isso pesa por mês, e o SLA está escondendo o problema?
-- O SLA dos repetidos fica separado de propósito: eles são fáceis e puxam a média para cima.
WITH marcado AS (
    SELECT c.*,
           CASE WHEN EXISTS (
               SELECT 1 FROM chamado a
               WHERE a.causa_id = c.causa_id
                 AND a.abertura <  c.abertura
                 AND a.abertura >= datetime(c.abertura, '-30 days')
           ) THEN 1 ELSE 0 END AS repetido
    FROM chamado c
)
SELECT strftime('%Y-%m', r.abertura)                                   AS mes,
       COUNT(*)                                                        AS chamados,
       SUM(repetido)                                                   AS repetidos,
       ROUND(100.0 * SUM(repetido) / COUNT(*), 1)                      AS pct_repetidos,
       ROUND(SUM(CASE WHEN repetido = 1 THEN minutos END) / 60.0, 0)   AS horas_com_repetidos,
       ROUND(100.0 * AVG(no_prazo), 1)                                 AS sla_geral,
       ROUND(100.0 * AVG(CASE WHEN repetido = 1 THEN no_prazo END), 1) AS sla_repetidos,
       ROUND(100.0 * AVG(CASE WHEN repetido = 0 THEN no_prazo END), 1) AS sla_novos
FROM marcado r
GROUP BY strftime('%Y-%m', r.abertura)
ORDER BY mes;

-- === 3. Quais causas atacar primeiro?
-- Mostra quantidade e horas lado a lado, porque a ordem muda.
WITH marcado AS (
    SELECT c.*
    FROM chamado c
    WHERE c.abertura >= '2025-06-01' AND c.abertura < '2026-06-01'
      AND EXISTS (
          SELECT 1 FROM chamado a
          WHERE a.causa_id = c.causa_id
            AND a.abertura <  c.abertura
            AND a.abertura >= datetime(c.abertura, '-30 days')
      )
)
SELECT causa,
       COUNT(*)                                             AS repetidos,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)   AS pct,
       ROUND(SUM(minutos) / 60.0 / 12, 1)                   AS horas_por_mes,
       RANK() OVER (ORDER BY COUNT(*) DESC)                 AS ordem_por_quantidade,
       RANK() OVER (ORDER BY SUM(minutos) DESC)             AS ordem_por_horas
FROM marcado
GROUP BY causa
ORDER BY repetidos DESC;

-- === 4. Que causa passou do limite e precisa virar item no registro de melhorias?
-- Gatilho do passo 7: cinco ou mais chamados da mesma causa em 30 dias.
SELECT causa, COUNT(*) AS chamados_30_dias
FROM chamado
WHERE abertura >= datetime('2026-12-01', '-30 days')
  AND abertura <  '2026-12-01'
GROUP BY causa_id, causa
HAVING COUNT(*) >= 5
ORDER BY chamados_30_dias DESC;

-- Central de serviços de ERP | consultas de diagnóstico (somente leitura)
-- Esquema e dados fictícios. Testado em SQLite; ajuste nomes e tipos ao banco usado.

-- === ESQUEMA ===
CREATE TABLE fornecedor   (id INTEGER PRIMARY KEY, nome TEXT, cnpj TEXT, cadastrado_por TEXT);
CREATE TABLE produto      (id INTEGER PRIMARY KEY, codigo TEXT, descricao TEXT);
CREATE TABLE pedido       (id INTEGER PRIMARY KEY, fornecedor_id INT, produto_id INT, quantidade REAL, preco_unit REAL);
CREATE TABLE nota_entrada (id INTEGER PRIMARY KEY, pedido_id INT, numero TEXT, chave_acesso TEXT, quantidade REAL, preco_unit REAL);
CREATE TABLE recebimento  (id INTEGER PRIMARY KEY, nota_id INT, quantidade REAL);
CREATE TABLE titulo       (id INTEGER PRIMARY KEY, nota_id INT, valor REAL, vencimento TEXT, status TEXT, aprovado_por TEXT);
CREATE TABLE saldo_estoque(produto_id INT, quantidade REAL);
CREATE TABLE contagem     (produto_id INT, quantidade REAL);

-- === DADOS ===
INSERT INTO fornecedor VALUES (1,'Fornecedor A','00000000000100','maria'), (2,'Fornecedor B','00000000000200','joao');
INSERT INTO produto VALUES (1,'P001','Item em caixa com 12'), (2,'P002','Item unitário');
INSERT INTO pedido VALUES (1,1,1,120,5.00), (2,2,2,50,20.00), (3,1,2,10,20.00);
INSERT INTO nota_entrada VALUES (1,1,'101','CHAVE-101',120,5.00), (2,2,'202','CHAVE-202',50,22.00), (3,3,'303','CHAVE-303',10,20.00),
                                (4,3,'303','CHAVE-303',10,20.00);
INSERT INTO recebimento VALUES (1,1,108), (2,2,50);
INSERT INTO titulo VALUES (1,1,600.00,'2026-12-18','BLOQUEADO',NULL), (2,2,1100.00,'2026-12-15','BLOQUEADO',NULL),
                          (3,3,200.00,'2026-12-20','ABERTO','maria'), (4,3,200.00,'2026-12-20','ABERTO',NULL);
INSERT INTO saldo_estoque VALUES (1,120), (2,60);
INSERT INTO contagem VALUES (1,108), (2,60);

-- === CASO 1: estoque diferente do físico ===
SELECT p.codigo, p.descricao,
       s.quantidade AS saldo_erp, c.quantidade AS contagem,
       s.quantidade - c.quantidade AS diferenca
FROM produto p
JOIN saldo_estoque s ON s.produto_id = p.id
JOIN contagem c      ON c.produto_id = p.id
WHERE s.quantidade <> c.quantidade;

-- === CASO 2: nota lançada sem recebimento físico ===
SELECT n.numero, n.chave_acesso, n.quantidade
FROM nota_entrada n
LEFT JOIN recebimento r ON r.nota_id = n.id
WHERE r.id IS NULL;

-- === CASO 2: chave de acesso já lançada (nota em duplicidade) ===
SELECT chave_acesso, COUNT(*) AS lancamentos
FROM nota_entrada
GROUP BY chave_acesso
HAVING COUNT(*) > 1;

-- === CASO 3: conferência em três vias ===
SELECT n.numero,
       p.quantidade AS qtd_pedido, n.quantidade AS qtd_nota, COALESCE(SUM(r.quantidade), 0) AS qtd_recebida,
       p.preco_unit AS preco_pedido, n.preco_unit AS preco_nota
FROM nota_entrada n
JOIN pedido p           ON p.id = n.pedido_id
LEFT JOIN recebimento r ON r.nota_id = n.id
GROUP BY n.id, n.numero, p.quantidade, n.quantidade, p.preco_unit, n.preco_unit
HAVING n.quantidade <> COALESCE(SUM(r.quantidade), 0)
    OR n.quantidade > p.quantidade
    OR n.preco_unit <> p.preco_unit;

-- === CASO 3: título em duplicidade ===
SELECT nota_id, valor, vencimento, COUNT(*) AS titulos
FROM titulo
GROUP BY nota_id, valor, vencimento
HAVING COUNT(*) > 1;

-- === CONTROLE: quem cadastrou o fornecedor aprovou o pagamento ===
SELECT t.id AS titulo, f.nome, t.aprovado_por
FROM titulo t
JOIN nota_entrada n ON n.id = t.nota_id
JOIN pedido p       ON p.id = n.pedido_id
JOIN fornecedor f   ON f.id = p.fornecedor_id
WHERE t.aprovado_por = f.cadastrado_por;

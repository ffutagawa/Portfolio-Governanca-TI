"""Confere se o estudo de melhoria contínua está coerente de ponta a ponta.

    página  × dados     os números citados no texto são os calculados
    dados   × SQL       a consulta publicada marca os mesmos chamados
    BPMN                XML válido, fluxos ligados a elementos que existem
    planilha × página   prioridade, retorno e indicadores batem
    links               todo arquivo citado na página existe

Uso:
    python scripts/validar_melhoria_continua.py
"""

from __future__ import annotations

import csv
import html
import json
import re
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PAGINA = RAIZ / "melhoria-continua" / "index.html"
R = json.loads((RAIZ / "assets/dados/melhoria-continua-resultados.json").read_text(encoding="utf-8"))
with (RAIZ / "assets/dados/melhoria-continua-chamados.csv").open(encoding="utf-8-sig") as arq:
    CHAMADOS = list(csv.DictReader(arq))

falhas: list[str] = []
feitos = 0


def confere(condicao: bool, descricao: str) -> None:
    global feitos
    feitos += 1
    if not condicao:
        falhas.append(descricao)


def pct(v: float) -> str:
    return f"{100 * v:.0f}%"


def milhar(v: float) -> str:
    return f"{round(v):,}".replace(",", ".")


# ------------------------------------------------------------------ página × dados
bruto = PAGINA.read_text(encoding="utf-8")
texto = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", " ", bruto, flags=re.S))))
texto = re.sub(r" ([.,:;?!”])", r"\1", texto)
b, nov, nov25, ago = R["linha_de_base"], R["por_mes"]["2026-11"], R["por_mes"]["2025-11"], R["por_mes"]["2026-08"]
par = {p["id"]: p for p in R["pareto"]}
ret, central = R["retorno"], R["central_ajuda"]["2026-11"]
cbs = {m: sum(c["causa_id"] == "R11" and c["mes"] == m for c in CHAMADOS) for m in ("2026-08", "2026-11")}
quatro = sum(par[c]["pct"] for c in ("R01", "R02", "R03", "R04"))
cinco = [par[c] for c in ("R01", "R02", "R03", "R04", "R06")]
quedas = sorted(1 - c["novembro"] / c["por_mes"] for c in cinco)
sobra = b["repetidos_mes"] - 0.8 * sum(c["por_mes"] for c in cinco)
semana = [c for c in CHAMADOS if c["causa_id"] == "R01" and "2025-11-17" <= c["abertura"][:10] <= "2025-11-23"]
minutos = sum(int(c["minutos"]) for c in semana)
queda_ia = next(s for s in R["ia"]["semanas"] if s["semana"] == "2026-08-03")["Fiscal"]["pct"]

FRASES = {
    "abertura": f"{pct(b['pct_repetidos'])[:-1]} de cada 100 chamados",
    "resumo, antes e depois": f"caíram de {pct(b['pct_repetidos'])[:-1]} para {pct(nov['pct_repetidos'])[:-1]} em cada 100",
    "horas devolvidas": f"{round(b['horas_mes'] - nov['horas_repetidos'])} horas por mês",
    "base": f"{milhar(sum(v['chamados'] for v in R['por_mes'].values()))} chamados simulados",
    "semana comum": f"Seis chamados, seis no prazo, {minutos // 60}h{minutos % 60:02d} de trabalho",
    "chamados lidos": f"Foram {milhar(b['chamados'])} em doze meses",
    "repetidos por mês": f"{round(b['repetidos_mes'])} por mês",
    "horas por mês": f"{round(b['horas_mes'])} horas por mês",
    "quatro causas": f"Quatro causas somam {pct(quatro)}",
    "causa Outros": f"{R['outros']['qtd']} chamados, {pct(R['outros']['pct'])} do total",
    "ordem da transferência": f"do {R['ordem_registrada'].index('R03') + 1}º para o {R['ordem_revisada'].index('R03') + 1}º lugar",
    "cinco causas": f"Cinco causas somam {pct(sum(c['pct'] for c in cinco))}",
    "conta da meta": f"sobram {round(100 * sobra / (sobra + b['chamados_mes'] - b['repetidos_mes']))} repetidos em cada 100",
    "chamados de CBS": f"Foram {cbs['2026-08']} chamados da mesma causa em um mês",
    "SLA de agosto": f"O SLA caiu para {pct(ago['sla'])}, o pior dos 18 meses",
    "queda da IA": f"caiu para {pct(queda_ia)} na primeira semana",
    "CBS em novembro": f"essa causa apareceu {cbs['2026-11']} vezes",
    "novembro a novembro": f"{nov25['repetidos']} repetidos em 2025, {nov['repetidos']} em 2026",
    "efeito de mistura": f"teria caído para {pct(R['sla_novembro_sem_melhora'])}",
    "carta de controle": f"de {100 * R['faixa_normal'][0]:.0f}% a {100 * R['faixa_normal'][1]:.0f}%",
    "central de ajuda": f"Resolveu {pct(central['Total']['pct'])}",
    "queda das causas": f"entre {pct(quedas[0])} e {pct(quedas[-1])}",
    "horas do plano": f"{ret['horas_plano']} horas",
    "recuperado": f"{pct(ret['pct_recuperado'])} desse valor já voltou",
}
for nome, frase in FRASES.items():
    confere(frase in texto, f"página: não achei “{frase}” ({nome})")
confere(ago["sla"] == min(v["sla"] for v in R["por_mes"].values()), "agosto deixou de ser o pior SLA")
confere(max(R["pareto"], key=lambda p: p["novembro"])["id"] == "R05", "fechamento de caixa deixou de ser a maior causa")
confere(all(R["por_mes"][m]["pct_repetidos"] < R["faixa_normal"][0] for m in ("2026-09", "2026-10", "2026-11")), "algum mês desde setembro voltou para a faixa normal")
confere(len(semana) == 6 and all(c["no_prazo"] == "1" for c in semana), "a semana de 17/11/2025 mudou na base")

# placar: a situação escrita precisa bater com o número
METAS = [("Chamados repetidos", nov["pct_repetidos"] <= .20), ("Horas com repetidos", nov["horas_repetidos"] <= 80),
         ("Dúvidas resolvidas na central de ajuda", central["Total"]["pct"] >= .30), ("Sugestões da IA aceitas", R["ia"]["aceitas_novembro"] >= .85),
         ("SLA geral", nov["sla"] >= .88), ("SLA dos chamados novos", nov["sla_novos"] >= .83), ("Satisfação de quem abriu o chamado", nov["satisfacao"] >= 3.8)]
for nome, ok in METAS:
    linha = re.search(rf'<tr><th scope="row">{re.escape(nome)}</th>(?:(?!</tr>).)*mc-selo (sim|nao)', bruto)
    confere(bool(linha) and (linha.group(1) == "sim") == ok, f"placar: situação de “{nome}” não bate com o resultado")
confere(sum(ok for _, ok in METAS) == 6, "o texto diz seis de sete metas atingidas")

# ------------------------------------------------------------------ dados × SQL
con = sqlite3.connect(":memory:")
con.execute("CREATE TABLE chamado (id TEXT, abertura TEXT, modulo TEXT, causa_id TEXT, causa TEXT, minutos INT, no_prazo INT)")
con.executemany("INSERT INTO chamado VALUES (?,?,?,?,?,?,?)", [(c["id"], c["abertura"], c["modulo"], c["causa_id"], c["causa"], int(c["minutos"]), int(c["no_prazo"])) for c in CHAMADOS])
con.execute("CREATE INDEX ix ON chamado (causa_id, abertura)")
blocos = re.split(r"^-- === ", (RAIZ / "assets/consultas/melhoria-continua.sql").read_text(encoding="utf-8"), flags=re.M)[1:]
consulta = lambda i: con.execute("\n".join(l for l in blocos[i].splitlines()[1:] if not l.strip().startswith("--")).strip().rstrip(";")).fetchall()
confere({r[0] for r in consulta(0)} == {c["id"] for c in CHAMADOS if c["repetido"] == "1"}, "SQL 1 marca chamados diferentes da base")
por_mes = {r[0]: r for r in consulta(1)}
for m, v in R["por_mes"].items():
    confere(por_mes[m][1:3] == (v["chamados"], v["repetidos"]), f"SQL 2 diverge em {m}")
ranking = consulta(2)
confere([r[0] for r in ranking[:10]] == [p["nome"] for p in R["pareto"] if p["id"] != "OUTRAS"], "SQL 3 traz outra ordem de causas")
confere(all(r[1] >= 5 for r in consulta(3)), "SQL 4 trouxe causa abaixo do gatilho")

# ------------------------------------------------------------------ BPMN
ns = {"b": "http://www.omg.org/spec/BPMN/20100524/MODEL", "di": "http://www.omg.org/spec/BPMN/20100524/DI"}
bpmn = ET.parse(RAIZ / "assets/modelos/07-melhoria-continua.bpmn").getroot()
ids = {e.get("id") for e in bpmn.find("b:process", ns) if e.get("id")}
for fluxo in bpmn.iterfind(".//b:sequenceFlow", ns):
    confere({fluxo.get("sourceRef"), fluxo.get("targetRef")} <= ids, f"BPMN: fluxo {fluxo.get('id')} solto")
desenhados = {e.get("bpmnElement") for e in bpmn.iter() if e.get("bpmnElement")}
confere(ids - {"LaneSet_1"} <= desenhados, "BPMN: há elemento sem posição no diagrama")
ET.parse(RAIZ / "assets/diagramas/07-melhoria-continua.svg")

# ------------------------------------------------------------------ planilha × página
try:
    from openpyxl import load_workbook
    wb = load_workbook(RAIZ / "assets/planilhas/registro-de-melhorias.xlsx", data_only=True)
    if wb["Retorno"]["B6"].value is None:
        print("aviso: planilha ainda sem valores calculados. Abra e salve no Excel ou no LibreOffice para conferir.")
    else:
        rt, rg = wb["Retorno"], wb["Registro"]
        confere(round(rt["B5"].value) == ret["horas_plano"], "planilha: horas investidas diferentes")
        confere(abs(rt["B6"].value - ret["investimento"]) < 1, "planilha: investimento diferente")
        confere(abs(rt["B8"].value - ret["pct_recuperado"]) < 0.001, "planilha: percentual recuperado diferente")
        confere(rt["B9"].value.strftime("%Y-%m") == ret["mes_que_se_paga"], "planilha: mês em que se paga diferente")
        for a in R["acoes"]:
            confere(round(rg.cell(4 + a["n"], 14).value + 1e-9) == a["horas_mes"], f"planilha: horas da ação {a['n']} diferentes da página")
            confere(rg.cell(4 + a["n"], 15).value == a["esforco_h"], f"planilha: esforço da ação {a['n']} diferente da página")
        erros = [f"{ws.title}!{c.coordinate}" for ws in wb for linha in ws.iter_rows() for c in linha if isinstance(c.value, str) and c.value.startswith("#")]
        confere(not erros, f"planilha: erro de fórmula em {erros[:5]}")
except ImportError:
    print("aviso: openpyxl não instalado, planilha não conferida")

# ------------------------------------------------------------------ links internos
ancoras = set(re.findall(r'\bid="([^"]+)"', bruto))
for alvo in sorted(set(re.findall(r'(?:href|src)="([^"]+)"', bruto))):
    if alvo.startswith("#"):
        confere(alvo[1:] in ancoras, f"link: âncora {alvo} não existe")
    elif not re.match(r"[a-z]+:", alvo):
        destino = (PAGINA.parent / re.split(r"[?#]", alvo)[0]).resolve()
        confere(destino.exists(), f"link: {alvo} não existe")

print(f"{feitos} conferências, {len(falhas)} falha(s)")
for linha in falhas:
    print(" -", linha)
raise SystemExit(bool(falhas))

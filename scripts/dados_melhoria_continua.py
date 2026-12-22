"""Gera a base fictícia do estudo de melhoria contínua e calcula os indicadores.

A base simula os chamados de ERP de uma rede de varejo fictícia com 24 lojas, um
centro de distribuição e a matriz. São 12 meses de linha de base (jun/2025 a
mai/2026) e 6 meses de projeto (jun a nov/2026). Maio de 2025 entra só para que
a regra de "chamado repetido" tenha 30 dias para olhar para trás.

Nada aqui é dado real. O volume por causa é definido abaixo, à vista de quem
quiser conferir. A marca de repetido, os percentuais, as horas e o retorno são
calculados a partir dos chamados, pela mesma regra da consulta SQL do estudo.

Uso:
    python scripts/dados_melhoria_continua.py
"""

from __future__ import annotations

import csv
import json
import random
import sqlite3
from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA_DADOS = RAIZ / "assets" / "dados"
CSV_CHAMADOS = PASTA_DADOS / "melhoria-continua-chamados.csv"
JSON_RESULTADOS = PASTA_DADOS / "melhoria-continua-resultados.json"
JS_PAGINA = RAIZ / "assets" / "melhoria-dados.js"

SEMENTE = 2099
JANELA_DIAS = 30

AQUECIMENTO = ["2025-05"]
BASE = [f"2025-{m:02d}" for m in range(6, 13)] + [f"2026-{m:02d}" for m in range(1, 6)]
PROJETO = [f"2026-{m:02d}" for m in range(6, 12)]
MESES = AQUECIMENTO + BASE + PROJETO

# ------------------------------------------------------------------ premissas
CUSTO_HORA = 60.0  # R$ por hora da equipe, com encargos (premissa)
LICENCA_IA_MES = 1200.0  # R$ por mês, a partir de julho (premissa)

# Causas que se repetem. "base" é a média mensal na linha de base; "projeto" traz
# o volume de cada mês de jun a nov/2026. "min" é o tempo médio da equipe.
CAUSAS = {
    "R01": dict(modulo="Fiscal", nome="Produto sem dados fiscais", tipo="Incidente", base=41, min=62,
                projeto=[36, 14, 10, 7, 6, 5], publico=(25, 30, 45), outros=0.02),
    "R02": dict(modulo="Compras", nome="XML do fornecedor não entra", tipo="Incidente", base=28, min=74,
                projeto=[29, 21, 12, 9, 7, 6], publico=(10, 60, 30), outros=0.02),
    "R03": dict(modulo="Estoque", nome="Transferência entre lojas sem confirmação", tipo="Incidente", base=25, min=58,
                projeto=[25, 24, 23, 15, 9, 7], publico=(80, 20, 0), outros=0.52),
    "R04": dict(modulo="Acesso", nome="Senha vencida ou bloqueada", tipo="Solicitação", base=19, min=16,
                projeto=[11, 4, 4, 3, 3, 3], publico=(75, 8, 17), outros=0.0),
    "R05": dict(modulo="Caixa", nome="Fechamento de caixa com diferença", tipo="Incidente", base=16, min=55,
                projeto=[16, 16, 17, 16, 15, 16], publico=(100, 0, 0), outros=0.02),
    "R06": dict(modulo="Preços", nome="Preço do caixa diferente da etiqueta", tipo="Incidente", base=15, min=48,
                projeto=[15, 7, 5, 4, 5, 4], publico=(100, 0, 0), outros=0.03),
    "R07": dict(modulo="Relatórios", nome="Como tirar um relatório", tipo="Dúvida", base=11, min=24,
                projeto=[11, 12, 10, 9, 8, 8], publico=(62, 6, 32), outros=0.03),
    "R08": dict(modulo="Fiscal", nome="Devolução sem a nota de origem", tipo="Incidente", base=9, min=66,
                projeto=[9, 9, 8, 9, 8, 8], publico=(85, 15, 0), outros=0.02),
    "R09": dict(modulo="Financeiro", nome="Título lançado em duplicidade", tipo="Incidente", base=7, min=62,
                projeto=[7, 7, 6, 7, 6, 6], publico=(5, 10, 85), outros=0.03),
    "R10": dict(modulo="Infraestrutura", nome="Impressora de etiquetas parada", tipo="Incidente", base=5, min=45,
                projeto=[5, 5, 6, 5, 5, 4], publico=(92, 8, 0), outros=0.02),
    "R11": dict(modulo="Fiscal", nome="Produto sem a classificação de CBS e IBS", tipo="Incidente", base=0, min=50,
                projeto=[0, 0, 57, 27, 9, 4], publico=(35, 20, 45), outros=0.0),
}
# Causas pequenas, de um ou dois chamados por mês. Somadas, formam a barra "Outras".
PEQUENAS = [
    ("Compras", "Pedido parado na aprovação"), ("Estoque", "Inventário com contagem em aberto"),
    ("Vendas", "Promoção que não aplicou o desconto"), ("Financeiro", "Baixa de cartão não conciliada"),
    ("Vendas", "Orçamento que não vira pedido"), ("Compras", "Fornecedor bloqueado no cadastro"),
    ("Infraestrutura", "Coletor de dados sem sincronizar"), ("Relatórios", "Relatório que demora e cai"),
]
for i, (modulo, nome) in enumerate(PEQUENAS, start=12):
    CAUSAS[f"R{i}"] = dict(modulo=modulo, nome=nome, tipo="Incidente", base=1.6, min=50,
                           projeto=None, publico=(65, 15, 20), outros=0.05, pequena=True)

# Chamados de causa nova por mês (pedidos, dúvidas e erros que não se repetem em 30 dias).
NOVOS = {
    "2025-05": 288, "2025-06": 283, "2025-07": 286, "2025-08": 295, "2025-09": 288, "2025-10": 297,
    "2025-11": 329, "2025-12": 338, "2026-01": 306, "2026-02": 274, "2026-03": 297, "2026-04": 287, "2026-05": 292,
    "2026-06": 289, "2026-07": 284, "2026-08": 331, "2026-09": 293, "2026-10": 288, "2026-11": 326,
}
SAZONAL = {
    "2025-05": 1.00, "2025-06": 0.96, "2025-07": 0.98, "2025-08": 1.01, "2025-09": 0.97, "2025-10": 1.00,
    "2025-11": 1.09, "2025-12": 1.08, "2026-01": 1.02, "2026-02": 0.92, "2026-03": 1.00, "2026-04": 0.98, "2026-05": 1.01,
}
MODULOS_NOVOS = [("Fiscal", 17), ("Compras", 14), ("Estoque", 14), ("Vendas", 15), ("Financeiro", 12),
                 ("Caixa", 11), ("Relatórios", 8), ("Infraestrutura", 9)]
TIPOS_NOVOS = [("Incidente", 45), ("Solicitação", 29), ("Dúvida", 26)]

# Cumprimento do prazo e satisfação do usuário (1 a 5), para repetidos e para novos.
PRAZO_REPETIDO = 0.962
PRAZO_NOVO_BASE = 0.832
PRAZO_NOVO_PROJETO = [0.832, 0.840, 0.780, 0.858, 0.884, 0.904]
SATISFACAO_REPETIDO, SATISFACAO_NOVO_BASE = 3.45, 4.15
SATISFACAO_NOVO_PROJETO = [4.15, 4.22, 3.95, 4.40, 4.60, 4.75]

# Triagem com IA: começa em 06/07/2026. No Fiscal, cai com a entrada dos campos de
# CBS e IBS, é desligada em 10/08 e volta em 31/08, com exemplos novos.
IA_INICIO = date(2026, 7, 6)
IA_LIMITE = 0.80
IA_FISCAL_PAUSA = (date(2026, 8, 10), date(2026, 8, 30))


def acerto_ia(modulo: str, dia: date) -> float | None:
    if dia < IA_INICIO:
        return None
    semana = (dia - IA_INICIO).days // 7
    if modulo != "Fiscal":
        return min(0.93, 0.855 + 0.0052 * semana)
    if IA_FISCAL_PAUSA[0] <= dia <= IA_FISCAL_PAUSA[1]:
        return None
    if dia < date(2026, 8, 3):
        return 0.875
    if dia < IA_FISCAL_PAUSA[0]:
        return 0.68
    return min(0.92, 0.84 + 0.007 * (semana - 8))


# Central de ajuda: dúvidas resolvidas sem abrir chamado, de ago a nov/2026.
CENTRAL_AJUDA = {
    "2026-08": {"Loja": 2, "Matriz e CD": 4},
    "2026-09": {"Loja": 3, "Matriz e CD": 8},
    "2026-10": {"Loja": 4, "Matriz e CD": 11},
    "2026-11": {"Loja": 4, "Matriz e CD": 13},
}

ACOES = [
    dict(n=1, nome="Senha redefinida pelo próprio usuário", causa="R04", onda="Onda 1", inicio="2026-06-15",
         esforco_h=24, evita_mes=15, horas_mes=4, risco="Baixo", decisao="fazer"),
    dict(n=2, nome="Produto só é liberado com os dados fiscais", causa="R01", onda="Onda 1", inicio="2026-06-29",
         esforco_h=64, evita_mes=32, horas_mes=33, risco="Médio", decisao="fazer"),
    dict(n=3, nome="Alerta quando a carga de preços falha", causa="R06", onda="Onda 1", inicio="2026-07-06",
         esforco_h=32, evita_mes=10, horas_mes=8, risco="Baixo", decisao="fazer"),
    dict(n=4, nome="Tabela de conversão de unidades por fornecedor", causa="R02", onda="Onda 2", inicio="2026-07-20",
         esforco_h=80, evita_mes=20, horas_mes=25, risco="Médio", decisao="fazer"),
    dict(n=5, nome="Central de ajuda para dúvidas de uso", causa="R07", onda="Onda 2", inicio="2026-08-03",
         esforco_h=96, evita_mes=27, horas_mes=14, risco="Baixo", decisao="fazer"),
    dict(n=6, nome="Triagem com apoio de IA", causa=None, onda="Piloto", inicio="2026-07-06",
         esforco_h=104, evita_mes=0, horas_mes=21, risco="Alto", decisao="fazer"),
    dict(n=7, nome="Aviso de transferência sem confirmação em 24 h", causa="R03", onda="Onda 3", inicio="2026-09-14",
         esforco_h=56, evita_mes=15, horas_mes=15, risco="Baixo", decisao="fazer"),
    dict(n=8, nome="Nova rotina de sangria no fechamento de caixa", causa="R05", onda="Próximo ciclo", inicio=None,
         esforco_h=140, evita_mes=11, horas_mes=10, risco="Alto", decisao="depois"),
    dict(n=9, nome="Trocar a ferramenta de chamados", causa=None, onda="Fora", inicio=None,
         esforco_h=400, evita_mes=0, horas_mes=6, risco="Alto", decisao="fora"),
]
HORAS_GESTAO = 72  # reuniões, comunicação e medição ao longo dos seis meses


# ------------------------------------------------------------------ geração
def sorteio(rng: random.Random, opcoes: list[tuple[str, float]]) -> str:
    return rng.choices([o for o, _ in opcoes], weights=[p for _, p in opcoes])[0]


def abertura(rng: random.Random, mes: str, causa: str | None) -> datetime:
    ano, m = map(int, mes.split("-"))
    ultimo = monthrange(ano, m)[1]
    dias = list(range(1, ultimo + 1))
    pesos = [{5: 0.62, 6: 0.30}.get(date(ano, m, d).weekday(), 1.0) for d in dias]
    if causa == "R11" and mes == "2026-08":  # só existe a partir de 03/08
        pesos = [0 if d < 3 else p * (1.7 if d <= 15 else 1.0) for d, p in zip(dias, pesos)]
    if causa == "R05":  # fechamento pesa no início e no fim do mês
        pesos = [p * (1.5 if d <= 3 or d >= ultimo - 2 else 1.0) for d, p in zip(dias, pesos)]
    dia = rng.choices(dias, weights=pesos)[0]
    hora = rng.choices(range(8, 21), weights=[9, 11, 12, 11, 8, 7, 9, 10, 9, 7, 4, 2, 1])[0]
    return datetime(ano, m, dia, hora, rng.randrange(60), rng.randrange(60))


def local(rng: random.Random, publico: tuple[int, int, int]) -> tuple[str, str]:
    quem = rng.choices(["Loja", "CD", "Matriz"], weights=publico)[0]
    if quem == "Loja":
        return f"Loja {rng.randint(1, 24):02d}", "Loja"
    return quem, "Matriz e CD"


def minutos(rng: random.Random, media: float) -> int:
    return max(4, round(rng.lognormvariate(0, 0.42) * media / 1.092))


def gerar() -> list[dict]:
    rng = random.Random(SEMENTE)
    linhas: list[dict] = []
    contador_unico = 0

    for mes in MESES:
        no_projeto = mes in PROJETO
        i = PROJETO.index(mes) if no_projeto else None

        for cid, c in CAUSAS.items():
            if c.get("pequena"):
                qtd = sum(rng.random() < (0.36 if no_projeto else 0.40) for _ in range(4))
            elif no_projeto:
                qtd = c["projeto"][i]
            else:
                alvo = c["base"] * SAZONAL[mes]
                qtd = max(0, round(rng.gauss(alvo, 0.055 * alvo))) if alvo else 0
            for _ in range(qtd):
                onde, publico = local(rng, c["publico"])
                media = c["min"] * (0.95 if no_projeto and i >= 3 else 1.0)
                linhas.append(dict(
                    abertura=abertura(rng, mes, cid), local=onde, publico=publico, modulo=c["modulo"], tipo=c["tipo"],
                    causa_id=cid, causa=c["nome"],
                    causa_registrada="Outros" if (not no_projeto and rng.random() < c["outros"]) else c["nome"],
                    minutos=minutos(rng, media), familia="recorrente"))

        for _ in range(NOVOS[mes]):
            contador_unico += 1
            modulo = sorteio(rng, MODULOS_NOVOS)
            tipo = sorteio(rng, TIPOS_NOVOS)
            onde, publico = local(rng, (71, 9, 20))
            linhas.append(dict(
                abertura=abertura(rng, mes, None), local=onde, publico=publico, modulo=modulo, tipo=tipo,
                causa_id=f"N{contador_unico:05d}", causa="Causa nova",
                causa_registrada="Outros" if (not no_projeto and rng.random() < 0.035) else "Causa nova",
                minutos=minutos(rng, 68), familia="nova"))

    linhas.sort(key=lambda r: r["abertura"])

    # Regra do estudo: mesma causa já atendida nos 30 dias anteriores.
    ultima: dict[str, datetime] = {}
    for r in linhas:
        anterior = ultima.get(r["causa_id"])
        r["repetido"] = int(anterior is not None and r["abertura"] - anterior <= timedelta(days=JANELA_DIAS))
        ultima[r["causa_id"]] = r["abertura"]

    for n, r in enumerate(linhas, start=1):
        mes = r["abertura"].strftime("%Y-%m")
        i = PROJETO.index(mes) if mes in PROJETO else None
        r["id"] = f"CH-{n:05d}"
        r["mes"] = mes
        r["prioridade"] = rng.choices(["P1", "P2", "P3", "P4"], weights=[4, 17, 49, 30])[0]
        r["satisfacao"] = ""
        if rng.random() < 0.38:
            media = SATISFACAO_REPETIDO if r["repetido"] else (SATISFACAO_NOVO_BASE if i is None else SATISFACAO_NOVO_PROJETO[i])
            r["satisfacao"] = min(5, max(1, round(rng.gauss(media, 0.95))))
        r["no_prazo"], r["ia"] = 0, ""

    # Prazo e triagem com IA seguem uma proporção por período. O sorteio decide quais
    # chamados, não quantos, para que um mês não oscile só por acaso.
    def distribuir(grupo: list[dict], proporcao: float, campo: str, sim, nao) -> None:
        alvo = min(len(grupo), max(0, round(len(grupo) * (proporcao + rng.uniform(-0.012, 0.012)))))
        escolhidos = {id(r) for r in rng.sample(grupo, alvo)}
        for r in grupo:
            r[campo] = sim if id(r) in escolhidos else nao

    for mes in MESES:
        i = PROJETO.index(mes) if mes in PROJETO else None
        do_mes = [r for r in linhas if r["mes"] == mes]
        distribuir([r for r in do_mes if r["repetido"]], PRAZO_REPETIDO, "no_prazo", 1, 0)
        distribuir([r for r in do_mes if not r["repetido"]], PRAZO_NOVO_BASE if i is None else PRAZO_NOVO_PROJETO[i], "no_prazo", 1, 0)

    com_ia: dict[tuple[int, bool], list[dict]] = defaultdict(list)
    for r in linhas:
        if r["abertura"].date() >= IA_INICIO:
            com_ia[(r["abertura"].date() - IA_INICIO).days // 7, r["modulo"] == "Fiscal"].append(r)
    for (_, _), grupo in sorted(com_ia.items()):
        a = acerto_ia(grupo[0]["modulo"], grupo[0]["abertura"].date())
        if a is not None:
            distribuir(grupo, a, "ia", "aceita", "corrigida")
    return linhas


COLUNAS = ["id", "abertura", "mes", "local", "publico", "modulo", "tipo", "causa_registrada", "causa_id", "causa",
           "prioridade", "minutos", "no_prazo", "satisfacao", "ia", "repetido"]


def gravar_csv(linhas: list[dict]) -> None:
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    with CSV_CHAMADOS.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, extrasaction="ignore")
        w.writeheader()
        for r in linhas:
            w.writerow({**r, "abertura": r["abertura"].strftime("%Y-%m-%d %H:%M:%S")})


# ------------------------------------------------------------------ indicadores
def media(valores) -> float:
    valores = list(valores)
    return sum(valores) / len(valores) if valores else 0.0


def resumo(linhas: list[dict]) -> dict:
    rep = [r for r in linhas if r["repetido"]]
    nov = [r for r in linhas if not r["repetido"]]
    return dict(
        chamados=len(linhas), repetidos=len(rep), pct_repetidos=len(rep) / len(linhas),
        horas_repetidos=sum(r["minutos"] for r in rep) / 60,
        sla=media(r["no_prazo"] for r in linhas), sla_repetidos=media(r["no_prazo"] for r in rep),
        sla_novos=media(r["no_prazo"] for r in nov),
        satisfacao=media(r["satisfacao"] for r in linhas if r["satisfacao"] != ""),
    )


def calcular(linhas: list[dict]) -> dict:
    por_mes = {m: resumo([r for r in linhas if r["mes"] == m]) for m in BASE + PROJETO}
    base = [r for r in linhas if r["mes"] in BASE]
    b = resumo(base)
    b["repetidos_mes"] = b["repetidos"] / 12
    b["horas_mes"] = b["horas_repetidos"] / 12
    b["chamados_mes"] = b["chamados"] / 12

    # Faixa em que o percentual variava sozinho (carta p, 3 desvios)
    p, n = b["pct_repetidos"], b["chamados_mes"]
    desvio = (p * (1 - p) / n) ** 0.5
    faixa = (p - 3 * desvio, p + 3 * desvio)

    # Pareto da linha de base, antes e depois da revisão da causa "Outros"
    grupos: dict[str, dict] = {}
    for r in base:
        if not r["repetido"]:
            continue
        cid = r["causa_id"] if not CAUSAS[r["causa_id"]].get("pequena") else "OUTRAS"
        g = grupos.setdefault(cid, dict(qtd=0, minutos=0, registrada=0))
        g["qtd"] += 1
        g["minutos"] += r["minutos"]
        g["registrada"] += r["causa_registrada"] != "Outros"
    novembro = [r for r in linhas if r["mes"] == "2026-11" and r["repetido"]]
    pareto = []
    for cid, g in grupos.items():
        c = CAUSAS.get(cid)
        depois = [r for r in novembro if (r["causa_id"] == cid) or (cid == "OUTRAS" and CAUSAS[r["causa_id"]].get("pequena"))]
        pareto.append(dict(
            id=cid, nome=c["nome"] if c else "Outras causas pequenas", modulo=c["modulo"] if c else "Vários",
            qtd_ano=g["qtd"], por_mes=g["qtd"] / 12, horas_mes=g["minutos"] / 60 / 12, pct=g["qtd"] / b["repetidos"],
            min_medio=g["minutos"] / g["qtd"], registrada_por_mes=g["registrada"] / 12, novembro=len(depois),
            horas_novembro=sum(r["minutos"] for r in depois) / 60))
    pareto.sort(key=lambda g: (g["id"] == "OUTRAS", -g["qtd_ano"]))
    ordem_revisada = [g["id"] for g in pareto if g["id"] != "OUTRAS"]
    ordem_registrada = [g["id"] for g in sorted((g for g in pareto if g["id"] != "OUTRAS"), key=lambda g: -g["registrada_por_mes"])]
    ordem_horas = [g["id"] for g in sorted((g for g in pareto if g["id"] != "OUTRAS"), key=lambda g: -g["horas_mes"])]

    outros = sum(r["causa_registrada"] == "Outros" for r in base)

    # Efeito de mistura no SLA: novembro, se os chamados novos tivessem o prazo da linha de base
    nov26 = por_mes["2026-11"]
    sla_sem_melhora = nov26["pct_repetidos"] * b["sla_repetidos"] + (1 - nov26["pct_repetidos"]) * b["sla_novos"]

    # Central de ajuda
    central = {}
    for mes, resolvidas in CENTRAL_AJUDA.items():
        duv = defaultdict(int)
        for r in linhas:
            if r["mes"] == mes and r["tipo"] == "Dúvida":
                duv[r["publico"]] += 1
        central[mes] = {q: dict(resolvidas=resolvidas[q], chamados=duv[q], pct=resolvidas[q] / (resolvidas[q] + duv[q])) for q in resolvidas}
        t_res, t_ch = sum(resolvidas.values()), sum(duv.values())
        central[mes]["Total"] = dict(resolvidas=t_res, chamados=t_ch, pct=t_res / (t_res + t_ch))

    # Triagem com IA, por semana e grupo
    ia = []
    semanas = sorted({(r["abertura"].date() - IA_INICIO).days // 7 for r in linhas if r["abertura"].date() >= IA_INICIO})
    for s in semanas:
        ini = IA_INICIO + timedelta(days=7 * s)
        item = dict(semana=ini.isoformat())
        for grupo in ("Fiscal", "Demais"):
            sel = [r for r in linhas if r["ia"] and (r["abertura"].date() - IA_INICIO).days // 7 == s
                   and ((r["modulo"] == "Fiscal") == (grupo == "Fiscal"))]
            item[grupo] = dict(sugestoes=len(sel), aceitas=sum(r["ia"] == "aceita" for r in sel))
            item[grupo]["pct"] = item[grupo]["aceitas"] / len(sel) if sel else None
        ia.append(item)
    ia_nov = [r for r in linhas if r["mes"] == "2026-11" and r["ia"]]
    ia_total = [r for r in linhas if r["ia"]]

    # Retorno
    horas_plano = sum(a["esforco_h"] for a in ACOES if a["decisao"] == "fazer") + HORAS_GESTAO
    investimento = horas_plano * CUSTO_HORA
    acumulado, serie = 0.0, []
    for m in PROJETO:
        ganho_h = b["horas_mes"] - por_mes[m]["horas_repetidos"]
        licenca = LICENCA_IA_MES if m >= "2026-07" else 0.0
        acumulado += ganho_h * CUSTO_HORA - licenca
        serie.append(dict(mes=m, horas=ganho_h, liquido=ganho_h * CUSTO_HORA - licenca, acumulado=acumulado))
    ritmo = serie[-1]["liquido"]
    falta = investimento - acumulado
    meses_falta = falta / ritmo
    ano, mes_n = 2026, 11 + int(-(-meses_falta // 1))
    ano, mes_n = ano + (mes_n - 1) // 12, (mes_n - 1) % 12 + 1

    return dict(
        linha_de_base=b, faixa_normal=faixa, por_mes=por_mes, pareto=pareto,
        ordem_revisada=ordem_revisada, ordem_registrada=ordem_registrada, ordem_horas=ordem_horas,
        outros=dict(qtd=outros, pct=outros / len(base)),
        sla_novembro_sem_melhora=sla_sem_melhora, central_ajuda=central,
        ia=dict(semanas=ia, total_sugestoes=len(ia_total), aceitas_total=media(r["ia"] == "aceita" for r in ia_total),
                aceitas_novembro=media(r["ia"] == "aceita" for r in ia_nov), limite=IA_LIMITE),
        retorno=dict(custo_hora=CUSTO_HORA, licenca_ia_mes=LICENCA_IA_MES, horas_plano=horas_plano, investimento=investimento,
                     horas_ganhas=sum(s["horas"] for s in serie), serie=serie, pct_recuperado=acumulado / investimento,
                     meses_que_faltam=meses_falta, mes_que_se_paga=f"{ano}-{mes_n:02d}"),
        acoes=ACOES,
    )


def gravar_js(r: dict) -> None:
    """Resumo que alimenta os gráficos da página. A página não carrega a base inteira."""
    nomes = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    pct = lambda v: round(100 * v, 1)
    b = r["linha_de_base"]
    dados = dict(
        meses=[dict(m=m, r=f"{nomes[int(m[5:]) - 1]}/{m[2:4]}", ch=v["chamados"], rep=v["repetidos"], p=pct(v["pct_repetidos"]),
                    h=int(v["horas_repetidos"] + 0.5), sla=pct(v["sla"]), novos=pct(v["sla_novos"]), satisfacao=round(v["satisfacao"], 1))
               for m, v in r["por_mes"].items()],
        base=dict(ch=round(b["chamados_mes"]), rep=round(b["repetidos_mes"]), p=pct(b["pct_repetidos"]), h=int(b["horas_mes"] + 0.5),
                  sla=pct(b["sla"]), novos=pct(b["sla_novos"]), satisfacao=round(b["satisfacao"], 1)),
        faixa=[round(100 * v, 2) for v in r["faixa_normal"]],
        # A última semana tem um dia só e fica fora do gráfico.
        ia=[dict(s=s["semana"], f=None if s["Fiscal"]["pct"] is None else pct(s["Fiscal"]["pct"]), fn=s["Fiscal"]["sugestoes"],
                 d=pct(s["Demais"]["pct"]), dn=s["Demais"]["sugestoes"]) for s in r["ia"]["semanas"][:-1]],
        limite=round(100 * r["ia"]["limite"]),
    )
    texto = json.dumps(dados, ensure_ascii=False, separators=(",", ":"))
    JS_PAGINA.write_text(f"/* Gerado por scripts/dados_melhoria_continua.py. Dados fictícios. */\nwindow.MC={texto};\n", encoding="utf-8")


def conferir_sql(linhas: list[dict]) -> None:
    """A consulta publicada no estudo precisa marcar exatamente os mesmos chamados."""
    caminho = RAIZ / "assets" / "consultas" / "melhoria-continua.sql"
    if not caminho.exists():
        return
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE chamado (id TEXT, abertura TEXT, modulo TEXT, causa_id TEXT, causa TEXT, minutos INT, no_prazo INT)")
    con.executemany("INSERT INTO chamado VALUES (?,?,?,?,?,?,?)", [
        (r["id"], r["abertura"].strftime("%Y-%m-%d %H:%M:%S"), r["modulo"], r["causa_id"], r["causa"], r["minutos"], r["no_prazo"]) for r in linhas])
    con.execute("CREATE INDEX ix ON chamado (causa_id, abertura)")
    bloco = caminho.read_text(encoding="utf-8").split("-- === 1")[1].split("-- === 2")[0]
    sql = "\n".join(l for l in bloco.splitlines()[1:] if not l.strip().startswith("--"))
    marcados = {row[0] for row in con.execute(sql.strip().rstrip(";"))}
    esperado = {r["id"] for r in linhas if r["repetido"]}
    assert marcados == esperado, f"SQL e Python divergem em {len(marcados ^ esperado)} chamados"
    print(f"SQL conferido: {len(marcados)} chamados repetidos, igual ao Python")


def main() -> None:
    linhas = gerar()
    gravar_csv(linhas)
    resultados = calcular(linhas)
    JSON_RESULTADOS.write_text(json.dumps(resultados, ensure_ascii=False, indent=1), encoding="utf-8")
    gravar_js(resultados)
    conferir_sql(linhas)
    print(f"{len(linhas)} chamados gravados em {CSV_CHAMADOS.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()

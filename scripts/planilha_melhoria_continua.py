"""Gera a planilha "Registro de melhorias" do estudo de melhoria contínua.

A planilha foi feita para ser usada em uma equipe de verdade. As linhas
preenchidas são as do estudo fictício. Prioridade, alertas, medição, retorno e
painel são fórmulas do Excel: mudou a entrada, muda o resultado.

Uso:
    python scripts/dados_melhoria_continua.py      # antes, para gerar a base
    python scripts/planilha_melhoria_continua.py
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.comments import Comment
from openpyxl.drawing.line import LineProperties
from openpyxl.formatting.rule import DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

RAIZ = Path(__file__).resolve().parents[1]
DADOS = RAIZ / "assets" / "dados"
SAIDA = RAIZ / "assets" / "planilhas" / "registro-de-melhorias.xlsx"

FONTE = "Arial"
TINTA, CINZA, VERDE, LARANJA = "142138", "4E6076", "126950", "C2541A"
ENTRA = PatternFill("solid", fgColor="FFF8E1")
CALC = PatternFill("solid", fgColor="EEF3F8")
TOPO = PatternFill("solid", fgColor=TINTA)
FAIXA = PatternFill("solid", fgColor="E7F7F0")
FINA = Side(style="thin", color="D3DCE7")
CAIXA = Border(left=FINA, right=FINA, top=FINA, bottom=FINA)
DATA, MES = "dd/mm/yyyy", "[$-416]mmm/yy"  # 416 é português do Brasil
PRIMEIRA, ULTIMA = 5, 54  # 50 linhas de registro
MESES_LINHA = 40  # linhas da aba Indicadores


def f(cor=TINTA, negrito=False, tam=10, italico=False):
    return Font(name=FONTE, color=cor, bold=negrito, size=tam, italic=italico)


def titulo(ws, texto, sub):
    ws["A1"], ws["A2"] = texto, sub
    ws["A1"].font, ws["A2"].font = f(negrito=True, tam=16), f(CINZA)
    ws.row_dimensions[1].height = 26
    ws.sheet_view.showGridLines = False


def cabecalho(ws, linha, rotulos, altura=44, inicio=1):
    for i, r in enumerate(rotulos):
        c = ws.cell(linha, inicio + i, r)
        c.font, c.fill, c.border = f("FFFFFF", True), TOPO, CAIXA
        c.alignment = Alignment(vertical="center", horizontal="left", wrap_text=True, indent=1)
    ws.row_dimensions[linha].height = altura


def celula(ws, ref, valor=None, entra=False, formato=None, centro=False, quebra=False, negrito=False):
    c = ws[ref]
    if valor is not None:
        c.value = valor
    c.fill, c.border = (ENTRA if entra else CALC), CAIXA
    c.font = f("0000FF" if entra and isinstance(valor, (int, float)) else TINTA, negrito)
    c.alignment = Alignment(vertical="center", horizontal="center" if centro else "left", wrap_text=quebra, indent=0 if centro else 1)
    if formato:
        c.number_format = formato
    return c


def larguras(ws, valores):
    for i, w in enumerate(valores, 1):
        ws.column_dimensions[col(i)].width = w


def pagina(ws, area=None, uma=False):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, int(uma)
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.4
    if area:
        ws.print_area = area


# ------------------------------------------------------------------ dados do estudo
R = json.loads((DADOS / "melhoria-continua-resultados.json").read_text(encoding="utf-8"))
with (DADOS / "melhoria-continua-chamados.csv").open(encoding="utf-8-sig") as arq:
    CHAMADOS = list(csv.DictReader(arq))
MESES_PROJETO = [f"2026-{m:02d}" for m in range(6, 12)]
MESES_BASE = [m for m in R["por_mes"] if m < "2026-06"]
REPETIDOS = Counter((r["causa_id"], r["mes"]) for r in CHAMADOS if r["repetido"] == "1")
DUVIDAS = Counter(r["mes"] for r in CHAMADOS if r["tipo"] == "Dúvida")
serie = lambda causa: [REPETIDOS[causa, m] for m in MESES_PROJETO]
antes = {p["id"]: round(p["por_mes"]) for p in R["pareto"]}
duvidas_antes = round(sum(DUVIDAS[m] for m in MESES_BASE) / 12)
ESFORCO = {a["n"]: a["esforco_h"] for a in R["acoes"]}
RISCO = {a["n"]: a["risco"] for a in R["acoes"]}
CBS_AGOSTO = sum(r["causa_id"] == "R11" and r["mes"] == "2026-08" for r in CHAMADOS)

# nº, aberto em, o que volta, causa, ação, quem sente, dono, status, prazo, antes, meta, minutos, esforço, risco, próximo passo
ITENS = [
    (1, date(2026, 6, 1), "Pessoa sem acesso ao ERP", "Só o suporte podia redefinir a senha", "Senha redefinida pelo próprio usuário", "Lojas", "Diego (suporte)", "Encerrada", date(2026, 6, 15), antes["R04"], 4, 16, ESFORCO[1], RISCO[1], "Vitória rápida. Mostrou para todo mundo que o projeto era sério."),
    (2, date(2026, 6, 1), "Nota fiscal que não sai", "Produto liberado sem NCM, CFOP ou CST", "Produto só é liberado com os dados fiscais", "Fiscal", "Renata (fiscal)", "Encerrada", date(2026, 6, 29), antes["R01"], 9, 62, ESFORCO[2], RISCO[2], "Duas semanas só avisando, antes de bloquear, evitaram parar venda."),
    (3, date(2026, 6, 1), "Preço do caixa diferente da etiqueta", "Carga de preços falhava de madrugada sem aviso", "Alerta quando a carga de preços falha", "Lojas", "Sustentação ERP", "Encerrada", date(2026, 7, 6), antes["R06"], 5, 48, ESFORCO[3], RISCO[3], "O alerta precisa chegar antes de a loja abrir, às 7h."),
    (4, date(2026, 6, 8), "XML do fornecedor não entra", "Unidade do fornecedor sem conversão no ERP", "Tabela de conversão de unidades por fornecedor", "Compras", "Compras", "Medindo", date(2026, 7, 20), antes["R02"], 8, 74, ESFORCO[4], RISCO[4], "Fornecedor novo entra na tabela no cadastro, não depois."),
    (5, date(2026, 6, 15), "Dúvidas de uso do sistema", "Passo a passo não estava escrito", "Central de ajuda para dúvidas de uso", "Lojas e matriz", "Service desk", "Medindo", date(2026, 8, 3), duvidas_antes, duvidas_antes - 27, 30, ESFORCO[5], RISCO[5], "Funcionou na matriz e não na loja. Virou o item 11."),
    (6, date(2026, 6, 15), "Triagem demorada, causa errada no registro", "Classificação feita na pressa, uma a uma", "Triagem com apoio de IA (cerca de 3 min a menos por chamado)", "Suporte", "Gerente de sustentação", "Medindo", date(2026, 7, 6), 420, 0, 3, ESFORCO[6], RISCO[6], "Acompanhar o aceite toda semana. Abaixo de 80%, desligar."),
    (7, date(2026, 6, 22), "Mercadoria chegou e o saldo não", "Loja recebe e não confirma a transferência", "Aviso quando passam 24 h sem confirmação", "Lojas", "Estoque", "Medindo", date(2026, 9, 14), antes["R03"], 10, 58, ESFORCO[7], RISCO[7], "Falta um mês dentro da meta para encerrar."),
    (8, date(2026, 6, 22), "Caixa não fecha", "Sangria lançada depois do fechamento", "Nova rotina de sangria no fechamento de caixa", "Lojas", "Sônia (loja 06)", "Aprovada", date(2027, 4, 30), antes["R05"], 4, 55, ESFORCO[8], RISCO[8], "Entrou no próximo ciclo por ser hoje a maior causa. Piloto em duas lojas antes de levar para as 24."),
    (9, date(2026, 6, 22), "Chamado sem causa, difícil de contar", "Ferramenta de chamados limitada", "Trocar a ferramenta de chamados", "Suporte", "Gerente de sustentação", "Descartada", None, round(R["linha_de_base"]["chamados_mes"]), 0, 0.75, ESFORCO[9], RISCO[9], "Muito esforço para organizar melhor os mesmos erros."),
    (10, date(2026, 11, 30), "Dúvida e erro na virada da CBS", "PIS e Cofins dão lugar à CBS em 1º/01/2027", "Ensaio com notas de teste e artigo pronto antes da virada", "Fiscal e lojas", "Renata (fiscal)", "Em andamento", date(2027, 1, 15), CBS_AGOSTO, 15, 50, 60, "Médio", "Em agosto a equipe foi pega de surpresa. Desta vez o item veio antes."),
    (11, date(2026, 11, 30), "Loja não abre a central de ajuda", "Quem está no caixa não procura portal", "Resposta dentro da tela do ERP, na hora do erro", "Lojas", "Sustentação ERP", "Aprovada", date(2027, 3, 31), 70, 53, 30, 80, "Médio", "Começar por uma manhã no balcão de três lojas."),
    (12, date(2026, 6, 22), "Fornecedor cobrando duas vezes", "A mesma nota entra pelo XML e também é digitada", "Bloquear nota com chave de acesso já lançada", "Financeiro", "Financeiro", "Ideia", None, antes["R09"], 1, 62, 90, "Baixo", "Esperar a tabela de conversão (item 4) assentar."),
    (13, date(2026, 6, 22), "Impressora de etiquetas parada", "Atualização do computador troca a configuração", "Configuração padrão reaplicada sozinha", "Lojas", "Infraestrutura", "Ideia", None, antes["R10"], 1, 45, 40, "Baixo", "Ainda sem data."),
]
MEDICAO = {1: serie("R04"), 2: serie("R01"), 3: serie("R06"), 4: serie("R02"), 5: [DUVIDAS[m] for m in MESES_PROJETO], 7: serie("R03"), 8: serie("R05")}

wb = Workbook()

# ------------------------------------------------------------------ parâmetros (criada primeiro, fica no fim)
pa = wb.active
pa.title = "Parâmetros"
titulo(pa, "Parâmetros", "Mude aqui e a planilha inteira acompanha.")
cabecalho(pa, 4, ["Parâmetro", "Valor", "Para que serve"], 24)
PARAM = [
    ("hoje", "Data de hoje", "=TODAY()", DATA, "Automática. Para simular outra data, digite por cima."),
    ("custo_hora", "Custo da hora da equipe (R$)", R["retorno"]["custo_hora"], '"R$" #,##0.00', "Salário com encargos dividido pelas horas do mês. Premissa do estudo."),
    ("licenca_mes", "Licença mensal de ferramentas (R$)", R["retorno"]["licenca_ia_mes"], '"R$" #,##0.00', "Custo que continua depois do projeto. Premissa do estudo."),
    ("licenca_inicio", "Licença paga a partir de", date(2026, 7, 1), MES, "Primeiro mês com esse custo."),
    ("horas_gestao", "Horas de gestão do projeto", R["retorno"]["horas_plano"] - sum(ESFORCO[n] for n in range(1, 8)), "0", "Reuniões, comunicação e medição. Somam ao esforço das ações."),
    ("meta_pct", "Meta de chamados repetidos", 0.20, "0%", "Linha de meta do gráfico."),
    ("gatilho_pct", "Alarme de chamados repetidos", 0.25, "0%", "Dois meses seguidos acima disso trazem o plano de volta para a mesa."),
    ("gatilho_causa", "Chamados da mesma causa que abrem um item", 5, "0", "Contagem em 30 dias, em todas as lojas."),
    ("meses_encerrar", "Meses seguidos na meta para encerrar", 3, "0", "Evita comemorar um mês bom."),
    ("dias_aviso", "Dias de aviso antes do prazo", 15, "0", "Quando o alerta passa a mostrar que vence."),
]
for i, (nome, rot, valor, fmt, uso) in enumerate(PARAM, 5):
    celula(pa, f"A{i}", rot)
    celula(pa, f"B{i}", valor, entra=True, formato=fmt, centro=True)
    celula(pa, f"C{i}", uso)
    wb.defined_names[nome] = DefinedName(nome, attr_text=f"'Parâmetros'!$B${i}")
cabecalho(pa, 17, ["Status", "Risco", "Peso do risco"], 24)
STATUS = ["Ideia", "Aprovada", "Em andamento", "Medindo", "Encerrada", "Descartada"]
for i, s in enumerate(STATUS, 18):
    celula(pa, f"A{i}", s)
for i, (r, peso) in enumerate([("Baixo", 1.0), ("Médio", 0.8), ("Alto", 0.6)], 18):
    celula(pa, f"B{i}", r)
    celula(pa, f"C{i}", peso, entra=True, formato="0.0", centro=True)
pa["C17"].comment = Comment("Multiplica a prioridade. Risco alto vale menos na fila.", "Registro de melhorias")
larguras(pa, [44, 18, 74])
pagina(pa, uma=True)

# ------------------------------------------------------------------ registro
rg = wb.create_sheet("Registro", 0)
titulo(rg, "Registro de melhorias", "Uma linha por problema que volta. Amarelo você preenche, cinza a planilha calcula.")
CAB = ["Nº", "Aberto em", "O que volta", "Causa", "Ação", "Quem sente", "Dono", "Status", "Prazo", "Alerta", "Chamados por mês, antes", "Meta por mês",
       "Minutos por chamado", "Horas que devolve por mês", "Esforço em horas", "Risco", "Prioridade", "Ordem na fila", "Último mês medido", "Caminho andado",
       "Pode encerrar?", "Próximo passo ou aprendizado"]
cabecalho(rg, 4, CAB, 48)
FILA = '((H${0}:H${1}="Ideia")+(H${0}:H${1}="Aprovada"))'.format(PRIMEIRA, ULTIMA)
for i in range(PRIMEIRA, ULTIMA + 1):
    item = ITENS[i - PRIMEIRA] if i - PRIMEIRA < len(ITENS) else (None,) * 15
    n, aberto, volta, causa, acao, quem, dono, status, prazo, h_antes, meta, minu, esf, risco, prox = item
    for letra, v, fmt, centro, quebra in [("A", n, "0", True, False), ("B", aberto, DATA, True, False), ("C", volta, None, False, True), ("D", causa, None, False, True),
                                          ("E", acao, None, False, True), ("F", quem, None, False, True), ("G", dono, None, False, True), ("H", status, None, True, False),
                                          ("I", prazo, DATA, True, False), ("K", h_antes, "0", True, False), ("L", meta, "0", True, False), ("M", minu, "0.##", True, False),
                                          ("O", esf, "0", True, False), ("P", risco, None, True, False), ("V", prox, None, False, True)]:
        celula(rg, f"{letra}{i}", v, True, fmt, centro, quebra)
    formulas = {
        "J": (f'=IF(OR(H{i}="",H{i}="Encerrada",H{i}="Descartada",H{i}="Medindo"),"",IF(I{i}="","Sem prazo",IF(I{i}<hoje,"Atrasada",IF(I{i}-hoje<=dias_aviso,"Vence em "&INT(I{i}-hoje)&" d","No prazo"))))', None),
        "N": (f'=IF(OR(K{i}="",M{i}=""),"",(K{i}-L{i})*M{i}/60)', "0"),
        "Q": (f'=IF(OR(N{i}="",O{i}="",P{i}=""),"",IF(O{i}=0,"",ROUND(100*N{i}/O{i}*INDEX(\'Parâmetros\'!$C$18:$C$20,MATCH(P{i},\'Parâmetros\'!$B$18:$B$20,0)),0)))', "0"),
        "R": (f'=IF(OR(Q{i}="",AND(H{i}<>"Ideia",H{i}<>"Aprovada")),"",1+SUMPRODUCT({FILA}*(Q${PRIMEIRA}:Q${ULTIMA}<>"")*(Q${PRIMEIRA}:Q${ULTIMA}>Q{i})))', "0"),
        "S": (f'=IF(A{i}="","",IFERROR(INDEX(\'Medição\'!$P${PRIMEIRA}:$P${ULTIMA},MATCH(A{i},\'Medição\'!$A${PRIMEIRA}:$A${ULTIMA},0)),""))', "0"),
        "T": (f'=IF(OR(S{i}="",K{i}="",L{i}=""),"",IF(K{i}=L{i},"",MAX(0,MIN(1,(K{i}-S{i})/(K{i}-L{i})))))', "0%"),
        "U": (f'=IF(S{i}="","",IF(IFERROR(INDEX(\'Medição\'!$Q${PRIMEIRA}:$Q${ULTIMA},MATCH(A{i},\'Medição\'!$A${PRIMEIRA}:$A${ULTIMA},0)),0)>=meses_encerrar,"Sim","Ainda não"))', None),
    }
    for letra, (formula, fmt) in formulas.items():
        celula(rg, f"{letra}{i}", formula, formato=fmt, centro=True)
    rg.row_dimensions[i].height = 42 if n else 22
rg.freeze_panes = "D5"
rg.auto_filter.ref = f"A4:V{ULTIMA}"
larguras(rg, [7, 12, 32, 34, 36, 15, 20, 15, 12, 14, 13, 11, 12, 13, 11, 10, 12, 10, 12, 12, 12, 54])
rg["Q4"].comment = Comment("Horas devolvidas por mês para cada 100 horas de esforço, com desconto pelo risco. Quanto maior, antes entra.", "Registro de melhorias")
rg["R4"].comment = Comment("Só entra na fila o que está como Ideia ou Aprovada.", "Registro de melhorias")
rg["U4"].comment = Comment("Libera quando os últimos meses medidos ficaram dentro da meta. O número de meses está em Parâmetros.", "Registro de melhorias")
rg["K4"].comment = Comment("Média de chamados dessa causa por mês, antes da ação. No exemplo, média de jun/2025 a mai/2026 do estudo fictício.", "Registro de melhorias")
faixa_r = lambda letra: f"{letra}{PRIMEIRA}:{letra}{ULTIMA}"
for formula, alvo in [("'Parâmetros'!$A$18:$A$23", "H"), ("'Parâmetros'!$B$18:$B$20", "P")]:
    dv = DataValidation(type="list", formula1=f"={formula}", allow_blank=True, showErrorMessage=True, errorTitle="Escolha da lista", error="Use uma das opções da lista. Ela fica na aba Parâmetros.")
    rg.add_data_validation(dv)
    dv.add(faixa_r(alvo))
dv = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=True, showErrorMessage=True, errorTitle="Só número", error="Digite um número a partir de zero.")
rg.add_data_validation(dv)
for letra in "KLMO":
    dv.add(faixa_r(letra))
cheio = lambda cor: PatternFill("solid", bgColor=cor)
P = PRIMEIRA
for cond, cor, letra in [(f'$J{P}="Atrasada"', "F9D5C4", "J"), (f'LEFT($J{P},5)="Vence"', "FCE7B8", "J"), (f'$J{P}="Sem prazo"', "FCE7B8", "J"),
                         (f'$H{P}="Encerrada"', "CDEBDD", "H"), (f'$H{P}="Medindo"', "D9ECF7", "H"), (f'$H{P}="Em andamento"', "FCE7B8", "H"), (f'$H{P}="Descartada"', "DEE4EB", "H"),
                         (f'$U{P}="Sim"', "CDEBDD", "U")]:
    rg.conditional_formatting.add(faixa_r(letra), FormulaRule(formula=[cond], fill=cheio(cor)))
rg.conditional_formatting.add(faixa_r("T"), DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="7CC9B0", showValue=True))
pagina(rg, f"A1:V{PRIMEIRA + 24}")
rg.print_title_rows = "4:4"

# ------------------------------------------------------------------ medição
me = wb.create_sheet("Medição", 1)
titulo(me, "Medição", "Todo mês, anote quantos chamados daquela causa entraram. É essa linha que prova que a melhoria pegou.")
cabecalho(me, 4, ["Nº", "Ação", "Meta por mês"] + [None] * 12 + ["Último valor", "Meses seguidos na meta"], 34)
me["D4"] = date(2026, 6, 1)
for k in range(5, 16):
    me.cell(4, k, f"=EDATE({col(k - 1)}4,1)")
for k in range(4, 16):
    me.cell(4, k).number_format = MES
    me.cell(4, k).alignment = Alignment(horizontal="center", vertical="center")
me["D4"].comment = Comment("Mude só este mês. Os outros acompanham.", "Registro de melhorias")
ordem_med = list(MEDICAO)
for i in range(PRIMEIRA, ULTIMA + 1):
    k = i - PRIMEIRA
    n = ordem_med[k] if k < len(ordem_med) else None
    celula(me, f"A{i}", n, True, "0", True)
    busca = f"MATCH(A{i},Registro!$A${PRIMEIRA}:$A${ULTIMA},0)"
    celula(me, f"B{i}", f'=IF(A{i}="","",IFERROR(INDEX(Registro!$E${PRIMEIRA}:$E${ULTIMA},{busca}),"Nº não está no Registro"))')
    celula(me, f"C{i}", f'=IF(A{i}="","",IFERROR(INDEX(Registro!$L${PRIMEIRA}:$L${ULTIMA},{busca}),""))', formato="0", centro=True)
    for j in range(12):
        v = MEDICAO[n][j] if n and j < 6 else None
        celula(me, f"{col(4 + j)}{i}", v, True, "0", True)
    celula(me, f"P{i}", f'=IF(COUNT(D{i}:O{i})=0,"",LOOKUP(9.99E+307,D{i}:O{i}))', formato="0", centro=True)
    celula(me, f"Q{i}", f'=IF(COUNT(D{i}:O{i})=0,"",MATCH(9.99E+307,D{i}:O{i})-SUMPRODUCT(MAX((D{i}:O{i}<>"")*(D{i}:O{i}>C{i})*(COLUMN(D{i}:O{i})-COLUMN(D{i})+1))))', formato="0", centro=True)
me.conditional_formatting.add(f"D{P}:O{ULTIMA}", FormulaRule(formula=[f'AND(D{P}<>"",$C{P}<>"",D{P}<=$C{P})'], fill=cheio("CDEBDD")))
me.conditional_formatting.add(f"Q{P}:Q{ULTIMA}", FormulaRule(formula=[f'AND($Q{P}<>"",$Q{P}>=meses_encerrar)'], fill=cheio("CDEBDD")))
me.freeze_panes = "D5"
larguras(me, [6, 58, 11] + [8.5] * 12 + [11, 14])
pagina(me, f"A1:Q{PRIMEIRA + 24}")

# ------------------------------------------------------------------ indicadores
ind = wb.create_sheet("Indicadores", 2)
titulo(ind, "Indicadores do mês", "Uma linha por mês. O percentual, a meta e o alarme saem sozinhos.")
cabecalho(ind, 4, ["Mês", "Fase", "Chamados", "Repetidos", "% repetidos", "Meta", "Alarme em", "Tocou?", "Horas com repetidos", "SLA geral", "SLA dos chamados novos", "Satisfação de quem abriu (1 a 5)"], 44)
linhas_mes = list(R["por_mes"].items())
for i in range(5, MESES_LINHA + 5):
    k = i - 5
    m, v = linhas_mes[k] if k < len(linhas_mes) else (None, None)
    celula(ind, f"A{i}", date(int(m[:4]), int(m[5:]), 1) if m else None, True, MES, True)
    celula(ind, f"B{i}", ("Antes" if m in MESES_BASE else "Projeto") if m else None, True, centro=True)
    celula(ind, f"C{i}", v["chamados"] if v else None, True, "0", True)
    celula(ind, f"D{i}", v["repetidos"] if v else None, True, "0", True)
    celula(ind, f"E{i}", f'=IF(OR(C{i}="",C{i}=0,D{i}=""),"",D{i}/C{i})', formato="0.0%", centro=True)
    celula(ind, f"F{i}", f"=IF(A{i}=\"\",\"\",meta_pct)", formato="0%", centro=True)
    celula(ind, f"G{i}", f"=IF(A{i}=\"\",\"\",gatilho_pct)", formato="0%", centro=True)
    ant = f'IF(ISNUMBER(E{i - 1}),E{i - 1}>gatilho_pct,FALSE)' if i > 5 else "FALSE"
    celula(ind, f"H{i}", f'=IF(OR(NOT(ISNUMBER(E{i})),B{i}="Antes"),"",IF(AND(E{i}>gatilho_pct,{ant}),"Alarme","Não"))', centro=True)
    celula(ind, f"I{i}", round(v["horas_repetidos"], 2) if v else None, True, "0", True)
    celula(ind, f"J{i}", round(v["sla"], 4) if v else None, True, "0.0%", True)
    celula(ind, f"K{i}", round(v["sla_novos"], 4) if v else None, True, "0.0%", True)
    celula(ind, f"L{i}", round(v["satisfacao"], 2) if v else None, True, "0.0", True)
fim_i = MESES_LINHA + 4
dv = DataValidation(type="list", formula1='"Antes,Projeto,Rotina"', allow_blank=True)
ind.add_data_validation(dv)
dv.add(f"B5:B{fim_i}")
ind.conditional_formatting.add(f"H5:H{fim_i}", FormulaRule(formula=['$H5="Alarme"'], fill=cheio("F9D5C4")))
# Janela dos últimos 18 meses. É ela que alimenta o gráfico do Painel, para ele andar sozinho.
JANELA = 18
cabecalho(ind, 4, ["Mês", "Repetidos", "Meta", "Alarme"], 44, 14)
ind["N3"] = "Últimos 18 meses, para o gráfico do Painel"
ind["N3"].font = f(CINZA, tam=9)
for k in range(1, JANELA + 1):
    i, posicao = 4 + k, f"COUNT($C$5:$C${fim_i})-{JANELA}+{k}"
    for letra, origem, fmt in [("N", "A", MES), ("O", "E", "0.0%"), ("P", "F", "0%"), ("Q", "G", "0%")]:
        celula(ind, f"{letra}{i}", f"=IF({posicao}<1,NA(),INDEX(${origem}$5:${origem}${fim_i},{posicao}))", formato=fmt, centro=True)
ind.conditional_formatting.add(f"N5:Q{4 + JANELA}", FormulaRule(formula=["ISNA(N5)"], font=Font(color="EEF3F8")))
ind["H4"].comment = Comment("Toca quando dois meses seguidos passam do limite. Não avalia os meses marcados como Antes.", "Registro de melhorias")
ind["K4"].comment = Comment("Chamado repetido é fácil e puxa o SLA para cima. Quando ele some, o SLA geral pode cair sem ninguém ter piorado. Por isso os novos ficam separados.", "Registro de melhorias")
ind.freeze_panes = "B5"
larguras(ind, [11, 11, 11, 11, 12, 9, 10, 10, 13, 11, 14, 15, 4, 11, 11, 9, 9])
pagina(ind, "A1:L34", True)

# ------------------------------------------------------------------ retorno
re = wb.create_sheet("Retorno", 3)
titulo(re, "Retorno", "Quanto custou, quanto já voltou e quando se paga. Tudo vem das outras abas.")
RESUMO = [
    ("Horas com repetidos por mês, antes", f'=AVERAGEIFS(Indicadores!I5:I{fim_i},Indicadores!B5:B{fim_i},"Antes")', "0.0"),
    ("Horas investidas (ações em medição ou encerradas, mais gestão)", f'=SUMIFS(Registro!O{P}:O{ULTIMA},Registro!H{P}:H{ULTIMA},"Medindo")+SUMIFS(Registro!O{P}:O{ULTIMA},Registro!H{P}:H{ULTIMA},"Encerrada")+horas_gestao', "0"),
    ("Investimento", "=B5*custo_hora", '"R$" #,##0'),
    ("Já voltou até agora", "=IF(COUNT(G14:G49)=0,0,LOOKUP(9.99E+307,G14:G49))", '"R$" #,##0'),
    ("Parte do investimento recuperada", '=IF(B6=0,"",B7/B6)', "0%"),
    ("Mês em que se paga, no ritmo do último mês", '=IF(COUNT(G14:G49)=0,"",IF(B7>=B6,"Já se pagou",IF(LOOKUP(9.99E+307,F14:F49)<=0,"Não se paga nesse ritmo",EDATE(MAX(A14:A49),ROUNDUP((B6-B7)/LOOKUP(9.99E+307,F14:F49),0)))))', MES),
]
for i, (rot, formula, fmt) in enumerate(RESUMO, 4):
    celula(re, f"A{i}", rot)
    celula(re, f"B{i}", formula, formato=fmt, centro=True, negrito=True)
celula(re, "A10", "A conta usa só o tempo da equipe. O tempo de quem espera na loja fica de fora e deixa o resultado mais conservador.", quebra=True)
re.merge_cells("A10:G10")
re.row_dimensions[10].height = 30
cabecalho(re, 13, ["Mês", "Horas com repetidos", "Horas ganhas", "Valor das horas", "Licença", "Líquido do mês", "Acumulado"], 32)
for k in range(36):
    i, orig = 14 + k, 17 + k  # a linha 17 de Indicadores é o primeiro mês do projeto
    if orig > fim_i:
        break
    tem = f'AND(ISNUMBER(Indicadores!A{orig}),ISNUMBER(Indicadores!I{orig}),Indicadores!B{orig}<>"Antes")'
    celula(re, f"A{i}", f'=IF({tem},Indicadores!A{orig},"")', formato=MES, centro=True)
    celula(re, f"B{i}", f'=IF(A{i}="","",Indicadores!I{orig})', formato="0", centro=True)
    celula(re, f"C{i}", f'=IF(A{i}="","",$B$4-B{i})', formato="0", centro=True)
    celula(re, f"D{i}", f'=IF(A{i}="","",C{i}*custo_hora)', formato='"R$" #,##0;[Red]-"R$" #,##0', centro=True)
    celula(re, f"E{i}", f'=IF(A{i}="","",IF(A{i}>=licenca_inicio,licenca_mes,0))', formato='"R$" #,##0;-"R$" #,##0;"-"', centro=True)
    celula(re, f"F{i}", f'=IF(A{i}="","",D{i}-E{i})', formato='"R$" #,##0;[Red]-"R$" #,##0', centro=True)
    celula(re, f"G{i}", f'=IF(A{i}="","",SUM(F$14:F{i}))', formato='"R$" #,##0;[Red]-"R$" #,##0', centro=True)
larguras(re, [60, 20, 14, 16, 12, 16, 14])
pagina(re, "A1:G32", True)

# ------------------------------------------------------------------ painel
pn = wb.create_sheet("Painel", 0)
titulo(pn, "Painel de melhorias", "Uma página para a reunião do mês. Nada aqui é digitado.")
ult = f"MATCH(9.99E+307,Indicadores!C5:C{fim_i})"
CARTOES = [
    ("Chamados repetidos no último mês", f"=INDEX(Indicadores!E5:E{fim_i},{ult})", "0%", f'="antes eram "&TEXT(SUMIFS(Indicadores!D5:D{fim_i},Indicadores!B5:B{fim_i},"Antes")/SUMIFS(Indicadores!C5:C{fim_i},Indicadores!B5:B{fim_i},"Antes"),"0%")'),
    ("Horas devolvidas no último mês", "=IF(COUNT(Retorno!C14:C49)=0,0,LOOKUP(9.99E+307,Retorno!C14:C49))", '0" h"', '="de "&TEXT(Retorno!B4,"0")&" h gastas por mês antes"'),
    ("Investimento recuperado", "=Retorno!B8", "0%", '=IF(ISNUMBER(Retorno!B9),"se paga em "&TEXT(MONTH(Retorno!B9),"00")&"/"&YEAR(Retorno!B9),Retorno!B9)'),
    ("Itens atrasados", f'=COUNTIF(Registro!J{P}:J{ULTIMA},"Atrasada")', "0", f'=COUNTIF(Registro!H{P}:H{ULTIMA},"Ideia")+COUNTIF(Registro!H{P}:H{ULTIMA},"Aprovada")+COUNTIF(Registro!H{P}:H{ULTIMA},"Em andamento")+COUNTIF(Registro!H{P}:H{ULTIMA},"Medindo")&" itens abertos"'),
]
for k, (rot, valor, fmt, nota) in enumerate(CARTOES):
    a, b = col(1 + 2 * k), col(2 + 2 * k)
    for linha, conteudo, fonte, alt in [(4, rot, f(CINZA, True), 24), (5, valor, f(VERDE, True, 26), 44), (6, nota, f(CINZA), 22)]:
        pn.merge_cells(f"{a}{linha}:{b}{linha}")
        c = pn[f"{a}{linha}"]
        c.value, c.font, c.fill = conteudo, fonte, FAIXA
        c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        pn[f"{b}{linha}"].fill = FAIXA
        pn.row_dimensions[linha].height = alt
    pn[f"{a}5"].number_format = fmt
    for linha in (4, 5, 6):
        pn[f"{a}{linha}"].border = Border(left=Side(style="medium", color=VERDE))

pn["A8"] = "Próximos da fila"
pn["A8"].font = f(negrito=True, tam=12)
cabecalho(pn, 9, ["Ordem", "Ação", None, None, "Dono", "Horas por mês", "Esforço", "Prazo"], 24)
pn.merge_cells("B9:D9")
for k in range(1, 6):
    i = 9 + k
    acha = f"MATCH($A{i},Registro!$R${P}:$R${ULTIMA},0)"
    celula(pn, f"A{i}", k, formato="0", centro=True)
    for letra, origem, fmt, centro in [("B", "E", None, False), ("E", "G", None, False), ("F", "N", "0", True), ("G", "O", "0", True), ("H", "I", DATA, True)]:
        valor = f"INDEX(Registro!${origem}${P}:${origem}${ULTIMA},{acha})"
        celula(pn, f"{letra}{i}", f'=IFERROR(IF({valor}="","sem prazo",{valor}),"")', formato=fmt, centro=centro)
    for letra in "CD":
        celula(pn, f"{letra}{i}")
    pn.merge_cells(f"B{i}:D{i}")
    pn.row_dimensions[i].height = 22
pn["A16"] = "Itens por status"
pn["A16"].font = f(negrito=True, tam=12)
for k, s in enumerate(STATUS):
    c1, c2 = f"{col(1 + k)}17", f"{col(1 + k)}18"
    celula(pn, c1, s, centro=True)
    pn[c1].font = f(CINZA, True)
    celula(pn, c2, f'=COUNTIF(Registro!$H${P}:$H${ULTIMA},{col(1 + k)}17)', formato="0", centro=True, negrito=True)
    pn[c2].font = f(negrito=True, tam=14)
pn.row_dimensions[18].height = 28


def estilo_grafico(g, titulo_g, w, h):
    g.title, g.width, g.height, g.roundedCorners = titulo_g, w, h, False
    g.title.overlay = False
    if g.legend:
        g.legend.position, g.legend.overlay = "b", False
    g.x_axis.delete = g.y_axis.delete = False
    g.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="E3E9F1", w=6350))


g1 = LineChart()
g1.add_data(Reference(ind, min_col=15, max_col=17, min_row=4, max_row=4 + JANELA), titles_from_data=True)
g1.set_categories(Reference(ind, min_col=14, min_row=5, max_row=4 + JANELA))
estilo_grafico(g1, "Chamados repetidos, em % do total", 17.0, 8.6)
for s, (cor, traco, larg) in zip(g1.series, [("D9641E", None, 28575), ("126950", "dash", 15875), ("8697AC", "sysDash", 15875)]):
    s.graphicalProperties.line.solidFill, s.graphicalProperties.line.width, s.smooth = cor, larg, False
    if traco:
        s.graphicalProperties.line.dashStyle = traco
    s.marker.symbol = "none"
g1.y_axis.scaling.min, g1.y_axis.scaling.max, g1.y_axis.number_format, g1.x_axis.number_format = 0, 0.5, "0%", MES
g1.x_axis.tickLblSkip = 3
g1.y_axis.majorUnit = 0.1
pn.add_chart(g1, "A20")

g2 = BarChart()
g2.type = "col"
g2.add_data(Reference(re, min_col=3, min_row=13, max_row=25), titles_from_data=True)
g2.set_categories(Reference(re, min_col=1, min_row=14, max_row=25))
estilo_grafico(g2, "Horas devolvidas por mês", 9.7, 8.6)
g2.legend = None
g2.series[0].graphicalProperties.solidFill = "00897B"
g2.gapWidth = 60
g2.y_axis.number_format, g2.x_axis.number_format = "0", MES
pn.add_chart(g2, "F20")
larguras(pn, [17, 17, 17, 17, 21, 17, 17, 17])
pagina(pn, "A1:H38", True)

# ------------------------------------------------------------------ comece aqui
ca = wb.create_sheet("Comece aqui", 0)
ca.sheet_view.showGridLines = False
larguras(ca, [3, 24, 92])
ca["B2"], ca["B3"] = "Registro de melhorias", "Para transformar o chamado que volta em melhoria com dono, prazo e prova."
ca["B2"].font, ca["B3"].font = f(negrito=True, tam=20), f(CINZA, tam=12)
ca.row_dimensions[2].height = 32
linha = 5


def secao(texto):
    global linha
    ca[f"B{linha}"] = texto
    ca[f"B{linha}"].font = f(VERDE, True, 13)
    ca.row_dimensions[linha].height = 24
    linha += 1


def par(a, b, preench=None, alt=32):
    global linha
    ca[f"B{linha}"], ca[f"C{linha}"] = a, b
    ca[f"B{linha}"].font, ca[f"C{linha}"].font = f(negrito=True), f()
    for letra in "BC":
        ca[f"{letra}{linha}"].alignment = Alignment(vertical="center", wrap_text=True, indent=1 if letra == "B" and preench else 0)
        ca[f"{letra}{linha}"].border = Border(bottom=FINA)
    if preench:
        ca[f"B{linha}"].fill = preench
    ca.row_dimensions[linha].height = alt
    linha += 1


secao("Como usar")
par("1. Registre o que volta", "Na aba Registro, cada linha é um problema que se repete. Escreva a causa, a ação, quem sente e quem é o dono.")
par("2. Deixe a fila se ordenar", "Preencha chamados por mês, meta, minutos, esforço e risco. A planilha calcula as horas que a ação devolve e sugere a ordem. Quem decide é o grupo.")
par("3. Meça todo mês", "Na aba Medição, anote quantos chamados daquela causa entraram. Na aba Indicadores, os números gerais do mês.")
par("4. Encerre só com prova", "A coluna Pode encerrar libera depois de três meses seguidos dentro da meta. Antes disso, um mês bom ainda é só um mês bom.")
linha += 1
secao("Cores")
par("Amarelo", "Você preenche. Números digitados ficam em azul.", ENTRA, 22)
par("Cinza", "A planilha calcula. Não digite por cima.", CALC, 22)
linha += 1
secao("Abas")
for a, b in [("Painel", "O resumo para a reunião do mês, com gráfico."), ("Registro", "A lista de problemas, ações, donos, prazos e prioridade."), ("Medição", "Os chamados de cada causa, mês a mês."),
             ("Indicadores", "Percentual de repetidos, SLA e satisfação, com alarme."), ("Retorno", "Investimento, valor que já voltou e mês em que se paga."), ("Parâmetros", "Custo da hora, metas, limites e listas.")]:
    par(a, b, alt=20)
linha += 1
secao("Sobre o exemplo")
par("Dados fictícios", "As linhas preenchidas são do estudo O chamado que volta todo mês, de uma rede de varejo fictícia. Para começar o seu, apague o conteúdo das células amarelas e mantenha as cinzas.")
par("Autor", "Fabrício Futagawa. Pode copiar, adaptar e usar na sua equipe.", alt=22)
ca[f"C{linha}"] = "https://ffutagawa.github.io/Portfolio-Governanca-TI/melhoria-continua/"
ca[f"C{linha}"].hyperlink = ca[f"C{linha}"].value
ca[f"C{linha}"].font = Font(name=FONTE, size=10, color="0B6672", underline="single")
pagina(ca, uma=True)

ordem = ["Comece aqui", "Painel", "Registro", "Medição", "Indicadores", "Retorno", "Parâmetros"]
wb._sheets = [wb[n] for n in ordem]
for ws, cor in zip(wb, ["126950", "126950", "D9641E", "D9641E", "D9641E", "8697AC", "8697AC"]):
    ws.sheet_properties.tabColor = cor
wb.active = 0
for ws in wb:
    ws.sheet_view.tabSelected = ws.title == "Comece aqui"
wb.properties.title, wb.properties.creator = "Registro de melhorias", "Fabrício Futagawa"
SAIDA.parent.mkdir(parents=True, exist_ok=True)
wb.save(SAIDA)
print("gerada:", SAIDA.relative_to(RAIZ))

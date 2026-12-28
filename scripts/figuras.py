"""Desenha as figuras dos estudos: a mesma peça (um chamado) contando o antes e o depois.

Cada figura é um SVG de 360 x 230 (as do estudo de melhoria contínua têm formato próprio). Cada peça guarda a posição e a cor dos dois estados em
variáveis CSS (--a e --b), e assets/figuras.css anima a passagem de um para o outro.
As figuras "painel" e "nivel" usam os 90 incidentes do projeto Painel-incidentes-sla
(resumidos em DADOS_PAINEL, abaixo) e a figura "dmaic" usa os 72 chamados do projeto
DMAIC-sla-fiscal (DADOS_DMAIC). As outras ilustram o texto do próprio estudo.

Uso: python3 scripts/figuras.py   (reescreve o trecho entre <!-- figura:x --> e <!-- /figura --> nas páginas)
"""
import random
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

# módulo, prioridade e tempo gasto dividido pelo prazo, em ordem de abertura. Fonte: dados/incidentes.csv
# do repositório Painel-incidentes-sla (base fictícia). Acima de 1,00 o prazo estourou.
DADOS_PAINEL = """
Fiscal:P1:0.700 Estoque:P4:0.406 Fiscal:P3:0.494 Fiscal:P3:0.408 Vendas:P3:0.265 Fiscal:P2:0.396
Vendas:P3:0.542 Estoque:P3:0.333 Financeiro:P3:0.265 Estoque:P4:0.332 Vendas:P1:0.708 Fiscal:P4:0.634
Fiscal:P3:1.538 Estoque:P3:0.312 Estoque:P2:1.121 Financeiro:P2:0.846 Fiscal:P3:0.771 Estoque:P2:0.396
Estoque:P3:0.917 Fiscal:P3:0.892 Financeiro:P3:0.671 Financeiro:P1:0.725 Fiscal:P2:1.529 Vendas:P3:0.915
Financeiro:P2:0.379 Fiscal:P1:0.292 Estoque:P4:0.566 Financeiro:P2:0.321 Fiscal:P2:1.546 Fiscal:P3:1.248
Estoque:P2:0.396 Financeiro:P4:0.362 Fiscal:P2:1.400 Fiscal:P4:0.305 Fiscal:P4:1.521 Fiscal:P4:0.484
Estoque:P2:0.329 Vendas:P2:0.575 Financeiro:P2:0.517 Fiscal:P2:0.537 Estoque:P2:0.704 Fiscal:P2:0.296
Financeiro:P1:0.633 Vendas:P4:0.242 Financeiro:P4:1.089 Estoque:P4:0.201 Fiscal:P2:0.442 Fiscal:P3:0.881
Estoque:P2:0.554 Estoque:P2:0.558 Fiscal:P4:0.580 Estoque:P4:0.591 Financeiro:P2:0.821 Vendas:P3:0.237
Fiscal:P1:1.308 Financeiro:P1:0.525 Fiscal:P3:0.233 Estoque:P3:0.567 Vendas:P2:0.417 Fiscal:P3:0.202
Vendas:P3:1.352 Fiscal:P3:0.287 Fiscal:P3:0.887 Estoque:P1:0.242 Financeiro:P4:0.504 Fiscal:P4:0.897
Financeiro:P3:0.369 Vendas:P3:0.683 Estoque:P3:0.883 Financeiro:P2:0.729 Financeiro:P2:0.367 Estoque:P4:0.406
Fiscal:P3:0.567 Fiscal:P4:0.431 Estoque:P3:0.850 Vendas:P2:0.621 Fiscal:P2:0.358 Fiscal:P2:0.325
Estoque:P2:0.458 Fiscal:P3:0.217 Financeiro:P4:0.686 Vendas:P1:0.792 Fiscal:P3:1.379 Estoque:P1:0.608
Fiscal:P3:0.738 Estoque:P4:0.912 Fiscal:P1:0.917 Fiscal:P3:0.379 Financeiro:P4:0.449 Estoque:P3:1.337
"""

# chamados fiscais em ordem de abertura, 12 por mês, de maio a outubro. c = aberto com os dados mínimos,
# i = incompleto; maiúscula = estourou o prazo. Fonte: dados/chamados_fiscais.csv do repositório DMAIC-sla-fiscal (base fictícia).
DADOS_DMAIC = "ccccccIcicic icIiccccccii CcIcicIcIccI cccciIiiIcII IiIiicciiIcc ccicicccIicc"

TICKET = "M-9-8H9a3 3 0 0 1 3 3v2.4a2.6 2.6 0 0 0 0 5.2V5a3 3 0 0 1-3 3H-9a3 3 0 0 1-3-3V2.6a2.6 2.6 0 0 0 0-5.2V-5a3 3 0 0 1 3-3z"


def n(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


def bilhete(w, h, r=6, m=6, x=0, y=0):
    """Contorno de um bilhete de qualquer tamanho, com o picote dos dois lados. Canto em (x, y)."""
    meio = h / 2
    return (f"M{n(x+r)} {n(y)}h{n(w-2*r)}a{r} {r} 0 0 1 {r} {r}v{n(meio-m-r)}a{m} {m} 0 0 0 0 {2*m}v{n(meio-m-r)}a{r} {r} 0 0 1-{r} {r}"
            f"h-{n(w-2*r)}a{r} {r} 0 0 1-{r}-{r}v-{n(meio-m-r)}a{m} {m} 0 0 0 0-{2*m}v-{n(meio-m-r)}a{r} {r} 0 0 1 {r}-{r}z")


def peca(a, b, cores, sa=1, sb=None, ra=0, rb=0, d=0.0, extra=""):
    """Um chamado: sai de a, chega em b. cores = letra do antes + letra do depois."""
    st = f"--a:{n(a[0])}px,{n(a[1])}px;--b:{n(b[0])}px,{n(b[1])}px"
    if ra: st += f";--ra:{n(ra)}deg"
    if rb: st += f";--rb:{n(rb)}deg"
    if sa != 1: st += f";--sa:{sa:g}"
    if sb is not None and sb != sa: st += f";--sb:{sb:g}"
    if d: st += f";--d:{d:.2f}s"
    return f'<use href="#tk" class="t a{cores[0]} d{cores[1]}{extra}" style="{st}"/>'


def txt(x, y, s, cls="", anc=None, extra=""):
    a = f' text-anchor="{anc}"' if anc else ""
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{n(x)}" y="{n(y)}"{a}{c}{extra}>{s}</text>'


def espalha(q, x0, y0, x1, y1, semente, folga):
    """Pontos soltos, mas sem amontoar: cada novo ponto é o mais afastado entre vários sorteios."""
    rnd = random.Random(semente); pts = []
    for _ in range(q):
        melhor, dist = None, -1
        for _ in range(folga):
            p = (rnd.uniform(x0, x1), rnd.uniform(y0, y1))
            dd = min(((p[0]-o[0])**2 + (1.4*(p[1]-o[1]))**2 for o in pts), default=1e9)
            if dd > dist: melhor, dist = p, dd
        pts.append(melhor)
    return pts, rnd


def dados():
    linhas = [l.split() for l in DADOS_PAINEL.strip().splitlines()]
    return [(m, p, float(r)) for l in linhas for m, p, r in [x.split(":") for x in l]]


# ------------------------------------------------------------------------------------------- figuras
def melhoria():
    """100 chamados, 38 repetidos antes e 19 depois. Mesmos números do estudo."""
    o = []
    for i in range(100):
        c, l = i % 10, i // 10
        p = (28 + c * 33.8, 24 + l * 23.6)
        o.append(peca(p, p, ("r" if i < 38 else "n") + ("r" if i < 19 else "n"), sa=1.2, d=.03 * (37 - i) if 19 <= i < 38 else 0))
    o.append(txt(12, 306, "38", "num a") + txt(12, 306, "19", "num d"))
    o.append(txt(88, 287, "de cada 100") + txt(88, 302, "já tinham sido resolvidos antes", "a") + txt(88, 302, "ainda voltam", "d"))
    return "".join(o)


def faixa():
    """Os mesmos 100 chamados em 20 x 5, para a faixa do estudo principal na página inicial."""
    o = []
    for i in range(100):
        c, l = i % 20, i // 20
        p = (13 + c * 29.65, 9 + l * 22)
        o.append(peca(p, p, ("r" if i < 38 else "n") + ("r" if i < 19 else "n"), sa=1.07, d=.03 * (37 - i) if 19 <= i < 38 else 0))
    o.append(txt(-2, 172, "38", "num a") + txt(-2, 172, "19", "num d"))
    o.append(txt(86, 148, "de cada 100") + txt(86, 169, "já tinham sido resolvidos antes", "a") + txt(86, 169, "ainda voltam", "d"))
    return "".join(o)


def painel():
    """90 incidentes: na ordem de chegada e, depois, separados por módulo."""
    base = dados(); o = []
    grupos = [("Fiscal", 6), ("Estoque", 4), ("Financeiro", 3), ("Vendas", 2)]
    passo, folga, x0 = 19.2, 13, 17
    inicio = {}; x = x0
    for g, col in grupos:
        inicio[g] = (x, col); x += col * passo + folga
    vagas = {}
    for g, col in grupos:
        # atrasados embaixo, juntos
        cel = [(c, l) for l in range(5, -1, -1) for c in range(col)]
        vagas[g] = {"r": iter(cel)}
        atr = sum(1 for m, _, r in base if m == g and r > 1)
        vagas[g] = {"r": iter(cel[:atr]), "n": iter(cel[atr:])}
    for i, (m, _, r) in enumerate(base):
        c, l = i % 15, i // 15
        a = (26 + c * 22, 58 + l * 23)
        cor = "r" if r > 1 else "n"
        cc, ll = next(vagas[m][cor]); xg, _ = inicio[m]
        b = (xg + 8 + cc * passo, 34 + ll * 23)
        o.append(peca(a, b, cor + cor, sa=.76, sb=.68, d=.004 * i))
    for g, col in grupos:
        xg, _ = inicio[g]; tot = sum(1 for m, _, _ in base if m == g); atr = sum(1 for m, _, r in base if m == g and r > 1)
        o.append(txt(xg, 184, g, "d forte") + txt(xg, 201, f"{atr} de {tot}", "d" + (" lar" if g == "Fiscal" else "")))
    return "".join(o)


def incidentes():
    """Pilha sem critério e, depois, matriz de impacto e urgência."""
    o = []; X0, Y0, W, H, G = 61, 14, 91, 56, 7
    mapa = [["P3", "P2", "P1"], ["P4", "P3", "P2"], ["P4", "P4", "P3"]]
    qtd = [[2, 2, 1], [3, 3, 2], [3, 2, 2]]
    for l in range(3):
        for c in range(3):
            x, y = X0 + c * (W + G), Y0 + l * (H + G)
            o.append(f'<rect class="d cel c{mapa[l][c][1]}" x="{x}" y="{y}" width="{W}" height="{H}" rx="7"/>' + txt(x + 9, y + 18, mapa[l][c], f"d forte t{mapa[l][c][1]}"))
    for l, r in enumerate(("alto", "médio", "baixo")): o.append(txt(X0 - 9, Y0 + l * (H + G) + H / 2 + (11 if l == 0 else 4), r, "d fraco", "end"))
    o.append(txt(X0 - 9, Y0 + H / 2 - 4, "impacto", "d fraco", "end"))
    for c, r in enumerate(("urgência baixa", "média", "alta")): o.append(txt(X0 + c * (W + G) + W / 2, 218, r, "d fraco", "middle"))
    pts, rnd = espalha(20, 62, 38, 298, 192, 11, 5); k = 0
    for l in range(3):
        for c in range(3):
            for j in range(qtd[l][c]):
                x, y = X0 + c * (W + G), Y0 + l * (H + G)
                b = (x + 21 + j * 25.5, y + 39)
                o.append(peca(pts[k], b, "r" + mapa[l][c][1], sa=1.25, sb=.92, ra=rnd.uniform(-48, 48), d=.02 * k)); k += 1
    return "".join(o)


def mudancas():
    """A mesma GMUD: primeiro só perguntas, depois respostas e o carimbo."""
    o = ['<g class="folha">', f'<path class="papel" d="{bilhete(296, 188, 10, 11, 32, 21)}"/>', '<path class="picote" d="M32 68H328" stroke-dasharray="3 5"/>']
    o.append(txt(56, 50, "Mudança no ERP", "titulo"))
    itens = [("Qual é o risco?", "Risco avaliado"), ("Quem autorizou?", "Autorização registrada"), ("Quando entra?", "Janela combinada"), ("E se falhar?", "Reversão pronta")]
    for i, (q, r) in enumerate(itens):
        y = 93 + i * 29
        o.append(f'<circle class="vazio" cx="63" cy="{y-5}" r="8" style="--d:{.12*i:.2f}s"/><path class="visto" d="M59 {y-5}l3 3.2 5.4-6.4" style="--d:{.12*i+.1:.2f}s"/>')
        o.append(txt(82, y, q, "a item") + txt(82, y, r, "d item", extra=f' style="--d:{.12*i:.2f}s"'))
    o.append('</g><g class="carimbo"><rect x="-52" y="-17" width="104" height="34" rx="6"/><text text-anchor="middle" y="5">AUTORIZADA</text></g>')
    return "".join(o)


def problemas():
    """Chamados soltos e, depois, ligados à mesma causa."""
    import math
    o = []; cx, cy = 180, 113; q = 14
    pts, rnd = espalha(q, 34, 26, 326, 202, 5, 9)
    alvo = [(cx + 136 * math.cos(2 * math.pi * i / q - 1.57), cy + 84 * math.sin(2 * math.pi * i / q - 1.57)) for i in range(q)]
    # cada chamado vai para a vaga livre mais próxima, para os caminhos não se cruzarem à toa
    livres = list(range(q)); par = {}
    for i in sorted(range(q), key=lambda i: -((pts[i][0]-cx)**2 + (pts[i][1]-cy)**2)):
        j = min(livres, key=lambda j: (pts[i][0]-alvo[j][0])**2 + (pts[i][1]-alvo[j][1])**2); livres.remove(j); par[i] = j
    for j, (x, y) in enumerate(alvo):
        o.append(f'<path class="fio" d="M{n(x)} {n(y)}L{cx} {cy}" pathLength="1" style="--d:{.35+.025*j:.2f}s"/>')
    for i in range(q): o.append(peca(pts[i], alvo[par[i]], "rl", sa=1.15, sb=1.02, ra=rnd.uniform(-34, 34), d=.02 * i))
    o.append(f'<g class="causa"><circle r="33"/><text text-anchor="middle" y="-2">mesma</text><text text-anchor="middle" y="14">causa</text></g>')
    return "".join(o)


def nivel():
    """Os 90 incidentes do painel, cada um na fração do prazo que gastou."""
    base = dados(); o = []; prazo = {"P1": "2 h", "P2": "4 h", "P3": "8 h", "P4": "16 h"}
    X0, ESC = 44, 186
    for li, p in enumerate(("P1", "P2", "P3", "P4")):
        y = 38 + li * 46
        o.append(f'<path class="trilho" d="M{X0} {y}H346"/>' + txt(X0 - 12, y + 4, p, "forte", "end"))
        usados = []
        for k, r in enumerate(sorted(r for m, q, r in base if q == p)):
            x = X0 + 6 + r * ESC; dy = 0
            mx, my = (13.5, 9) if r > 1 else (10.6, 7)
            for tent in (0, -8, 8, -16, 16) if r <= 1 else (0, -10, 10, -20):
                if all(abs(x - ux) > mx or abs(tent - uy) > my for ux, uy in usados): dy = tent; break
            usados.append((x, dy)); pt = (x, y + dy)
            o.append(peca(pt, pt, "l" + ("r" if r > 1 else "l"), sa=.41, sb=.54 if r > 1 else .41, d=.1 + li * .12 if r > 1 else 0))
        o.append(txt(X0 + 6 + ESC + 5, y - 13, prazo[p], "d men"))
    xl = X0 + 6 + ESC
    o.append(f'<path class="linha-prazo" d="M{xl} 14V200" pathLength="1"/>' + txt(xl, 219, "prazo combinado", "d men", "middle"))
    return "".join(o)


def requisicoes():
    """Uma fila só, que se divide: pedido padrão para um lado e mudança para o outro."""
    o = []; faixa = bilhete(328, 86, 9, 8, 16, 0)
    o.append(f'<path class="faixa um" d="{faixa}"/><path class="faixa dois" d="{faixa}"/>')
    o.append(txt(36, 98, "Fila única", "a forte") + txt(36, 36, "Pedido padrão: catálogo", "d forte") + txt(36, 140, "Exigência legal: mudança", "d forte"))
    fila = [i for i in range(13) if i != 7]
    for k, i in enumerate(fila):
        o.append(peca((42 + i * 23, 126), (48 + k * 24, 68), "lb", sa=.82, sb=.88, d=.02 * k))
    for k, t in enumerate(("Análise", "Teste", "GMUD")):
        x = 164 + k * 64
        o.append(f'<path class="d trilho" d="M{x-41} 169H{x-25}"/><circle class="d no" cx="{x}" cy="169" r="8"/><path class="d visto2" d="M{x-4} 169l3 3.2 5.4-6.4"/>' + txt(x, 193, t, "d men", "middle"))
    o.append('<g class="legal"><use href="#tk" class="t ar dr" style="--a:0px,0px;--b:0px,0px"/><text class="d" text-anchor="middle" y="1.8">CBS/IBS</text></g>')
    return "".join(o)


def central():
    """Dominó: a nota lançada sem conferência derruba o resto. Com a conferência, tudo fica de pé."""
    import math
    o = ['<path class="trilho" d="M14 190H346"/>']; W, H, D = 34, 128, 50
    nomes = ["Pedido", "Recebimento", "Nota", "Estoque", "Fiscal", "Pagamento"]
    # a última começa a cair; cada peça anterior encosta o canto de cima na seguinte
    q = [15.0]
    for _ in range(3): r = math.radians(q[0]); q.insert(0, q[0] + math.degrees(math.asin((D * math.cos(r) - W) / H)))
    quedas = [0, 0] + q
    for i, nome in enumerate(nomes):
        x = 24 + i * D + W; cai = quedas[i] > 0
        o.append(f'<g class="peca {"ar" if cai else "al"} db" style="--x:{x + (4 if cai else 0)}px;--xb:{x + 4}px;--q:{quedas[i]:.1f}deg;--d:{(.07 * (5 - i) if cai else .3):.2f}s">'
                 f'<path d="{bilhete(W, H, 6, 5, -W, -H)}"/><text transform="translate({n(-W/2+4.6)} {n(-H/2)}) rotate(-90)" text-anchor="middle">{nome}</text></g>')
    o.append('<path class="d chave" d="M29 53v-9H161v9"/>' + txt(29, 33, "conferência em três vias", "d forte"))
    return "".join(o)


def dmaic():
    """72 chamados fiscais: um mês por linha e, depois, separados pelo que veio preenchido na abertura."""
    base = DADOS_DMAIC.replace(" ", ""); o = []
    grupos = [("c", 5, 20, "Com dados mínimos"), ("i", 4, 205, "Sem dados mínimos")]
    vagas = {}
    for g, col, x0, _ in grupos:
        # atrasados em cima, juntos
        cel = [(x0 + 12 + c * 27, 66 + l * 20.5) for l in range(8) for c in range(col)]
        vagas[g] = iter(cel[:base.count(g.upper())]); vagas[g + "n"] = iter(cel[base.count(g.upper()):])
    o.append(txt(14, 32, "72 chamados fiscais", "a forte") + txt(346, 32, "15 atrasos", "a lar", "end"))
    for i, k in enumerate(base):
        atrasou = k.isupper(); cor = "r" if atrasou else "n"
        a = (26 + i % 12 * 28, 66 + i // 12 * 27)
        b = next(vagas[k.lower() + ("" if atrasou else "n")])
        o.append(peca(a, b, cor + cor, sa=.95, sb=.88, d=.004 * i))
    for g, _, x0, nome in grupos:
        atr = base.count(g.upper()); tot = atr + base.count(g)
        o.append(txt(x0, 28, nome, "d forte") + txt(x0, 46, f"{atr} de {tot} " + ("atrasou" if atr == 1 else "atrasaram"), "d" + (" lar" if g == "i" else "")))
    return "".join(o)


def cobit():
    """Quatro objetivos com lacuna e, depois, o plano de 90 dias do estudo."""
    o = []; linhas = [("DSS02", "Incidentes", 0, 30), ("BAI06", "Mudanças", 0, 30), ("APO12", "Riscos", 30, 60), ("MEA01", "Desempenho", 30, 90)]
    X0, ESC = 112, 2.55
    for d in (0, 30, 60, 90):
        x = X0 + d * ESC
        o.append(f'<path class="d grade" d="M{n(x)} 20V196"/>' + txt(x, 215, "hoje" if d == 0 else f"{d} dias", "d men", "middle" if d not in (90,) else "end", ' dx="6"' if d == 90 else ""))
    for i, (cod, nome, ini, fim) in enumerate(linhas):
        y = 28 + i * 43
        o.append(txt(18, y + 13, cod, "forte") + txt(18, y + 28, nome, "fraco"))
        w = (fim - ini) * ESC
        o.append(f'<path class="a lacuna" d="{bilhete(3*30*ESC, 32, 6, 5, X0, y)}"/>' + txt(X0 + 1.5 * 30 * ESC, y + 20.5, "sem dono, sem prazo", "a lar", "middle"))
        o.append(f'<g class="barra" style="--x:{n(X0+ini*ESC)}px;--d:{.12*i:.2f}s"><path d="{bilhete(w-6, 32, 6, 5, 3, y)}"/></g>')
    return "".join(o)


FIGURAS = {
    # nome: (função, legenda do antes, legenda do depois)
    "melhoria": (melhoria, "O mesmo erro era resolvido todo mês.", "A causa foi corrigida e os repetidos caíram pela metade."),
    "faixa": (faixa, "O mesmo erro era resolvido todo mês.", "A causa foi corrigida e os repetidos caíram pela metade."),
    "painel": (painel, "86,7% no prazo. Parece tudo bem.", "8 dos 12 atrasos estão no Fiscal."),
    "dmaic": (dmaic, "15 atrasos, sem causa à vista.", "14 dos 15 foram abertos sem os dados mínimos."),
    "incidentes": (incidentes, "Sem critério, tudo é urgente.", "Impacto e urgência definem a ordem."),
    "mudancas": (mudancas, "A mudança entra com perguntas em aberto.", "Só entra com risco, dono e plano de volta."),
    "problemas": (problemas, "Cada chamado é tratado sozinho.", "Juntos, eles mostram a mesma causa."),
    "nivel": (nivel, "Sem prazo combinado, atraso é opinião.", "Com o prazo na mesa, os 12 atrasos aparecem."),
    "requisicoes": (requisicoes, "Tudo entra na mesma fila.", "Pedido simples anda. Exigência legal vira mudança."),
    "central": (central, "Uma nota sem conferência derruba o resto.", "Pedido, recebimento e nota batem antes de seguir."),
    "cobit": (cobit, "Quatro controles com lacuna.", "Cada lacuna com entrega e prazo, em 90 dias."),
}


def bloco(nome):
    f, antes, depois = FIGURAS[nome]
    largo, alto = {"melhoria": (360, 314), "faixa": (590, 178)}.get(nome, (360, 230))
    return (f'<svg class="fig f-{nome}" viewBox="0 0 {largo} {alto}" aria-hidden="true" focusable="false">{f()}</svg>'
            f'<p class="fig-leg"><span class="a"><b>Antes</b> {antes}</span> <span class="d"><b>Depois</b> {depois}</span></p>')


def aplicar():
    total = 0
    for pag in sorted(RAIZ.glob("**/index.html")):
        s = pag.read_text(encoding="utf-8")
        novo = re.sub(r"<!-- figura:([a-z]+) -->.*?<!-- /figura -->", lambda m: f"<!-- figura:{m[1]} -->{bloco(m[1])}<!-- /figura -->", s, flags=re.S)
        if novo != s: pag.write_text(novo, encoding="utf-8")
        q = len(re.findall(r"<!-- figura:", novo)); total += q
        if q: print(f"{pag.relative_to(RAIZ)}: {q} figura(s)")
    return total


if __name__ == "__main__":
    print(aplicar(), "figuras no site")

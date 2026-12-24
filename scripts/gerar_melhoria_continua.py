"""Gera o modelo BPMN 2.0 e o diagrama SVG do estudo de Melhoria contínua.

O arquivo .bpmn traz o diagrama (BPMN DI) e pode ser importado no Bizagi
Modeler ou em qualquer ferramenta compatível com BPMN 2.0. Cada tarefa leva,
na documentação, a descrição da atividade e a referência à ITIL 4 e ao COBIT 2019.

Uso:
    python scripts/gerar_melhoria_continua.py
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = "07-melhoria-continua"

LARGURA_TAREFA, ALTURA_TAREFA = 150, 70
LADO_GATEWAY = 50
RAIO_EVENTO = 18
TOPO_POOL, ALTURA_RAIA, FAIXA_ROTULO = 110, 140, 44
X_POOL = 30
FOLGA_BPMN = 40  # só no .bpmn: afasta o início do nome das raias, cuja largura muda de uma ferramenta para outra

TINTA, TEXTO_2, LINHA = "#142138", "#4e6076", "#516477"
BORDA_RAIA, FUNDO_RAIA = "#b8c9d6", "#f3f7fb"
MARCA_FUNDO, MARCA_BORDA, MARCA_TEXTO = "#fdf1dc", "#c98a1b", "#7a4b00"


def y(raia: int) -> float:
    return TOPO_POOL + ALTURA_RAIA * raia + ALTURA_RAIA / 2


@dataclass
class No:
    id: str
    tipo: str  # inicio, fim, tarefa, servico, gateway
    raia: int
    x: float  # centro
    nome: str
    documentacao: str = ""
    marcas: list[str] = field(default_factory=list)
    rotulo: str = "acima"  # gateways: acima, acima_direita, abaixo, esquerda ou abaixo_direita; eventos: direita

    @property
    def y(self) -> float:
        return y(self.raia)

    def limites(self) -> tuple[float, float, float, float]:
        if self.tipo in ("tarefa", "servico"):
            w, h = LARGURA_TAREFA, ALTURA_TAREFA
        elif self.tipo == "gateway":
            w = h = LADO_GATEWAY
        else:
            w = h = RAIO_EVENTO * 2
        return self.x - w / 2, self.y - h / 2, w, h


@dataclass
class Fluxo:
    id: str
    origem: str
    destino: str
    pontos: list[tuple[float, float]]
    nome: str = ""
    posicao_rotulo: tuple[float, float] | None = None


TITULO = "Melhoria contínua — do chamado repetido à causa corrigida"
SUBTITULO = "Fabrício Futagawa · Portfólio BPMN 2.0 · TO-BE demonstrativo · ITIL 4 (Melhoria contínua e Gerenciamento de problemas) · COBIT 2019 DSS03 e MEA01"
PROCESSO = "Do chamado repetido à causa corrigida"
DOC_PROCESSO = (
    "Estudo demonstrativo TO-BE. Não representa processo implantado. "
    "Atender o chamado, contar quantas vezes a mesma causa voltou e transformar a repetição em melhoria com dono, prazo e medição. "
    "A IA apoia a triagem; a decisão é do analista. Referências: ITIL 4, práticas de Melhoria contínua e Gerenciamento de problemas; "
    "COBIT 2019, DSS03 e MEA01."
)
RAIAS = ["Usuário da área", "Service Desk (N1)", "Ferramenta de chamados", "Sustentação ERP (N2)", "Grupo de melhoria"]

NOS = [
    No("inicio", "inicio", 0, 122, "Erro ou dúvida no ERP",
       "Alguém da loja, do centro de distribuição ou da matriz não consegue seguir com o trabalho."),
    No("abrir", "tarefa", 0, 250, "Abrir chamado",
       "Informar o que tentou fazer, o número do documento e a mensagem de erro."),
    No("sugerir", "servico", 2, 250, "IA sugere causa, prioridade e artigo",
       "A IA lê o texto do chamado, já com dados pessoais mascarados, e sugere causa, prioridade e artigo da base (S1).", ["S1"]),
    No("conferir", "tarefa", 1, 430, "Conferir a sugestão e decidir",
       "O analista aceita ou corrige cada sugestão. O registro alimenta a taxa de acerto da IA. Chamado P1 não espera a sugestão (S2).", ["S2"]),
    No("g_vista", "gateway", 1, 590, "Causa já vista em 30 dias?"),
    No("artigo", "tarefa", 1, 770, "Resolver com o artigo da causa",
       "A solução já é conhecida. O N1 aplica o roteiro no primeiro contato."),
    No("diagnosticar", "tarefa", 3, 770, "Diagnosticar e registrar a causa",
       "Causa nova ou solução que não funcionou: a sustentação investiga, resolve e registra a causa para que o próximo caso seja reconhecido."),
    No("confirmar", "tarefa", 0, 960, "Confirmar que resolveu",
       "Quem abriu o chamado refaz a operação e confirma. Se o erro continua, o chamado volta ao diagnóstico."),
    No("g_ok", "gateway", 0, 1100, "Resolvido?"),
    No("encerrar", "tarefa", 1, 1235, "Encerrar chamado",
       "O Service Desk registra a solução e fecha o chamado. A melhoria segue à parte e não segura o atendimento."),
    No("somar", "servico", 2, 1235, "Somar no contador da causa",
       "A ferramenta conta quantos chamados da mesma causa entraram nos últimos 30 dias, em todas as lojas."),
    No("g_cinco", "gateway", 2, 1390, "Cinco ou mais em 30 dias?", rotulo="abaixo_direita"),
    No("fim_observacao", "fim", 2, 1510, "Causa em observação", rotulo="direita"),
    No("item", "tarefa", 4, 1390, "Abrir item no registro de melhorias",
       "A repetição vira item com causa, dono, prazo, linha de base e meta (S3). COBIT DSS03.", ["S3"]),
    No("priorizar", "tarefa", 4, 1570, "Priorizar na reunião da quinzena",
       "Comparar horas devolvidas, esforço e risco. O que não entra agora fica no registro com o motivo."),
    No("g_entra", "gateway", 4, 1720, "Entra no plano?", rotulo="acima_direita"),
    No("fim_registro", "fim", 4, 1815, "Fica no registro", rotulo="direita"),
    No("corrigir", "tarefa", 3, 1720, "Corrigir a causa por GMUD",
       "Homologar, aplicar com plano de reversão e avisar quem usa (S4). COBIT BAI06.", ["S4"]),
    No("medir", "tarefa", 4, 2010, "Medir por três meses",
       "Acompanhar a quantidade de chamados da causa. A melhoria só encerra depois de três meses dentro da meta (S5). COBIT MEA01.", ["S5"]),
    No("g_caiu", "gateway", 4, 2170, "A repetição caiu?"),
    No("fim_melhoria", "fim", 4, 2285, "Melhoria vira padrão"),
]

FLUXOS = [
    Fluxo("f1", "inicio", "abrir", [(140, y(0)), (175, y(0))]),
    Fluxo("f2", "abrir", "sugerir", [(250, y(0) + 35), (250, y(2) - 35)]),
    Fluxo("f3", "sugerir", "conferir", [(325, y(2)), (430, y(2)), (430, y(1) + 35)]),
    Fluxo("f4", "conferir", "g_vista", [(505, y(1)), (565, y(1))]),
    Fluxo("f5", "g_vista", "artigo", [(615, y(1)), (695, y(1))], "Sim", (628, y(1) - 10)),
    Fluxo("f6", "g_vista", "diagnosticar", [(590, y(1) + 25), (590, y(3)), (695, y(3))], "Não", (602, y(3) - 10)),
    Fluxo("f7", "artigo", "confirmar", [(770, y(1) - 35), (770, y(0)), (885, y(0))]),
    Fluxo("f8", "diagnosticar", "confirmar", [(845, y(3)), (960, y(3)), (960, y(0) + 35)]),
    Fluxo("f9", "confirmar", "g_ok", [(1035, y(0)), (1075, y(0))]),
    Fluxo("f10", "g_ok", "encerrar", [(1125, y(0)), (1235, y(0)), (1235, y(1) - 35)], "Sim", (1138, y(0) - 10)),
    Fluxo("f11", "g_ok", "diagnosticar", [(1100, y(0) + 25), (1100, y(3) + 55), (770, y(3) + 55), (770, y(3) + 35)], "Não", (1108, y(0) + 44)),
    Fluxo("f12", "encerrar", "somar", [(1235, y(1) + 35), (1235, y(2) - 35)]),
    Fluxo("f13", "somar", "g_cinco", [(1310, y(2)), (1365, y(2))]),
    Fluxo("f14", "g_cinco", "fim_observacao", [(1415, y(2)), (1492, y(2))], "Não", (1430, y(2) - 10)),
    Fluxo("f15", "g_cinco", "item", [(1390, y(2) + 25), (1390, y(4) - 35)], "Sim", (1398, y(3) + 5)),
    Fluxo("f16", "item", "priorizar", [(1465, y(4)), (1495, y(4))]),
    Fluxo("f17", "priorizar", "g_entra", [(1645, y(4)), (1695, y(4))]),
    Fluxo("f18", "g_entra", "corrigir", [(1720, y(4) - 25), (1720, y(3) + 35)], "Sim", (1691, y(4) - 40)),
    Fluxo("f19", "g_entra", "fim_registro", [(1745, y(4)), (1797, y(4))], "Não", (1756, y(4) + 20)),
    Fluxo("f20", "corrigir", "medir", [(1795, y(3)), (2010, y(3)), (2010, y(4) - 35)]),
    Fluxo("f21", "medir", "g_caiu", [(2085, y(4)), (2145, y(4))]),
    Fluxo("f22", "g_caiu", "fim_melhoria", [(2195, y(4)), (2267, y(4))], "Sim", (2210, y(4) - 10)),
    Fluxo("f23", "g_caiu", "priorizar", [(2170, y(4) + 25), (2170, y(4) + 55), (1570, y(4) + 55), (1570, y(4) + 35)], "Não", (2120, y(4) + 49)),
]

LARGURA = 2360
LEGENDA_TITULO = "Controles propostos no TO-BE"
LEGENDA = [
    ("S1", "A IA só sugere. O texto vai com CPF, telefone e nome mascarados."),
    ("S2", "O analista decide, e cada aceite ou correção fica registrado. Chamado P1 não espera a sugestão."),
    ("S3", "Cinco chamados da mesma causa em 30 dias abrem um item com dono, prazo, linha de base e meta."),
    ("S4", "A correção passa por homologação e GMUD, com plano de reversão."),
    ("S5", "A melhoria só encerra depois de três meses medidos dentro da meta."),
]

TAG = {"inicio": "startEvent", "timer": "startEvent", "fim": "endEvent", "tarefa": "task", "servico": "serviceTask", "gateway": "exclusiveGateway"}


# ------------------------------------------------------------------ BPMN XML
def limites_rotulo(n: No) -> tuple[float, float, float, float] | None:
    """Posição do nome de eventos e gateways, para nenhuma seta passar por cima do texto."""
    if n.tipo in ("tarefa", "servico"):
        return None
    meia = n.limites()[2] / 2
    largura, letras = (100, 18) if n.tipo == "gateway" else (80, 14)
    altura = 15 * len(textwrap.wrap(n.nome, letras))
    if n.rotulo == "direita":
        return n.x + meia + 6, n.y - altura / 2, largura, altura
    if n.rotulo == "abaixo_direita":
        return n.x + 10, n.y + meia + 2, largura, altura
    if n.rotulo == "acima_direita":
        return n.x + 10, n.y - meia - altura - 2, largura, altura
    if n.tipo == "gateway" and n.rotulo == "acima":
        return n.x - largura / 2, n.y - meia - altura - 4, largura, altura
    return n.x - largura / 2, n.y + meia + 6, largura, altura


def gerar_bpmn() -> str:
    altura_pool = ALTURA_RAIA * len(RAIAS)
    entradas: dict[str, list[str]] = {n.id: [] for n in NOS}
    saidas: dict[str, list[str]] = {n.id: [] for n in NOS}
    for f in FLUXOS:
        saidas[f.origem].append(f.id)
        entradas[f.destino].append(f.id)

    l = [
        "<?xml version='1.0' encoding='utf-8'?>",
        '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
        'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
        'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" id="Definitions_07" '
        'targetNamespace="https://example.org/portfolio-bpmn" exporter="Portfolio demonstrativo" exporterVersion="1.0">',
        '  <bpmn:collaboration id="Collaboration_1">',
        f'    <bpmn:participant id="Pool_1" name="{escape(PROCESSO)}" processRef="Process_1" />',
        "  </bpmn:collaboration>",
        f'  <bpmn:process id="Process_1" name="{escape(PROCESSO)}" isExecutable="false">',
        f"    <bpmn:documentation>{escape(DOC_PROCESSO)}</bpmn:documentation>",
        '    <bpmn:laneSet id="LaneSet_1">',
    ]
    for i, raia in enumerate(RAIAS):
        l.append(f'      <bpmn:lane id="Lane_{i}" name="{escape(raia)}">')
        l += [f"        <bpmn:flowNodeRef>{n.id}</bpmn:flowNodeRef>" for n in NOS if n.raia == i]
        l.append("      </bpmn:lane>")
    l.append("    </bpmn:laneSet>")
    for n in NOS:
        extra = ' gatewayDirection="Diverging"' if n.tipo == "gateway" else ""
        l.append(f'    <bpmn:{TAG[n.tipo]} id="{n.id}" name="{escape(n.nome)}"{extra}>')
        if n.documentacao:
            l.append(f"      <bpmn:documentation>{escape(n.documentacao)}</bpmn:documentation>")
        l += [f"      <bpmn:incoming>{f}</bpmn:incoming>" for f in entradas[n.id]]
        l += [f"      <bpmn:outgoing>{f}</bpmn:outgoing>" for f in saidas[n.id]]
        if n.tipo == "timer":
            l += [
                f'      <bpmn:timerEventDefinition id="{n.id}_timer">',
                '        <bpmn:timeCycle xsi:type="bpmn:tFormalExpression">R/P1M</bpmn:timeCycle>',
                "      </bpmn:timerEventDefinition>",
            ]
        l.append(f"    </bpmn:{TAG[n.tipo]}>")
    for f in FLUXOS:
        nome = f' name="{escape(f.nome)}"' if f.nome else ""
        l.append(f'    <bpmn:sequenceFlow id="{f.id}"{nome} sourceRef="{f.origem}" targetRef="{f.destino}" />')
    l += [
        "  </bpmn:process>",
        '  <bpmndi:BPMNDiagram id="Diagram_1">',
        '    <bpmndi:BPMNPlane id="Plane_1" bpmnElement="Collaboration_1">',
        '      <bpmndi:BPMNShape id="Pool_1_di" bpmnElement="Pool_1" isHorizontal="true">',
        f'        <dc:Bounds x="{X_POOL}" y="{TOPO_POOL}" width="{LARGURA - X_POOL + FOLGA_BPMN}" height="{altura_pool}" />',
        "      </bpmndi:BPMNShape>",
    ]
    for i in range(len(RAIAS)):
        l += [
            f'      <bpmndi:BPMNShape id="Lane_{i}_di" bpmnElement="Lane_{i}" isHorizontal="true">',
            f'        <dc:Bounds x="{X_POOL + 30}" y="{TOPO_POOL + ALTURA_RAIA * i}" width="{LARGURA - X_POOL - 30 + FOLGA_BPMN}" height="{ALTURA_RAIA}" />',
            "      </bpmndi:BPMNShape>",
        ]
    for n in NOS:
        x0, y0, w, h = n.limites()
        marcador = ' isMarkerVisible="true"' if n.tipo == "gateway" else ""
        l += [
            f'      <bpmndi:BPMNShape id="{n.id}_di" bpmnElement="{n.id}"{marcador}>',
            f'        <dc:Bounds x="{x0 + FOLGA_BPMN:.0f}" y="{y0:.0f}" width="{w:.0f}" height="{h:.0f}" />',
        ]
        rotulo = limites_rotulo(n)
        if rotulo:
            rx, ry, rw, rh = rotulo
            l += ["        <bpmndi:BPMNLabel>", f'          <dc:Bounds x="{rx + FOLGA_BPMN:.0f}" y="{ry:.0f}" width="{rw:.0f}" height="{rh:.0f}" />', "        </bpmndi:BPMNLabel>"]
        l.append("      </bpmndi:BPMNShape>")
    for f in FLUXOS:
        l.append(f'      <bpmndi:BPMNEdge id="{f.id}_di" bpmnElement="{f.id}">')
        l += [f'        <di:waypoint x="{px + FOLGA_BPMN:.0f}" y="{py:.0f}" />' for px, py in f.pontos]
        if f.nome and f.posicao_rotulo:
            lx, ly = f.posicao_rotulo
            l += ["        <bpmndi:BPMNLabel>", f'          <dc:Bounds x="{lx + FOLGA_BPMN:.0f}" y="{ly - 14:.0f}" width="{8 * len(f.nome):.0f}" height="18" />', "        </bpmndi:BPMNLabel>"]
        l.append("      </bpmndi:BPMNEdge>")
    l += ["    </bpmndi:BPMNPlane>", "  </bpmndi:BPMNDiagram>", "</bpmn:definitions>", ""]
    return "\n".join(l)


# ------------------------------------------------------------------ SVG
def texto(x: float, yc: float, linhas: list[str], tamanho: float, peso: str = "normal", cor: str = TINTA, ancora: str = "middle") -> str:
    altura = tamanho * 1.25
    y0 = yc - altura * (len(linhas) - 1) / 2
    partes = [f'<text x="{x:.1f}" y="{y0:.1f}" font-size="{tamanho}" font-weight="{peso}" fill="{cor}" text-anchor="{ancora}" dominant-baseline="central">']
    for i, linha in enumerate(linhas):
        partes.append(f'<tspan x="{x:.1f}" dy="{0 if i == 0 else altura:.1f}">{escape(linha)}</tspan>')
    partes.append("</text>")
    return "".join(partes)


def marca(x: float, yc: float, rotulo: str) -> str:
    largura = 14 + 8.5 * len(rotulo)
    return (f'<rect x="{x:.1f}" y="{yc - 11:.1f}" width="{largura:.1f}" height="22" rx="11" fill="{MARCA_FUNDO}" stroke="{MARCA_BORDA}" stroke-width="1.5"/>'
            f'<text x="{x + largura / 2:.1f}" y="{yc:.1f}" font-size="12.5" font-weight="700" fill="{MARCA_TEXTO}" text-anchor="middle" dominant-baseline="central">{escape(rotulo)}</text>')


def gerar_svg() -> str:
    altura_pool = ALTURA_RAIA * len(RAIAS)
    y_legenda = TOPO_POOL + altura_pool + 40
    altura_total = y_legenda + 34 + 30 * len(LEGENDA) + 20
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{LARGURA + 30}" height="{altura_total}" viewBox="0 0 {LARGURA + 30} {altura_total}" role="img" aria-label="{escape(TITULO)}">',
        f"<title>{escape(TITULO)}</title>",
        f'<defs><marker id="seta" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0 0 L10 4 L0 8Z" fill="{LINHA}"/></marker></defs>',
        '<style>text{font-family:Inter,"Segoe UI",Arial,sans-serif}</style>',
        '<rect width="100%" height="100%" fill="#fff"/>',
        f'<text x="{X_POOL}" y="44" font-size="26" font-weight="700" fill="{TINTA}">{escape(TITULO)}</text>',
        f'<text x="{X_POOL}" y="76" font-size="16" fill="{TEXTO_2}">{escape(SUBTITULO)}</text>',
    ]
    for i, raia in enumerate(RAIAS):
        y0 = TOPO_POOL + ALTURA_RAIA * i
        s.append(f'<rect x="{X_POOL}" y="{y0}" width="{LARGURA - X_POOL}" height="{ALTURA_RAIA}" fill="{FUNDO_RAIA if i % 2 == 0 else "#ffffff"}" stroke="{BORDA_RAIA}"/>')
        s.append(f'<rect x="{X_POOL}" y="{y0}" width="{FAIXA_ROTULO}" height="{ALTURA_RAIA}" fill="#e6eef6" stroke="{BORDA_RAIA}"/>')
        linhas = textwrap.wrap(raia, 16)
        cx, cy = X_POOL + FAIXA_ROTULO / 2, y0 + ALTURA_RAIA / 2
        partes = [f'<text transform="translate({cx:.1f} {cy:.1f}) rotate(-90)" font-size="13" font-weight="700" fill="{TINTA}" text-anchor="middle" dominant-baseline="central">']
        for j, linha in enumerate(linhas):
            partes.append(f'<tspan x="0" dy="{-7.5 * (len(linhas) - 1) if j == 0 else 15:.1f}">{escape(linha)}</tspan>')
        partes.append("</text>")
        s.append("".join(partes))

    for f in FLUXOS:
        pontos = " ".join(f"{px:.1f},{py:.1f}" for px, py in f.pontos)
        s.append(f'<polyline points="{pontos}" fill="none" stroke="{LINHA}" stroke-width="2" stroke-linejoin="round" marker-end="url(#seta)"/>')
    for f in FLUXOS:
        if f.nome and f.posicao_rotulo:
            lx, ly = f.posicao_rotulo
            s.append(f'<rect x="{lx - 4:.1f}" y="{ly - 14:.1f}" width="{6.8 * len(f.nome) + 8:.1f}" height="19" fill="#fff" opacity="0.92"/>')
            s.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="13" font-weight="600" fill="{TEXTO_2}">{escape(f.nome)}</text>')

    for n in NOS:
        x0, y0, w, h = n.limites()
        if n.tipo in ("tarefa", "servico"):
            s.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w}" height="{h}" rx="10" fill="#fff" stroke="{LINHA}" stroke-width="2"/>')
            if n.tipo == "servico":
                s.append(texto(n.x + 7, n.y, textwrap.wrap(n.nome, 17), 13.5))
                gx, gy = x0 + 13, y0 + 13
                s.append(f'<circle cx="{gx}" cy="{gy}" r="6" fill="none" stroke="{LINHA}" stroke-width="2" stroke-dasharray="2.4 1.6"/><circle cx="{gx}" cy="{gy}" r="2.2" fill="{LINHA}"/>')
            else:
                s.append(texto(n.x, n.y, textwrap.wrap(n.nome, 19), 13.5))
        elif n.tipo == "gateway":
            cx, cy, r = n.x, n.y, LADO_GATEWAY / 2
            s.append(f'<path d="M{cx} {cy - r} L{cx + r} {cy} L{cx} {cy + r} L{cx - r} {cy}Z" fill="#fff" stroke="{LINHA}" stroke-width="2"/>')
            s.append(f'<path d="M{cx - 8} {cy - 8} L{cx + 8} {cy + 8} M{cx + 8} {cy - 8} L{cx - 8} {cy + 8}" stroke="{TINTA}" stroke-width="3" stroke-linecap="round"/>')
            linhas = textwrap.wrap(n.nome, 18)
            if n.rotulo == "abaixo":
                s.append(texto(cx, cy + r + 10 + 8 * len(linhas), linhas, 12.5, "600"))
            elif n.rotulo == "abaixo_direita":
                s.append(texto(cx + 12, cy + r + 6 + 8 * len(linhas), linhas, 12.5, "600", ancora="start"))
            elif n.rotulo == "acima_direita":
                s.append(texto(cx + 12, cy - r - 6 - 8 * len(linhas), linhas, 12.5, "600", ancora="start"))
            elif n.rotulo == "esquerda":
                s.append(texto(cx - r - 8, cy - r - 4, linhas, 12.5, "600", ancora="end"))
            else:
                s.append(texto(cx, cy - r - 22, linhas, 12.5, "600"))
        else:
            if n.tipo == "timer":
                s.append(f'<circle cx="{n.x}" cy="{n.y}" r="{RAIO_EVENTO}" fill="#fff" stroke="{LINHA}" stroke-width="2"/>')
                s.append(f'<circle cx="{n.x}" cy="{n.y}" r="{RAIO_EVENTO - 5}" fill="#fff" stroke="{LINHA}" stroke-width="1.5"/>')
                s.append(f'<path d="M{n.x} {n.y - 9} V{n.y} L{n.x + 6} {n.y + 4}" fill="none" stroke="{TINTA}" stroke-width="1.8" stroke-linecap="round"/>')
            elif n.tipo == "inicio":
                s.append(f'<circle cx="{n.x}" cy="{n.y}" r="{RAIO_EVENTO}" fill="#fff" stroke="{LINHA}" stroke-width="2"/>')
            else:
                s.append(f'<circle cx="{n.x}" cy="{n.y}" r="{RAIO_EVENTO}" fill="#fff" stroke="{LINHA}" stroke-width="4.5"/>')
            if n.rotulo == "direita":  # evento que recebe a seta por baixo
                s.append(texto(n.x + RAIO_EVENTO + 9, n.y, textwrap.wrap(n.nome, 14), 12.5, cor=TEXTO_2, ancora="start"))
            else:
                s.append(texto(n.x, n.y + RAIO_EVENTO + 22, textwrap.wrap(n.nome, 14), 12.5, cor=TEXTO_2))
        if n.marcas:
            mx = x0 + w - 6
            for rotulo in n.marcas:
                s.append(marca(mx, y0 - 2, rotulo))
                mx += 14 + 8.5 * len(rotulo) + 5

    s.append(f'<text x="{X_POOL}" y="{y_legenda}" font-size="15" font-weight="700" fill="{TINTA}">{escape(LEGENDA_TITULO)}</text>')
    for i, (rotulo, descricao) in enumerate(LEGENDA):
        ly = y_legenda + 32 + 30 * i
        s.append(marca(X_POOL, ly - 5, rotulo))
        s.append(f'<text x="{X_POOL + 48}" y="{ly}" font-size="14" fill="{TINTA}">{escape(descricao)}</text>')
    s.append("</svg>")
    return "\n".join(s)


def main() -> None:
    (RAIZ / "assets" / "modelos" / f"{ARQUIVO}.bpmn").write_text(gerar_bpmn(), encoding="utf-8")
    (RAIZ / "assets" / "diagramas" / f"{ARQUIVO}.svg").write_text(gerar_svg(), encoding="utf-8")
    print("gerado:", ARQUIVO)


if __name__ == "__main__":
    main()

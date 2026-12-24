"""Gera o modelo BPMN 2.0 e o diagrama SVG do estudo de Gestão de Nível de Serviço.

O arquivo .bpmn traz o diagrama (BPMN DI) e pode ser importado no Bizagi
Modeler ou em qualquer ferramenta compatível com BPMN 2.0. Cada tarefa leva,
na documentação, a descrição da atividade e a referência à ITIL 4 e ao COBIT 2019.

Uso:
    python scripts/gerar_nivel_servico.py
"""

from __future__ import annotations

import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = "04-gestao-nivel-servico"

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
    tipo: str  # timer, fim, tarefa, servico, gateway
    raia: int
    x: float  # centro
    nome: str
    documentacao: str = ""
    marcas: list[str] = field(default_factory=list)
    rotulo: str = "acima"  # gateways: acima, abaixo, esquerda ou abaixo_direita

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


TITULO = "Gestão de nível de serviço — ciclo mensal de revisão do SLA"
SUBTITULO = "Fabrício Futagawa · Portfólio BPMN 2.0 · TO-BE demonstrativo · ITIL 4 (Gestão de nível de serviço) · COBIT 2019 APO09"
PROCESSO = "Gestão de nível de serviço do ERP"
DOC_PROCESSO = (
    "Estudo demonstrativo TO-BE. Não representa processo implantado. "
    "Medir, revisar e melhorar mensalmente os níveis de serviço acordados com o negócio, "
    "transformando desvios de SLA em ações com dono e prazo. Referências: ITIL 4, prática de "
    "Gestão de nível de serviço; COBIT 2019, APO09 Acordos de serviço gerenciados."
)
RAIAS = ["Responsável de negócio", "Gestor de nível de serviço", "Sustentação ERP (N2/N3)", "Ferramenta ITSM (automático)"]

NOS = [
    No("inicio", "timer", 3, 120, "1º dia útil do mês",
       "Gatilho mensal. A revisão também pode ser antecipada quando a ferramenta alerta risco de violação de um serviço crítico."),
    No("extrair", "servico", 3, 290, "Extrair medições e calcular indicadores",
       "Relatório automático com cumprimento do SLA por prioridade e módulo, tempo de restauração, reabertura e satisfação. "
       "As regras de cálculo seguem o dicionário de indicadores (S1). ITIL 4: medição e relato. COBIT APO09.04.", ["S1"]),
    No("validar", "tarefa", 1, 290, "Validar dados e aplicar regras de exclusão",
       "Conferir pausas legítimas (aguardando cliente), chamados fora do escopo e janelas de manutenção aprovadas, conforme regras "
       "acordadas e registradas no SLA (S2). Toda exclusão fica justificada no relatório.", ["S2"]),
    No("g_metas", "gateway", 1, 470, "Metas do SLA atingidas?", rotulo="abaixo_direita"),
    No("analisar", "tarefa", 2, 620, "Analisar causa do desvio",
       "A sustentação estratifica os chamados fora do prazo (módulo, categoria, etapa, fila) e aponta a causa provável. "
       "COBIT APO09.04 e DSS02.07."),
    No("g_rec", "gateway", 2, 800, "Desvio recorrente ou crítico?", rotulo="abaixo"),
    No("problema", "tarefa", 2, 980, "Abrir problema ou projeto de melhoria",
       "Desvio em dois meses seguidos ou em serviço crítico gera registro de problema ou projeto DMAIC (S3). "
       "ITIL 4: Gestão de problemas e Melhoria contínua. COBIT DSS03.", ["S3"]),
    No("plano", "tarefa", 1, 980, "Registrar ação no plano de melhoria",
       "Cada desvio entra no registro de melhoria contínua com ação, dono e prazo. Ações abertas são revisitadas no ciclo seguinte. "
       "ITIL 4: Melhoria contínua (registro de melhorias)."),
    No("publicar", "tarefa", 1, 1200, "Publicar relatório de serviço",
       "Relatório mensal com tendência de 6 meses, desvios, causas e ações (S4). Enviado ao responsável de negócio antes da reunião. "
       "COBIT APO09.04 Monitorar e relatar os níveis de serviço.", ["S4"]),
    No("reuniao", "tarefa", 0, 1380, "Revisar desempenho na reunião de serviço",
       "Reunião mensal de 30 minutos com o responsável de negócio: resultados, ações em andamento e percepção do usuário. "
       "ITIL 4: revisões de serviço. COBIT APO09.05."),
    No("g_acordo", "gateway", 0, 1560, "O acordo precisa mudar?"),
    No("fim_ciclo", "fim", 0, 1720, "Ciclo mensal encerrado"),
    No("negociar", "tarefa", 1, 1560, "Negociar e versionar o SLA",
       "Propor nova meta, escopo ou horário de atendimento com base nos dados e na capacidade da equipe. "
       "A proposta gera nova versão do documento de SLA e, se preciso, dos OLAs internos (S5). COBIT APO09.03.", ["S5"]),
    No("aprovar", "tarefa", 0, 1860, "Avaliar nova versão do acordo",
       "Aceite formal do responsável de negócio. A aprovação fica registrada no histórico de versões do SLA. "
       "Sem o aceite, a proposta volta para negociação e o SLA vigente continua valendo."),
    No("g_versao", "gateway", 0, 2000, "Versão aprovada?"),
    No("atualizar", "servico", 3, 2130, "Atualizar metas, alertas e catálogo",
       "A ferramenta ITSM passa a medir pelas novas metas a partir do mês seguinte, e o catálogo de serviços é atualizado (S5)."),
    No("fim_sla", "fim", 3, 2280, "Nova versão do SLA vigente"),
]

FLUXOS = [
    Fluxo("f1", "inicio", "extrair", [(138, y(3)), (215, y(3))]),
    Fluxo("f2", "extrair", "validar", [(290, y(3) - 35), (290, y(1) + 35)]),
    Fluxo("f3", "validar", "g_metas", [(365, y(1)), (445, y(1))]),
    Fluxo("f4", "g_metas", "analisar", [(470, y(1) + 25), (470, y(2)), (545, y(2))], "Não", (482, y(2) - 10)),
    Fluxo("f5", "g_metas", "publicar", [(470, y(1) - 25), (470, y(1) - 58), (1200, y(1) - 58), (1200, y(1) - 35)], "Sim", (479, y(1) - 34)),
    Fluxo("f6", "analisar", "g_rec", [(695, y(2)), (775, y(2))]),
    Fluxo("f7", "g_rec", "problema", [(825, y(2)), (905, y(2))], "Sim", (840, y(2) - 10)),
    Fluxo("f8", "g_rec", "plano", [(800, y(2) - 25), (800, y(1)), (905, y(1))], "Não", (808, y(1) + 60)),
    Fluxo("f9", "problema", "plano", [(980, y(2) - 35), (980, y(1) + 35)]),
    Fluxo("f10", "plano", "publicar", [(1055, y(1)), (1125, y(1))]),
    Fluxo("f11", "publicar", "reuniao", [(1275, y(1)), (1380, y(1)), (1380, y(0) + 35)]),
    Fluxo("f12", "reuniao", "g_acordo", [(1455, y(0)), (1535, y(0))]),
    Fluxo("f13", "g_acordo", "fim_ciclo", [(1585, y(0)), (1702, y(0))], "Não", (1600, y(0) - 10)),
    Fluxo("f14", "g_acordo", "negociar", [(1560, y(0) + 25), (1560, y(1) - 35)], "Sim", (1568, y(0) + 62)),
    Fluxo("f15", "negociar", "aprovar", [(1635, y(1)), (1860, y(1)), (1860, y(0) + 35)]),
    Fluxo("f16", "aprovar", "g_versao", [(1935, y(0)), (1975, y(0))]),
    Fluxo("f17", "g_versao", "atualizar", [(2025, y(0)), (2130, y(0)), (2130, y(3) - 35)], "Sim", (2040, y(0) - 10)),
    Fluxo("f18", "g_versao", "negociar", [(2000, y(0) + 25), (2000, y(1) + 55), (1560, y(1) + 55), (1560, y(1) + 35)], "Não", (2008, y(0) + 44)),
    Fluxo("f19", "atualizar", "fim_sla", [(2205, y(3)), (2262, y(3))]),
]

LARGURA = 2360
LEGENDA_TITULO = "Controles propostos no TO-BE"
LEGENDA = [
    ("S1", "Dicionário de indicadores: uma única regra de cálculo para o painel, o relatório e o Power BI."),
    ("S2", "Regras de pausa e exclusão escritas no SLA. Toda exclusão aparece justificada no relatório."),
    ("S3", "Gatilho objetivo: desvio em dois meses seguidos ou em serviço crítico abre problema ou projeto DMAIC."),
    ("S4", "Relatório mensal com tendência, causas e ações com dono e prazo, enviado antes da reunião."),
    ("S5", "Controle de versão do SLA e dos OLAs, com aceite formal do negócio e atualização da ferramenta."),
]

TAG = {"timer": "startEvent", "fim": "endEvent", "tarefa": "task", "servico": "serviceTask", "gateway": "exclusiveGateway"}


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
        'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" id="Definitions_04" '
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
            elif n.rotulo == "esquerda":
                s.append(texto(cx - r - 8, cy - r - 4, linhas, 12.5, "600", ancora="end"))
            else:
                s.append(texto(cx, cy - r - 22, linhas, 12.5, "600"))
        else:
            if n.tipo == "timer":
                s.append(f'<circle cx="{n.x}" cy="{n.y}" r="{RAIO_EVENTO}" fill="#fff" stroke="{LINHA}" stroke-width="2"/>')
                s.append(f'<circle cx="{n.x}" cy="{n.y}" r="{RAIO_EVENTO - 5}" fill="#fff" stroke="{LINHA}" stroke-width="1.5"/>')
                s.append(f'<path d="M{n.x} {n.y - 9} V{n.y} L{n.x + 6} {n.y + 4}" fill="none" stroke="{TINTA}" stroke-width="1.8" stroke-linecap="round"/>')
            else:
                s.append(f'<circle cx="{n.x}" cy="{n.y}" r="{RAIO_EVENTO}" fill="#fff" stroke="{LINHA}" stroke-width="4.5"/>')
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

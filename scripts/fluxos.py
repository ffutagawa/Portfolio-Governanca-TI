"""Desenha os oito fluxos do site e posiciona os mesmos elementos no arquivo .bpmn.

O conteúdo (atividades, decisões, raias e ligações) é lido do modelo em
assets/modelos/. Aqui fica só o desenho: onde cada elemento aparece e por onde
passa cada seta. O diagrama da página e o .bpmn saem do mesmo desenho, então não
há como um ficar diferente do outro.

As medidas estão em pixels da página: o desenho foi feito para caber na largura
do estudo com o texto em tamanho de leitura, sem precisar de zoom.

Uso:
    python scripts/fluxos.py                      # todos
    python scripts/fluxos.py 01-gestao-incidentes # só um
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape

RAIZ = Path(__file__).resolve().parents[1]
B = "{http://www.omg.org/spec/BPMN/20100524/MODEL}"
DI = "{http://www.omg.org/spec/BPMN/20100524/DI}"

TAREFA_L, TAREFA_A = 104, 70
GATEWAY, EVENTO = 38, 26  # largura do losango e diâmetro do círculo
TOPO, X0, FAIXA = 58, 1, 32
MARGEM = 10  # respiro branco em volta do desenho
FONTE, FONTE_NOME, FONTE_RAIA = 12.5, 11.5, 12
ENTRELINHA = 1.2
FOLGA_BPMN = 40  # só no .bpmn: afasta o início do nome das raias, cuja largura muda de uma ferramenta para outra

TINTA, TEXTO_2, LINHA = "#142138", "#4e6076", "#516477"
BORDA_RAIA, FUNDO_RAIA = "#b8c9d6", "#f3f7fb"
MARCA_FUNDO, MARCA_BORDA, MARCA_TEXTO = "#fdf1dc", "#c98a1b", "#7a4b00"
PALETAS = {
    "azul": {"tarefa": "#e3f0fb", "borda": "#2f6797", "gateway": "#fff1cf", "gateway_borda": "#94712a", "inicio": "#dff3e6", "evento": "#2c6a4f"},
    "branca": {"tarefa": "#fff", "borda": LINHA, "gateway": "#fff", "gateway_borda": LINHA, "inicio": "#fff", "evento": LINHA},
}
LEITURA = "Leitura: círculo = início ou fim · retângulo = atividade · losango = decisão · faixa = quem responde. Fluxo descritivo, não executável."

Ponto = tuple[float, float]
Caixa = tuple[float, float, float, float]  # x, y, largura, altura


@dataclass
class Desenho:
    """nos: id -> (x do centro, raia[, desvio vertical]).

    setas: id da ligação -> (saída, desvios, chegada). Saída e chegada são o lado do
    elemento (C cima, B baixo, E esquerda, D direita), com deslocamento opcional, como
    "B+15". Cada desvio é ("x", valor) ou ("y", valor); em y, "2-" é a borda de cima e
    "2+" a de baixo da raia 2, com 12 px de folga.
    rotulos: onde fica o nome de um evento ou decisão (acima, abaixo, direita), com a
    largura máxima da linha quando a padrão não serve, como "abaixo:60".
    """

    titulo: str
    subtitulo: str
    largura: int
    raias: list[int]
    nos: dict[str, tuple]
    setas: dict[str, tuple]
    rotulos: dict[str, str] = field(default_factory=dict)
    paleta: str = "branca"
    marcas: dict[str, str] = field(default_factory=dict)
    legenda: list[tuple[str, str]] = field(default_factory=list)


AUTOR = "Fabrício Futagawa · Portfólio BPMN 2.0 · TO-BE demonstrativo"

DESENHOS = {
    "01-gestao-incidentes": Desenho(
        "Gestão de incidentes de ERP", AUTOR, 1144, [126, 158, 136], paleta="azul",
        nos={
            "inicio": (66, 0), "registro": (156, 0), "triagem": (284, 0), "g1": (386, 0),
            "investigar": (386, 1), "g2": (490, 1), "mudanca": (597, 1), "g3": (704, 1), "aplicar": (820, 1),
            "validar": (820, 2), "g4": (926, 2), "encerrar": (1014, 0), "fim": (1105, 0),
        },
        setas={
            "Flow_0": ("D", [], "E"), "Flow_1": ("D", [], "E"), "Flow_2": ("D", [], "E"),
            "Flow_3": ("D", [], "C+16"), "Flow_4": ("B", [], "C"), "Flow_5": ("D", [], "E"), "Flow_6": ("D", [], "E"),
            "Flow_7": ("C", [("y", "1-")], "C-16"), "Flow_8": ("D", [], "E"), "Flow_9": ("D", [("x", 745)], "E"),
            "Flow_10": ("B", [("y", "1+")], "B+18"), "Flow_11": ("B", [], "C"), "Flow_12": ("D", [], "E"),
            "Flow_13": ("C", [], "E"), "Flow_14": ("B", [("y", "2+")], "B-18"), "Flow_15": ("D", [], "E"),
        },
        rotulos={"g1": "acima", "g2": "abaixo", "g3": "acima", "g4": "direita"},
    ),
    "02-gestao-mudancas": Desenho(
        "Gestão de mudanças de TI — GMUD", AUTOR, 1144, [118, 178, 146], paleta="azul",
        nos={
            "inicio": (66, 0), "registrar": (156, 0), "avaliar": (156, 1, -16), "g1": (272, 1, -16), "agendar": (272, 0),
            "rejeitar": (390, 1, -16), "fimr": (390, 1, 60), "executar": (490, 2), "testar": (614, 2), "g2": (718, 2),
            "reverter": (823, 2), "g3": (928, 2), "incidente": (928, 0), "revisar": (1010, 1, -16), "fim": (1100, 1, -16),
        },
        setas={
            "Flow_0": ("D", [], "E"), "Flow_1": ("B", [], "C"), "Flow_2": ("D", [], "E"), "Flow_3": ("D", [], "E"),
            "Flow_4": ("B", [], "C"), "Flow_5": ("C", [], "B"), "Flow_6": ("D", [], "C"), "Flow_7": ("D", [], "E"),
            "Flow_8": ("D", [], "E"), "Flow_9": ("B", [("y", "2+")], "B+20"), "Flow_10": ("D", [], "E"),
            "Flow_11": ("D", [], "E"), "Flow_12": ("D", [], "B-20"), "Flow_13": ("C", [], "B"),
            "Flow_14": ("D", [], "C"), "Flow_15": ("D", [], "E"),
        },
        rotulos={"g1": "abaixo", "g2": "acima", "g3": "abaixo", "fimr": "direita:78", "fim": "abaixo:72"},
    ),
    "03-gestao-problemas": Desenho(
        "Análise de problemas recorrentes", AUTOR, 1144, [142, 156, 146], paleta="azul",
        nos={
            "inicio": (68, 0), "registrar": (160, 0), "analisar": (160, 1), "g1": (272, 1), "coletar": (382, 1),
            "planejar": (510, 1), "priorizar": (560, 2), "g2": (680, 2), "pendente": (680, 0), "espera": (785, 0),
            "corrigir": (792, 1), "medir": (880, 2), "g3": (990, 2), "encerrar": (990, 0), "fim": (1095, 0),
        },
        setas={
            "Flow_0": ("D", [], "E"), "Flow_1": ("B", [], "C"), "Flow_2": ("D", [], "E"), "Flow_3": ("D", [], "E"),
            "Flow_4": ("B", [("y", "1+")], "B+18"), "Flow_5": ("C", [("y", "1-")], "C"), "Flow_6": ("B+20", [], "C-30"),
            "Flow_7": ("D", [], "E"), "Flow_8": ("C", [], "B"), "Flow_9": ("D", [], "E"),
            "Flow_10": ("C", [("y", "0-")], "C+28"), "Flow_11": ("D", [], "B-30"), "Flow_12": ("D", [], "C"),
            "Flow_13": ("D", [], "E"), "Flow_14": ("B", [("y", "2+")], "B-18"), "Flow_15": ("C", [], "B"), "Flow_16": ("D", [], "E"),
        },
        rotulos={"g1": "abaixo", "g2": "abaixo", "g3": "direita"},
    ),
    "04-gestao-nivel-servico": Desenho(
        "Gestão de nível de serviço — ciclo mensal de revisão do SLA",
        AUTOR + " · ITIL 4 (Gestão de nível de serviço) · COBIT 2019 APO09", 1160, [130, 134, 134, 130],
        nos={
            "inicio": (70, 3), "extrair": (162, 3), "validar": (162, 1), "g_metas": (268, 1), "analisar": (268, 2),
            "g_rec": (376, 2), "problema": (488, 2), "plano": (488, 1), "publicar": (616, 1), "reuniao": (616, 0),
            "g_acordo": (742, 0), "negociar": (742, 1), "fim_ciclo": (820, 0), "aprovar": (915, 0), "g_versao": (1020, 0),
            "atualizar": (1030, 3), "fim_sla": (1121, 3),
        },
        setas={
            "f1": ("D", [], "E"), "f2": ("C", [], "B"), "f3": ("D", [], "E"), "f4": ("B", [], "C"),
            "f5": ("C", [("y", "1-")], "C-22"), "f6": ("D", [], "E"), "f7": ("D", [], "E"), "f8": ("C", [], "E"),
            "f9": ("C", [], "B"), "f10": ("D", [], "E"), "f11": ("C+8", [], "B+8"), "f12": ("D", [], "E"),
            "f13": ("D", [], "E"), "f14": ("B", [], "C"), "f15": ("D", [], "B"), "f16": ("D", [], "E"),
            "f17": ("D", [("x", 1064)], "C+34"), "f18": ("B", [("y", "1+")], "B"), "f19": ("D", [], "E"),
        },
        rotulos={"g_metas": "direita:78", "fim_ciclo": "abaixo:66", "fim_sla": "abaixo:72", "g_rec": "abaixo:92", "g_acordo": "acima", "g_versao": "acima"},
        marcas={"extrair": "S1", "validar": "S2", "problema": "S3", "publicar": "S4", "negociar": "S5"},
        legenda=[
            ("S1", "Dicionário de indicadores: uma única regra de cálculo para o painel, o relatório e o Power BI."),
            ("S2", "Regras de pausa e exclusão escritas no SLA. Toda exclusão aparece justificada no relatório."),
            ("S3", "Gatilho objetivo: desvio em dois meses seguidos ou em serviço crítico abre problema ou projeto DMAIC."),
            ("S4", "Relatório mensal com tendência, causas e ações com dono e prazo, enviado antes da reunião."),
            ("S5", "Controle de versão do SLA e dos OLAs, com aceite formal do negócio e atualização da ferramenta."),
        ],
    ),
    "05-gestao-requisicoes": Desenho(
        "Gestão de requisições — exigência legal (CBS/IBS), da triagem à implantação", AUTOR + " · ITIL 4", 1330,
        [134, 146, 130, 134, 146],
        nos={
            "S": (79, 0), "T1": (180, 0), "T2": (180, 1), "G0": (285, 1), "TP": (394, 1), "TC": (444, 0), "G5": (546, 0),
            "EP": (546, 1), "T3": (285, 4), "T4": (406, 2), "T5": (534, 2), "T6": (534, 3), "G1": (644, 3),
            "T7": (716, 0), "G4": (820, 0), "T8": (820, 1), "T9": (820, 4), "G2": (926, 4), "T10": (1004, 2),
            "T11": (1004, 1), "G3": (1106, 1), "T12": (1128, 2), "T13": (1212, 1), "E1": (1296, 1),
        },
        setas={
            "F_S_T1": ("D", [], "E"), "F_T1_T2": ("B", [], "C"), "F_T2_G0": ("D", [], "E"), "F_G0_TP": ("D", [], "E"),
            "F_TP_TC": ("C+22", [], "B-28"), "F_TC_G5": ("D", [], "E"), "F_G5_EP": ("B", [], "C"),
            "F_G5_TP": ("C", [("y", "0-")], "C-28"), "F_G0_T3": ("B", [], "C"), "F_T3_T4": ("D", [], "B-18"),
            "F_T4_T5": ("D", [], "E"), "F_T5_T6": ("B", [], "C"), "F_T6_G1": ("D", [], "E"), "F_G1_T5": ("C", [], "D"),
            "F_G1_T7": ("D", [], "B"), "F_T7_G4": ("D", [], "E"), "F_G4_T8": ("B", [], "C"),
            "F_G4_T5": ("C", [("y", "0-"), ("x", 632), ("y", "2-")], "C+20"), "F_T8_T9": ("B", [], "C"),
            "F_T9_G2": ("D", [], "E"), "F_G2_T8": ("C", [], "D"), "F_G2_T10": ("D", [], "B"), "F_T10_T11": ("C", [], "B"),
            "F_T11_G3": ("D", [], "E"), "F_G3_T13": ("D", [], "E"), "F_G3_T12": ("B", [], "C-22"),
            "F_T12_T4": ("B", [("y", "4+")], "B+18"), "F_T13_E1": ("D", [], "E"),
        },
        rotulos={"S": "abaixo:88", "E1": "abaixo:66", "G0": "acima:92", "G5": "direita:62", "G1": "abaixo", "G4": "direita", "G2": "abaixo", "G3": "acima"},
    ),
    "06-central-servicos-erp": Desenho(
        "Central de serviços de ERP — do pedido de compra ao pagamento",
        AUTOR + " · ITIL 4 (Central de serviços e incidentes) · COBIT 2019 DSS02", 1144, [126, 130, 134, 138],
        nos={
            "inicio": (72, 0), "abrir": (178, 0), "registrar": (178, 1), "g_kb": (306, 1), "roteiro": (444, 1),
            "diagnosticar": (306, 2), "g_origem": (444, 2), "corrigir": (580, 2), "desenvolver": (444, 3), "gmud": (600, 3),
            "validar": (752, 0), "g_ok": (892, 0), "encerrar": (892, 1), "fim": (1016, 1),
        },
        setas={
            "f1": ("D", [], "E"), "f2": ("B", [], "C"), "f3": ("D", [], "E"), "f4": ("D", [], "E"), "f5": ("B", [], "C"),
            "f6": ("C", [], "E"), "f7": ("D", [], "E"), "f8": ("D", [], "E"), "f9": ("B", [], "C"),
            "f10": ("D", [], "B-20"), "f11": ("D", [], "E"), "f12": ("D", [], "B+20"), "f13": ("D", [], "E"),
            "f14": ("D", [("x", 1106), ("y", "3+")], "B"), "f15": ("B", [], "C"), "f16": ("D", [], "E"),
        },
        rotulos={"g_kb": "acima", "g_origem": "acima:96", "g_ok": "acima"},
        marcas={"abrir": "S1", "diagnosticar": "S2", "corrigir": "S3", "gmud": "S4", "encerrar": "S5"},
        legenda=[
            ("S1", "Chamado só segue com número do documento, mensagem de erro e prazo envolvido."),
            ("S2", "Conferência em três vias (pedido, nota e recebimento) e consultas SQL somente de leitura."),
            ("S3", "Correção pelas rotinas do ERP, com registro de quem fez. Sem alteração direta no banco."),
            ("S4", "Mudança de parâmetro ou programa passa por homologação e GMUD com plano de reversão."),
            ("S5", "Todo chamado encerrado registra causa e solução. Reincidência abre um problema."),
        ],
    ),
    "07-melhoria-continua": Desenho(
        "Melhoria contínua — do chamado repetido à causa corrigida",
        AUTOR + " · ITIL 4 (Melhoria contínua e Gerenciamento de problemas) · COBIT 2019 DSS03 e MEA01", 1300,
        [126, 128, 134, 130, 146],
        nos={
            "inicio": (70, 0), "abrir": (164, 0), "sugerir": (164, 2), "conferir": (280, 1), "g_vista": (388, 1),
            "artigo": (496, 1), "diagnosticar": (496, 3), "confirmar": (548, 0), "g_ok": (658, 0), "encerrar": (752, 1),
            "somar": (752, 2), "g_cinco": (860, 2), "fim_observacao": (932, 2), "item": (700, 4), "priorizar": (828, 4),
            "g_entra": (934, 4), "fim_registro": (1000, 4), "corrigir": (934, 3), "medir": (1094, 4), "g_caiu": (1196, 4),
            "fim_melhoria": (1266, 4),
        },
        setas={
            "f1": ("D", [], "E"), "f2": ("B", [], "C"), "f3": ("D", [], "B"), "f4": ("D", [], "E"), "f5": ("D", [], "E"),
            "f6": ("B", [], "E"), "f7": ("C+22", [], "B-30"), "f8": ("D", [], "B+28"), "f9": ("D", [], "E"),
            "f10": ("D", [], "C"), "f11": ("B", [("y", "3+")], "B"), "f12": ("B", [], "C"), "f13": ("D", [], "E"),
            "f14": ("D", [], "E"), "f15": ("B", [("y", "4-")], "C"), "f16": ("D", [], "E"), "f17": ("D", [], "E"),
            "f18": ("C", [], "B"), "f19": ("D", [], "E"), "f20": ("D", [], "C"), "f21": ("D", [], "E"), "f22": ("D", [], "E"),
            "f23": ("B", [("y", "4+")], "B"),
        },
        rotulos={"g_vista": "acima", "g_ok": "acima", "g_cinco": "acima", "g_entra": "abaixo:62", "g_caiu": "acima",
                 "fim_observacao": "direita", "fim_registro": "abaixo:56", "fim_melhoria": "abaixo:62"},
        marcas={"sugerir": "S1", "conferir": "S2", "item": "S3", "corrigir": "S4", "medir": "S5"},
        legenda=[
            ("S1", "A IA só sugere. O texto vai com CPF, telefone e nome mascarados."),
            ("S2", "O analista decide, e cada aceite ou correção fica registrado. Chamado P1 não espera a sugestão."),
            ("S3", "Cinco chamados da mesma causa em 30 dias abrem um item com dono, prazo, linha de base e meta."),
            ("S4", "A correção passa por homologação e GMUD, com plano de reversão."),
            ("S5", "A melhoria só encerra depois de três meses medidos dentro da meta."),
        ],
    ),
    "08-dmaic-sla-fiscal": Desenho(
        "DMAIC no Fiscal — triagem com as soluções do piloto", AUTOR + " · Lean Six Sigma, fase Melhorar", 1144, [130, 134, 134, 134],
        nos={
            "inicio": (70, 0), "formulario": (172, 0), "validar": (172, 1), "g_completo": (290, 1), "registrar": (410, 1),
            "g_devolucao": (530, 1), "triar": (650, 2), "g_n1": (770, 2), "encerrar": (890, 2), "fim_n1": (1000, 2),
            "diagnosticar": (890, 3), "registrar_causa": (1010, 3), "fim_n2": (1105, 3),
        },
        setas={
            "f1": ("D", [], "E"), "f2": ("B", [], "C"), "f3": ("D", [], "E"), "f4": ("C", [], "D"), "f5": ("D", [], "E"),
            "f6": ("D", [], "E"), "f7": ("D", [], "C"), "f8": ("B", [], "E"), "f9": ("D", [], "E"), "f10": ("D", [], "E"),
            "f11": ("B", [("y", "3-")], "C"), "f12": ("D", [], "E"), "f13": ("D", [], "E"), "f14": ("D", [], "E"),
        },
        rotulos={"g_devolucao": "acima", "g_n1": "acima"},
        marcas={"formulario": "S2", "validar": "S1", "diagnosticar": "S3", "triar": "S4"},
        legenda=[
            ("S1", "Formulário com campos obrigatórios e validação da chave da NF-e. Sem os dados mínimos, o portal devolve e aponta o campo."),
            ("S2", "Subcategorias de devolução: venda, compra e recusa de recebimento."),
            ("S3", "Regra de roteamento: devolução com dados completos vai direto ao N2 Fiscal."),
            ("S4", "Roteiro de triagem e artigo de conhecimento (KCS) para o N1."),
        ],
    ),
}


# ------------------------------------------------------------------ texto
def largura_texto(texto: str, tamanho: float, negrito: bool = False) -> float:
    """Largura aproximada, um pouco para cima: a fonte muda conforme o computador de quem abre."""
    soma = 0.0
    for c in texto:
        if c in "iíIljt.,:'|!":
            soma += 0.29
        elif c in "fr/()- ":
            soma += 0.36
        elif c in "mwMW—":
            soma += 0.88
        elif c.isupper():
            soma += 0.70
        else:
            soma += 0.58
    return soma * tamanho * (1.05 if negrito else 1)


def quebrar(texto: str, limite: float, tamanho: float, negrito: bool = False) -> list[str]:
    linhas, atual = [], ""
    for palavra in texto.split():
        junto = f"{atual} {palavra}".strip()
        if atual and largura_texto(junto, tamanho, negrito) > limite:
            linhas.append(atual)
            atual = palavra
        else:
            atual = junto
    return linhas + [atual]


# ------------------------------------------------------------------ modelo + desenho
@dataclass
class No:
    id: str
    tipo: str  # inicio, timer, espera, fim, tarefa, servico, gateway
    nome: str
    x: float
    y: float
    rotulo: str = ""

    @property
    def caixa(self) -> Caixa:
        l, a = {"tarefa": (TAREFA_L, TAREFA_A), "servico": (TAREFA_L, TAREFA_A), "gateway": (GATEWAY, GATEWAY)}.get(self.tipo, (EVENTO, EVENTO))
        return self.x - l / 2, self.y - a / 2, l, a

    def porta(self, lado: str) -> Ponto:
        x, y, l, a = self.caixa
        d = float(lado[1:] or 0)
        return {"C": (self.x + d, y), "B": (self.x + d, y + a), "E": (x, self.y + d), "D": (x + l, self.y + d)}[lado[0]]

    def texto(self) -> tuple[list[str], Caixa, str] | None:
        """Nome de eventos e decisões: linhas, caixa ocupada e alinhamento."""
        if self.tipo in ("tarefa", "servico"):
            return None
        decisao = self.tipo == "gateway"
        lugar, _, limite = self.rotulo.partition(":")
        linhas = quebrar(self.nome, float(limite or 80), FONTE_NOME, decisao)
        l = max(largura_texto(t, FONTE_NOME, decisao) for t in linhas)
        a = len(linhas) * FONTE_NOME * ENTRELINHA
        meia = self.caixa[2] / 2
        if lugar == "direita":
            return linhas, (self.x + meia + 6, self.y - a / 2, l, a), "start"
        if lugar == "acima":
            return linhas, (self.x - l / 2, self.y - meia - a - 3, l, a), "middle"
        return linhas, (self.x - l / 2, self.y + meia + 5, l, a), "middle"


@dataclass
class Seta:
    id: str
    origem: str
    destino: str
    nome: str
    pontos: list[Ponto]
    saida: str

    def texto(self) -> Caixa | None:
        """Lugar do Sim ou Não: sempre ao lado do canto de onde a seta sai."""
        if not self.nome:
            return None
        x, y = self.pontos[0]
        l, a = largura_texto(self.nome, FONTE_NOME, True), FONTE_NOME * ENTRELINHA
        return {"D": (x + 5, y - a - 2, l, a), "B": (x + 6, y + 5, l, a), "C": (x + 6, y - a - 4, l, a), "E": (x - l - 5, y - a - 2, l, a)}[self.saida[0]]


@dataclass
class Fluxo:
    arquivo: str
    desenho: Desenho
    raias: list[tuple[str, str, float, float]]  # id, nome, topo, altura
    nos: dict[str, No]
    setas: list[Seta]
    colaboracao: str
    participante: str


def montar(arquivo: str) -> Fluxo:
    d = DESENHOS[arquivo]
    raiz = ET.parse(RAIZ / "assets/modelos" / f"{arquivo}.bpmn").getroot()
    processo, colaboracao = raiz.find(B + "process"), raiz.find(B + "collaboration")
    raias, topo = [], float(TOPO)
    for raia, altura in zip(processo.iter(B + "lane"), d.raias, strict=True):
        raias.append((raia.get("id"), raia.get("name"), topo, altura))
        topo += altura

    nos: dict[str, No] = {}
    for e in processo:
        if e.get("id") not in d.nos:
            continue
        x, raia, *desvio = d.nos[e.get("id")]
        tag, relogio = e.tag.replace(B, ""), e.find(B + "timerEventDefinition") is not None
        tipo = {"task": "tarefa", "serviceTask": "servico", "exclusiveGateway": "gateway", "endEvent": "fim",
                "startEvent": "timer" if relogio else "inicio", "intermediateCatchEvent": "espera"}[tag]
        nos[e.get("id")] = No(e.get("id"), tipo, e.get("name"), x, raias[raia][2] + raias[raia][3] / 2 + (desvio[0] if desvio else 0),
                              d.rotulos.get(e.get("id"), ""))

    def altura_de(v) -> float:
        if isinstance(v, str):
            _, _, t, a = raias[int(v[0])]
            return t + 12 if v[1] == "-" else t + a - 12
        return v

    setas = []
    for f in processo.iter(B + "sequenceFlow"):
        saida, desvios, chegada = d.setas[f.get("id")]
        pontos, fim = [nos[f.get("sourceRef")].porta(saida)], nos[f.get("targetRef")].porta(chegada)
        for eixo, v in desvios:
            x, y = pontos[-1]
            pontos.append((v, y) if eixo == "x" else (x, altura_de(v)))
        x, y = pontos[-1]
        canto = (x, fim[1]) if chegada[0] in "ED" else (fim[0], y)
        pontos += [p for p in (canto, fim)]
        limpos = [pontos[0]]
        for p in pontos[1:]:
            if p != limpos[-1]:
                limpos.append(p)
        setas.append(Seta(f.get("id"), f.get("sourceRef"), f.get("targetRef"), f.get("name") or "", limpos, saida))

    faltam = {e.text.strip() for e in processo.iter(B + "flowNodeRef")} ^ set(nos)
    if faltam:
        raise SystemExit(f"{arquivo}: elemento sem posição ou que não existe no modelo: {sorted(faltam)}")
    return Fluxo(arquivo, d, raias, nos, setas, colaboracao.get("id"), colaboracao.find(B + "participant").get("id"))


# ------------------------------------------------------------------ conferência
def cruza(a: Caixa, b: Caixa) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def conferir(f: Fluxo) -> list[str]:
    """Aponta sobreposição entre elementos, nomes e setas."""
    erros, caixas = [], [(n.id, n.caixa) for n in f.nos.values()]
    nomes = [(f"nome de {n.id}", n.texto()[1]) for n in f.nos.values() if n.texto()]
    nomes += [(f"{s.nome} de {s.id}", s.texto()) for s in f.setas if s.nome]
    trechos = []
    for s in f.setas:
        for (xa, ya), (xb, yb) in zip(s.pontos, s.pontos[1:]):
            if xa != xb and ya != yb:
                erros.append(f"{s.id} tem trecho inclinado")
            trechos.append((s, (min(xa, xb), min(ya, yb), abs(xa - xb), abs(ya - yb))))
    tudo = caixas + nomes
    for i, (na, a) in enumerate(tudo):
        if a[0] < X0 + FAIXA or a[0] + a[2] > f.desenho.largura - 1:
            erros.append(f"{na} sai do quadro")
        erros += [f"{na} encosta em {nb}" for nb, b in tudo[i + 1:] if cruza(a, b)]
        for s, t in trechos:
            if na in (s.origem, s.destino):
                x, y, l, h = a
                a_ = (x + 1, y + 1, l - 2, h - 2)
            else:
                a_ = a
            if cruza(a_, (t[0] - .5, t[1] - .5, t[2] + 1, t[3] + 1)):
                erros.append(f"{na} fica sob a seta {s.id}")
    for n in f.nos.values():
        _, _, topo, altura = f.raias[f.desenho.nos[n.id][1]]
        if n.texto() and not (topo < n.texto()[1][1] and n.texto()[1][1] + n.texto()[1][3] < topo + altura):
            erros.append(f"nome de {n.id} passa da raia")
        if n.tipo in ("tarefa", "servico") and len(linhas_tarefa(n)) > 4:
            erros.append(f"{n.id}: nome não cabe na caixa")
    # duas setas nunca dividem o mesmo trecho
    for i, (sa, a) in enumerate(trechos):
        for sb, b in trechos[i + 1:]:
            if sa is sb:
                continue
            junto = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]), min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
            if (a[2] == b[2] == 0 and junto[0] == 0 and junto[1] > 0) or (a[3] == b[3] == 0 and junto[1] == 0 and junto[0] > 0):
                erros.append(f"{sa.id} e {sb.id} andam pela mesma linha")
    return erros


# ------------------------------------------------------------------ SVG
def linhas_tarefa(n: No) -> list[str]:
    return quebrar(n.nome, TAREFA_L - (18 if n.tipo == "servico" else 8), FONTE)


def bloco(x: float, topo: float, linhas: list[str], tamanho: float, ancora: str, cor: str, peso: int = 400) -> str:
    passo = tamanho * ENTRELINHA
    s = f'<text font-size="{tamanho}" fill="{cor}" text-anchor="{ancora}"' + (f' font-weight="{peso}"' if peso != 400 else "") + ">"
    s += "".join(f'<tspan x="{x:g}" y="{topo + passo * i + tamanho * .93:.1f}">{escape(t)}</tspan>' for i, t in enumerate(linhas))
    return s + "</text>"


def marca(x: float, y: float, rotulo: str) -> str:
    return (f'<rect x="{x:g}" y="{y - 9:g}" width="27" height="18" rx="9" fill="{MARCA_FUNDO}" stroke="{MARCA_BORDA}" stroke-width="1.2"/>'
            f'<text x="{x + 13.5:g}" y="{y + 4:g}" font-size="11" font-weight="700" fill="{MARCA_TEXTO}" text-anchor="middle">{rotulo}</text>')


def svg(f: Fluxo) -> str:
    d, p = f.desenho, PALETAS[f.desenho.paleta]
    base = f.raias[-1][2] + f.raias[-1][3]
    altura = base + (52 + 23 * len(d.legenda) if d.legenda else 32)
    l_total, a_total = d.largura + 2 * MARGEM, altura + MARGEM
    s = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{l_total}" height="{a_total:g}" viewBox="{-MARGEM} {-MARGEM} {l_total} {a_total:g}" role="img" aria-label="{escape(d.titulo)}">',
        f"<title>{escape(d.titulo)}</title>",
        f'<defs><marker id="seta" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="9" refX="10" refY="4.5" orient="auto"><path d="M0 0L11 4.5L0 9Z" fill="{LINHA}"/></marker></defs>',
        '<style>text{font-family:Inter,"Segoe UI",Arial,sans-serif}</style>',
        f'<rect x="{-MARGEM}" y="{-MARGEM}" width="100%" height="100%" fill="#fff"/>',
        f'<text x="{X0}" y="20" font-size="17" font-weight="700" fill="{TINTA}">{escape(d.titulo)}</text>',
        f'<text x="{X0}" y="41" font-size="12" fill="{TEXTO_2}">{escape(d.subtitulo)}</text>',
    ]
    for i, (_, nome, topo, a) in enumerate(f.raias):
        s.append(f'<rect x="{X0}" y="{topo:g}" width="{d.largura - 2 * X0}" height="{a:g}" fill="{"#fff" if i % 2 else FUNDO_RAIA}" stroke="{BORDA_RAIA}"/>')
        s.append(f'<rect x="{X0}" y="{topo:g}" width="{FAIXA}" height="{a:g}" fill="#e6eef6" stroke="{BORDA_RAIA}"/>')
        linhas = quebrar(nome, a - 10, FONTE_RAIA, True)
        t = "".join(f'<tspan x="0" y="{(j - (len(linhas) - 1) / 2) * 14 + 4:g}">{escape(l)}</tspan>' for j, l in enumerate(linhas))
        s.append(f'<text transform="translate({X0 + FAIXA / 2:g} {topo + a / 2:g}) rotate(-90)" font-size="{FONTE_RAIA}" font-weight="700" fill="{TINTA}" text-anchor="middle">{t}</text>')
    for seta in f.setas:
        pontos = " ".join(f"{x:g},{y:g}" for x, y in seta.pontos)
        s.append(f'<polyline points="{pontos}" fill="none" stroke="{LINHA}" stroke-width="1.6" stroke-linejoin="round" marker-end="url(#seta)"/>')
    for seta in f.setas:
        if seta.nome:
            x, y, l, a = seta.texto()
            s.append(bloco(x, y, [seta.nome], FONTE_NOME, "start", TEXTO_2, 600))
    for n in f.nos.values():
        x, y, l, a = n.caixa
        if n.tipo in ("tarefa", "servico"):
            s.append(f'<rect x="{x:g}" y="{y:g}" width="{l}" height="{a}" rx="8" fill="{p["tarefa"]}" stroke="{p["borda"]}" stroke-width="1.6"/>')
            linhas = linhas_tarefa(n)
            s.append(bloco(n.x + (5 if n.tipo == "servico" else 0), n.y - len(linhas) * FONTE * ENTRELINHA / 2, linhas, FONTE, "middle", TINTA))
            if n.tipo == "servico":
                s.append(f'<circle cx="{x + 10:g}" cy="{y + 10:g}" r="4.6" fill="none" stroke="{LINHA}" stroke-width="1.8" stroke-dasharray="1.9 1.3"/><circle cx="{x + 10:g}" cy="{y + 10:g}" r="1.6" fill="{LINHA}"/>')
        elif n.tipo == "gateway":
            r = GATEWAY / 2
            s.append(f'<path d="M{n.x:g} {n.y - r:g}L{n.x + r:g} {n.y:g}L{n.x:g} {n.y + r:g}L{n.x - r:g} {n.y:g}Z" fill="{p["gateway"]}" stroke="{p["gateway_borda"]}" stroke-width="1.6"/>')
            s.append(f'<path d="M{n.x - 5.5:g} {n.y - 5.5:g}l11 11m0-11l-11 11" stroke="{TINTA}" stroke-width="2.4" stroke-linecap="round"/>')
        else:
            grosso = 3.4 if n.tipo == "fim" else 1.6
            s.append(f'<circle cx="{n.x:g}" cy="{n.y:g}" r="{EVENTO / 2 - (.9 if n.tipo == "fim" else 0):g}" fill="{"#fff" if n.tipo == "fim" else p["inicio"]}" stroke="{p["evento"]}" stroke-width="{grosso}"/>')
            if n.tipo in ("timer", "espera"):
                s.append(f'<circle cx="{n.x:g}" cy="{n.y:g}" r="9.2" fill="#fff" stroke="{p["evento"]}" stroke-width="1.2"/>')
                s.append(f'<path d="M{n.x:g} {n.y - 6:g}V{n.y:g}L{n.x + 4:g} {n.y + 2.6:g}" fill="none" stroke="{TINTA}" stroke-width="1.5" stroke-linecap="round"/>')
        if n.texto():
            linhas, (tx, ty, tl, _), ancora = n.texto()
            decisao = n.tipo == "gateway"
            s.append(bloco(tx if ancora == "start" else tx + tl / 2, ty, linhas, FONTE_NOME, ancora, TINTA if decisao else TEXTO_2, 600 if decisao else 400))
        if n.id in d.marcas:
            s.append(marca(x + l - 15, y - 1, d.marcas[n.id]))
    if d.legenda:
        s.append(f'<text x="{X0}" y="{base + 27:g}" font-size="13" font-weight="700" fill="{TINTA}">Controles propostos no TO-BE</text>')
        for i, (rotulo, descricao) in enumerate(d.legenda):
            y = base + 48 + 23 * i
            s.append(marca(X0 + 1, y, rotulo))
            s.append(f'<text x="{X0 + 38}" y="{y + 4.5:g}" font-size="12.5" fill="{TINTA}">{escape(descricao)}</text>')
    else:
        s.append(f'<text x="{X0}" y="{base + 22:g}" font-size="12" fill="{TEXTO_2}">{escape(LEITURA)}</text>')
    s.append("</svg>")
    return "\n".join(s) + "\n"


# ------------------------------------------------------------------ posições no .bpmn
def posicoes(f: Fluxo, antigos: dict[str, str]) -> str:
    """Trecho BPMNDiagram do modelo, com os ids que o arquivo já usava."""
    def ident(e: str) -> str:
        return antigos.get(e, f"{e}_di")

    def limites(c: Caixa, recuo: str) -> str:
        return f'{recuo}<dc:Bounds x="{c[0]:.0f}" y="{c[1]:.0f}" width="{c[2]:.0f}" height="{c[3]:.0f}" />'

    def nome(c: Caixa) -> list[str]:
        folga = (c[0] + FOLGA_BPMN - 2, c[1] - 1, c[2] + 4, c[3] + 2)
        return ["        <bpmndi:BPMNLabel>", limites(folga, "          "), "        </bpmndi:BPMNLabel>"]

    largura = f.desenho.largura - 2 * X0 + FOLGA_BPMN
    l = [
        f'  <bpmndi:BPMNDiagram id="{antigos.get("#diagrama", "Diagram_1")}">',
        f'    <bpmndi:BPMNPlane id="{antigos.get("#plano", "Plane_1")}" bpmnElement="{f.colaboracao}">',
        f'      <bpmndi:BPMNShape id="{ident(f.participante)}" bpmnElement="{f.participante}" isHorizontal="true">',
        limites((X0, TOPO, largura, sum(r[3] for r in f.raias)), "        "),
        "      </bpmndi:BPMNShape>",
    ]
    for i, _, topo, a in f.raias:
        l += [f'      <bpmndi:BPMNShape id="{ident(i)}" bpmnElement="{i}" isHorizontal="true">', limites((X0 + 30, topo, largura - 30, a), "        "), "      </bpmndi:BPMNShape>"]
    for n in f.nos.values():
        x, y, w, h = n.caixa
        l.append(f'      <bpmndi:BPMNShape id="{ident(n.id)}" bpmnElement="{n.id}"' + (' isMarkerVisible="true">' if n.tipo == "gateway" else ">"))
        l.append(limites((x + FOLGA_BPMN, y, w, h), "        "))
        if n.texto():
            l += nome(n.texto()[1])
        l.append("      </bpmndi:BPMNShape>")
    for s in f.setas:
        l.append(f'      <bpmndi:BPMNEdge id="{ident(s.id)}" bpmnElement="{s.id}">')
        l += [f'        <di:waypoint x="{x + FOLGA_BPMN:.0f}" y="{y:.0f}" />' for x, y in s.pontos]
        if s.nome:
            l += nome(s.texto())
        l.append("      </bpmndi:BPMNEdge>")
    return "\n".join(l + ["    </bpmndi:BPMNPlane>", "  </bpmndi:BPMNDiagram>"])


def desenhar(arquivo: str) -> None:
    f = montar(arquivo)
    erros = conferir(f)
    for e in erros:
        print(f"  atenção, {arquivo}: {e}")
    modelo = RAIZ / "assets/modelos" / f"{arquivo}.bpmn"
    xml = modelo.read_text(encoding="utf-8")
    raiz = ET.fromstring(xml.encode("utf-8"))
    antigos = {e.get("bpmnElement"): e.get("id") for e in raiz.iter() if e.tag in (DI + "BPMNShape", DI + "BPMNEdge")}
    for chave, tag in (("#diagrama", "BPMNDiagram"), ("#plano", "BPMNPlane")):
        antigo = raiz.find(f".//{DI}{tag}")
        if antigo is not None:
            antigos[chave] = antigo.get("id")
    xml = re.sub(r"\s*<bpmndi:BPMNDiagram.*</bpmndi:BPMNDiagram>", "", xml, flags=re.S)
    modelo.write_text(xml.replace("</bpmn:definitions>", posicoes(f, antigos) + "\n</bpmn:definitions>").replace("\n\n", "\n"), encoding="utf-8")
    (RAIZ / "assets/diagramas" / f"{arquivo}.svg").write_text(svg(f), encoding="utf-8")
    print(f"desenhado: {arquivo}, {len(f.nos)} elementos, {len(f.setas)} setas, {len(erros)} aviso(s)")


if __name__ == "__main__":
    for nome_arquivo in sys.argv[1:] or DESENHOS:
        desenhar(nome_arquivo)

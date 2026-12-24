"""Gera o modelo BPMN 2.0 e o diagrama SVG do estudo da Central de serviços de ERP.

O arquivo .bpmn traz o diagrama (BPMN DI) e pode ser importado no Bizagi
Modeler ou em qualquer ferramenta compatível com BPMN 2.0. Cada tarefa leva,
na documentação, a descrição da atividade e a referência à ITIL 4 e ao COBIT 2019.

O conteúdo do processo fica aqui; o desenho e as posições, em fluxos.py.

Uso:
    python scripts/gerar_central_servicos.py
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from fluxos import desenhar

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = "06-central-servicos-erp"


@dataclass
class No:
    id: str
    tipo: str  # inicio, fim, tarefa, servico, gateway
    raia: int
    nome: str
    documentacao: str = ""


@dataclass
class Fluxo:
    id: str
    origem: str
    destino: str
    nome: str = ""


PROCESSO = "Atendimento de chamados do ERP"
DOC_PROCESSO = (
    "Estudo demonstrativo TO-BE. Não representa processo implantado. "
    "Atender erros do ciclo compra, recebimento, nota fiscal, estoque e pagamento, separando erro de cadastro ou uso "
    "de falha de parametrização ou defeito do sistema. Referências: ITIL 4, práticas de Central de serviços e Gestão "
    "de incidentes; COBIT 2019, DSS02."
)
RAIAS = ["Usuário da área", "Service Desk (N1)", "Sustentação ERP (N2)", "Desenvolvimento (N3)"]

NOS = [
    No("inicio", "inicio", 0, "Erro no ciclo de compra",
       "Compras, recebimento, fiscal, estoque ou financeiro encontra um erro no ERP."),
    No("abrir", "tarefa", 0, "Abrir chamado com evidências",
       "Informar número do pedido, da nota ou da ordem de pagamento, mensagem de erro, filial e prazo envolvido (S1)."),
    No("registrar", "tarefa", 1, "Classificar módulo e prioridade",
       "P1: faturamento parado ou pagamento vencendo no dia. P2: fechamento fiscal com prazo próximo ou estoque que impede a venda. "
       "P3: erro com contorno. P4: dúvida. ITIL 4: Central de serviços."),
    No("g_kb", "gateway", 1, "Há solução conhecida?"),
    No("roteiro", "tarefa", 1, "Aplicar roteiro da base de conhecimento",
       "O N1 resolve no primeiro contato quando há artigo aprovado para o erro."),
    No("diagnosticar", "tarefa", 2, "Diagnosticar com três vias e SQL",
       "Comparar pedido, nota e recebimento e rodar consultas somente de leitura para localizar a divergência (S2)."),
    No("g_origem", "gateway", 2, "Erro de cadastro ou de uso?"),
    No("corrigir", "tarefa", 2, "Corrigir pela tela do ERP e orientar",
       "Ajustar cadastro, estornar ou relançar pelas rotinas do sistema, sem alterar o banco diretamente (S3)."),
    No("desenvolver", "tarefa", 3, "Corrigir parâmetro ou defeito",
       "Tratar regra fiscal, parametrização ou falha de programa. ITIL 4: Gestão de incidentes e de problemas."),
    No("gmud", "tarefa", 3, "Homologar e aplicar por GMUD",
       "Testar em homologação, registrar a mudança com plano de reversão e aplicar (S4). COBIT BAI06."),
    No("validar", "tarefa", 0, "Validar a solução na área",
       "O usuário refaz a operação que falhou e confirma o resultado."),
    No("g_ok", "gateway", 0, "Resolvido?"),
    No("encerrar", "tarefa", 1, "Atualizar base e encerrar chamado",
       "Registrar causa, solução e artigo de conhecimento. Reincidência vira problema (S5)."),
    No("fim", "fim", 1, "Chamado encerrado"),
]

FLUXOS = [
    Fluxo("f1", "inicio", "abrir"),
    Fluxo("f2", "abrir", "registrar"),
    Fluxo("f3", "registrar", "g_kb"),
    Fluxo("f4", "g_kb", "roteiro", "Sim"),
    Fluxo("f5", "g_kb", "diagnosticar", "Não"),
    Fluxo("f6", "roteiro", "validar"),
    Fluxo("f7", "diagnosticar", "g_origem"),
    Fluxo("f8", "g_origem", "corrigir", "Sim"),
    Fluxo("f9", "g_origem", "desenvolver", "Não"),
    Fluxo("f10", "corrigir", "validar"),
    Fluxo("f11", "desenvolver", "gmud"),
    Fluxo("f12", "gmud", "validar"),
    Fluxo("f13", "validar", "g_ok"),
    Fluxo("f14", "g_ok", "diagnosticar", "Não"),
    Fluxo("f15", "g_ok", "encerrar", "Sim"),
    Fluxo("f16", "encerrar", "fim"),
]

TAG = {"inicio": "startEvent", "timer": "startEvent", "fim": "endEvent", "tarefa": "task", "servico": "serviceTask", "gateway": "exclusiveGateway"}


# ------------------------------------------------------------------ BPMN XML
def gerar_bpmn() -> str:
    entradas: dict[str, list[str]] = {n.id: [] for n in NOS}
    saidas: dict[str, list[str]] = {n.id: [] for n in NOS}
    for f in FLUXOS:
        saidas[f.origem].append(f.id)
        entradas[f.destino].append(f.id)

    l = [
        "<?xml version='1.0' encoding='utf-8'?>",
        '<bpmn:definitions xmlns:bpmn="http://www.omg.org/spec/BPMN/20100524/MODEL" '
        'xmlns:bpmndi="http://www.omg.org/spec/BPMN/20100524/DI" xmlns:dc="http://www.omg.org/spec/DD/20100524/DC" '
        'xmlns:di="http://www.omg.org/spec/DD/20100524/DI" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" id="Definitions_06" '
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
    l += ["  </bpmn:process>", "</bpmn:definitions>", ""]
    return "\n".join(l)


def main() -> None:
    (RAIZ / "assets" / "modelos" / f"{ARQUIVO}.bpmn").write_text(gerar_bpmn(), encoding="utf-8")
    desenhar(ARQUIVO)


if __name__ == "__main__":
    main()

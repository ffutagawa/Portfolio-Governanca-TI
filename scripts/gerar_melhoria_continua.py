"""Gera o modelo BPMN 2.0 e o diagrama SVG do estudo de Melhoria contínua.

O arquivo .bpmn traz o diagrama (BPMN DI) e pode ser importado no Bizagi
Modeler ou em qualquer ferramenta compatível com BPMN 2.0. Cada tarefa leva,
na documentação, a descrição da atividade e a referência à ITIL 4 e ao COBIT 2019.

O conteúdo do processo fica aqui; o desenho e as posições, em fluxos.py.

Uso:
    python scripts/gerar_melhoria_continua.py
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from fluxos import desenhar

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = "07-melhoria-continua"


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


PROCESSO = "Do chamado repetido à causa corrigida"
DOC_PROCESSO = (
    "Estudo demonstrativo TO-BE. Não representa processo implantado. "
    "Atender o chamado, contar quantas vezes a mesma causa voltou e transformar a repetição em melhoria com dono, prazo e medição. "
    "A IA apoia a triagem; a decisão é do analista. Referências: ITIL 4, práticas de Melhoria contínua e Gerenciamento de problemas; "
    "COBIT 2019, DSS03 e MEA01."
)
RAIAS = ["Usuário da área", "Service Desk (N1)", "Ferramenta de chamados", "Sustentação ERP (N2)", "Grupo de melhoria"]

NOS = [
    No("inicio", "inicio", 0, "Erro ou dúvida no ERP",
       "Alguém da loja, do centro de distribuição ou da matriz não consegue seguir com o trabalho."),
    No("abrir", "tarefa", 0, "Abrir chamado",
       "Informar o que tentou fazer, o número do documento e a mensagem de erro."),
    No("sugerir", "servico", 2, "IA sugere causa, prioridade e artigo",
       "A IA lê o texto do chamado, já com dados pessoais mascarados, e sugere causa, prioridade e artigo da base (S1)."),
    No("conferir", "tarefa", 1, "Conferir a sugestão e decidir",
       "O analista aceita ou corrige cada sugestão. O registro alimenta a taxa de acerto da IA. Chamado P1 não espera a sugestão (S2)."),
    No("g_vista", "gateway", 1, "Causa já vista em 30 dias?"),
    No("artigo", "tarefa", 1, "Resolver com o artigo da causa",
       "A solução já é conhecida. O N1 aplica o roteiro no primeiro contato."),
    No("diagnosticar", "tarefa", 3, "Diagnosticar e registrar a causa",
       "Causa nova ou solução que não funcionou: a sustentação investiga, resolve e registra a causa para que o próximo caso seja reconhecido."),
    No("confirmar", "tarefa", 0, "Confirmar que resolveu",
       "Quem abriu o chamado refaz a operação e confirma. Se o erro continua, o chamado volta ao diagnóstico."),
    No("g_ok", "gateway", 0, "Resolvido?"),
    No("encerrar", "tarefa", 1, "Encerrar chamado",
       "O Service Desk registra a solução e fecha o chamado. A melhoria segue à parte e não segura o atendimento."),
    No("somar", "servico", 2, "Somar no contador da causa",
       "A ferramenta conta quantos chamados da mesma causa entraram nos últimos 30 dias, em todas as lojas."),
    No("g_cinco", "gateway", 2, "Cinco ou mais em 30 dias?"),
    No("fim_observacao", "fim", 2, "Causa em observação"),
    No("item", "tarefa", 4, "Abrir item no registro de melhorias",
       "A repetição vira item com causa, dono, prazo, linha de base e meta (S3). COBIT DSS03."),
    No("priorizar", "tarefa", 4, "Priorizar na reunião da quinzena",
       "Comparar horas devolvidas, esforço e risco. O que não entra agora fica no registro com o motivo."),
    No("g_entra", "gateway", 4, "Entra no plano?"),
    No("fim_registro", "fim", 4, "Fica no registro"),
    No("corrigir", "tarefa", 3, "Corrigir a causa por GMUD",
       "Homologar, aplicar com plano de reversão e avisar quem usa (S4). COBIT BAI06."),
    No("medir", "tarefa", 4, "Medir por três meses",
       "Acompanhar a quantidade de chamados da causa. A melhoria só encerra depois de três meses dentro da meta (S5). COBIT MEA01."),
    No("g_caiu", "gateway", 4, "A repetição caiu?"),
    No("fim_melhoria", "fim", 4, "Melhoria vira padrão"),
]

FLUXOS = [
    Fluxo("f1", "inicio", "abrir"),
    Fluxo("f2", "abrir", "sugerir"),
    Fluxo("f3", "sugerir", "conferir"),
    Fluxo("f4", "conferir", "g_vista"),
    Fluxo("f5", "g_vista", "artigo", "Sim"),
    Fluxo("f6", "g_vista", "diagnosticar", "Não"),
    Fluxo("f7", "artigo", "confirmar"),
    Fluxo("f8", "diagnosticar", "confirmar"),
    Fluxo("f9", "confirmar", "g_ok"),
    Fluxo("f10", "g_ok", "encerrar", "Sim"),
    Fluxo("f11", "g_ok", "diagnosticar", "Não"),
    Fluxo("f12", "encerrar", "somar"),
    Fluxo("f13", "somar", "g_cinco"),
    Fluxo("f14", "g_cinco", "fim_observacao", "Não"),
    Fluxo("f15", "g_cinco", "item", "Sim"),
    Fluxo("f16", "item", "priorizar"),
    Fluxo("f17", "priorizar", "g_entra"),
    Fluxo("f18", "g_entra", "corrigir", "Sim"),
    Fluxo("f19", "g_entra", "fim_registro", "Não"),
    Fluxo("f20", "corrigir", "medir"),
    Fluxo("f21", "medir", "g_caiu"),
    Fluxo("f22", "g_caiu", "fim_melhoria", "Sim"),
    Fluxo("f23", "g_caiu", "priorizar", "Não"),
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
    l += ["  </bpmn:process>", "</bpmn:definitions>", ""]
    return "\n".join(l)


def main() -> None:
    (RAIZ / "assets" / "modelos" / f"{ARQUIVO}.bpmn").write_text(gerar_bpmn(), encoding="utf-8")
    desenhar(ARQUIVO)


if __name__ == "__main__":
    main()

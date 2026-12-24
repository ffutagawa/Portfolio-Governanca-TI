"""Gera o modelo BPMN 2.0 e o diagrama SVG do estudo de Gestão de Nível de Serviço.

O arquivo .bpmn traz o diagrama (BPMN DI) e pode ser importado no Bizagi
Modeler ou em qualquer ferramenta compatível com BPMN 2.0. Cada tarefa leva,
na documentação, a descrição da atividade e a referência à ITIL 4 e ao COBIT 2019.

O conteúdo do processo fica aqui; o desenho e as posições, em fluxos.py.

Uso:
    python scripts/gerar_nivel_servico.py
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from fluxos import desenhar

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = "04-gestao-nivel-servico"


@dataclass
class No:
    id: str
    tipo: str  # timer, fim, tarefa, servico, gateway
    raia: int
    nome: str
    documentacao: str = ""


@dataclass
class Fluxo:
    id: str
    origem: str
    destino: str
    nome: str = ""


PROCESSO = "Gestão de nível de serviço do ERP"
DOC_PROCESSO = (
    "Estudo demonstrativo TO-BE. Não representa processo implantado. "
    "Medir, revisar e melhorar mensalmente os níveis de serviço acordados com o negócio, "
    "transformando desvios de SLA em ações com dono e prazo. Referências: ITIL 4, prática de "
    "Gestão de nível de serviço; COBIT 2019, APO09 Acordos de serviço gerenciados."
)
RAIAS = ["Responsável de negócio", "Gestor de nível de serviço", "Sustentação ERP (N2/N3)", "Ferramenta ITSM (automático)"]

NOS = [
    No("inicio", "timer", 3, "1º dia útil do mês",
       "Gatilho mensal. A revisão também pode ser antecipada quando a ferramenta alerta risco de violação de um serviço crítico."),
    No("extrair", "servico", 3, "Extrair medições e calcular indicadores",
       "Relatório automático com cumprimento do SLA por prioridade e módulo, tempo de restauração, reabertura e satisfação. "
       "As regras de cálculo seguem o dicionário de indicadores (S1). ITIL 4: medição e relato. COBIT APO09.04."),
    No("validar", "tarefa", 1, "Validar dados e aplicar regras de exclusão",
       "Conferir pausas legítimas (aguardando cliente), chamados fora do escopo e janelas de manutenção aprovadas, conforme regras "
       "acordadas e registradas no SLA (S2). Toda exclusão fica justificada no relatório."),
    No("g_metas", "gateway", 1, "Metas do SLA atingidas?"),
    No("analisar", "tarefa", 2, "Analisar causa do desvio",
       "A sustentação estratifica os chamados fora do prazo (módulo, categoria, etapa, fila) e aponta a causa provável. "
       "COBIT APO09.04 e DSS02.07."),
    No("g_rec", "gateway", 2, "Desvio recorrente ou crítico?"),
    No("problema", "tarefa", 2, "Abrir problema ou projeto de melhoria",
       "Desvio em dois meses seguidos ou em serviço crítico gera registro de problema ou projeto DMAIC (S3). "
       "ITIL 4: Gestão de problemas e Melhoria contínua. COBIT DSS03."),
    No("plano", "tarefa", 1, "Registrar ação no plano de melhoria",
       "Cada desvio entra no registro de melhoria contínua com ação, dono e prazo. Ações abertas são revisitadas no ciclo seguinte. "
       "ITIL 4: Melhoria contínua (registro de melhorias)."),
    No("publicar", "tarefa", 1, "Publicar relatório de serviço",
       "Relatório mensal com tendência de 6 meses, desvios, causas e ações (S4). Enviado ao responsável de negócio antes da reunião. "
       "COBIT APO09.04 Monitorar e relatar os níveis de serviço."),
    No("reuniao", "tarefa", 0, "Revisar desempenho na reunião de serviço",
       "Reunião mensal de 30 minutos com o responsável de negócio: resultados, ações em andamento e percepção do usuário. "
       "ITIL 4: revisões de serviço. COBIT APO09.05."),
    No("g_acordo", "gateway", 0, "O acordo precisa mudar?"),
    No("fim_ciclo", "fim", 0, "Ciclo mensal encerrado"),
    No("negociar", "tarefa", 1, "Negociar e versionar o SLA",
       "Propor nova meta, escopo ou horário de atendimento com base nos dados e na capacidade da equipe. "
       "A proposta gera nova versão do documento de SLA e, se preciso, dos OLAs internos (S5). COBIT APO09.03."),
    No("aprovar", "tarefa", 0, "Avaliar nova versão do acordo",
       "Aceite formal do responsável de negócio. A aprovação fica registrada no histórico de versões do SLA. "
       "Sem o aceite, a proposta volta para negociação e o SLA vigente continua valendo."),
    No("g_versao", "gateway", 0, "Versão aprovada?"),
    No("atualizar", "servico", 3, "Atualizar metas, alertas e catálogo",
       "A ferramenta ITSM passa a medir pelas novas metas a partir do mês seguinte, e o catálogo de serviços é atualizado (S5)."),
    No("fim_sla", "fim", 3, "Nova versão do SLA vigente"),
]

FLUXOS = [
    Fluxo("f1", "inicio", "extrair"),
    Fluxo("f2", "extrair", "validar"),
    Fluxo("f3", "validar", "g_metas"),
    Fluxo("f4", "g_metas", "analisar", "Não"),
    Fluxo("f5", "g_metas", "publicar", "Sim"),
    Fluxo("f6", "analisar", "g_rec"),
    Fluxo("f7", "g_rec", "problema", "Sim"),
    Fluxo("f8", "g_rec", "plano", "Não"),
    Fluxo("f9", "problema", "plano"),
    Fluxo("f10", "plano", "publicar"),
    Fluxo("f11", "publicar", "reuniao"),
    Fluxo("f12", "reuniao", "g_acordo"),
    Fluxo("f13", "g_acordo", "fim_ciclo", "Não"),
    Fluxo("f14", "g_acordo", "negociar", "Sim"),
    Fluxo("f15", "negociar", "aprovar"),
    Fluxo("f16", "aprovar", "g_versao"),
    Fluxo("f17", "g_versao", "atualizar", "Sim"),
    Fluxo("f18", "g_versao", "negociar", "Não"),
    Fluxo("f19", "atualizar", "fim_sla"),
]

TAG = {"timer": "startEvent", "fim": "endEvent", "tarefa": "task", "servico": "serviceTask", "gateway": "exclusiveGateway"}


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
    l += ["  </bpmn:process>", "</bpmn:definitions>", ""]
    return "\n".join(l)


def main() -> None:
    (RAIZ / "assets" / "modelos" / f"{ARQUIVO}.bpmn").write_text(gerar_bpmn(), encoding="utf-8")
    desenhar(ARQUIVO)


if __name__ == "__main__":
    main()

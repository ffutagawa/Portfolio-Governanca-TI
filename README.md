# Portfólio de Governança de TI e Processos | Fabrício Futagawa

Estudos demonstrativos de gestão de serviços de TI, inspirados na minha experiência com sustentação de ERP. O portfólio mostra como estruturar responsabilidades, registrar decisões e definir indicadores em processos de TI.

| Estudo de caso | O que demonstro | Diagrama e modelo |
| --- | --- | --- |
| [Diagnóstico de governança com COBIT 2019](https://ffutagawa.github.io/Portfolio-Governanca-TI/diagnostico-cobit-2019/) | Quatro objetivos do COBIT, a lacuna de cada um, a evidência esperada e um plano de ação de 90 dias. | Página do estudo |
| Gestão de incidentes de ERP | Triagem por impacto e urgência, escalonamento e validação da restauração com o negócio. | [Diagrama](assets/diagramas/01-gestao-incidentes.svg) · [BPMN](assets/modelos/01-gestao-incidentes.bpmn) |
| Gestão de mudanças de TI (GMUD) | Avaliação de risco, autorização, testes e plano de reversão. | [Diagrama](assets/diagramas/02-gestao-mudancas.svg) · [BPMN](assets/modelos/02-gestao-mudancas.bpmn) |
| Análise de problemas recorrentes | Investigação de causa raiz, reavaliação de pendências e verificação de eficácia. | [Diagrama](assets/diagramas/03-gestao-problemas.svg) · [BPMN](assets/modelos/03-gestao-problemas.bpmn) |
| Gestão de nível de serviço | Ciclo mensal de revisão do SLA com o negócio, gatilho para problema ou DMAIC, matriz RACI e versionamento do acordo (ITIL 4 e COBIT APO09). | [Diagrama](assets/diagramas/04-gestao-nivel-servico.svg) · [BPMN](assets/modelos/04-gestao-nivel-servico.bpmn) |
| Gestão de requisições de ERP | Catálogo com aprovação e SLA, triagem entre requisição padrão e mudança (RFC) e um caso de exigência legal (CBS/IBS) com rastreabilidade norma → teste → GMUD. | [Diagrama](assets/diagramas/05-gestao-requisicoes.svg) · [BPMN](assets/modelos/05-gestao-requisicoes.bpmn) · [Projeto completo](https://github.com/ffutagawa/Requisicao-legal-cbs-ibs) |
| Central de serviços de ERP | Triagem, diagnóstico e correção de erros do pedido de compra ao pagamento, com conferência em três vias, consultas SQL e segregação de funções. | [Diagrama](assets/diagramas/06-central-servicos-erp.svg) · [BPMN](assets/modelos/06-central-servicos-erp.bpmn) · [SQL](assets/consultas/central-servicos-erp.sql) |
| [Melhoria contínua: o chamado que volta todo mês](https://ffutagawa.github.io/Portfolio-Governanca-TI/melhoria-continua/) | Os sete passos da melhoria contínua do ITIL 4 em um ERP de varejo: linha de base, metas, priorização, triagem com IA e suas regras, resultado (com uma meta não atingida), retorno e rotina para sustentar. | [Diagrama](assets/diagramas/07-melhoria-continua.svg) · [BPMN](assets/modelos/07-melhoria-continua.bpmn) · [SQL](assets/consultas/melhoria-continua.sql) · [Planilha](assets/planilhas/registro-de-melhorias.xlsx) · [Base](assets/dados/melhoria-continua-chamados.csv) |
| [DMAIC: atrasos de SLA no Fiscal](https://ffutagawa.github.io/Portfolio-Governanca-TI/dmaic-sla-fiscal/) | Projeto Lean Six Sigma sobre os atrasos do painel: sete hipóteses testadas, causa na abertura do chamado e proposta de piloto para levar o SLA de 79,2% a pelo menos 90%. | [Diagrama](assets/diagramas/08-dmaic-sla-fiscal.svg) · [BPMN](assets/modelos/08-dmaic-sla-fiscal.bpmn) · [Projeto completo](https://github.com/ffutagawa/DMAIC-sla-fiscal) |

Os cenários AS-IS são hipotéticos. Os diagramas TO-BE representam propostas, e os indicadores foram definidos para uma futura avaliação em piloto. Os arquivos BPMN 2.0 estão disponíveis para revisão no Bizagi Modeler.

O estudo de nível de serviço fecha o ciclo com os outros projetos: ele usa as metas do [Painel de Incidentes e SLA](https://github.com/ffutagawa/Painel-incidentes-sla) e mostra o gatilho que leva um desvio recorrente a um projeto como o [DMAIC de SLA fiscal](https://github.com/ffutagawa/DMAIC-sla-fiscal). O modelo é gerado por `scripts/gerar_nivel_servico.py`; o da central de serviços, por `scripts/gerar_central_servicos.py`.

O desenho dos oito fluxos fica em `scripts/fluxos.py`. Ele lê cada modelo, gera o diagrama da página e grava as mesmas posições no `.bpmn`, e avisa se algum texto ou seta ficar sobreposto:

```sh
python scripts/fluxos.py
```

## As figuras do site

Todas as figuras usam a mesma peça, um chamado, e mostram o antes e o depois. Elas são desenhadas por um script, em SVG, e animadas só com CSS:

```sh
python scripts/figuras.py    # redesenha as figuras em todas as páginas
```

As figuras do painel e do nível de serviço usam os 90 incidentes fictícios do [Painel de Incidentes e SLA](https://github.com/ffutagawa/Painel-incidentes-sla), e a do DMAIC, os 72 chamados fictícios do [próprio projeto](https://github.com/ffutagawa/DMAIC-sla-fiscal). Na abertura da página inicial, os 175 chamados representam o volume mensal aproximado da minha experiência em sustentação; a divisão em grupos é ilustrativa. A fonte Manrope é distribuída com o site sob a licença SIL OFL (`assets/fontes/LICENCA-MANROPE.txt`).

## Melhoria contínua: como os números são feitos

O estudo simula 18 meses de chamados de uma rede de varejo fictícia. A base, os indicadores, o diagrama e a planilha saem dos scripts, e um deles confere se a página diz o mesmo que os dados.

```sh
python scripts/dados_melhoria_continua.py      # base de chamados, indicadores e dados do painel
python scripts/gerar_melhoria_continua.py      # BPMN e diagrama
python scripts/planilha_melhoria_continua.py   # planilha (requer openpyxl)
python scripts/validar_melhoria_continua.py    # página × dados × SQL × BPMN × planilha
```

Os fatos sobre a reforma tributária citados no estudo são reais, com as fontes no fim da página. Empresa, pessoas e números são fictícios.

## Como abrir no Bizagi

1. No Bizagi Modeler, crie um modelo em branco.
2. Na aba **Exportar/Importar**, clique em **Importar → BPMN** e escolha um arquivo de `assets/modelos/`.
3. Clique em uma tarefa e abra as propriedades para ver a descrição da atividade e a referência à ITIL 4 ou ao COBIT 2019.
4. Salve no formato nativo (`.bpm`) se quiser continuar editando no Bizagi.

## Visualização interativa

O site está pronto para servir a partir da raiz do repositório. Se estiver hospedado no GitHub Pages, o endereço aparece em **Settings → Pages**. Para visualizar localmente, execute na pasta extraída:

```sh
python -m http.server 8000
```

Depois acesse [localhost:8000](http://localhost:8000).

## Sobre mim

Analista de Sustentação de TI com atuação em ERP, incidentes, SLAs e GMUDs. Minha trajetória de formação inclui ITIL® 4, COBIT® 2019, ISO/IEC 27001, Lean Six Sigma Yellow Belt e BPM/BPMN pela ABPMP Brasil.

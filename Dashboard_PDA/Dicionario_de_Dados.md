# Dicionário de Dados — tabela `tblPRs`

Fonte: aba **`PRs`** de `Base_PRs_Demo.xlsx` (demonstração) ou de `Modelo_Base_PRs.xlsx` (dados reais).
Cada linha é **uma** Purchase Requisition. Não pode haver linhas de total, subtítulos nem células mescladas.

## Colunas de entrada

| Coluna | Formato | Preenchimento | Finalidade | Exemplo |
|---|---|---|---|---|
| `NumeroPR` | Texto | **Obrigatório** | Identificador único da PR. Linhas sem número são ignoradas. | `PR-2026-0001` |
| `DataAbertura` | Data (dd/mm/aaaa) | **Obrigatório** | Base para dias em aberto, filtro de período e gráfico de tendência | `03/11/2026` |
| `Solicitante` | Texto | Recomendado | Exibido na tabela de detalhe | `Nome Sobrenome` |
| `Area` | Texto | **Obrigatório** | Gráfico "PRs abertas por área" e filtro de área | `Manutenção` |
| `Fornecedor` | Texto | Opcional | Filtro e tabela. Pode ficar vazio antes da cotação. | `Fornecedor Alfa` |
| `Status` | Texto (lista) | **Obrigatório** | Interpretado pela tabela `tblCfgStatus` | `Em andamento` |
| `EtapaAtual` | Texto (lista) | **Fortemente recomendado** | **Principal campo para identificar o gargalo** (`tblCfgEtapas`) | `Cotação` |
| `ResponsavelAtual` | Texto | Recomendado | Regra reserva quando a etapa não resolve (`tblCfgResponsaveis`, ou responsável = fornecedor) | `Nome do comprador` |
| `MotivoPendencia` | Texto | Opcional | Apenas informativo | `Aguardando proposta técnica` |
| `DataUltimaAtualizacao` | Data (dd/mm/aaaa) | Recomendado | Data "Base atualizada em" do cabeçalho e dias sem atualização | `25/11/2026` |
| `DataConclusao` | Data (dd/mm/aaaa) | **Obrigatório quando concluída** | Tempo até conclusão e gráfico de conclusões por mês. Preenchida, ela já marca a PR como concluída. | `20/11/2026` |

> Os campos vazios recebem no painel rótulos como "(não informada)" ou "(não definido)", para não aparecerem como "(Em branco)".

## Campos mínimos por indicador

| Indicador / visual | Campos indispensáveis | Campos que melhoram o resultado |
|---|---|---|
| Total, abertas, concluídas | `NumeroPR`, `Status` | `DataConclusao`, `EtapaAtual` |
| Tempo médio em aberto e faixas de dias | `DataAbertura` e a situação (aberta ou concluída) | — |
| Tempo médio até conclusão | `DataAbertura`, `DataConclusao` | — |
| Onde estão as PRs (gargalo) | `EtapaAtual` **ou** `ResponsavelAtual` | ambos |
| PRs com gargalo | gargalo (acima) + `DataAbertura` | — |
| PRs abertas por área | `Area` | — |
| Tendência mensal | `DataAbertura` (entradas), `DataConclusao` (conclusões) | — |
| Data de atualização no cabeçalho | `DataUltimaAtualizacao` | Sem ela, o painel mostra a data da carga. |
| Filtro e tabela | `Fornecedor`, `Solicitante` | — |

## Colunas calculadas pelo Power BI (tabela `fPRs`)

| Coluna | Como é calculada |
|---|---|
| `GrupoStatus` | `Status` cruzado com `tblCfgStatus` (ABERTA, PAUSA, CONCLUIDA). "(não mapeado)" se o status não estiver cadastrado. |
| `CodigoSituacao` | Resultado da função `fnClassificarPR`, descrita em [Regras_de_Classificacao.md](Regras_de_Classificacao.md) |
| `Situacao` / `OrdemSituacao` | Rótulo e ordem do código, vindos de `tblCfgSituacoes` |
| `ContaComoGargalo` | "Sim" ou "Não", de `tblCfgSituacoes` |
| `SituacaoGeral` | "Concluída" se `CodigoSituacao = CONCLUIDA`. "Aberta" nos demais casos. |
| `DiasEmAberto` | Só PRs abertas: `DataReferencia − DataAbertura` |
| `DiasAteConclusao` | Só PRs concluídas: `DataConclusao − DataAbertura` |
| `DiasSemAtualizacao` | Só PRs abertas: `DataReferencia − DataUltimaAtualizacao` |
| `FaixaDias` / `OrdemFaixa` / `NivelAlerta` | `DiasEmAberto` cruzado com `tblCfgFaixasDias` |

## Tabela `dCalendario`

Calendário gerado em DAX entre 1º de janeiro do ano da primeira abertura e 31 de dezembro do ano da última data da base. Colunas: `Data`, `Ano`, `MesAno` (ex.: `jan/26`, ordenada por `AnoMesOrdem`), `InicioMes` e `NoPeriodoTendencia` ("Sim" para os 12 meses até a última movimentação).

Relacionamentos:
- `fPRs[DataAbertura]` → `dCalendario[Data]`, **ativo**: filtro de período e eixo de entradas.
- `fPRs[DataConclusao]` → `dCalendario[Data]`, **inativo**: usado só por `[Conclusões de PRs]`.

## Tabelas de configuração (aba `Configuracoes`)

| Tabela | Colunas | Valores aceitos |
|---|---|---|
| `tblCfgStatus` | `Status`, `GrupoStatus` | `ABERTA`, `PAUSA`, `CONCLUIDA`, `DESCONSIDERAR` |
| `tblCfgEtapas` | `EtapaAtual`, `Categoria`, `OrdemEtapa` | `APROVACAO`, `COMPRADOR`, `FORNECEDOR`, `PAUSA`, `CONCLUIDA` |
| `tblCfgResponsaveis` | `ResponsavelAtual`, `Categoria` | `APROVACAO`, `COMPRADOR`, `FORNECEDOR` |
| `tblCfgSituacoes` | `Codigo` (**não alterar**), `Situacao`, `Ordem`, `ContaComoGargalo` | `Sim` / `Não` |
| `tblCfgFaixasDias` | `Faixa`, `DiasMin`, `DiasMax` (vazio = sem limite), `Ordem`, `Nivel` | `NORMAL`, `ATENCAO`, `CRITICO` |
| `tblCfgColunas` | `ColunaNaBase`, `ColunaPadrao` | nome de cabeçalho alternativo → nome padrão |

As comparações **ignoram maiúsculas/minúsculas e espaços extras** ("em cotação " = "Em cotação").

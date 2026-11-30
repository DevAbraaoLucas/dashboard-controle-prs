# Regras de Classificação das PRs

> **Proposta inicial.** Os nomes de status, etapas, situações e faixas de dias são exemplos que devem ser validados com a área de Suprimentos. Eles não descrevem procedimentos oficiais da Porto do Açu.

## Por que a classificação não usa só o Status

O texto do status costuma ser genérico. "Em andamento", por exemplo, pode significar aprovação pendente, cotação com o comprador ou proposta atrasada do fornecedor. Por isso o painel identifica o gargalo principalmente pela **`EtapaAtual`** e usa o **`ResponsavelAtual`** como regra reserva. O `Status` entra apenas para saber se a PR está concluída, em pausa ou se deve ser desconsiderada.

Na base demonstrativa há várias PRs com status "Em andamento" que são classificadas corretamente em situações diferentes graças à etapa.

## Onde a regra está implementada

A lógica fica em **um único lugar**: a função Power Query **`fnClassificarPR`**, no arquivo `Dashboard_PDA.SemanticModel/definition/expressions.tmdl`. No Power BI Desktop ela aparece em *Transformar dados > grupo "3. Funcoes e Auxiliares"*.

As medidas DAX **não repetem a regra**: elas apenas filtram as colunas que a função gera (`CodigoSituacao`, `SituacaoGeral`, `NivelAlerta`, `ContaComoGargalo`).

## Fluxo de preparação (consulta `fPRs`)

1. Lê `tblPRs` do arquivo indicado no parâmetro `CaminhoArquivoBase`.
2. Renomeia cabeçalhos alternativos (`tblCfgColunas`) e cria as colunas que faltarem, vazias. Uma coluna opcional ausente não quebra a atualização.
3. Limpa textos (espaços e caracteres invisíveis) e converte datas. Datas inválidas viram vazio.
4. Descarta linhas sem `NumeroPR`.
5. Cruza `Status` com `tblCfgStatus`, `EtapaAtual` com `tblCfgEtapas` e `ResponsavelAtual` com `tblCfgResponsaveis`. As comparações ignoram maiúsculas/minúsculas e espaços.
6. **Remove as PRs cujo `GrupoStatus` seja `DESCONSIDERAR`**, como as canceladas.
7. Aplica **`fnClassificarPR`** (abaixo).
8. Busca rótulo, ordem e "conta como gargalo" em `tblCfgSituacoes`.
9. Calcula os dias e a faixa de dias (`tblCfgFaixasDias`).

## `fnClassificarPR` — ordem de prioridade (IF / ELSE IF)

A primeira condição verdadeira define a situação:

| # | Condição | Código | Rótulo padrão |
|---|---|---|---|
| 1 | `GrupoStatus = CONCLUIDA` **ou** categoria da etapa = `CONCLUIDA` **ou** `DataConclusao` preenchida | `CONCLUIDA` | Concluída |
| 2 | `GrupoStatus = PAUSA` **ou** categoria da etapa = `PAUSA` | `PAUSA` | Em pausa |
| 3 | Categoria da **etapa** ∈ {APROVACAO, COMPRADOR, FORNECEDOR} | a própria categoria | Aguardando aprovação / Em atuação do comprador / Aguardando fornecedor |
| 4 | Categoria do **responsável** (`tblCfgResponsaveis`) ∈ {APROVACAO, COMPRADOR, FORNECEDOR} | a própria categoria | idem |
| 5 | `ResponsavelAtual` é igual ao `Fornecedor` da própria PR | `FORNECEDOR` | Aguardando fornecedor |
| 6 | Nenhuma das anteriores | `NAO_CLASSIFICADA` | Não classificada (revisar) |

Pseudocódigo equivalente:

```
SE   grupoStatus = CONCLUIDA OU categoriaEtapa = CONCLUIDA OU dataConclusao <> vazio → CONCLUIDA
SENÃO SE grupoStatus = PAUSA OU categoriaEtapa = PAUSA                             → PAUSA
SENÃO SE categoriaEtapa ∈ {APROVACAO, COMPRADOR, FORNECEDOR}                       → categoriaEtapa
SENÃO SE categoriaResponsavel ∈ {APROVACAO, COMPRADOR, FORNECEDOR}                 → categoriaResponsavel
SENÃO SE responsavelAtual = fornecedor                                             → FORNECEDOR
SENÃO                                                                              → NAO_CLASSIFICADA
```

Um status **não cadastrado** (ex.: "Aguardando retorno") não impede a classificação. A PR é tratada como aberta e segue para as regras 3 a 6. Uma etapa não cadastrada (ex.: "Análise interna") também segue para as regras reservas.

## Tempo de abertura

| Medida / coluna | Considera | Fórmula |
|---|---|---|
| `DiasEmAberto` → **Tempo médio em aberto** | **Somente PRs abertas** | `DataReferencia − DataAbertura` |
| `DiasAteConclusao` → **Tempo médio até conclusão** | **Somente PRs concluídas** com `DataConclusao` | `DataConclusao − DataAbertura` |

As duas medidas **não se misturam**. O KPI "Tempo médio em aberto" mostra apenas PRs pendentes. O tempo até conclusão aparece no subtítulo do KPI "PRs concluídas".

**`DataReferencia`** é um parâmetro opcional, no formato `AAAA-MM-DD`. Vazio, vale a data do dia em que a atualização roda. Os dias são corridos e calculados **no momento da atualização**: se o painel não for atualizado, os dias não avançam.

## Faixas de dias e níveis de alerta (EXEMPLO)

| Faixa | Dias | Nível | Cor no painel |
|---|---|---|---|
| Até 7 dias | 0–7 | NORMAL | cinza |
| 8 a 15 dias | 8–15 | NORMAL | cinza |
| 16 a 30 dias | 16–30 | ATENCAO | laranja |
| 31 a 60 dias | 31–60 | CRITICO | terracota |
| Acima de 60 dias | 61+ | CRITICO | terracota |

Esses limites **não são SLAs oficiais**. Altere-os em `tblCfgFaixasDias`. As faixas não podem se sobrepor: se duas faixas cobrirem o mesmo número de dias, vale a de menor `DiasMin`.

## "PR com gargalo" (KPI)

PR **aberta**, com `ContaComoGargalo = Sim` (por padrão: aprovação, comprador e fornecedor) **e** nível de alerta `ATENCAO` ou `CRITICO`. Pausas e não classificadas ficam de fora. Para incluir as pausas, mude `ContaComoGargalo` da linha `PAUSA` para `Sim` em `tblCfgSituacoes`.

## Cuidados ao editar as configurações

- **Não altere** a coluna `Codigo` de `tblCfgSituacoes`. Os códigos são usados pela função e pelas cores.
- Dois códigos não podem ter o **mesmo rótulo** em `Situacao`. O Power BI recusa a ordenação nesse caso.
- Após qualquer alteração: salve a planilha e clique em **Atualizar** no Power BI.
- Para conferir o efeito antes de atualizar o painel, rode `python ferramentas/simular_regras.py --arquivo <planilha>`.

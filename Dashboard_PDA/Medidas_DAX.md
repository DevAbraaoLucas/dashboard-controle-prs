# Medidas DAX

Todas as medidas ficam na tabela **`_Medidas`**, organizadas em pastas de exibição. Elas trabalham sobre a tabela importada `fPRs` e **não contêm dados fixos**. A classificação já chega pronta do Power Query, e as medidas apenas filtram as colunas calculadas.

Definição completa: `Dashboard_PDA.SemanticModel/definition/tables/_Medidas.tmdl`.

## 1. Contagens

```DAX
Total de PRs = COUNTROWS ( fPRs )

PRs Abertas = CALCULATE ( COUNTROWS ( fPRs ), KEEPFILTERS ( fPRs[SituacaoGeral] = "Aberta" ) )

PRs Concluídas = CALCULATE ( COUNTROWS ( fPRs ), KEEPFILTERS ( fPRs[SituacaoGeral] = "Concluída" ) )

PRs com Gargalo =
CALCULATE (
    [PRs Abertas],
    KEEPFILTERS ( fPRs[ContaComoGargalo] = "Sim" ),
    KEEPFILTERS ( fPRs[NivelAlerta] IN { "ATENCAO", "CRITICO" } )
)
```

- O `KEEPFILTERS` faz a medida **respeitar** os filtros do usuário. Se a pessoa filtrar "Concluída" no filtro de situação, `[PRs Abertas]` fica em branco em vez de ignorar o filtro.
- Também existem `PRs com Gargalo Crítico`, `PRs Em Pausa` e `PRs Não Classificadas` (indicador de qualidade da base), além de `Abertas - Dentro da referência`, `Abertas - Atenção` e `Abertas - Crítico`, usadas no gráfico empilhado por área.

## 2. Percentuais

```DAX
% Abertas               = DIVIDE ( [PRs Abertas], [Total de PRs] )
% Concluídas            = DIVIDE ( [PRs Concluídas], [Total de PRs] )
% Gargalo sobre Abertas = DIVIDE ( [PRs com Gargalo], [PRs Abertas] )
```

`DIVIDE` devolve vazio em vez de erro quando o denominador é zero.

## 3. Tempo

```DAX
Tempo Médio em Aberto (dias)     = AVERAGE ( fPRs[DiasEmAberto] )      -- só PRs abertas
Tempo Médio até Conclusão (dias) = AVERAGE ( fPRs[DiasAteConclusao] )  -- só PRs concluídas
Maior Tempo em Aberto (dias)     = MAX ( fPRs[DiasEmAberto] )
Tempo Médio sem Atualização (dias) = AVERAGE ( fPRs[DiasSemAtualizacao] )
```

As colunas de dias são preenchidas no Power Query **somente** para o grupo correspondente: `DiasEmAberto` fica vazio nas concluídas e `DiasAteConclusao` fica vazio nas abertas. Como `AVERAGE` ignora vazios, os dois tempos médios **não se misturam**.

## 4. Tendência

```DAX
Entradas de PRs = [Total de PRs]          -- eixo de tempo = data de abertura (relação ativa)

Conclusões de PRs =
CALCULATE (
    COUNTROWS ( fPRs ),
    USERELATIONSHIP ( fPRs[DataConclusao], dCalendario[Data] )   -- ativa a relação inativa
)
```

Observação: com `[Conclusões de PRs]`, o filtro "Período de abertura" passa a valer para a **data de conclusão**. No gráfico mensal, as conclusões aparecem no mês em que aconteceram.

## 5. Cards (exibição)

Versões para os cartões que exibem `0` em vez de "(Em branco)" e montam os subtítulos. Exemplos:

```DAX
Card - PRs Abertas = COALESCE ( [PRs Abertas], 0 )

Card - Tempo Médio em Aberto =
VAR _Media = [Tempo Médio em Aberto (dias)]
RETURN IF ( ISBLANK ( _Media ), "—", FORMAT ( _Media, "#,0" ) & " dias" )

Card - Sub Gargalo =
FORMAT ( COALESCE ( [% Gargalo sobre Abertas], 0 ), "0%" ) & " das abertas · "
    & COALESCE ( [PRs com Gargalo Crítico], 0 ) & " em nível crítico"
```

As medidas de gráficos **não** usam `COALESCE`. Assim, categorias sem PRs, como "Concluída" no gráfico de PRs abertas, simplesmente não aparecem.

## 6. Cabeçalho

```DAX
Texto Última Atualização =
VAR _UltimaMov = CALCULATE ( MAX ( fPRs[DataUltimaAtualizacao] ), REMOVEFILTERS () )
VAR _Carga     = MAX ( _Medidas[AtualizadoEm] )
RETURN "Base atualizada em "
    & IF ( ISBLANK ( _UltimaMov ), FORMAT ( _Carga, "dd/mm/yyyy" ), FORMAT ( _UltimaMov, "dd/mm/yyyy" ) )
```

O `REMOVEFILTERS()` mantém a data fixa, independentemente dos filtros aplicados.

## 7. Formatação (cores)

Medidas que retornam códigos de cor, usadas em *formatação condicional > valor do campo*:

| Medida | Onde é usada | Regra |
|---|---|---|
| `Cor - Situação` | Barras do gráfico "Onde estão as PRs abertas" | laranja = gargalo ativo · oliva = pausa · cinza = não classificada · verde = concluída |
| `Cor - Nível de Alerta` | Colunas do gráfico de faixas de dias | cinza = NORMAL · laranja = ATENCAO · terracota = CRITICO |
| `Cor - Fundo Dias` / `Cor - Texto Dias` | Coluna "Dias em aberto" da tabela | tons claros de laranja e terracota |
| `Cor - Texto Situação` | Coluna "Situação" da tabela | texto colorido por situação |

As cores dependem dos **códigos** (`CodigoSituacao`, `NivelAlerta`), não dos rótulos. Renomear uma situação na planilha não quebra a formatação.

## Como incluir um novo indicador

1. Crie a medida na tabela `_Medidas`, reaproveitando as medidas base (`[PRs Abertas]`, `[Total de PRs]`…).
2. Se ela depender de uma nova regra de negócio, crie a coluna no Power Query (consulta `fPRs`), e não dentro da medida.
3. Documente a medida neste arquivo.

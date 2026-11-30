# Controle de Purchase Requisitions — Dashboard Power BI

Painel gerencial para acompanhar **Purchase Requisitions (PRs)**: quantas estão abertas e concluídas, **onde cada PR está parada** (aprovação, comprador ou fornecedor), **há quanto tempo** e **quais áreas** concentram as pendências.

> **Dados fictícios.** A base `Base_PRs_Demo.xlsx` foi gerada por script para testar o painel. Ela não contém nem representa informações reais da Porto do Açu. As regras de classificação e as faixas de dias são **propostas iniciais configuráveis**. Elas não representam procedimentos nem SLAs oficiais.

---

## 1. Estrutura dos arquivos

```
Dashboard_PDA/
├── Dashboard_PDA.pbip                  ← abra ESTE arquivo no Power BI Desktop
├── Dashboard_PDA.Report/               ← relatório (formato PBIR: páginas e visuais em JSON)
│   ├── definition/pages/visaoGerencial/…
│   └── StaticResources/RegisteredResources/Tema_PDA_PRs.json   ← tema visual
├── Dashboard_PDA.SemanticModel/        ← modelo de dados (formato TMDL)
│   └── definition/
│       ├── expressions.tmdl            ← parâmetros, consultas de configuração e REGRA DE CLASSIFICAÇÃO
│       ├── relationships.tmdl
│       └── tables/ (fPRs, dCalendario, _Medidas)
├── Base_PRs_Demo.xlsx                  ← 460 PRs fictícias (fonte padrão)
├── Modelo_Base_PRs.xlsx                ← planilha vazia, com validações, para os dados reais
├── Dicionario_de_Dados.md
├── Regras_de_Classificacao.md
├── Medidas_DAX.md
├── Checklist_Substituicao_da_Base.md
└── ferramentas/                        ← scripts Python de apoio (geração e validação)
```

As duas planilhas têm a mesma estrutura:

| Aba | Conteúdo |
|---|---|
| `PRs` | Tabela **`tblPRs`**: uma linha por PR. É a fonte do painel. |
| `Configuracoes` | Tabelas que definem as regras: `tblCfgStatus`, `tblCfgEtapas`, `tblCfgResponsaveis`, `tblCfgSituacoes`, `tblCfgFaixasDias` e `tblCfgColunas` |
| `Dicionario` | Significado, formato e obrigatoriedade de cada coluna |
| `Leia-me` | Instruções de uso |

## 2. Ferramentas

- **Microsoft Power BI Desktop**, em versão recente. O projeto usa o formato *Power BI Project* (`.pbip`) com relatório em **PBIR** e modelo em **TMDL**. Versões de 2025 em diante abrem esse formato. Em versões mais antigas, pode ser necessário ativar em *Arquivo > Opções > Recursos em versão prévia* as opções "Power BI Project (.pbip) save option", "Store semantic model using TMDL format" e "Store reports using enhanced metadata format (PBIR)".
- **Microsoft Excel**, para manter a base e as configurações.
- *(Opcional)* **Python 3** com `openpyxl` e `pandas`, só para os scripts da pasta `ferramentas/`.

## 3. Como abrir o projeto (primeira vez)

1. Copie a pasta `Dashboard_PDA` inteira para o computador, por exemplo em **`C:\Dashboard_PDA\`**.
2. Dê dois cliques em **`Dashboard_PDA.pbip`**.
3. O projeto abre **sem dados**, porque arquivos `.pbip` não guardam o cache de dados no repositório. Os visuais ficam vazios até a primeira atualização.
4. Se a pasta **não** estiver em `C:\Dashboard_PDA\`, ajuste o caminho:
   *Página Inicial > Transformar dados > **Editar parâmetros*** e altere **`CaminhoArquivoBase`** para o caminho completo da planilha, por exemplo `D:\Projetos\Dashboard_PDA\Base_PRs_Demo.xlsx`.
5. Clique em **Atualizar**. Se o Power BI perguntar o nível de privacidade do arquivo, escolha **Organizacional**.
6. Salve com **Ctrl+S**. O Desktop grava o projeto no mesmo formato `.pbip`.

> **Para conferir os números com o gabarito da seção 8**, preencha o parâmetro **`DataReferencia`** com `2026-11-30` antes de atualizar. Vazio, ele usa a data do dia, e os "dias em aberto" crescem com o tempo.

## 4. Como atualizar os dados no dia a dia

1. Atualize a planilha (aba `PRs`) e salve.
2. No Power BI Desktop, clique em **Atualizar**.

A data exibida no cabeçalho ("Base atualizada em…") é a **maior `DataUltimaAtualizacao`** da base. Logo abaixo aparecem a data usada no cálculo dos dias e o horário da carga.

## 5. Como trocar a base fictícia pela real

Resumo. O passo a passo completo está em [`Checklist_Substituicao_da_Base.md`](Checklist_Substituicao_da_Base.md).

1. Faça uma cópia de `Modelo_Base_PRs.xlsx` com o nome que preferir, por exemplo `Base_PRs.xlsx`.
2. Cole os dados reais na tabela `tblPRs`, mantendo os cabeçalhos.
3. Revise a aba `Configuracoes` para que os status e as etapas usados pela empresa estejam cadastrados.
4. No Power BI, altere o parâmetro **`CaminhoArquivoBase`** para o novo arquivo e clique em **Atualizar**.

Nada no relatório precisa ser refeito. O parâmetro é o **único ponto** de conexão com a fonte: todas as consultas partem da consulta `ArquivoBase`.

## 6. Como alterar as regras sem mexer no Power BI

Toda a interpretação dos dados fica nas tabelas da aba **`Configuracoes`** da planilha:

| Quero… | Onde |
|---|---|
| Cadastrar um status novo ou mudar seu grupo (aberta, pausa, concluída, desconsiderar) | `tblCfgStatus` |
| Dizer que uma etapa é de aprovação, comprador ou fornecedor | `tblCfgEtapas` |
| Usar o responsável como regra reserva | `tblCfgResponsaveis` |
| Renomear "Aguardando aprovação" etc., mudar a ordem ou o que conta como gargalo | `tblCfgSituacoes` |
| Mudar as faixas de dias e os níveis de alerta | `tblCfgFaixasDias` |
| Ler uma base com cabeçalhos diferentes (ex.: "Nº PR") | `tblCfgColunas` |

Depois de editar, salve a planilha e clique em **Atualizar** no Power BI. A lógica está documentada em [`Regras_de_Classificacao.md`](Regras_de_Classificacao.md).

## 7. O que o painel mostra

Página **Visão Gerencial** (1600 × 900, ajustada à janela):

| Área | Conteúdo |
|---|---|
| Cabeçalho | Título, subtítulo, data da última atualização da base e data de referência do cálculo |
| Filtros (à esquerda) | Período de abertura, Área, Situação, Status, Etapa atual, Fornecedor, busca por Nº PR e botão **Limpar filtros** |
| KPIs | Total de PRs · PRs abertas · PRs concluídas (com tempo médio até concluir) · Tempo médio em aberto (só abertas) · PRs com gargalo |
| Onde estão as PRs abertas | Barras por situação: laranja = gargalo ativo, oliva = pausa, cinza = não classificada |
| PRs abertas por área | Barras empilhadas por nível de alerta (dentro da referência, atenção, crítico) |
| Há quanto tempo estão abertas | Colunas por faixa de dias, nas cores do nível de alerta |
| PRs abertas x concluídas por mês | Linhas dos últimos 12 meses com movimentação |
| Detalhamento das PRs | Tabela ordenada por dias em aberto, com formatação condicional nos dias e na situação |

Todos os filtros afetam todos os visuais. Clicar em uma barra filtra os demais visuais por destaque (interação padrão do Power BI).

**Definição de "PR com gargalo"**: PR **aberta**, em situação marcada como gargalo (`ContaComoGargalo = Sim`, isto é, aprovação, comprador ou fornecedor) e com dias em aberto numa faixa de nível **ATENCAO** ou **CRITICO**. PRs em pausa e não classificadas ficam fora. As não classificadas aparecem no gráfico de situação e no subtítulo do KPI "PRs abertas" ("x a revisar").

## 8. Gabarito da base demonstrativa

Valores calculados de forma independente pelo script `ferramentas/simular_regras.py`, com `DataReferencia = 2026-11-30` e **sem filtros**. Servem para conferir o painel depois da primeira atualização.

| Indicador | Valor esperado |
|---|---|
| Total de PRs (8 canceladas são desconsideradas) | **449** |
| PRs abertas | **92** (20%) |
| PRs concluídas | **357** (80%) |
| Tempo médio em aberto | **47 dias** (47,3) · mais antiga: 307 dias |
| Tempo médio até conclusão | **19 dias** (18,7) |
| PRs com gargalo | **65** (71% das abertas) · 43 em nível crítico |
| Abertas por situação | Comprador 33 · Fornecedor 26 · Aprovação 23 · Pausa 6 · Não classificada 4 |
| Abertas por faixa | Até 7: 7 · 8–15: 12 · 16–30: 27 · 31–60: 29 · > 60: 17 |

## 9. Validação realizada e limitações

O projeto foi construído **sem acesso ao Power BI Desktop**, num ambiente Linux. Foi validado assim:

- Todos os arquivos JSON do PBIP e do PBIR foram conferidos contra os **JSON Schemas oficiais da Microsoft** (`microsoft/json-schemas`): 0 erros.
- Os nomes de todos os objetos e propriedades de formatação (661) foram conferidos contra o **schema oficial de temas do Power BI** (`reportThemeSchema-2.159`), e o tema também foi validado nele.
- Cada campo usado nos visuais existe no modelo. Cada referência DAX aponta para coluna ou medida existente. Os parênteses estão balanceados e `sortByColumn` e os relacionamentos apontam para colunas válidas.
- As regras foram reimplementadas em Python, de forma independente, para gerar o gabarito acima.
- Foi feita uma revisão de layout com um **esboço aproximado** da página, desenhado fora do Power BI a partir das posições reais dos visuais.

**O que não foi possível testar:** abrir o projeto no Power BI Desktop, executar o Power Query e o DAX no motor real e capturar telas do relatório. O TMDL também não passou pelo parser oficial da Microsoft: a instalação do .NET no ambiente foi bloqueada. Ao abrir pela primeira vez, faça a conferência da seção 8. Se o Desktop apontar algum erro de leitura, a mensagem indica o arquivo e a linha.

**Se algo não abrir como esperado:**

| Situação | O que fazer |
|---|---|
| O Desktop recusa o projeto por versão de formato | Atualize o Power BI Desktop ou ative as opções de versão prévia da seção 2 |
| O tema não é aplicado: cores padrão do Power BI | *Exibição > Temas > Procurar temas* e selecione `Dashboard_PDA.Report/StaticResources/RegisteredResources/Tema_PDA_PRs.json`. O projeto usa só o tema personalizado, sem tema-base. |
| Um visual aparece com aviso ("Corrigir isto") | Anote o nome do visual e a mensagem. O restante da página continua funcionando. |
| Erro de atualização no Power Query | *Transformar dados* mostra a etapa com erro. Normalmente o problema é o caminho do arquivo ou uma tabela renomeada na planilha (veja o checklist). |

## 10. Scripts de apoio (`ferramentas/`)

| Script | Uso |
|---|---|
| `gerar_planilhas.py` | Recria `Base_PRs_Demo.xlsx` e `Modelo_Base_PRs.xlsx`. **Sobrescreve os dois arquivos**, então não use depois de preencher o modelo com dados reais. |
| `simular_regras.py` | Calcula os KPIs esperados de qualquer planilha no padrão: `python ferramentas/simular_regras.py --arquivo Base_PRs.xlsx --data-ref 2026-11-30` |
| `gerar_relatorio.py` | Gerou o layout inicial do relatório. Depois de editar no Desktop, **não rode de novo**: ele sobrescreve as páginas. |
| `validar_projeto.py` | Validação estática do projeto: referências, TMDL, layout e, opcionalmente, os JSON Schemas. |
| `config_padrao.py` | Valores iniciais das tabelas de configuração |

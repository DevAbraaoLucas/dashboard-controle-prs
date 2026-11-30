# Checklist — Preparação e substituição da base de PRs

Para a pessoa responsável pela planilha de dados. Siga na ordem.

## A. Preparar a planilha

- [ ] Partir de uma **cópia** de `Modelo_Base_PRs.xlsx`. Não edite o modelo original.
- [ ] Manter a aba **`PRs`** e a tabela **`tblPRs`** com esses nomes. Para conferir, clique numa célula da tabela e veja *Design da Tabela > Nome da Tabela*.
- [ ] **Não** renomear, apagar nem reordenar os cabeçalhos. Se a sua extração tiver outros nomes de coluna, cadastre-os em `tblCfgColunas`, na aba `Configuracoes`.
- [ ] Colar os dados a partir da linha 2 com **Colar especial > Valores**. A tabela se expande sozinha.
- [ ] Não deixar linhas de total, subtítulos, linhas em branco no meio nem células mescladas.

## B. Conferir as colunas

- [ ] **`NumeroPR`** preenchido em todas as linhas e **sem repetição**. A planilha avisa quando há duplicidade.
- [ ] **`DataAbertura`** preenchida em todas as linhas, como **data do Excel**. Teste: ao mudar o formato para "Número", a célula deve virar um número como 46000.
- [ ] **`Area`** preenchida, com grafia padronizada. "Manutenção" e "Manutencao" aparecem como áreas diferentes.
- [ ] **`Status`** preenchido com valores cadastrados em `tblCfgStatus`. A planilha avisa quando o valor não está na lista.
- [ ] **`EtapaAtual`** preenchida com valores cadastrados em `tblCfgEtapas`. É o campo mais importante para identificar o gargalo.
- [ ] **`ResponsavelAtual`** preenchido sempre que possível. Ele é usado quando a etapa está vazia.
- [ ] **`DataConclusao`** preenchida **somente** nas PRs concluídas, e nunca antes da `DataAbertura`.
- [ ] **`DataUltimaAtualizacao`** preenchida, se a informação existir. Ela vira a data "Base atualizada em" do painel.
- [ ] PRs canceladas: usar um status mapeado como `DESCONSIDERAR` (ex.: "Cancelada") para que saiam do painel.

## C. Revisar as configurações (aba `Configuracoes`)

- [ ] `tblCfgStatus`: todos os status usados pela empresa estão cadastrados com o grupo correto?
- [ ] `tblCfgEtapas`: todas as etapas estão cadastradas com a categoria correta (APROVACAO, COMPRADOR, FORNECEDOR, PAUSA, CONCLUIDA)?
- [ ] `tblCfgResponsaveis`: aprovadores e compradores cadastrados? Opcional, mas reduz as PRs "não classificadas".
- [ ] `tblCfgFaixasDias`: limites de dias validados com a gestão? Os valores atuais são **exemplos**.
- [ ] `tblCfgSituacoes`: rótulos como devem aparecer no painel. A coluna `Codigo` **não** deve ser alterada.
- [ ] Os nomes de pessoas de exemplo foram apagados de `tblCfgResponsaveis` e substituídos pelos reais?

## D. Apontar o Power BI para a nova planilha

- [ ] Salvar e fechar a planilha no Excel.
- [ ] No Power BI Desktop: *Página Inicial > Transformar dados > Editar parâmetros*.
- [ ] Alterar **`CaminhoArquivoBase`** para o caminho completo do novo arquivo (ex.: `C:\Dashboard_PDA\Base_PRs.xlsx`).
- [ ] Deixar **`DataReferencia`** vazio, para usar a data do dia.
- [ ] Clicar em **Atualizar**.
- [ ] Salvar o projeto (Ctrl+S).

## E. Conferir o resultado

- [ ] O cabeçalho mostra a data de atualização esperada.
- [ ] **Total de PRs** = linhas da planilha − linhas com status `DESCONSIDERAR` − linhas sem `NumeroPR`.
- [ ] O KPI "PRs abertas" mostra "x a revisar"? Filtre **Situação = Não classificada (revisar)** e veja na tabela quais PRs estão sem etapa ou com valores não cadastrados. Corrija a planilha ou complete as configurações.
- [ ] Abra o filtro **Status (base)** e confira se todos os valores listados estão cadastrados em `tblCfgStatus`. Status não cadastrados são tratados como "aberta".
- [ ] *(Opcional)* Compare com o script: `python ferramentas/simular_regras.py --arquivo Base_PRs.xlsx`.

## Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| Erro "Não foi possível encontrar o arquivo" | Caminho do parâmetro incorreto | Corrigir `CaminhoArquivoBase` |
| Erro "A chave não correspondeu a nenhuma linha na tabela" | A tabela `tblPRs` ou alguma `tblCfg…` foi renomeada ou apagada | Restaurar os nomes, conferindo com o `Modelo_Base_PRs.xlsx` |
| Muitas PRs "Não classificada (revisar)" | Etapas ou status fora das listas, ou `EtapaAtual` vazia | Completar `tblCfgEtapas` / `tblCfgResponsaveis` ou preencher a etapa |
| Dias em aberto estranhos (negativos, enormes) | Datas digitadas como texto ou com dia e mês invertidos | Corrigir para data do Excel (dd/mm/aaaa) |
| Erro de ordenação em "Situacao" | Dois códigos com o mesmo rótulo em `tblCfgSituacoes` | Usar rótulos diferentes |

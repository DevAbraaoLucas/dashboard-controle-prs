"""
Configuração padrão (PROPOSTA INICIAL) usada para gerar as planilhas.

Tudo o que está aqui é ilustrativo: nomes de status, etapas, responsáveis e
faixas de dias NÃO representam procedimentos ou SLAs oficiais da empresa.
Depois de geradas, as tabelas de configuração são editadas direto no Excel
(aba "Configuracoes") — o Power BI lê os valores de lá a cada atualização.
"""

# ---------------------------------------------------------------------------
# Estrutura da tabela de dados (tblPRs)
# ---------------------------------------------------------------------------
# (coluna, tipo, obrigatoriedade, descrição, exemplo)
COLUNAS_PRS = [
    ("NumeroPR", "Texto", "Obrigatório",
     "Identificador único da Purchase Requisition. Não pode se repetir.", "PR-2026-0001"),
    ("DataAbertura", "Data (dd/mm/aaaa)", "Obrigatório",
     "Data em que a PR foi criada. Base para dias em aberto, período e tendência.", "03/11/2026"),
    ("Solicitante", "Texto", "Recomendado",
     "Pessoa que abriu a PR. Usado na tabela de detalhe.", "Nome do solicitante"),
    ("Area", "Texto", "Obrigatório",
     "Área solicitante. Usado no gráfico de pendências por área e no filtro de área.", "Manutenção"),
    ("Fornecedor", "Texto", "Opcional",
     "Fornecedor envolvido. Pode ficar vazio enquanto a PR não chegou à cotação.", "Fornecedor Alfa"),
    ("Status", "Texto (lista)", "Obrigatório",
     "Status registrado no sistema/planilha. Precisa existir na tabela tblCfgStatus.", "Em andamento"),
    ("EtapaAtual", "Texto (lista)", "Fortemente recomendado",
     "Etapa em que a PR está parada. Principal campo para identificar o gargalo (tblCfgEtapas).",
     "Cotação"),
    ("ResponsavelAtual", "Texto", "Recomendado",
     "Pessoa/empresa com quem a pendência está. Usado como regra reserva quando a etapa "
     "não identifica o gargalo (tblCfgResponsaveis).", "Nome do comprador"),
    ("MotivoPendencia", "Texto", "Opcional",
     "Descrição livre do motivo da pendência. Apenas informativo.", "Aguardando proposta técnica"),
    ("DataUltimaAtualizacao", "Data (dd/mm/aaaa)", "Recomendado",
     "Última movimentação registrada na PR. A maior data é exibida no cabeçalho do painel.",
     "25/11/2026"),
    ("DataConclusao", "Data (dd/mm/aaaa)", "Obrigatório quando concluída",
     "Data de conclusão. Preencher somente quando a PR for concluída. "
     "Base para o tempo médio até conclusão e para a tendência de conclusões.", "20/11/2026"),
]

# ---------------------------------------------------------------------------
# Tabelas de configuração (aba "Configuracoes")
# ---------------------------------------------------------------------------
# GrupoStatus aceitos: ABERTA | PAUSA | CONCLUIDA | DESCONSIDERAR
CFG_STATUS = [
    ("Em andamento", "ABERTA"),
    ("Aguardando aprovação", "ABERTA"),
    ("Em cotação", "ABERTA"),
    ("Em análise do comprador", "ABERTA"),
    ("Em negociação", "ABERTA"),
    ("Aguardando proposta", "ABERTA"),
    ("Demora do fornecedor", "ABERTA"),
    ("Em pausa", "PAUSA"),
    ("Concluída", "CONCLUIDA"),
    ("Pedido emitido", "CONCLUIDA"),
    ("Cancelada", "DESCONSIDERAR"),
]

# Categoria aceitas: APROVACAO | COMPRADOR | FORNECEDOR | PAUSA | CONCLUIDA
CFG_ETAPAS = [
    ("Aprovação do gestor", "APROVACAO", 1),
    ("Aprovação da diretoria", "APROVACAO", 2),
    ("Cotação", "COMPRADOR", 3),
    ("Análise de propostas", "COMPRADOR", 4),
    ("Negociação", "COMPRADOR", 5),
    ("Emissão do pedido", "COMPRADOR", 6),
    ("Aguardando proposta do fornecedor", "FORNECEDOR", 7),
    ("Aguardando documentação do fornecedor", "FORNECEDOR", 8),
    ("Suspensa", "PAUSA", 9),
    ("Pedido emitido", "CONCLUIDA", 10),
]

# Regra reserva (usada só quando a etapa não identifica o gargalo)
CFG_RESPONSAVEIS = [
    ("Carla Mendes", "APROVACAO"),
    ("Rafael Souza", "APROVACAO"),
    ("Helena Prado", "APROVACAO"),
    ("Bruno Lima", "COMPRADOR"),
    ("Fernanda Costa", "COMPRADOR"),
    ("Tiago Alves", "COMPRADOR"),
    ("Juliana Rocha", "COMPRADOR"),
]

# Códigos de situação são FIXOS (usados na lógica); o rótulo exibido é editável.
CFG_SITUACOES = [
    ("APROVACAO", "Aguardando aprovação", 1, "Sim"),
    ("COMPRADOR", "Em atuação do comprador", 2, "Sim"),
    ("FORNECEDOR", "Aguardando fornecedor", 3, "Sim"),
    ("PAUSA", "Em pausa", 4, "Não"),
    ("NAO_CLASSIFICADA", "Não classificada (revisar)", 5, "Não"),
    ("CONCLUIDA", "Concluída", 6, "Não"),
]

# Nivel aceitos: NORMAL | ATENCAO | CRITICO  — valores de EXEMPLO, não são SLA oficial
CFG_FAIXAS = [
    ("Até 7 dias", 0, 7, 1, "NORMAL"),
    ("8 a 15 dias", 8, 15, 2, "NORMAL"),
    ("16 a 30 dias", 16, 30, 3, "ATENCAO"),
    ("31 a 60 dias", 31, 60, 4, "CRITICO"),
    ("Acima de 60 dias", 61, None, 5, "CRITICO"),
]

# Apelidos de colunas: permite ler bases cujo cabeçalho seja diferente do padrão
CFG_COLUNAS = [
    ("Nº PR", "NumeroPR"),
    ("Numero PR", "NumeroPR"),
    ("Número PR", "NumeroPR"),
    ("Área", "Area"),
    ("Data Abertura", "DataAbertura"),
    ("Data de Abertura", "DataAbertura"),
    ("Data Conclusão", "DataConclusao"),
    ("Etapa Atual", "EtapaAtual"),
    ("Responsável Atual", "ResponsavelAtual"),
    ("Motivo Pendência", "MotivoPendencia"),
    ("Data Última Atualização", "DataUltimaAtualizacao"),
]

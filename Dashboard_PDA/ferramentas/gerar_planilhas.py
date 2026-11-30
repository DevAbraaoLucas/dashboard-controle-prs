"""
Gera as duas planilhas do projeto:

  Base_PRs_Demo.xlsx   -> registros 100% FICTÍCIOS para testar o painel
  Modelo_Base_PRs.xlsx -> estrutura vazia para receber os dados reais

Uso (na pasta Dashboard_PDA):
    python ferramentas/gerar_planilhas.py

ATENÇÃO: o script sobrescreve os dois arquivos .xlsx da pasta Dashboard_PDA.
Não rode depois de preencher o modelo com dados reais.
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

from config_padrao import (CFG_COLUNAS, CFG_ETAPAS, CFG_FAIXAS, CFG_RESPONSAVEIS,
                           CFG_SITUACOES, CFG_STATUS, COLUNAS_PRS)

PASTA = Path(__file__).resolve().parent.parent
DATA_GERACAO = date(2026, 11, 30)   # "hoje" usado para gerar a base fictícia
DATA_EXTRACAO = date(2026, 11, 27)  # última movimentação registrada na base demo
SEMENTE = 20261130
QTD_PRS = 460

# ---------------------------------------------------------------- estilo ---
GRAFITE, LARANJA, OFFWHITE, OLIVA = "343638", "E87524", "F4F2ED", "858477"
FONTE = "Arial"
F_TITULO = Font(name=FONTE, size=16, bold=True, color=GRAFITE)
F_SUB = Font(name=FONTE, size=10, color="5A5B5D")
F_CAB = Font(name=FONTE, size=10, bold=True, color="FFFFFF")
F_TXT = Font(name=FONTE, size=10, color=GRAFITE)
F_NEG = Font(name=FONTE, size=10, bold=True, color=GRAFITE)
F_AVISO = Font(name=FONTE, size=10, bold=True, color="B94A32")
P_CAB = PatternFill("solid", fgColor=GRAFITE)
P_LARANJA = PatternFill("solid", fgColor=LARANJA)
P_SUAVE = PatternFill("solid", fgColor=OFFWHITE)
LINHA = Border(bottom=Side(style="thin", color="D9D6CC"))
QUEBRA = Alignment(wrap_text=True, vertical="top")

# ------------------------------------------------------- dados fictícios ---
AREAS = [  # (área, peso)
    ("Operação Portuária", 18), ("Manutenção", 22), ("Engenharia", 12),
    ("Meio Ambiente", 7), ("Saúde e Segurança", 9), ("Logística", 12),
    ("Tecnologia da Informação", 10), ("Facilities", 10),
]
FORNECEDORES = [f"Fornecedor {n}" for n in (
    "Alfa", "Beta", "Gama", "Delta", "Épsilon", "Zeta", "Eta", "Teta",
    "Iota", "Kappa", "Lambda", "Sigma")]
SOLICITANTES = [
    "Ana Martins", "Bruno Teixeira", "Camila Duarte", "Diego Fonseca", "Elisa Barros",
    "Felipe Araújo", "Gabriela Nunes", "Henrique Vidal", "Isabela Moura", "João Pires",
    "Karina Lopes", "Lucas Ferraz", "Marina Campos", "Nicolas Brito", "Olívia Santana",
    "Paulo Rezende", "Renata Castro", "Sérgio Matos", "Tatiane Reis", "Vinícius Melo",
    "Maria Siqueira", "Pedro Bastos", "Larissa Gomes", "Otávio Cardoso",
]
APROVADORES = ["Carla Mendes", "Rafael Souza", "Helena Prado"]
COMPRADORES = ["Bruno Lima", "Fernanda Costa", "Tiago Alves", "Juliana Rocha"]

MOTIVOS = {
    "APROVACAO": ["Aguardando validação orçamentária", "Aguardando aprovação do gestor da área",
                  "Valor acima da alçada — segue para diretoria", None],
    "COMPRADOR": ["Cotação em andamento", "Equalização técnica das propostas",
                  "Negociação de prazo de entrega", "Especificação técnica incompleta", None],
    "FORNECEDOR": ["Aguardando proposta comercial", "Aguardando certidões do fornecedor",
                   "Fornecedor solicitou prorrogação", "Aguardando ficha técnica", None],
    "PAUSA": ["Demanda suspensa pela área solicitante", "Revisão de escopo", "Orçamento congelado"],
}
# Status de texto livre que costuma aparecer em cada situação (inclui o genérico
# "Em andamento", que sozinho NÃO permite identificar o gargalo)
STATUS_POR_SITUACAO = {
    "APROVACAO": [("Aguardando aprovação", 6), ("Em andamento", 4)],
    "COMPRADOR": [("Em cotação", 4), ("Em análise do comprador", 3), ("Em negociação", 2),
                  ("Em andamento", 3)],
    "FORNECEDOR": [("Aguardando proposta", 4), ("Demora do fornecedor", 4), ("Em andamento", 2)],
}
ETAPAS_POR_SITUACAO = {
    "APROVACAO": [("Aprovação do gestor", 7), ("Aprovação da diretoria", 3)],
    "COMPRADOR": [("Cotação", 5), ("Análise de propostas", 3), ("Negociação", 2),
                  ("Emissão do pedido", 2)],
    "FORNECEDOR": [("Aguardando proposta do fornecedor", 6),
                   ("Aguardando documentação do fornecedor", 3)],
}


def escolher(rng: random.Random, pares):
    itens, pesos = zip(*pares)
    return rng.choices(itens, weights=pesos, k=1)[0]


def prob_aberta(idade: int) -> float:
    """Chance de a PR ainda estar aberta conforme a idade (quanto mais antiga, mais provável
    que já tenha sido concluída). Valores arbitrários, apenas para gerar dados plausíveis."""
    for limite, prob in ((10, 0.98), (20, 0.92), (35, 0.72), (60, 0.38), (120, 0.13), (200, 0.05)):
        if idade <= limite:
            return prob
    return 0.015


def gerar_registros() -> list[dict]:
    rng = random.Random(SEMENTE)
    inicio = date(2025, 12, 1)
    dias_periodo = (DATA_EXTRACAO - inicio).days
    registros = []
    for i in range(1, QTD_PRS + 1):
        area = escolher(rng, AREAS)
        solicitante = rng.choice(SOLICITANTES)
        fornecedor = rng.choice(FORNECEDORES)
        # volume levemente crescente ao longo do ano (mais PRs nos meses recentes)
        abertura = inicio + timedelta(days=int(dias_periodo * rng.random() ** 0.7))
        idade = (DATA_GERACAO - abertura).days
        sorteio = rng.random()

        if sorteio < 0.03:                                        # cancelada
            reg = dict(Status="Cancelada", EtapaAtual=None, ResponsavelAtual=None,
                       MotivoPendencia="Demanda cancelada pela área", DataConclusao=None,
                       DataUltimaAtualizacao=min(abertura + timedelta(days=rng.randint(1, 20)),
                                                 DATA_EXTRACAO))
        elif rng.random() > prob_aberta(idade) and (DATA_EXTRACAO - abertura).days >= 2:  # concluída
            limite = (DATA_EXTRACAO - abertura).days
            duracao = min(limite, max(2, int(rng.gammavariate(2.2, 9))))
            conclusao = abertura + timedelta(days=duracao)
            reg = dict(Status=rng.choice(["Concluída", "Pedido emitido"]),
                       EtapaAtual="Pedido emitido", ResponsavelAtual=rng.choice(COMPRADORES),
                       MotivoPendencia=None, DataConclusao=conclusao,
                       DataUltimaAtualizacao=conclusao)
        else:                                                     # aberta
            ultima = abertura + timedelta(days=rng.randint(0, max(0, (DATA_EXTRACAO - abertura).days)))
            ultima = min(max(ultima, abertura), DATA_EXTRACAO)
            situacao = escolher(rng, [("APROVACAO", 23), ("COMPRADOR", 34), ("FORNECEDOR", 27),
                                      ("PAUSA", 7), ("SO_RESPONSAVEL", 6), ("SEM_INFO", 6)])
            if situacao in STATUS_POR_SITUACAO:
                etapa = escolher(rng, ETAPAS_POR_SITUACAO[situacao])
                resp = {"APROVACAO": rng.choice(APROVADORES),
                        "COMPRADOR": rng.choice(COMPRADORES),
                        "FORNECEDOR": fornecedor}[situacao]
                reg = dict(Status=escolher(rng, STATUS_POR_SITUACAO[situacao]), EtapaAtual=etapa,
                           ResponsavelAtual=resp, MotivoPendencia=rng.choice(MOTIVOS[situacao]))
                if situacao == "APROVACAO" and rng.random() < 0.7:
                    fornecedor = None      # ainda não há fornecedor antes da cotação
            elif situacao == "PAUSA":
                reg = dict(Status="Em pausa", EtapaAtual=rng.choice(["Suspensa", "Cotação", None]),
                           ResponsavelAtual=rng.choice(COMPRADORES + [None]),
                           MotivoPendencia=rng.choice(MOTIVOS["PAUSA"]))
            elif situacao == "SO_RESPONSAVEL":
                # Etapa vazia: classificação depende da regra reserva (responsável)
                resp = rng.choice(APROVADORES + COMPRADORES + [fornecedor])
                reg = dict(Status="Em andamento", EtapaAtual=None, ResponsavelAtual=resp,
                           MotivoPendencia=None)
            else:
                # Informação insuficiente -> deve cair em "Não classificada"
                reg = dict(Status=rng.choice(["Em andamento", "Em andamento", "Aguardando retorno"]),
                           EtapaAtual=rng.choice([None, "Análise interna"]),
                           ResponsavelAtual=None, MotivoPendencia=None)
            reg.update(DataConclusao=None, DataUltimaAtualizacao=ultima)

        reg.update(NumeroPR=None, DataAbertura=abertura, Solicitante=solicitante, Area=area,
                   Fornecedor=fornecedor)
        registros.append(reg)

    registros.sort(key=lambda r: (r["DataAbertura"], r["Area"]))
    for n, reg in enumerate(registros, start=1):
        reg["NumeroPR"] = f"PR-{reg['DataAbertura'].year}-{n:04d}"
    return registros


# ------------------------------------------------------------- helpers xlsx -
def criar_tabela(ws, nome, cabecalhos, linhas, linha_ini, col_ini, larguras=None,
                 formatos=None):
    """Escreve uma tabela estruturada do Excel com cabeçalho formatado."""
    for j, cab in enumerate(cabecalhos):
        c = ws.cell(row=linha_ini, column=col_ini + j, value=cab)
        c.font, c.fill = F_CAB, P_CAB
        c.alignment = Alignment(vertical="center")
    if not linhas:
        linhas = [[None] * len(cabecalhos)]   # tabela do Excel precisa de >= 1 linha
    for i, linha in enumerate(linhas, start=1):
        for j, valor in enumerate(linha):
            c = ws.cell(row=linha_ini + i, column=col_ini + j, value=valor)
            c.font, c.border = F_TXT, LINHA
            if formatos and formatos.get(cabecalhos[j]):
                c.number_format = formatos[cabecalhos[j]]
    ref = (f"{get_column_letter(col_ini)}{linha_ini}:"
           f"{get_column_letter(col_ini + len(cabecalhos) - 1)}{linha_ini + len(linhas)}")
    tab = Table(displayName=nome, ref=ref)
    tab.tableStyleInfo = TableStyleInfo(name="TableStyleLight1", showRowStripes=False)
    ws.add_table(tab)
    if larguras:
        for j, w in enumerate(larguras):
            ws.column_dimensions[get_column_letter(col_ini + j)].width = w
    return ref


def aba_configuracoes(wb):
    ws = wb.create_sheet("Configuracoes")
    ws.sheet_view.showGridLines = False
    ws["A1"] = "Configurações de classificação — PROPOSTA INICIAL (editável)"
    ws["A1"].font = F_TITULO
    ws["A2"] = ("Estas tabelas controlam como o Power BI interpreta Status, Etapa e Responsável. "
                "Edite os valores aqui (não no Power BI). Os valores atuais são EXEMPLOS e não "
                "representam procedimentos ou SLAs oficiais da empresa.")
    ws["A2"].font = F_SUB
    blocos = [
        ("tblCfgStatus", ["Status", "GrupoStatus"], CFG_STATUS, [26, 18],
         "Status → grupo. GrupoStatus aceita: ABERTA, PAUSA, CONCLUIDA, DESCONSIDERAR "
         "(DESCONSIDERAR remove a PR do painel, ex.: canceladas)."),
        ("tblCfgEtapas", ["EtapaAtual", "Categoria", "OrdemEtapa"], CFG_ETAPAS, [36, 14, 12],
         "Etapa → onde está o gargalo. Categoria aceita: APROVACAO, COMPRADOR, FORNECEDOR, "
         "PAUSA, CONCLUIDA."),
        ("tblCfgResponsaveis", ["ResponsavelAtual", "Categoria"], CFG_RESPONSAVEIS, [22, 14],
         "Regra reserva: usada só quando a etapa está vazia ou não mapeada. "
         "Categoria aceita: APROVACAO, COMPRADOR, FORNECEDOR."),
        ("tblCfgSituacoes", ["Codigo", "Situacao", "Ordem", "ContaComoGargalo"], CFG_SITUACOES,
         [20, 28, 8, 18],
         "Rótulos exibidos no painel. NÃO altere a coluna Codigo; altere livremente Situacao, "
         "Ordem e ContaComoGargalo (Sim/Não)."),
        ("tblCfgFaixasDias", ["Faixa", "DiasMin", "DiasMax", "Ordem", "Nivel"],
         [list(f) for f in CFG_FAIXAS], [18, 9, 9, 8, 11],
         "Faixas de dias em aberto (EXEMPLO, não é SLA). DiasMax vazio = sem limite. "
         "Nivel aceita: NORMAL, ATENCAO, CRITICO."),
        ("tblCfgColunas", ["ColunaNaBase", "ColunaPadrao"], CFG_COLUNAS, [26, 22],
         "Apelidos de cabeçalho: se a base real vier com outro nome de coluna, "
         "informe aqui para o Power BI renomear automaticamente."),
    ]
    col = 1
    for nome, cabs, linhas, larg, nota in blocos:
        ws.cell(row=4, column=col, value=nome).font = Font(name=FONTE, size=11, bold=True,
                                                           color=LARANJA)
        c = ws.cell(row=5, column=col, value=nota)
        c.font, c.alignment = F_SUB, QUEBRA
        ws.merge_cells(start_row=5, start_column=col, end_row=5, end_column=col + len(cabs) - 1)
        criar_tabela(ws, nome, cabs, [list(l) for l in linhas], 7, col, larg)
        col += len(cabs) + 1
    ws.row_dimensions[5].height = 72
    ws.freeze_panes = "A7"
    return ws


def aba_dicionario(wb):
    ws = wb.create_sheet("Dicionario")
    ws.sheet_view.showGridLines = False
    ws["A1"] = "Dicionário de dados — tblPRs"
    ws["A1"].font = F_TITULO
    criar_tabela(ws, "tblDicionario", ["Coluna", "Formato", "Preenchimento", "Finalidade", "Exemplo"],
                 [list(c) for c in COLUNAS_PRS], 3, 1, [24, 18, 26, 80, 30])
    for linha in ws.iter_rows(min_row=4, max_row=3 + len(COLUNAS_PRS)):
        for c in linha:
            c.alignment = QUEBRA


def aba_leiame(wb, demo: bool):
    ws = wb.active
    ws.title = "Leia-me"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 110
    ws["B2"] = "Controle de Purchase Requisitions — " + ("BASE DEMONSTRATIVA" if demo
                                                        else "MODELO PARA DADOS REAIS")
    ws["B2"].font = F_TITULO
    ws["B3"].fill = P_LARANJA
    ws.row_dimensions[3].height = 4
    if demo:
        linhas = [
            ("DADOS 100% FICTÍCIOS — gerados automaticamente para testar o painel.", F_AVISO),
            ("Nomes de pessoas, fornecedores, áreas e datas não representam a Porto do Açu "
             "nem qualquer empresa real.", F_TXT),
            ("", F_TXT),
            ("Abas:", F_NEG),
            ("•  PRs — tabela tblPRs com os registros fictícios (fonte do painel).", F_TXT),
            ("•  Configuracoes — tabelas que definem a classificação (status, etapas, "
             "responsáveis, faixas de dias).", F_TXT),
            ("•  Dicionario — significado e obrigatoriedade de cada coluna.", F_TXT),
            ("", F_TXT),
            (f"Base gerada considerando a data de {DATA_GERACAO:%d/%m/%Y}; última movimentação "
             f"registrada em {DATA_EXTRACAO:%d/%m/%Y}.", F_SUB),
        ]
    else:
        linhas = [
            ("Como preencher", F_NEG),
            ("1. Use a aba PRs. Cada linha é uma Purchase Requisition. Não renomeie a tabela "
             "(tblPRs) nem os cabeçalhos.", F_TXT),
            ("2. Cole os dados a partir da linha 2 — a tabela se expande sozinha. Use "
             "'Colar valores' para não trazer formatação de outros arquivos.", F_TXT),
            ("3. Datas no formato dd/mm/aaaa (como data do Excel, não como texto).", F_TXT),
            ("4. Status e EtapaAtual devem usar os valores cadastrados na aba Configuracoes. "
             "Valor novo? Cadastre-o lá primeiro.", F_TXT),
            ("5. DataConclusao só deve ser preenchida quando a PR estiver concluída.", F_TXT),
            ("6. NumeroPR não pode se repetir (há uma validação que avisa).", F_TXT),
            ("", F_TXT),
            ("Linha de exemplo (NÃO digite na tabela; serve só como referência de formato):", F_NEG),
            ("NumeroPR: PR-2026-0001 | DataAbertura: 03/11/2026 | Solicitante: Nome Sobrenome | "
             "Area: Manutenção | Fornecedor: (vazio até a cotação) | Status: Em andamento | "
             "EtapaAtual: Aprovação do gestor | ResponsavelAtual: Nome do aprovador | "
             "MotivoPendencia: Aguardando validação orçamentária | DataUltimaAtualizacao: "
             "05/11/2026 | DataConclusao: (vazio)", F_SUB),
            ("", F_TXT),
            ("Células editáveis: toda a tabela da aba PRs e as tabelas da aba Configuracoes "
             "(exceto a coluna Codigo de tblCfgSituacoes).", F_TXT),
            ("Consulte também o arquivo Checklist_Substituicao_da_Base.md.", F_SUB),
        ]
    for i, (texto, fonte) in enumerate(linhas, start=5):
        c = ws.cell(row=i, column=2, value=texto)
        c.font, c.alignment = fonte, Alignment(wrap_text=True, vertical="top")


def aba_prs(wb, registros, validar: bool):
    ws = wb.create_sheet("PRs", 1)
    ws.sheet_view.showGridLines = False
    cabs = [c[0] for c in COLUNAS_PRS]
    larg = [15, 13, 20, 24, 18, 24, 36, 22, 40, 14, 14]
    formatos = {"DataAbertura": "dd/mm/yyyy", "DataConclusao": "dd/mm/yyyy",
                "DataUltimaAtualizacao": "dd/mm/yyyy"}
    linhas = [[r.get(c) for c in cabs] for r in registros]
    criar_tabela(ws, "tblPRs", cabs, linhas, 1, 1, larg, formatos)
    ws.freeze_panes = "B2"
    for j, (_, tipo, obrig, desc, _) in enumerate(COLUNAS_PRS, start=1):
        ws.cell(row=1, column=j).comment = Comment(f"{obrig} | {tipo}\n{desc}", "Modelo")
    if not validar:
        return
    # Validações (aplicadas até a linha 5000)
    ultimo = 5000
    col = {c: get_column_letter(i) for i, c in enumerate(cabs, start=1)}
    dv_dup = DataValidation(type="custom", formula1=f"COUNTIF($A$2:$A${ultimo},A2)=1",
                            showErrorMessage=True, errorTitle="NumeroPR repetido",
                            error="Este NumeroPR já existe na tabela.")
    dv_dup.add(f"A2:A{ultimo}")
    for nome_lista, coluna in (("lstStatus", "Status"), ("lstEtapas", "EtapaAtual")):
        dv = DataValidation(type="list", formula1=nome_lista, allow_blank=True,
                            showErrorMessage=True, errorStyle="warning",
                            errorTitle="Valor fora da lista",
                            error="Valor não cadastrado na aba Configuracoes. Se for um valor "
                                  "novo, cadastre-o lá para que a classificação funcione.")
        dv.add(f"{col[coluna]}2:{col[coluna]}{ultimo}")
        ws.add_data_validation(dv)
    for coluna in ("DataAbertura", "DataUltimaAtualizacao", "DataConclusao"):
        dv = DataValidation(type="date", operator="between", formula1="DATE(2000,1,1)",
                            formula2="DATE(2100,12,31)", allow_blank=True,
                            showErrorMessage=True, errorTitle="Data inválida",
                            error="Informe uma data válida no formato dd/mm/aaaa.")
        dv.add(f"{col[coluna]}2:{col[coluna]}{ultimo}")
        ws.add_data_validation(dv)
    a, k = col["DataAbertura"], col["DataConclusao"]
    dv_ord = DataValidation(type="custom", formula1=f"OR({k}2=\"\",{k}2>={a}2)",
                            showErrorMessage=True, errorTitle="Conclusão antes da abertura",
                            error="DataConclusao não pode ser anterior à DataAbertura.")
    dv_ord.add(f"{k}2:{k}{ultimo}")
    ws.add_data_validation(dv_dup)
    ws.add_data_validation(dv_ord)
    for i in range(2, 202):  # formatação de data pré-aplicada nas primeiras linhas
        for coluna in formatos:
            ws[f"{col[coluna]}{i}"].number_format = "dd/mm/yyyy"


def montar(caminho: Path, registros, demo: bool):
    wb = Workbook()
    aba_leiame(wb, demo)
    aba_prs(wb, registros, validar=not demo)
    aba_configuracoes(wb)
    aba_dicionario(wb)
    wb.defined_names["lstStatus"] = DefinedName("lstStatus", attr_text="tblCfgStatus[Status]")
    wb.defined_names["lstEtapas"] = DefinedName("lstEtapas", attr_text="tblCfgEtapas[EtapaAtual]")
    wb.active = 1 if demo else 0
    wb.save(caminho)
    print(f"Gerado: {caminho.name} ({len(registros)} registros)")


if __name__ == "__main__":
    montar(PASTA / "Base_PRs_Demo.xlsx", gerar_registros(), demo=True)
    montar(PASTA / "Modelo_Base_PRs.xlsx", [], demo=False)

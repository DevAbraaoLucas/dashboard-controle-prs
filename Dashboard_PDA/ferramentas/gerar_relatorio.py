"""
Gera a definição PBIR (páginas e visuais) do relatório Dashboard_PDA.Report.

Usado para construir a VERSÃO INICIAL do layout. Depois que o relatório for
aberto e salvo no Power BI Desktop, os arquivos em Dashboard_PDA.Report passam
a ser a fonte oficial — rodar este script de novo SOBRESCREVE a pasta
definition/pages (ajustes feitos no Desktop seriam perdidos).

Uso (na pasta Dashboard_PDA):
    python ferramentas/gerar_relatorio.py
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DEF = RAIZ / "Dashboard_PDA.Report" / "definition"

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
S_VISUAL = f"{SCHEMA}/visualContainer/2.1.0/schema.json"
S_PAGE = f"{SCHEMA}/page/2.0.0/schema.json"

# ------------------------------------------------------------- paleta ------
LARANJA, LARANJA_TXT, TERRACOTA = "#E87524", "#C45F17", "#B94A32"
GRAFITE, OLIVA, OLIVA_TXT, OFFWHITE = "#343638", "#858477", "#6B6A5F", "#F4F2ED"
VERDE_TXT, CINZA_CLARO, BORDA, BRANCO = "#3E6B4B", "#C9C5B9", "#E4E1D8", "#FFFFFF"
FONTE, FONTE_SEMI = "Segoe UI", "Segoe UI Semibold"

T, M, C = "fPRs", "_Medidas", "dCalendario"

# ------------------------------------------------------------- helpers -----


class Inteiro(int):
    """Marca propriedades do tipo inteiro (literal com sufixo L no PBIR)."""


def lit(v):
    if isinstance(v, bool):
        valor = "true" if v else "false"
    elif isinstance(v, Inteiro):
        valor = f"{int(v)}L"
    elif isinstance(v, (int, float)):
        valor = f"{v}D"
    else:
        valor = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": valor}}}


def cor(hex_):
    return {"solid": {"color": lit(hex_)}}


def col(tabela, coluna):
    return {"Column": {"Expression": {"SourceRef": {"Entity": tabela}}, "Property": coluna}}


def med(nome, tabela=M):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": tabela}}, "Property": nome}}


def cor_medida(nome):
    return {"solid": {"color": {"expr": med(nome)}}}


def qref(campo):
    k = "Column" if "Column" in campo else "Measure"
    return f'{campo[k]["Expression"]["SourceRef"]["Entity"]}.{campo[k]["Property"]}'


def proj(campo, nome_exibicao=None):
    p = {"field": campo, "queryRef": qref(campo), "nativeQueryRef": campo[next(iter(campo))]["Property"]}
    if nome_exibicao:
        p["displayName"] = nome_exibicao
    return p


def props(**kw):
    """Converte kwargs python em propriedades PBIR (valores literais)."""
    saida = {}
    for k, v in kw.items():
        if isinstance(v, dict):
            saida[k] = v
        elif isinstance(v, str) and v.startswith("#") and len(v) == 7:
            saida[k] = cor(v)
        else:
            saida[k] = lit(v)
    return saida


def obj(selector=None, **kw):
    o = {"properties": props(**kw)}
    if selector is not None:
        o["selector"] = selector
    return o


TODOS_PONTOS = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}


def container(titulo=None, subtitulo=None, fundo=True, borda=True, cabecalho=False,
              padding=None, alinhamento="left", tamanho_titulo=11, cor_fundo=BRANCO):
    vco = {}
    if titulo:
        vco["title"] = [obj(show=True, text=titulo, fontSize=tamanho_titulo, fontColor=GRAFITE,
                            fontFamily=FONTE_SEMI, alignment=alinhamento)]
    else:
        vco["title"] = [obj(show=False)]
    if subtitulo:
        vco["subTitle"] = [obj(show=True, text=subtitulo, fontSize=9, fontColor=OLIVA_TXT,
                               fontFamily=FONTE, alignment=alinhamento)]
    vco["background"] = [obj(show=fundo, color=cor_fundo, transparency=0)] if fundo else [obj(show=False)]
    vco["border"] = [obj(show=True, color=BORDA, radius=8, width=1)] if borda else [obj(show=False)]
    vco["dropShadow"] = [obj(show=False)]
    vco["visualHeader"] = [obj(show=cabecalho)]
    if padding is not None:
        t, b, l, r = padding
        vco["padding"] = [obj(top=t, bottom=b, left=l, right=r)]
    return vco


class Pagina:
    def __init__(self, nome, titulo, largura, altura):
        self.nome, self.titulo, self.largura, self.altura = nome, titulo, largura, altura
        self.visuais = []

    def add(self, nome, x, y, w, h, visual, filtros=None, ordem_tab=None):
        assert nome.isalnum() and len(nome) <= 50, nome
        z = len(self.visuais) * 1000
        v = {"$schema": S_VISUAL, "name": nome,
             "position": {"x": x, "y": y, "z": z, "height": h, "width": w,
                          "tabOrder": ordem_tab if ordem_tab is not None else z},
             "visual": visual}
        if filtros:
            v["filterConfig"] = {"filters": filtros}
        self.visuais.append(v)

    def salvar(self, pasta_paginas: Path):
        pasta = pasta_paginas / self.nome
        if pasta.exists():
            shutil.rmtree(pasta)
        (pasta / "visuals").mkdir(parents=True)
        pagina = {
            "$schema": S_PAGE, "name": self.nome, "displayName": self.titulo,
            "displayOption": "FitToPage", "height": self.altura, "width": self.largura,
            "objects": {
                "background": [obj(color=OFFWHITE, transparency=0)],
                "outspace": [obj(color="#E9E6DE", transparency=0)],
                "outspacePane": [obj(backgroundColor=OFFWHITE, foregroundColor=GRAFITE, transparency=0,
                                     border=True, borderColor=BORDA, checkboxAndApplyColor=LARANJA)],
            },
        }
        escrever(pasta / "page.json", pagina)
        for v in self.visuais:
            escrever(pasta / "visuals" / v["name"] / "visual.json", v)


def escrever(caminho: Path, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ------------------------------------------------------- fábricas de visual -


def textbox(paragrafos, **kw_container):
    return {"visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": paragrafos}}]},
            "visualContainerObjects": container(**kw_container),
            "drillFilterOtherVisuals": True}


def run(texto, tamanho, cor_txt, negrito=False, fonte=FONTE):
    estilo = {"fontSize": f"{tamanho}pt", "color": cor_txt, "fontFamily": fonte}
    if negrito:
        estilo["fontWeight"] = "bold"
    return {"value": texto, "textStyle": estilo}


def retangulo(cor_preenchimento):
    return {"visualType": "shape",
            "objects": {
                "shape": [obj({"id": "default"}, tileShape="rectangle")],
                "fill": [obj({"id": "default"}, show=True, fillColor=cor_preenchimento, transparency=0)],
                "outline": [obj({"id": "default"}, show=False)],
            },
            "visualContainerObjects": container(fundo=False, borda=False),
            "drillFilterOtherVisuals": True}


def card(medida, tamanho, cor_valor, fonte=FONTE_SEMI, quebra=False, **kw_container):
    objetos = {
        "labels": [obj(color=cor_valor, fontSize=tamanho, fontFamily=fonte)],
        "categoryLabels": [obj(show=False)],
    }
    if quebra:
        objetos["wordWrap"] = [obj(show=True)]
    return {"visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj(med(medida))]}}},
            "objects": objetos,
            "visualContainerObjects": container(**kw_container),
            "drillFilterOtherVisuals": True}


def slicer(campo, rotulo, modo="Dropdown", busca=False):
    objetos = {
        "data": [obj(mode=modo)],
        "header": [obj(show=True, fontColor="#5A5B5D", fontFamily=FONTE_SEMI, textSize=9)],
        "items": [obj(fontColor=GRAFITE, fontFamily=FONTE, textSize=9)],
    }
    if modo == "Dropdown":
        objetos["selection"] = [obj(selectAllCheckboxEnabled=True, singleSelect=False)]
    if modo == "Between":
        objetos["date"] = [obj(fontColor=GRAFITE, fontFamily=FONTE, textSize=9)]
        objetos["slider"] = [obj(show=True, color=LARANJA)]
    if busca:
        objetos["general"] = [obj(selfFilterEnabled=True)]
    return {"visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [proj(campo, rotulo)]}}},
            "objects": objetos,
            "visualContainerObjects": container(fundo=False, borda=False, padding=(0, 0, 0, 0)),
            "drillFilterOtherVisuals": True}


def eixos(objetos, mostrar_valor=True):
    objetos["categoryAxis"] = [obj(show=True, showAxisTitle=False, labelColor="#5A5B5D", fontSize=9,
                                   fontFamily=FONTE, gridlineShow=False)]
    objetos["valueAxis"] = [obj(show=mostrar_valor, showAxisTitle=False, labelColor=OLIVA_TXT,
                                fontSize=8, gridlineShow=True, gridlineColor="#E9E6DE",
                                gridlineStyle="dotted")]
    return objetos


def filtro_categorico(nome, tabela, coluna, valores):
    return {"name": nome, "field": col(tabela, coluna), "type": "Categorical",
            "filter": {"Version": 2,
                       "From": [{"Name": "t", "Entity": tabela, "Type": 0}],
                       "Where": [{"Condition": {"In": {
                           "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}},
                                                       "Property": coluna}}],
                           "Values": [[{"Literal": {"Value": "'" + v + "'"}}] for v in valores]}}}]},
            "howCreated": "User"}


# ------------------------------------------------------------- página ------


def pagina_visao_gerencial() -> Pagina:
    p = Pagina("visaoGerencial", "Visão Gerencial", 1600, 900)

    # ---- Cabeçalho -------------------------------------------------------
    p.add("cabecalhoFaixa", 0, 0, 1600, 72, retangulo(GRAFITE))
    p.add("cabecalhoAcento", 0, 72, 1600, 4, retangulo(LARANJA))
    p.add("cabecalhoTitulo", 24, 8, 1040, 60, textbox(
        [{"textRuns": [run("Controle de Purchase Requisitions", 20, BRANCO, True, FONTE_SEMI)]},
         {"textRuns": [run("Acompanhamento gerencial das solicitações de compra: volume, gargalos "
                           "por etapa e tempo em aberto", 10, "#D9D6CC")]}],
        fundo=False, borda=False, padding=(0, 0, 0, 0)), ordem_tab=0)
    p.add("cabecalhoAtualizacao", 1176, 12, 400, 28, card(
        "Texto Última Atualização", 11, BRANCO, fundo=False, borda=False, padding=(0, 0, 0, 0)))
    p.add("cabecalhoReferencia", 1176, 40, 400, 24, card(
        "Texto Referência de Cálculo", 9, "#BDBAB0", fonte=FONTE, fundo=False, borda=False,
        padding=(0, 0, 0, 0)))

    # ---- Trilho de filtros -----------------------------------------------
    p.add("filtrosPainel", 24, 96, 232, 780, textbox(
        [{"textRuns": [run("FILTROS", 9, OLIVA_TXT, True, FONTE_SEMI)]}],
        padding=(14, 12, 16, 16)))
    xs, ws = 40, 200
    p.add("filtroPeriodo", xs, 132, ws, 92, slicer(col(C, "Data"), "Período de abertura", "Between"))
    p.add("filtroArea", xs, 236, ws, 60, slicer(col(T, "Area"), "Área"))
    p.add("filtroSituacao", xs, 304, ws, 60, slicer(col(T, "Situacao"), "Situação (classificação)"))
    p.add("filtroStatus", xs, 372, ws, 60, slicer(col(T, "Status"), "Status (base)"))
    p.add("filtroEtapa", xs, 440, ws, 60, slicer(col(T, "EtapaAtual"), "Etapa atual"))
    p.add("filtroFornecedor", xs, 508, ws, 60, slicer(col(T, "Fornecedor"), "Fornecedor", busca=True))
    p.add("filtroNumeroPR", xs, 576, ws, 60, slicer(col(T, "NumeroPR"), "Buscar Nº PR", busca=True))
    botao = {
        "visualType": "actionButton",
        "objects": {
            "icon": [obj({"id": "default"}, show=False)],
            "text": [obj({"id": "default"}, show=True, text="Limpar filtros", fontColor=GRAFITE,
                         fontFamily=FONTE_SEMI, fontSize=10, horizontalAlignment="center",
                         verticalAlignment="middle")],
            "fill": [obj({"id": "default"}, show=True, fillColor=BRANCO, transparency=0)],
            "outline": [obj({"id": "default"}, show=True, lineColor=LARANJA, weight=1, transparency=0)],
            "shape": [obj({"id": "default"}, tileShape="rectangleRoundedByPixel", roundEdge=Inteiro(6))],
        },
        "visualContainerObjects": {
            **container(fundo=False, borda=False),
            "visualLink": [obj(show=True, type="ClearAllSlicers")],
        },
        "drillFilterOtherVisuals": True,
    }
    p.add("botaoLimparFiltros", xs, 652, ws, 34, botao)
    p.add("notaFiltros", xs, 708, ws, 156, textbox(
        [{"textRuns": [run("Como ler o painel", 9, GRAFITE, True, FONTE_SEMI)]},
         {"textRuns": [run("Situação é calculada pelas regras da aba Configuracoes da planilha "
                           "(etapa atual, com o responsável como regra reserva).", 8, OLIVA_TXT)]},
         {"textRuns": [run("Faixas de dias e níveis de alerta são valores de exemplo, "
                           "configuráveis — não representam SLA oficial.", 8, OLIVA_TXT)]}],
        fundo=False, borda=False, padding=(0, 0, 0, 0)))

    # ---- KPIs --------------------------------------------------------------
    kpis = [
        ("kpiTotal", "Total de PRs", "Card - Total de PRs", GRAFITE, "Card - Sub Total"),
        ("kpiAbertas", "PRs abertas", "Card - PRs Abertas", LARANJA_TXT, "Card - Sub Abertas"),
        ("kpiConcluidas", "PRs concluídas", "Card - PRs Concluídas", VERDE_TXT, "Card - Sub Concluídas"),
        ("kpiTempo", "Tempo médio em aberto", "Card - Tempo Médio em Aberto", GRAFITE,
         "Card - Sub Tempo Aberto"),
        ("kpiGargalo", "PRs com gargalo", "Card - PRs com Gargalo", TERRACOTA, "Card - Sub Gargalo"),
    ]
    x, y, w, h = 272, 96, 248, 116
    for nome, titulo, medida, cor_valor, sub in kpis:
        p.add(nome, x, y, w, h, card(medida, 26, cor_valor, titulo=titulo, alinhamento="center",
                                     tamanho_titulo=10, padding=(10, 34, 8, 8)))
        p.add(nome + "Sub", x + 8, y + 76, w - 16, 34, card(
            sub, 9, OLIVA_TXT, fonte=FONTE, quebra=True, fundo=False, borda=False,
            padding=(0, 0, 0, 0)))
        x += w + 16
    # destaque sutil no KPI de gargalo: barra terracota à esquerda
    p.add("kpiGargaloAcento", 1328, 112, 4, 84, retangulo(TERRACOTA))

    # ---- Gráficos ------------------------------------------------------------
    gy, gh = 228, 316

    # A) Onde estão as PRs abertas (situação)
    objetos = eixos({}, mostrar_valor=False)
    objetos["dataPoint"] = [obj(TODOS_PONTOS, fill=cor_medida("Cor - Situação"))]
    objetos["labels"] = [obj(show=True, color=GRAFITE, fontSize=9, fontFamily=FONTE_SEMI)]
    objetos["legend"] = [obj(show=False)]
    p.add("graficoSituacao", 272, gy, 336, gh, {
        "visualType": "clusteredBarChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(col(T, "Situacao"), "Situação")]},
                "Y": {"projections": [proj(med("PRs Abertas"))]},
            },
            "sortDefinition": {"sort": [{"field": col(T, "Situacao"), "direction": "Ascending"}],
                               "isDefaultSort": False},
        },
        "objects": objetos,
        "visualContainerObjects": container("Onde estão as PRs abertas",
                                            "Situação atual · laranja = gargalo ativo"),
        "drillFilterOtherVisuals": True,
    })

    # B) PRs abertas por área (empilhado por nível de alerta)
    niveis = [("Abertas - Dentro da referência", "Dentro da referência", CINZA_CLARO),
              ("Abertas - Atenção", "Atenção", LARANJA),
              ("Abertas - Crítico", "Crítico", TERRACOTA)]
    objetos = eixos({}, mostrar_valor=False)
    objetos["dataPoint"] = [obj({"metadata": f"{M}.{m}"}, fill=c) for m, _, c in niveis]
    objetos["legend"] = [obj(show=True, position="Top", fontSize=8, labelColor="#5A5B5D",
                             fontFamily=FONTE)]
    objetos["totals"] = [obj(show=True, fontSize=9, color=GRAFITE, fontFamily=FONTE_SEMI)]
    objetos["labels"] = [obj(show=False)]
    p.add("graficoArea", 624, gy, 336, gh, {
        "visualType": "barChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(col(T, "Area"), "Área")]},
                "Y": {"projections": [proj(med(m), rotulo) for m, rotulo, _ in niveis]},
                "Tooltips": {"projections": [proj(med("PRs Abertas"))]},
            },
            "sortDefinition": {"sort": [{"field": med("PRs Abertas"), "direction": "Descending"}],
                               "isDefaultSort": False},
        },
        "objects": objetos,
        "visualContainerObjects": container("PRs abertas por área",
                                            "Empilhado pelo nível de alerta da faixa de dias"),
        "drillFilterOtherVisuals": True,
    })

    # C) Antiguidade (faixas de dias)
    objetos = eixos({}, mostrar_valor=False)
    objetos["dataPoint"] = [obj(TODOS_PONTOS, fill=cor_medida("Cor - Nível de Alerta"))]
    objetos["labels"] = [obj(show=True, color=GRAFITE, fontSize=9, fontFamily=FONTE_SEMI)]
    objetos["legend"] = [obj(show=False)]
    p.add("graficoFaixas", 976, gy, 292, gh, {
        "visualType": "clusteredColumnChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(col(T, "FaixaDias"), "Dias em aberto")]},
                "Y": {"projections": [proj(med("PRs Abertas"))]},
            },
            "sortDefinition": {"sort": [{"field": col(T, "FaixaDias"), "direction": "Ascending"}],
                               "isDefaultSort": False},
        },
        "objects": objetos,
        "visualContainerObjects": container("Há quanto tempo estão abertas",
                                            "PRs abertas por faixa de dias (exemplo)"),
        "drillFilterOtherVisuals": True,
    })

    # D) Tendência mensal
    objetos = eixos({})
    objetos["dataPoint"] = [obj({"metadata": f"{M}.Entradas de PRs"}, fill=LARANJA),
                            obj({"metadata": f"{M}.Conclusões de PRs"}, fill=GRAFITE)]
    objetos["lineStyles"] = [obj(strokeWidth=2, showMarker=True, markerSize=4, lineChartType="linear")]
    objetos["legend"] = [obj(show=True, position="Top", fontSize=8, labelColor="#5A5B5D",
                             fontFamily=FONTE)]
    objetos["labels"] = [obj(show=False)]
    p.add("graficoTendencia", 1284, gy, 292, gh, {
        "visualType": "lineChart",
        "query": {
            "queryState": {
                "Category": {"projections": [proj(col(C, "MesAno"), "Mês")]},
                "Y": {"projections": [proj(med("Entradas de PRs"), "Abertas no mês"),
                                      proj(med("Conclusões de PRs"), "Concluídas no mês")]},
            },
            "sortDefinition": {"sort": [{"field": col(C, "MesAno"), "direction": "Ascending"}],
                               "isDefaultSort": False},
        },
        "objects": objetos,
        "visualContainerObjects": container("PRs abertas x concluídas por mês",
                                            "Últimos 12 meses com movimentação na base"),
        "drillFilterOtherVisuals": True,
    }, filtros=[filtro_categorico("filtroTendencia12m", C, "NoPeriodoTendencia", ["Sim"])])

    # ---- Tabela de detalhe -----------------------------------------------------
    colunas = [
        (col(T, "NumeroPR"), "Nº PR", 100),
        (col(T, "Situacao"), "Situação", 165),
        (col(T, "Area"), "Área", 145),
        (col(T, "Solicitante"), "Solicitante", 115),
        (col(T, "Fornecedor"), "Fornecedor", 130),
        (col(T, "Status"), "Status", 140),
        (col(T, "EtapaAtual"), "Etapa atual", 185),
        (col(T, "ResponsavelAtual"), "Responsável atual", 115),
        (col(T, "DataAbertura"), "Aberta em", 80),
        (col(T, "DiasEmAberto"), "Dias em aberto", 85),
    ]
    objetos = {
        "columnWidth": [obj({"metadata": qref(c)}, value=w) for c, _, w in colunas],
        "columnHeaders": [obj(fontColor=BRANCO, backColor=GRAFITE, fontFamily=FONTE_SEMI, fontSize=9,
                              wordWrap=False)],
        "values": [
            obj(fontColorPrimary=GRAFITE, backColorPrimary=BRANCO, fontColorSecondary=GRAFITE,
                backColorSecondary="#FAF9F6", fontFamily=FONTE, fontSize=9),
            {"properties": {"backColor": cor_medida("Cor - Fundo Dias"),
                            "fontColor": cor_medida("Cor - Texto Dias")},
             "selector": {**TODOS_PONTOS, "metadata": f"{T}.DiasEmAberto"}},
            {"properties": {"fontColor": cor_medida("Cor - Texto Situação")},
             "selector": {**TODOS_PONTOS, "metadata": f"{T}.Situacao"}},
        ],
        "grid": [obj(gridHorizontal=True, gridHorizontalColor="#ECE9E1", gridVertical=False,
                     rowPadding=4)],
        "total": [obj(totals=False)],
    }
    p.add("tabelaDetalhe", 272, 560, 1304, 316, {
        "visualType": "tableEx",
        "query": {
            "queryState": {"Values": {"projections": [proj(c, rotulo) for c, rotulo, _ in colunas]}},
            "sortDefinition": {"sort": [{"field": col(T, "DiasEmAberto"), "direction": "Descending"}],
                               "isDefaultSort": False},
        },
        "objects": objetos,
        "visualContainerObjects": container(
            "Detalhamento das PRs",
            "Ordenado por dias em aberto · fundo laranja = atenção, terracota = crítico (faixas de exemplo)",
            cabecalho=True),
        "drillFilterOtherVisuals": True,
    })
    return p


def main():
    escrever(DEF / "version.json", {"$schema": f"{SCHEMA}/versionMetadata/1.0.0/schema.json",
                                    "version": "2.0.0"})
    escrever(DEF / "report.json", {
        "$schema": f"{SCHEMA}/report/2.0.0/schema.json",
        "themeCollection": {
            "customTheme": {"name": "Tema_PDA_PRs.json", "reportVersionAtImport": "5.61",
                            "type": "RegisteredResources"}
        },
        "objects": {
            "outspacePane": [obj(expanded=False, visible=True)]
        },
        "resourcePackages": [{
            "name": "RegisteredResources", "type": "RegisteredResources",
            "items": [{"name": "Tema_PDA_PRs.json", "path": "Tema_PDA_PRs.json", "type": "CustomTheme"}],
        }],
        "settings": {
            "useStylableVisualContainerHeader": True,
            "defaultDrillFilterOtherVisuals": True,
            "useEnhancedTooltips": True,
            "allowChangeFilterTypes": True,
            "exportDataMode": "AllowSummarized",
        },
    })
    paginas = DEF / "pages"
    if paginas.exists():
        shutil.rmtree(paginas)
    pg = pagina_visao_gerencial()
    pg.salvar(paginas)
    escrever(paginas / "pages.json", {"$schema": f"{SCHEMA}/pagesMetadata/1.0.0/schema.json",
                                      "pageOrder": [pg.nome], "activePageName": pg.nome})
    print(f"Relatório gerado: {len(pg.visuais)} visuais na página '{pg.titulo}'.")


if __name__ == "__main__":
    main()

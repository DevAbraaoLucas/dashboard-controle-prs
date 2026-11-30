"""
Reimplementação INDEPENDENTE (em Python) das regras do Power Query e das
medidas DAX principais. Serve para conferir se os números exibidos no
Power BI batem com a base.

Uso (na pasta Dashboard_PDA):
    python ferramentas/simular_regras.py                       # data de referência = hoje
    python ferramentas/simular_regras.py --data-ref 2026-11-30  # mesma data do parâmetro DataReferencia
    python ferramentas/simular_regras.py --arquivo Modelo_Base_PRs.xlsx
"""
from __future__ import annotations

import argparse
from datetime import date, datetime
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

PASTA = Path(__file__).resolve().parent.parent
COLUNAS = ["NumeroPR", "DataAbertura", "Solicitante", "Area", "Fornecedor", "Status", "EtapaAtual",
           "ResponsavelAtual", "MotivoPendencia", "DataUltimaAtualizacao", "DataConclusao"]


def ler_tabela(wb, nome: str) -> pd.DataFrame:
    for ws in wb.worksheets:
        if nome in ws.tables:
            linhas = list(ws[ws.tables[nome].ref])
            cab = [c.value for c in linhas[0]]
            dados = [[c.value for c in l] for l in linhas[1:]]
            return pd.DataFrame(dados, columns=cab)
    raise KeyError(f"Tabela {nome} não encontrada")


def limpar(v):
    if v is None or v is pd.NaT or (not isinstance(v, str) and pd.isna(v)):
        return None
    t = str(v).strip()
    return t or None


def chave(v):
    t = limpar(v)
    return t.upper() if t else None


def para_data(v):
    if v is None or v is pd.NaT or (not isinstance(v, str) and pd.isna(v)):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    try:
        return datetime.strptime(str(v).strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def classificar(grupo, cat_etapa, cat_resp, dt_conc, k_resp, k_forn):
    gargalos = {"APROVACAO", "COMPRADOR", "FORNECEDOR"}
    if grupo == "CONCLUIDA" or cat_etapa == "CONCLUIDA" or dt_conc is not None:
        return "CONCLUIDA"
    if grupo == "PAUSA" or cat_etapa == "PAUSA":
        return "PAUSA"
    if cat_etapa in gargalos:
        return cat_etapa
    if cat_resp in gargalos:
        return cat_resp
    if k_resp is not None and k_resp == k_forn:
        return "FORNECEDOR"
    return "NAO_CLASSIFICADA"


def processar(arquivo: Path, data_ref: date) -> pd.DataFrame:
    wb = load_workbook(arquivo, data_only=True)
    prs = ler_tabela(wb, "tblPRs")
    apelidos = ler_tabela(wb, "tblCfgColunas")
    for _, a in apelidos.iterrows():
        o, n = limpar(a["ColunaNaBase"]), limpar(a["ColunaPadrao"])
        if o in prs.columns and n not in prs.columns:
            prs = prs.rename(columns={o: n})
    for c in COLUNAS:
        if c not in prs.columns:
            prs[c] = None
    st = {chave(r.Status): chave(r.GrupoStatus) for r in ler_tabela(wb, "tblCfgStatus").itertuples()
          if chave(r.Status)}
    et = {chave(r.EtapaAtual): chave(r.Categoria) for r in ler_tabela(wb, "tblCfgEtapas").itertuples()
          if chave(r.EtapaAtual)}
    rp = {chave(r.ResponsavelAtual): chave(r.Categoria)
          for r in ler_tabela(wb, "tblCfgResponsaveis").itertuples() if chave(r.ResponsavelAtual)}
    si = {chave(r.Codigo): (limpar(r.Situacao), r.Ordem,
                            "Sim" if chave(r.ContaComoGargalo) == "SIM" else "Não")
          for r in ler_tabela(wb, "tblCfgSituacoes").itertuples()}
    fx = ler_tabela(wb, "tblCfgFaixasDias").sort_values("DiasMin")

    saida = []
    for r in prs.to_dict("records"):
        num = limpar(r["NumeroPR"])
        if num is None:
            continue
        grupo = st.get(chave(r["Status"]))
        if grupo == "DESCONSIDERAR":
            continue
        dab, dco, dua = (para_data(r["DataAbertura"]), para_data(r["DataConclusao"]),
                         para_data(r["DataUltimaAtualizacao"]))
        cod = classificar(grupo, et.get(chave(r["EtapaAtual"])), rp.get(chave(r["ResponsavelAtual"])),
                          dco, chave(r["ResponsavelAtual"]), chave(r["Fornecedor"]))
        rot, ordem, garg = si.get(cod, (cod, 99, "Não"))
        aberta = cod != "CONCLUIDA"
        dias = max(0, (data_ref - dab).days) if aberta and dab else None
        faixa = nivel = None
        if dias is not None:
            for f in fx.itertuples():
                if dias >= f.DiasMin and (pd.isna(f.DiasMax) or f.DiasMax is None or dias <= f.DiasMax):
                    faixa, nivel = f.Faixa, chave(f.Nivel)
                    break
        saida.append(dict(
            NumeroPR=num, Area=limpar(r["Area"]) or "(não informada)",
            Fornecedor=limpar(r["Fornecedor"]) or "(não definido)", Status=limpar(r["Status"]),
            EtapaAtual=limpar(r["EtapaAtual"]) or "(não informada)",
            ResponsavelAtual=limpar(r["ResponsavelAtual"]) or "(não informado)",
            DataAbertura=dab, DataConclusao=dco, CodigoSituacao=cod, Situacao=rot,
            ContaComoGargalo=garg, SituacaoGeral="Aberta" if aberta else "Concluída",
            DiasEmAberto=dias,
            DiasAteConclusao=(max(0, (dco - dab).days) if not aberta and dco and dab else None),
            FaixaDias=faixa, NivelAlerta=nivel))
    return pd.DataFrame(saida)


def resumo(df: pd.DataFrame) -> str:
    ab = df[df.SituacaoGeral == "Aberta"]
    garg = ab[(ab.ContaComoGargalo == "Sim") & ab.NivelAlerta.isin(["ATENCAO", "CRITICO"])]
    linhas = [
        "## KPIs esperados (sem filtros)",
        f"- Total de PRs: {len(df)}",
        f"- PRs Abertas: {len(ab)} ({len(ab) / max(len(df), 1):.1%})",
        f"- PRs Concluídas: {len(df) - len(ab)} ({(len(df) - len(ab)) / max(len(df), 1):.1%})",
        f"- Tempo Médio em Aberto (dias): {ab.DiasEmAberto.mean():.1f}",
        f"- Maior Tempo em Aberto (dias): {ab.DiasEmAberto.max():.0f}",
        f"- Tempo Médio até Conclusão (dias): {df.DiasAteConclusao.dropna().mean():.1f}",
        f"- PRs com Gargalo: {len(garg)} ({len(garg) / max(len(ab), 1):.1%} das abertas)",
        f"- PRs com Gargalo Crítico: {len(garg[garg.NivelAlerta == 'CRITICO'])}",
        "",
        "## PRs abertas por situação",
        ab.Situacao.value_counts().to_string(),
        "",
        "## PRs abertas por faixa de dias",
        ab.FaixaDias.value_counts().to_string(),
        "",
        "## PRs abertas por área e nível",
        pd.crosstab(ab.Area, ab.NivelAlerta).to_string(),
    ]
    return "\n".join(linhas)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--arquivo", default=str(PASTA / "Base_PRs_Demo.xlsx"))
    ap.add_argument("--data-ref", default=None, help="AAAA-MM-DD (padrão: hoje)")
    a = ap.parse_args()
    ref = datetime.strptime(a.data_ref, "%Y-%m-%d").date() if a.data_ref else date.today()
    df = processar(Path(a.arquivo), ref)
    print(f"# Simulação — arquivo {Path(a.arquivo).name}, data de referência {ref:%d/%m/%Y}\n")
    print(resumo(df) if len(df) else "Nenhuma PR na base.")

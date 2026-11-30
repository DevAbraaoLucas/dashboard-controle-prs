"""
Validação estática do projeto PBIP (não substitui abrir no Power BI Desktop).

Verifica:
  1. JSON Schemas oficiais da Microsoft (PBIP, PBIR, .platform, .pbism) — opcional,
     requer um clone de https://github.com/microsoft/json-schemas (--schemas).
  2. Nomes de objetos/propriedades de formatação de cada visual contra o schema
     oficial de temas (--tema-schema, reportThemeSchema-2.xxx.json do repositório
     microsoft/powerbi-desktop-samples) — opcional.
  3. Referências de campos dos visuais x tabelas/colunas/medidas do modelo TMDL.
  4. Estrutura TMDL: indentação por tabulação, referências DAX, sortByColumn,
     relacionamentos, parênteses balanceados em DAX e M.
  5. Layout: visuais dentro da página e sem sobreposição não intencional.

Uso (na pasta Dashboard_PDA):
    python ferramentas/validar_projeto.py [--schemas CAMINHO] [--tema-schema ARQUIVO]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
REL = RAIZ / "Dashboard_PDA.Report"
SM = RAIZ / "Dashboard_PDA.SemanticModel"
URL_BASE = "https://developer.microsoft.com/json-schemas/"

erros: list[str] = []
avisos: list[str] = []


def erro(msg):
    erros.append(msg)


# ------------------------------------------------------------------ 1. schemas
def validar_schemas(pasta_schemas: Path):
    import jsonschema
    from referencing import Registry, Resource

    def recuperar(uri: str):
        caminho = pasta_schemas / uri.replace(URL_BASE, "")
        return Resource.from_contents(json.loads(caminho.read_text(encoding="utf-8")))

    registro = Registry(retrieve=recuperar)
    arquivos = [p for p in RAIZ.rglob("*") if p.is_file() and (
        p.suffix in (".json", ".pbir", ".pbism", ".pbip") or p.name == ".platform")
        and "StaticResources" not in p.parts and "ferramentas" not in p.parts]
    for p in sorted(arquivos):
        dados = json.loads(p.read_text(encoding="utf-8"))
        uri = dados.get("$schema")
        if not uri:
            erro(f"{p.relative_to(RAIZ)}: sem $schema")
            continue
        esquema = recuperar(uri).contents
        cls = jsonschema.validators.validator_for(esquema)
        v = cls(esquema, registry=registro)
        lista = sorted(v.iter_errors(dados), key=lambda e: list(e.absolute_path))
        for e in lista[:5]:
            erro(f"{p.relative_to(RAIZ)}: {list(e.absolute_path)} {e.message[:160]}")
    print(f"[1] JSON Schema: {len(arquivos)} arquivos verificados")


# --------------------------------------------- 2. propriedades de formatação
def carregar_props_tema(arquivo: Path):
    s = json.loads(arquivo.read_text(encoding="utf-8"))
    d = s["definitions"]

    def resolver(x):
        while isinstance(x, dict) and "$ref" in x:
            x = d[x["$ref"].split("/")[-1]]
        return x

    def coletar(x, saida):
        x = resolver(x)
        for k in ("allOf", "anyOf", "oneOf"):
            for y in x.get(k, []):
                coletar(y, saida)
        for k, val in x.get("properties", {}).items():
            saida.setdefault(k, val)
        return saida

    mapa = {}
    for nome, definicao in d.items():
        if not nome.startswith("visual-"):
            continue
        objetos = coletar(definicao, {})
        mapa[nome[7:]] = {o: set(coletar(resolver(v).get("items", {}), {}).keys())
                          for o, v in objetos.items()}
    return mapa


# Propriedades válidas em visual.json que não são "tematizáveis" (por isso não
# constam no schema de temas): conteúdo da caixa de texto e busca no slicer.
PROPS_FORA_DO_TEMA = {("textbox", "general", "paragraphs"), ("slicer", "general", "selfFilterEnabled")}


def validar_props(mapa):
    n = 0
    for vj in sorted(REL.rglob("visual.json")):
        v = json.loads(vj.read_text(encoding="utf-8"))["visual"]
        tipo = v["visualType"]
        if tipo not in mapa:
            erro(f"{vj.parent.name}: tipo de visual desconhecido no schema de tema: {tipo}")
            continue
        for grupo in ("objects", "visualContainerObjects"):
            for objeto, entradas in v.get(grupo, {}).items():
                if objeto not in mapa[tipo]:
                    erro(f"{vj.parent.name}: objeto '{objeto}' não existe em {tipo}")
                    continue
                for ent in entradas:
                    for prop in ent["properties"]:
                        n += 1
                        if (tipo, objeto, prop) in PROPS_FORA_DO_TEMA:
                            continue
                        if prop not in mapa[tipo][objeto]:
                            erro(f"{vj.parent.name}: propriedade '{objeto}.{prop}' não existe em {tipo}")
    print(f"[2] Propriedades de formatação: {n} verificadas")


# ------------------------------------------------------------------ 3/4. TMDL
def ler_modelo():
    tabelas: dict[str, dict] = {}
    for p in sorted((SM / "definition" / "tables").glob("*.tmdl")):
        texto = p.read_text(encoding="utf-8")
        nome = re.search(r"^table (.+)$", texto, re.M).group(1).strip().strip("'")
        colunas = [c.strip().strip("'") for c in re.findall(r"^\tcolumn (.+)$", texto, re.M)]
        medidas = [m.split("=")[0].strip().strip("'") for m in re.findall(r"^\tmeasure (.+)$", texto, re.M)]
        tabelas[nome] = {"colunas": set(colunas), "medidas": set(medidas), "arquivo": p, "texto": texto}
    return tabelas


def checar_indentacao(p: Path):
    linhas = p.read_text(encoding="utf-8").split("\n")
    for i, l in enumerate(linhas, 1):
        if not l.strip():
            continue
        prefixo = re.match(r"^[\t ]*", l).group(0)
        if " " in prefixo.split("\t")[0] and prefixo.startswith(" "):
            erro(f"{p.name}:{i}: indentação com espaços no início (TMDL usa tabulação)")


def balanceado(texto: str) -> bool:
    texto = re.sub(r'"([^"]|"")*"', '""', texto)      # ignora strings
    texto = re.sub(r"//[^\n]*", "", texto)            # ignora comentários
    pilha, pares = [], {")": "(", "]": "[", "}": "{"}
    for ch in texto:
        if ch in "([{":
            pilha.append(ch)
        elif ch in ")]}":
            if not pilha or pilha.pop() != pares[ch]:
                return False
    return not pilha


def blocos_expressao(texto: str):
    """Retorna (cabeçalho, corpo) de medidas/partições/expressões multilinha."""
    linhas = texto.split("\n")
    i = 0
    while i < len(linhas):
        l = linhas[i]
        m = re.match(r"^(\t*)(measure .+?=|source =|expression .+?=)\s*(.*)$", l)
        if m:
            nivel = len(m.group(1))
            corpo = [m.group(3)] if m.group(3) else []
            j = i + 1
            while j < len(linhas) and (not linhas[j].strip() or
                                       len(re.match(r"^\t*", linhas[j]).group(0)) > nivel + 1):
                corpo.append(linhas[j])
                j += 1
            yield m.group(2), "\n".join(corpo)
            i = j
        else:
            i += 1


def validar_tmdl(tabelas):
    todas_medidas = {m for t in tabelas.values() for m in t["medidas"]}
    for p in sorted((SM / "definition").rglob("*.tmdl")):
        checar_indentacao(p)
        texto = p.read_text(encoding="utf-8")
        for cab, corpo in blocos_expressao(texto):
            if not balanceado(corpo):
                erro(f"{p.name}: parênteses/colchetes desbalanceados em '{cab}'")
            if cab.startswith("measure") or (p.name == "dCalendario.tmdl" and cab.startswith("source")):
                sem_str = re.sub(r'"([^"]|"")*"', '""', corpo)
                for tab, coluna in re.findall(r"(\w+)\[([^\]]+)\]", sem_str):
                    if tab not in tabelas:
                        erro(f"{p.name} {cab}: tabela inexistente {tab}")
                    elif coluna not in tabelas[tab]["colunas"]:
                        erro(f"{p.name} {cab}: coluna inexistente {tab}[{coluna}]")
                for ref in re.findall(r"(?<![\w\]])\[([^\]]+)\]", sem_str):
                    if ref not in todas_medidas and ref not in ("Date", "Data"):
                        erro(f"{p.name} {cab}: medida inexistente [{ref}]")
    for nome, t in tabelas.items():
        for alvo in re.findall(r"sortByColumn: (.+)", t["texto"]):
            if alvo.strip() not in t["colunas"]:
                erro(f"{nome}: sortByColumn aponta para coluna inexistente {alvo}")
    rel = (SM / "definition" / "relationships.tmdl").read_text(encoding="utf-8")
    for tab, coluna in re.findall(r"(?:from|to)Column: (\w+)\.(\w+)", rel):
        if coluna not in tabelas.get(tab, {}).get("colunas", set()):
            erro(f"relationships.tmdl: coluna inexistente {tab}.{coluna}")
    # colunas declaradas x colunas produzidas pela consulta M de fPRs
    fprs = tabelas["fPRs"]["texto"]
    final = re.search(r"Final = Table\.SelectColumns\(Vazios, \{(.+?)\}\)", fprs, re.S).group(1)
    produzidas = set(re.findall(r'"(\w+)"', final))
    if produzidas != tabelas["fPRs"]["colunas"]:
        erro(f"fPRs: colunas TMDL x M divergentes: {produzidas ^ tabelas['fPRs']['colunas']}")
    print(f"[4] TMDL: {len(tabelas)} tabelas, {len(todas_medidas)} medidas verificadas")


def validar_referencias(tabelas):
    n = 0
    for vj in sorted(REL.rglob("visual.json")):
        texto = vj.read_text(encoding="utf-8")
        for tipo, ent, prop in re.findall(
                r'"(Column|Measure)": \{\s*"Expression": \{\s*"SourceRef": \{\s*"Entity": "([^"]+)"\s*\}\s*\},'
                r'\s*"Property": "([^"]+)"', texto):
            n += 1
            chave = "colunas" if tipo == "Column" else "medidas"
            if ent not in tabelas or prop not in tabelas[ent][chave]:
                erro(f"{vj.parent.name}: {tipo} inexistente {ent}.{prop}")
        dados = json.loads(texto)
        for f in dados.get("filterConfig", {}).get("filters", []):
            c = f["field"]["Column"]
            ent = c["Expression"]["SourceRef"]["Entity"]
            if c["Property"] not in tabelas.get(ent, {}).get("colunas", set()):
                erro(f"{vj.parent.name}: filtro em coluna inexistente {ent}.{c['Property']}")
    print(f"[3] Referências de campos nos visuais: {n} verificadas")


# ------------------------------------------------------------------ 5. layout
SOBREPOSICOES_INTENCIONAIS = {
    # (fundo, elemento sobreposto) — prefixos de nomes
    ("cabecalhoFaixa", "cabecalho"), ("filtrosPainel", "filtro"), ("filtrosPainel", "botao"),
    ("filtrosPainel", "nota"), ("kpi", "kpi"),
}


def validar_layout():
    for pj in REL.rglob("page.json"):
        pg = json.loads(pj.read_text(encoding="utf-8"))
        vis = [json.loads(v.read_text(encoding="utf-8")) for v in pj.parent.rglob("visual.json")]
        for v in vis:
            p = v["position"]
            if p["x"] < 0 or p["y"] < 0 or p["x"] + p["width"] > pg["width"] or p["y"] + p["height"] > pg["height"]:
                erro(f"{v['name']}: fora dos limites da página")
        for i, a in enumerate(vis):
            for b in vis[i + 1:]:
                pa, pb = a["position"], b["position"]
                if (pa["x"] < pb["x"] + pb["width"] and pb["x"] < pa["x"] + pa["width"] and
                        pa["y"] < pb["y"] + pb["height"] and pb["y"] < pa["y"] + pa["height"]):
                    par = tuple(sorted((a["name"], b["name"])))
                    if not any((par[0].startswith(x) and par[1].startswith(y)) or
                               (par[1].startswith(x) and par[0].startswith(y))
                               for x, y in SOBREPOSICOES_INTENCIONAIS):
                        erro(f"Sobreposição não intencional: {par[0]} x {par[1]}")
        print(f"[5] Layout: {len(vis)} visuais na página '{pg['displayName']}'")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--schemas", help="pasta do clone de microsoft/json-schemas")
    ap.add_argument("--tema-schema", help="arquivo reportThemeSchema-2.xxx.json")
    a = ap.parse_args()
    if a.schemas:
        validar_schemas(Path(a.schemas))
    if a.tema_schema:
        validar_props(carregar_props_tema(Path(a.tema_schema)))
    modelo = ler_modelo()
    validar_referencias(modelo)
    validar_tmdl(modelo)
    validar_layout()
    print()
    for e in erros:
        print("ERRO:", e)
    print(f"Resultado: {len(erros)} erro(s)")
    sys.exit(1 if erros else 0)

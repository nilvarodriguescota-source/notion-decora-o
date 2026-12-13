"""Lê os bancos do Notion e atualiza fonte/data.json.

Precisa da variável de ambiente NOTION_TOKEN (chave de uma integração interna
do Notion com acesso aos bancos Missões, Agenda, Matérias, Questões e Meu dia).
Sem a chave, não faz nada. Se um banco der erro, mantém os dados antigos dele.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

FONTE = os.path.dirname(os.path.abspath(__file__))
ARQ = os.path.join(FONTE, "data.json")
API = "https://api.notion.com/v1"

# (id da fonte de dados, id do banco) de cada banco
BANCOS = {
    "missoes": ("43411e18-9156-81e8-8020-000b4a2fbeb4", "43411e189156811c81e8e9b83fb3d6f2"),
    "agenda": ("35211e18-9156-82b2-a994-87f631e1ee8c", "25411e1891568346b4c3815e3ced740b"),
    "materias": ("bc411e18-9156-829b-b781-87751cbbfdc6", "93311e1891568352a6b901ebddf4cb52"),
    "meudia": ("43411e18-9156-81a8-9ef5-000b5f3b76d3", "43411e18915681a984d6e6c9e7c0e23a"),
}
AREA = {"UFSC": "U", "Inglês": "I", "Casa": "C", "Corpo": "B", "Conteúdo": "T", "Rotina": "R", "Livre": "L"}


def pedir(token, caminho, corpo, versao):
    req = urllib.request.Request(
        API + caminho, data=json.dumps(corpo).encode(), method="POST",
        headers={"Authorization": f"Bearer {token}", "Notion-Version": versao,
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def todas_as_linhas(token, nome):
    fonte_id, banco_id = BANCOS[nome]
    tentativas = [(f"/data_sources/{fonte_id}/query", "2025-09-03"),
                  (f"/databases/{banco_id}/query", "2022-06-28")]
    ultimo_erro = None
    for caminho, versao in tentativas:
        linhas, cursor = [], None
        try:
            while True:
                corpo = {"page_size": 100}
                if cursor:
                    corpo["start_cursor"] = cursor
                res = pedir(token, caminho, corpo, versao)
                linhas += [p for p in res.get("results", []) if not p.get("in_trash") and not p.get("archived")]
                if not res.get("has_more"):
                    return linhas
                cursor = res.get("next_cursor")
        except urllib.error.HTTPError as e:
            ultimo_erro = f"{e.code} {e.read()[:300]!r}"
    raise RuntimeError(f"{nome}: {ultimo_erro}")


def texto(p):
    if not p:
        return ""
    t = p.get("type")
    if t in ("title", "rich_text"):
        return "".join(x.get("plain_text", "") for x in p.get(t) or []).strip()
    if t in ("select", "status"):
        return (p.get(t) or {}).get("name", "") or ""
    if t == "number":
        return p.get("number")
    if t == "date":
        return (p.get("date") or {}).get("start", "") or ""
    if t == "checkbox":
        return bool(p.get("checkbox"))
    if t == "rollup":
        r = p.get("rollup") or {}
        if r.get("type") == "number":
            return r.get("number") or 0
        if r.get("type") == "array":
            return len(r.get("array") or [])
        return 0
    if t == "formula":
        f = p.get("formula") or {}
        return f.get(f.get("type"))
    return ""


def pid(pagina):
    return pagina["id"].replace("-", "")


def icone(pagina):
    ic = pagina.get("icon") or {}
    return ic.get("emoji", "") if ic.get("type") == "emoji" else ""


def missoes(linhas):
    out = []
    for pg in linhas:
        p = pg["properties"]
        d = texto(p.get("Data"))[:10]
        if not d:
            continue
        m = {"d": d, "m": texto(p.get("Missão"))}
        for chave, prop in (("b1", "Bloco 1"), ("b2", "Bloco 2"), ("en", "Inglês"),
                            ("c", "Corpo"), ("s", "Status"), ("o", "Observação")):
            v = texto(p.get(prop))
            if v:
                m[chave] = v
        out.append(m)
    return sorted(out, key=lambda x: x["d"])


def agenda(linhas):
    out = []
    for pg in linhas:
        p = pg["properties"]
        d = texto(p.get("Data"))
        if not d:
            continue
        out.append([pid(pg), texto(p.get("Nome")), d, texto(p.get("Tipo")),
                    texto(p.get("Status")) or "A fazer", texto(p.get("Tempo ou tamanho")),
                    texto(p.get("Onde ou observação"))])
    return sorted(out, key=lambda x: x[2])


def materias(linhas):
    out = []
    for i, pg in enumerate(linhas):
        p = pg["properties"]
        meta = texto(p.get("Meta")) or 0
        if not meta:
            continue
        feitas = texto(p.get("Feitas")) or 0
        out.append((-meta, i, [pid(pg), texto(p.get("Matéria")), icone(pg), int(meta), int(feitas)]))
    return [x[2] for x in sorted(out)]


EMOJI = re.compile(r"^([^\w\s(\[]{1,4})\s+(.*)$", re.S)


def hora_ordem(h):
    try:
        a, b = (int(x) for x in h.split(":")[:2])
        return (a + 24 if a < 5 else a) * 60 + b
    except ValueError:
        return 99999


def meu_dia(linhas):
    dias = {}
    for pg in linhas:
        p = pg["properties"]
        d = texto(p.get("Dia"))[:10]
        if not d:
            continue
        titulo = texto(p.get("Atividade"))
        m = EMOJI.match(titulo)
        emoji, nome = (m.group(1), m.group(2)) if m else ("•", titulo)
        area = AREA.get(texto(p.get("Área")), "R")
        dias.setdefault(d, []).append([texto(p.get("Hora")), emoji, nome, texto(p.get("Detalhe")),
                                      area, bool(texto(p.get("Feito")))])
    for d in dias:
        dias[d].sort(key=lambda x: hora_ordem(x[0]))
    return dict(sorted(dias.items()))


def main():
    token = os.environ.get("NOTION_TOKEN", "").strip()
    if not token:
        print("NOTION_TOKEN não configurado: nada a fazer.")
        return 0
    with open(ARQ, encoding="utf-8") as f:
        dados = json.load(f)
    erros = 0
    for chave, nome, conv in (("missoes", "missoes", missoes), ("agenda", "agenda", agenda),
                              ("materias", "materias", materias), ("special", "meudia", meu_dia)):
        try:
            dados[chave] = conv(todas_as_linhas(token, nome))
            print(f"ok: {nome} ({len(dados[chave])})")
        except Exception as e:  # mantém os dados antigos desse banco
            erros += 1
            print(f"AVISO: não consegui ler {nome}: {e}", file=sys.stderr)
    novo = json.dumps(dados, ensure_ascii=False, indent=1, sort_keys=True)
    with open(ARQ, "w", encoding="utf-8") as f:
        f.write(novo + "\n")
    if erros == len(BANCOS):
        print("Nenhum banco foi lido. Confira a chave e o acesso da integração.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

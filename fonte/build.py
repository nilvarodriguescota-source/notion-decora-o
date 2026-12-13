"""Monta o painel The Classroom (página inteira + uma página por seção).

Uso: python fonte/build.py
Lê fonte/template.html, fonte/data.json e fonte/schedule.json e escreve
index.html e <seção>/index.html na raiz do repositório.
"""
import base64
import json
import os
import re
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTE = os.path.join(RAIZ, "fonte")
SECOES = ["cabecalho", "navegacao", "pomodoro", "lofi", "missao",
          "proximos", "rotina", "contador", "calendario"]
FONTES = [
    ("Playfair Display", "playfair-display-latin-700-italic.woff2", 700, "italic"),
    ("Nunito", "nunito-latin-400-normal.woff2", 400, "normal"),
    ("Nunito", "nunito-latin-700-normal.woff2", 700, "normal"),
    ("DM Mono", "dm-mono-latin-500-normal.woff2", 500, "normal"),
    ("Caveat", "caveat-latin-600-normal.woff2", 600, "normal"),
]


def ler(nome):
    with open(os.path.join(FONTE, nome), encoding="utf-8") as f:
        return f.read()


def main():
    dados = json.loads(ler("data.json"))
    rotina = json.loads(ler("schedule.json"))
    agora = datetime.now(timezone(timedelta(hours=-3)))
    snap = agora.strftime("%d/%m/%Y %H:%M")

    html = ler("template.html")
    html = (html.replace("__DATA__", json.dumps(dados, ensure_ascii=False, separators=(",", ":")))
                .replace("__SCHED__", json.dumps(rotina, ensure_ascii=False, separators=(",", ":")))
                .replace("__SNAP__", snap))

    css = ""
    for familia, arquivo, peso, estilo in FONTES:
        with open(os.path.join(FONTE, "fonts", arquivo), "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        css += (f'@font-face{{font-family:"{familia}";src:url(data:font/woff2;base64,{b64}) '
                f'format("woff2");font-weight:{peso};font-style:{estilo};font-display:swap}}\n')
    html = re.sub(r'<link rel="preconnect"[^\n]*\n<link href="https://fonts.googleapis.com[^\n]*\n', "", html)
    html = html.replace('<meta name="viewport" content="width=device-width, initial-scale=1">',
                        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                        '<meta name="robots" content="noindex, nofollow">', 1)
    html = html.replace("<style>\n", "<style>\n" + css, 1)
    html = html.replace("⋆ dados do Notion de ${SNAP} · para atualizar o painel, peça ao Claude ⋆",
                        "⋆ atualizado do Notion em ${SNAP} ⋆")

    with open(os.path.join(RAIZ, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    for secao in SECOES:
        pasta = os.path.join(RAIZ, secao)
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, "index.html"), "w", encoding="utf-8") as f:
            f.write(html.replace("__SEC__", secao))
    print(f"painel montado ({snap}), {len(html)} bytes")


if __name__ == "__main__":
    main()

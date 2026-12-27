# -*- coding: utf-8 -*-
"""Acrescenta a secao do M4 ao ESTADO.md (uma vez so) e confere a pagina por script."""
import json
import os
import re

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
est = os.path.join(BASE, "ESTADO.md")
with open(est, encoding="utf-8") as f:
    txt = f.read()
if "## 14/12, M4" not in txt:
    bloco = (
        "\n\n## 14/12, M4\n\n"
        "Feito: os 435 moldes agrupados em 39 tipos e 3 avulsos (cobertura conferida por script). "
        "Arquivos em `m4\\`: `tipos.json`, `tipos_desempenho.tsv`, `REVISAR_MOLDES.html`. Relatório em `RELATORIO_M4.md`. "
        "12 tipos novos contra o catálogo antigo. Maior mediana de razão: \"Pergunta de por quê com causas contadas\" (47,99, 14 Reels, 8 perfis).\n\n"
        "Dele: abrir `m4\\REVISAR_MOLDES.html`, marcar \"presta\", \"não presta\" ou \"talvez\" em cada tipo e clicar em \"baixar escolhas\" "
        "(salva `escolhas_moldes.json`). A página ainda não foi aberta em navegador por ninguém.\n"
    )
    with open(est, "w", encoding="utf-8", newline="\n") as f:
        f.write(txt.rstrip("\n") + bloco)
    print("ESTADO.md: secao M4 acrescentada")
else:
    print("ESTADO.md: secao M4 ja existia")

pag = os.path.join(BASE, "m4", "REVISAR_MOLDES.html")
with open(pag, encoding="utf-8") as f:
    h = f.read()
m = re.search(r"const DADOS = (.*?);\nconst CHAVE", h, re.S)
d = json.loads(m.group(1).replace("<\\/", "</"))
print("pagina: %d bytes, tipos %d, avulsos %d" % (len(h.encode("utf-8")), len(d["tipos"]), len(d["avulsos"])))
print("tipos com menos de 3 exemplos:", [t["cod"] for t in d["tipos"] if len(t["ex"]) < 3])
print("links vazios:", sum(1 for t in d["tipos"] for x in t["membros"] if not x["u"]))
print("aspas angulares:", h.count("«") + h.count("»"), "| travessoes:", h.count("—"))
print("ordenado por mediana:", all(d["tipos"][i]["med"] >= d["tipos"][i + 1]["med"] for i in range(len(d["tipos"]) - 1)))

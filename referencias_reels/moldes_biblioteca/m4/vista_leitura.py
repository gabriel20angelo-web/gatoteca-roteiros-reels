# -*- coding: utf-8 -*-
"""Vista mais estreita do compacto, so para leitura (nao substitui compacto.tsv)."""
import csv
import os
import re
import sys

M4 = os.path.dirname(os.path.abspath(__file__))
CORTE = int(sys.argv[1]) if len(sys.argv) > 1 else 38


def curto(t, n):
    t = t.rstrip("~")
    return t if len(t) <= n else t[:n].rstrip()


with open(os.path.join(M4, "compacto.tsv"), encoding="utf-8") as f:
    linhas = list(csv.DictReader(f, delimiter="\t"))
with open(os.path.join(M4, "_vista_leitura.txt"), "w", encoding="utf-8", newline="\n") as f:
    for r in linhas:
        passos = []
        for p in r["formas"].split(" | "):
            m = re.match(r"(\d+)@(\d+) (.*)", p)
            passos.append("%s %s" % (m.group(2), curto(m.group(3), CORTE)))
        marca = "P " if r["perfil"] == "proprio" else ""
        f.write(
            "%s %s[%s] %s: %s || %s || %s %s\n"
            % (r["n"], marca, r["perfil"][:10], r["nome_provisorio"], curto(r["em_uma_linha"], 105), " | ".join(passos), r["relacoes"], r["fecho"])
        )
print(os.path.getsize(os.path.join(M4, "_vista_leitura.txt")))

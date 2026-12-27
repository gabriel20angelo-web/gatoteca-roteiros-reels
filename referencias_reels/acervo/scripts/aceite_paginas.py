"""Aceite de gerar_paginas.py: aceite_paginas.py PASTA
1) N arquivos md (esperado 10); 2) links [[..]] resolvem; 3) nenhuma pagina por Reel;
4) nenhum trecho de 9+ palavras seguidas igual a transcricao de qualquer Reel."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import os
import re
import sqlite3
import sys
import unicodedata

BANCO = _os.path.normpath(_BASE + "/referencias_reels/acervo/acervo.sqlite")


def norm(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"\w+", t)


pasta = sys.argv[1]
mds = sorted(f for f in os.listdir(pasta) if f.endswith(".md"))
stems = {f[:-3] for f in mds}
ok = True
esperado = int(sys.argv[2]) if len(sys.argv) > 2 else 10
print("md:", len(mds), "OK" if (esperado == 0 or len(mds) == esperado) else "FALHA")
ok &= esperado == 0 or len(mds) == esperado
ruins = []
alvos = 0
for f in mds:
    for m in re.findall(r"\[\[([^\]|#]+)", open(os.path.join(pasta, f), encoding="utf8").read()):
        alvos += 1
        if m.strip() not in stems:
            ruins.append((f, m))
print("links:", alvos, "quebrados:", len(ruins), ruins[:5], "OK" if not ruins else "FALHA")
ok &= not ruins
cod = re.compile(r"^[A-Za-z0-9_-]{11}$")
db = sqlite3.connect("file:" + BANCO.replace("\\", "/") + "?mode=ro", uri=True)
codigos = {c for (c,) in db.execute("select codigo from reel")}
por_reel = [f for f in mds if f[:-3] in codigos or cod.match(f[:-3])]
fm = [f for f in mds if re.search(r"^tipo: reel\s*$", open(os.path.join(pasta, f), encoding="utf8").read(), re.M)]
print("paginas por Reel:", len(por_reel) + len(fm), "OK" if not por_reel and not fm else "FALHA")
ok &= not por_reel and not fm
N = 9
alvo = {}
for f in mds:
    txt = open(os.path.join(pasta, f), encoding="utf8").read()
    # titulo da obra e variantes do nome sao nome de livro, nao fala copiada (17/12 fecho)
    txt = "\n".join(l for l in txt.split("\n") if not (l.startswith("# ") or l.startswith("id: ") or l.startswith("**Variantes do nome:**")))
    p = norm(txt)
    for i in range(len(p) - N + 1):
        alvo.setdefault(tuple(p[i:i + N]), f)
ach = {}
for c, t in db.execute("select codigo,transcricao from reel where transcricao is not null"):
    p = norm(t)
    for i in range(len(p) - N + 1):
        k = tuple(p[i:i + N])
        if k in alvo:
            ach[k] = (alvo[k], c)
print("trechos de 9+ palavras copiados da transcricao:", len(ach), "OK" if not ach else "FALHA")
for k, v in list(ach.items())[:5]:
    print("  ", v, " ".join(k))
ok &= not ach
print("ACEITE", "PASSOU" if ok else "FALHOU")
sys.exit(0 if ok else 1)

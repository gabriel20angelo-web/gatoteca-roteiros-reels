"""aceite_experimentos.py: aceite da OS O4 EXPERIMENTOS. Roda efeitos.py e experimentos.py duas vezes e confere."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import csv
import glob
import hashlib
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = _os.path.normpath(_BASE + "/referencias_reels/acervo/_construcao/experimentos")
falhas = []


def rodar():
    for s in ("efeitos.py", "experimentos.py"):
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(AQUI, s)], capture_output=True, text=True,
                           encoding="utf-8")
        print(r.stdout.strip())
        if r.returncode:
            falhas.append("%s rc %d %s" % (s, r.returncode, r.stderr[-300:]))


def md5s():
    return {os.path.basename(p): hashlib.md5(open(p, "rb").read()).hexdigest()
            for p in sorted(glob.glob(os.path.join(SAIDA, "*"))) if p.endswith((".tsv", ".md"))}


def tsv(nome):
    with open(os.path.join(SAIDA, nome), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


rodar()
h1 = md5s()
rodar()
h2 = md5s()
print("arquivos:", len(h1))
if h1 != h2 or len(h1) < 10:
    falhas.append("rodar 2 vezes nao deu o mesmo (ou faltam arquivos): %s" % [k for k in h1 if h1[k] != h2.get(k)])
ef = tsv("efeitos.tsv")
cab = ef[0].keys()
baixo = [r for r in ef if int(r["n_com"]) < 15 or int(r["perfis"]) < 4]
print("efeitos: %d linhas; abaixo do piso: %d" % (len(ef), len(baixo)))
if baixo:
    falhas.append("efeitos abaixo do n minimo")
for c in ("efeito_z", "razao_fator", "alcance_fator"):
    if c not in cab:
        falhas.append("falta coluna " + c)
sem_alc = sum(1 for r in ef if r["alcance_fator"] == "")
print("efeitos com razao e alcance lado a lado: %d de %d" % (len(ef) - sem_alc, len(ef)))
for p in sorted(glob.glob(os.path.join(SAIDA, "*_pares.tsv"))):
    L = tsv(os.path.basename(p))
    mesmo = [r for r in L if r["a"] == r["b"]]
    rep = len(L) - len({(r["a"], r["b"]) for r in L})
    inv = len(L) - len({frozenset((r["a"], r["b"])) for r in L})
    print("%s: %d pares; mesmo Reel dos dois lados %d; repetidos %d; invertidos %d" %
          (os.path.basename(p), len(L), len(mesmo), rep, inv))
    if mesmo or inv:
        falhas.append("par invalido em " + os.path.basename(p))
    if not L:
        falhas.append("sem pares em " + os.path.basename(p))
print("ACEITE", "PASSOU" if not falhas else "FALHOU %s" % falhas)

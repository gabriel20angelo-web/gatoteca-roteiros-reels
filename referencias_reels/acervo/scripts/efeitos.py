"""efeitos.py (OS O4 EXPERIMENTOS, PLANO 2.9): efeito de cada valor de faceta sobre o desempenho.
So script, zero IA. Le o banco (so leitura; espera se existir BANCO.lock). Grava em
acervo\\_construcao\\experimentos\\: efeitos.tsv e efeitos.md. Rodar duas vezes da o mesmo arquivo.

Metodo (PLANO 2.9): so Reels maduros (maduro = 1). Dentro de cada perfil, diferenca da medida entre os Reels
COM e SEM o valor (SEM = Reels examinados na faceta que nao tem o valor); o perfil precisa de pelo menos
MIN_LADO Reels em cada lado. Media entre perfis, cada perfil valendo o mesmo; intervalo de 95% sorteando de
novo os perfis 2.000 vezes (semente fixa). Tres medidas lado a lado: views_z, razao (em log; o efeito sai como
fator, x1,5 = 50% acima) e alcance (idem; so perfis com seguidores).
N minimo declarado: MIN_REELS = 15 Reels COM o valor, em MIN_PERFIS = 4 perfis ou mais (piso do Unificado).
Valor abaixo do piso nao entra na tabela (so a contagem no .md). "forte" = piso cumprido na views_z e
intervalo da views_z longe do zero.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import collections
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io  # noqa: E402

ACERVO = _os.path.normpath(_BASE + "/referencias_reels/acervo")
SAIDA = os.path.join(ACERVO, "_construcao", "experimentos")
LOCK = os.path.join(ACERVO, "_construcao", "BANCO.lock")
MIN_REELS = 15
MIN_PERFIS = 4
MIN_LADO = 2
SORTEIOS = 2000
SEMENTE = 20261217
MAX_VALORES = 60       # faceta com mais valores que isso nao e atributo (texto livre)
MIN_EXAMINADOS = 200
EXCLUIR = {"views_z", "razao", "alcance", "maduro", "conversa", "duplica", "duplica_vetor", "vizinhos_fala",
           "vizinhos_tese", "obra_padrao", "discussao", "transcricao_cortada"}


def esperar_trava(max_s=600):
    t = 0
    while os.path.exists(LOCK) and t < max_s:
        time.sleep(30)
        t += 30
    if os.path.exists(LOCK):
        sys.exit("BANCO.lock continua; tente depois")


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def carregar_medidas(con):
    """{codigo: dict(perfil, data, views, z, razao, alcance, maduro)} para Reels com views."""
    reel = {}
    for r in con.execute("SELECT codigo, perfil, data, visualizacoes FROM reel WHERE visualizacoes IS NOT NULL"):
        reel[r["codigo"]] = {"codigo": r["codigo"], "perfil": r["perfil"], "data": (r["data"] or "")[:10],
                             "views": r["visualizacoes"], "z": None, "razao": None, "alcance": None,
                             "maduro": None}
    for f, k in (("views_z", "z"), ("razao", "razao"), ("alcance", "alcance"), ("maduro", "maduro")):
        for r in con.execute("SELECT codigo, valor FROM valor WHERE faceta=? AND corrente=1", (f,)):
            if r["codigo"] in reel:
                reel[r["codigo"]][k] = num(r["valor"])
    return reel


def valores_da_faceta(con, faceta):
    """({codigo: set(valores)}) dos examinados; null entra como conjunto vazio."""
    d = collections.defaultdict(set)
    for r in con.execute("SELECT codigo, valor FROM valor WHERE faceta=? AND corrente=1", (faceta,)):
        d[r["codigo"]]
        if r["valor"] is not None and str(r["valor"]).strip() != "":
            d[r["codigo"]].add(str(r["valor"]))
    return d


def efeito(pares, rng):
    """pares: lista (perfil, com(bool), medida). Devolve (efeito, lo, hi, n_com, n_sem, perfis) ou None."""
    por = collections.defaultdict(lambda: ([], []))
    for p, com, m in pares:
        por[p][0 if com else 1].append(m)
    difs, ncom, nsem = [], 0, 0
    for p in sorted(por):
        c, s = por[p]
        if len(c) >= MIN_LADO and len(s) >= MIN_LADO:
            difs.append(sum(c) / len(c) - sum(s) / len(s))
            ncom += len(c)
            nsem += len(s)
    if not difs:
        return None
    d = np.array(difs)
    idx = rng.integers(0, len(d), size=(SORTEIOS, len(d)))
    med = d[idx].mean(axis=1)
    lo, hi = np.percentile(med, [2.5, 97.5])
    return float(d.mean()), float(lo), float(hi), ncom, nsem, len(d)


def f(x, nd=3):
    return "" if x is None else ("%.*f" % (nd, x))


def main():
    esperar_trava()
    os.makedirs(SAIDA, exist_ok=True)
    con = io.abrir_banco()
    reel = carregar_medidas(con)
    maduros = {c for c, r in reel.items() if r["maduro"] == 1.0}
    facetas = [r[0] for r in con.execute(
        "SELECT faceta FROM valor WHERE corrente=1 AND valor IS NOT NULL GROUP BY faceta "
        "HAVING COUNT(DISTINCT valor) BETWEEN 2 AND ? ORDER BY faceta", (MAX_VALORES,))]
    rng = np.random.default_rng(SEMENTE)
    linhas, descartados, usadas = [], 0, 0
    for fc in facetas:
        if fc in EXCLUIR:
            continue
        vals = valores_da_faceta(con, fc)
        exam = [c for c in vals if c in maduros]
        if len(exam) < MIN_EXAMINADOS:
            continue
        usadas += 1
        todos = sorted({v for c in exam for v in vals[c]})
        for v in todos:
            n_com = sum(1 for c in exam if v in vals[c])
            if n_com < MIN_REELS:
                descartados += 1
                continue
            med = {}
            for nome, chave, tr in (("z", "z", lambda x: x),
                                    ("razao", "razao", lambda x: math.log(x) if x and x > 0 else None),
                                    ("alcance", "alcance", lambda x: math.log(x) if x and x > 0 else None)):
                pares = []
                for c in exam:
                    x = reel[c][chave]
                    x = None if x is None else tr(x)
                    if x is not None:
                        pares.append((reel[c]["perfil"], v in vals[c], x))
                e = efeito(pares, rng)
                if e and e[3] >= MIN_REELS and e[5] >= MIN_PERFIS:
                    med[nome] = e
            if "z" not in med:
                descartados += 1
                continue
            ez, loz, hiz, ncz, nsz, pz = med["z"]
            forte = "forte" if (loz > 0 or hiz < 0) else "sem_efeito_claro"
            row = [fc, v, forte, str(ncz), str(nsz), str(pz), f(ez), f(loz), f(hiz)]
            for nome in ("razao", "alcance"):
                if nome in med:
                    e, lo, hi, nc, ns, pp = med[nome]
                    row += [f(math.exp(e), 2), f(math.exp(lo), 2), f(math.exp(hi), 2), str(nc), str(pp)]
                else:
                    row += ["", "", "", "", ""]
            conc = ""
            if "razao" in med:
                conc = "sim" if (med["razao"][0] > 0) == (ez > 0) else "nao"
            row.append(conc)
            linhas.append(row)
    con.close()
    cab = ["faceta", "valor", "leitura", "n_com", "n_sem", "perfis", "efeito_z", "z_lo", "z_hi",
           "razao_fator", "razao_lo", "razao_hi", "razao_n_com", "razao_perfis",
           "alcance_fator", "alcance_lo", "alcance_hi", "alcance_n_com", "alcance_perfis", "razao_concorda"]
    linhas.sort(key=lambda r: (r[2] != "forte", -abs(float(r[6])), r[0], r[1]))
    with open(os.path.join(SAIDA, "efeitos.tsv"), "w", encoding="utf-8", newline="") as fh:
        fh.write("\t".join(cab) + "\n")
        for r in linhas:
            fh.write("\t".join(r) + "\n")
    fortes = [r for r in linhas if r[2] == "forte"]
    md = ["# Efeitos de atributo sobre o desempenho (efeitos.py)", "",
          "Metodo (PLANO 2.9): so Reels maduros; dentro de cada perfil, diferenca entre Reels COM e SEM o valor "
          "(perfil com pelo menos %d de cada lado); media entre perfis, cada um valendo o mesmo; intervalo de 95%% "
          "sorteando de novo os perfis %d vezes. **N minimo declarado: %d Reels com o valor, em %d perfis ou mais.** "
          "Valor abaixo disso nao entra." % (MIN_LADO, SORTEIOS, MIN_REELS, MIN_PERFIS), "",
          "Leitura: `efeito_z` e a diferenca em desvios (views_z); `razao_fator` e `alcance_fator` sao fatores "
          "(1,50 = 50% acima do normal do perfil); as duas medidas vao lado a lado e `razao_concorda` diz se razao e "
          "views_z apontam para o mesmo lado. O alcance so existe para perfis com seguidores (menos Reels, menos perfis; "
          "vazio quando nao cumpre o piso). **Forte** = piso cumprido e intervalo do views_z longe do zero.", "",
          "Ressalva: publicidade pode ter sido impulsionada, e isso nao aparece nos dados. Efeito aqui e associacao "
          "dentro do perfil, nao prova de causa.", "",
          "Contagem: %d facetas usadas, %d valores na tabela (%d fortes), %d valores abaixo do piso." %
          (usadas, len(linhas), len(fortes), descartados), "",
          "## Os 40 efeitos fortes de maior tamanho", "",
          "| faceta | valor | n com/sem | perfis | efeito z [IC] | razao x [IC] | alcance x [IC] | concorda |",
          "|---|---|---|---|---|---|---|---|"]
    for r in fortes[:40]:
        raz = "%s [%s a %s]" % (r[9], r[10], r[11]) if r[9] else "-"
        alc = "%s [%s a %s]" % (r[14], r[15], r[16]) if r[14] else "-"
        md.append("| %s | %s | %s/%s | %s | %s [%s a %s] | %s | %s | %s |" %
                  (r[0], r[1], r[3], r[4], r[5], r[6], r[7], r[8], raz, alc, r[19] or "-"))
    with open(os.path.join(SAIDA, "efeitos.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md) + "\n")
    print("facetas %d; linhas %d; fortes %d; abaixo do piso %d" % (usadas, len(linhas), len(fortes), descartados))


if __name__ == "__main__":
    main()

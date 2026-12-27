"""regua_gabarito.py: gabarito por script (sem IA) e tabela de AUC da regua da semelhanca (17/12, OS_CAMINHOS_LIGAR passo 3).

Pares de Reels do acervo com o mesmo sentido (mesmo grupo de discussao, mesma obra padrao, mesmo tema raro) contra pares de
sentido diferente (grupos e obras diferentes), perfis diferentes nos dois lados, sem duplicata (cosseno cru >= 0,97 fora).
Semente fixa. Mede AUC e a distancia (d') entre as duas distribuicoes, para cada combinacao:
  cru, centrado, centrado + 1/2/3 componentes removidas, branqueado (64 e 128 dimensoes);
  em 3 espacos: fala (transcricao), ficha (tese contra tese, "ideia contra ideia"), cruzado (fala contra ficha);
  fusoes por postos: fala+ficha, e com palavra rara (tf-idf).
So CPU e algebra; nenhum modelo e carregado.

Uso:
  regua_gabarito.py tabela [--n 2000] [--semente 17122026]   grava a tabela e escolhe a melhor combinacao (escolha.json + transform_*.npz)
  regua_gabarito.py p99                                       avalia o batido relativo (percentil 99) contra o limiar fixo
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse
import csv
import itertools
import json
import os
import pickle
import random
import sqlite3
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import regua_lib as rl  # noqa: E402

ACERVO = _os.path.normpath(_BASE + "/referencias_reels/acervo")
VET = os.path.join(ACERVO, "vetores")
CAM = os.path.join(ACERVO, "camadas")
TMP = _os.path.normpath(_BASE + "/_trabalho_tmp/regua")
TABELA = _os.path.normpath(_BASE + "/referencias_reels/plano/acervo_geral_1312/execucao/TABELA_AUC_REGUA.md")
SEMENTE = 17122026
LIM_DUP = 0.97


# ------------------------------------------------------------------ dados
def jsonl_ultimo(nome):
    d = {}
    with open(os.path.join(CAM, nome), encoding="utf-8") as f:
        for l in f:
            l = l.strip()
            if l:
                r = json.loads(l)
                d[r["codigo"]] = r.get("valor")
    return d


def carregar():
    ini_m = np.load(os.path.join(VET, "transcricao.npy")).astype(np.float32)
    ini_u = json.load(open(os.path.join(VET, "transcricao.json"), encoding="utf-8"))["uids"]
    fi_m = np.load(os.path.join(VET, "ficha.npy")).astype(np.float32)
    fi_u = json.load(open(os.path.join(VET, "ficha.json"), encoding="utf-8"))["uids"]
    ini = {u[:-4]: i for i, u in enumerate(ini_u) if u.endswith("#ini")}
    fic = {u[:-6]: i for i, u in enumerate(fi_u) if u.endswith("#ficha")}
    cods = sorted(set(ini) & set(fic))
    con = sqlite3.connect("file:" + os.path.join(ACERVO, "acervo.sqlite").replace("\\", "/") + "?mode=ro", uri=True)
    perfil, texto = {}, {}
    for c, p, t in con.execute("SELECT codigo, perfil, transcricao FROM reel"):
        perfil[c], texto[c] = p, t or ""
    con.close()
    grupos = {}
    with open(os.path.join(ACERVO, "discussoes", "membros.tsv"), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            grupos.setdefault(r["codigo"], set()).add(r["grupo_id"])
    obras = {c: set(v) for c, v in jsonl_ultimo("obra_padrao.jsonl").items() if v}
    temas = {c: set(v) for c, v in jsonl_ultimo("temas.jsonl").items() if v}
    D = {"cods": cods, "perfil": [perfil.get(c, "?") for c in cods], "texto": [texto.get(c, "") for c in cods],
         "ini_all": ini_m, "ini_idx": np.array([ini[c] for c in cods]), "fic_idx": np.array([fic[c] for c in cods]),
         "fic_all": fi_m, "grupos": [grupos.get(c, set()) for c in cods], "obras": [obras.get(c, set()) for c in cods],
         "temas": [temas.get(c, set()) for c in cods], "ini_uids": ini_u}
    D["ini"] = ini_m[D["ini_idx"]]
    D["fic"] = fi_m[D["fic_idx"]]
    return D


# ------------------------------------------------------------------ pares
def pares(D, rng, n):
    """{gabarito: (pos[(i,j)], neg[(i,j)])}"""
    N = len(D["cods"])
    perfil = D["perfil"]
    ini = rl.norm(D["ini"])
    fic = rl.norm(D["fic"])

    def dup(i, j):
        return float(ini[i] @ ini[j]) >= LIM_DUP or float(fic[i] @ fic[j]) >= LIM_DUP

    def invertido(chave, minimo=2, maximo=400):
        inv = {}
        for i in range(N):
            for v in D[chave][i]:
                inv.setdefault(v, []).append(i)
        return {v: m for v, m in inv.items() if minimo <= len(m) <= maximo}

    out = {}
    for nome, chave, maximo in (("G grupos", "grupos", 400), ("O obras", "obras", 400), ("T temas raros", "temas", 150)):
        inv = invertido(chave, 2, maximo)
        cand = []
        for v, m in inv.items():
            ps = list(itertools.combinations(m, 2))
            if len(ps) > 120:
                ps = rng.sample(ps, 120)
            cand += [(a, b, v) for a, b in ps if perfil[a] != perfil[b]]
        rng.shuffle(cand)
        pos = []
        for a, b, v in cand:
            if not dup(a, b):
                pos.append((a, b))
            if len(pos) >= n:
                break
        com = [i for i in range(N) if D[chave][i]]
        neg = []
        while len(neg) < n and len(com) > 1:
            a, b = rng.sample(com, 2)
            if perfil[a] == perfil[b] or (D[chave][a] & D[chave][b]):
                continue
            if chave != "grupos" and (D["grupos"][a] & D["grupos"][b]):
                continue
            if chave != "obras" and (D["obras"][a] & D["obras"][b]):
                continue
            neg.append((a, b))
        out[nome] = (pos, neg)
    return out


# ------------------------------------------------------------------ medidas
def auc_d(sp, sn):
    from scipy.stats import rankdata
    sp, sn = np.asarray(sp), np.asarray(sn)
    r = rankdata(np.r_[sp, sn])
    u = r[:len(sp)].sum() - len(sp) * (len(sp) + 1) / 2
    auc = u / (len(sp) * len(sn))
    dp = (sp.mean() - sn.mean()) / np.sqrt((sp.var() + sn.var()) / 2 + 1e-12)
    return float(auc), float(dp)


def postos(x):
    from scipy.stats import rankdata
    return rankdata(x) / len(x)


def cos_pares(A, B, ps):
    i = np.array([p[0] for p in ps])
    j = np.array([p[1] for p in ps])
    return np.einsum("ij,ij->i", A[i], B[j])


TRANSF = [("cru", dict(k=0)), ("centrado", dict(k=0, mu=True)), ("c-1pc", dict(k=1)), ("c-2pc", dict(k=2)), ("c-3pc", dict(k=3)),
          ("branq64", dict(k=0, d=64, eps=1e-3)), ("branq128", dict(k=0, d=128, eps=1e-3))]


def transforma(nome, kw, X):
    if nome == "cru":
        return rl.norm(X), None
    if nome == "centrado":
        T = rl.ajustar(X, k=0)
        return rl.aplicar(X, T), T
    T = rl.ajustar(X, k=kw.get("k", 0), branquear=kw.get("d", 0), eps=kw.get("eps", 0.0))
    return rl.aplicar(X, T), T


def tfidf(D):
    from sklearn.feature_extraction.text import TfidfVectorizer
    v = TfidfVectorizer(strip_accents="unicode", lowercase=True, token_pattern=r"(?u)\b[^\W\d_]{4,}\b", min_df=2, max_df=0.08,
                        sublinear_tf=True, dtype=np.float32)
    M = v.fit_transform(D["texto"])
    return v, M


def sim_tfidf(M, ps):
    i = np.array([p[0] for p in ps])
    j = np.array([p[1] for p in ps])
    return np.asarray(M[i].multiply(M[j]).sum(1)).ravel()


def cmd_tabela(a):
    os.makedirs(TMP, exist_ok=True)
    rng = random.Random(a.semente)
    D = carregar()
    N = len(D["cods"])
    print("Reels com vetor de fala e de ficha: %d; com grupo %d, obra %d, tema %d" % (
        N, sum(1 for x in D["grupos"] if x), sum(1 for x in D["obras"] if x), sum(1 for x in D["temas"] if x)), flush=True)
    G = pares(D, rng, a.n)
    for k, (p, n) in G.items():
        print("gabarito %-14s %d pares iguais, %d pares diferentes" % (k, len(p), len(n)), flush=True)
    v, M = tfidf(D)
    esp = {}
    for nome, kw in TRANSF:
        esp[nome] = {"fala": transforma(nome, kw, D["ini"]), "ficha": transforma(nome, kw, D["fic"])}
    linhas, medidas = [], {}
    for gk, (pos, neg) in G.items():
        sp_t, sn_t = sim_tfidf(M, pos), sim_tfidf(M, neg)
        medidas[(gk, "palavras raras (tf-idf)")] = auc_d(sp_t, sn_t)
        for nome, _ in TRANSF:
            (Xf, _t1), (Xc, _t2) = esp[nome]["fala"], esp[nome]["ficha"]
            sp = {"fala": cos_pares(Xf, Xf, pos), "ficha": cos_pares(Xc, Xc, pos)}
            sn = {"fala": cos_pares(Xf, Xf, neg), "ficha": cos_pares(Xc, Xc, neg)}
            # cruzado: fala de um contra ficha do outro (os dois sentidos, media)
            sp["cruz"] = 0.5 * (np.einsum("ij,ij->i", Xf[[p[0] for p in pos]], Xc[[p[1] for p in pos]]) + np.einsum("ij,ij->i", Xc[[p[0] for p in pos]], Xf[[p[1] for p in pos]]))
            sn["cruz"] = 0.5 * (np.einsum("ij,ij->i", Xf[[p[0] for p in neg]], Xc[[p[1] for p in neg]]) + np.einsum("ij,ij->i", Xc[[p[0] for p in neg]], Xf[[p[1] for p in neg]]))
            for e in ("fala", "ficha", "cruz"):
                medidas[(gk, "%s / %s" % (nome, e))] = auc_d(sp[e], sn[e])
            # fusao por postos (postos sobre o conjunto pos+neg do gabarito)
            def fus(partes):
                allv = [np.r_[sp[p], sn[p]] if p != "tfidf" else np.r_[sp_t, sn_t] for p in partes]
                s = sum(postos(x) for x in allv) / len(allv)
                return s[:len(pos)], s[len(pos):]
            medidas[(gk, "%s / fala+ficha" % nome)] = auc_d(*fus(["fala", "ficha"]))
            medidas[(gk, "%s / fala+ficha+palavras" % nome)] = auc_d(*fus(["fala", "ficha", "tfidf"]))
            medidas[(gk, "%s / ficha+palavras" % nome)] = auc_d(*fus(["ficha", "tfidf"]))
            medidas[(gk, "%s / fala+palavras" % nome)] = auc_d(*fus(["fala", "tfidf"]))
            medidas[(gk, "%s / fala+cruz" % nome)] = auc_d(*fus(["fala", "cruz"]))
            medidas[(gk, "%s / cruz+palavras" % nome)] = auc_d(*fus(["cruz", "tfidf"]))
            medidas[(gk, "%s / fala+cruz+palavras" % nome)] = auc_d(*fus(["fala", "cruz", "tfidf"]))
        print("gabarito %s medido" % gk, flush=True)
    comb = sorted({k[1] for k in medidas})
    gks = list(G)
    linhas = ["# Tabela de AUC da regua da semelhanca (17/12, script, sem IA)", "",
              "Gabarito por script: pares do acervo (13 mil Reels com fala e ficha), perfis diferentes nos dois lados, sem duplicata (cosseno cru >= 0,97 fora), semente %d, ate %d pares iguais e %d diferentes por gabarito." % (a.semente, a.n, a.n),
              "G = mesmo grupo de discussao contra grupos diferentes; O = mesma obra padrao contra obras diferentes; T = mesmo tema raro (<= 150 Reels) contra temas sem nada em comum.",
              "Cada celula: AUC (d' entre as duas distribuicoes). Media = media das AUCs dos 3 gabaritos. Pares: %s." % "; ".join("%s %d+/%d-" % (k, len(p), len(n)) for k, (p, n) in G.items()), "",
              "| combinacao | " + " | ".join(gks) + " | media AUC |", "|---|" + "---|" * (len(gks) + 1)]
    med = {c: np.mean([medidas[(g, c)][0] for g in gks]) for c in comb}
    for c in sorted(comb, key=lambda x: -med[x]):
        linhas.append("| %s | %s | %.4f |" % (c, " | ".join("%.4f (%.2f)" % medidas[(g, c)] for g in gks), med[c]))
    open(TABELA, "w", encoding="utf-8").write("\n".join(linhas) + "\n")
    print("tabela gravada em", TABELA)
    for c in sorted(comb, key=lambda x: -med[x])[:8]:
        print("  %.4f  %s" % (med[c], c))
    pickle.dump({"medidas": medidas, "med": med}, open(os.path.join(TMP, "medidas.pkl"), "wb"))
    # escolha: so combinacoes que a consulta (uma parte de roteiro) consegue usar: fala, cruz (consulta contra a ficha) e palavras
    IMPL = {"fala", "cruz", "palavras", "fala+cruz", "cruz+palavras", "fala+cruz+palavras", "fala+palavras"}
    cand = []
    for c in comb:
        if " / " in c:
            tr, es = c.split(" / ")
            if es in IMPL and not tr.startswith("branq"):
                cand.append((med[c], c, tr, es))
        elif c.startswith("palavras"):
            cand.append((med[c], c, "cru", "palavras"))
    cand.sort(reverse=True)
    m0, c0, tr, es = cand[0]
    cru = med.get("cru / fala", 0.0)
    print("ESCOLHIDA (pela AUC media, so combinacoes que a consulta usa): %s  AUC %.4f  (cru / fala: %.4f)" % (c0, m0, cru))
    esc = {"nome": c0, "transform": tr, "espacos": es.split("+"), "auc_media": round(float(m0), 4), "auc_cru_fala": round(float(cru), 4),
           "auc_por_gabarito": {g: round(float(medidas[(g, c0)][0]), 4) for g in gks}, "data": "2026-12-17", "semente": a.semente,
           "n_reels": N, "tabela": TABELA}
    os.makedirs(rl.PASTA, exist_ok=True)
    kw = dict(TRANSF)[tr] if tr in dict(TRANSF) else dict(k=0)
    for espaco, X in (("fala", D["ini"]), ("ficha", D["fic"])):
        _, T = transforma(tr, kw, X)
        if T is not None:
            rl.gravar(T, espaco)
            esc["variancia_removida_" + espaco] = round(float(T.get("var_k", 0.0)), 4)
    # compressao: faixa p5 a p95 do cosseno entre pares diferentes, antes e depois
    neg = G["O obras"][1]
    Xc, _ = esp["cru"]["fala"]
    Xe, _ = esp[tr]["fala"]
    for nome, X in (("cru", Xc), (tr, Xe)):
        v = cos_pares(X, X, neg)
        esc["fala_pares_diferentes_p5_p50_p95_" + nome] = [round(float(x), 3) for x in np.percentile(v, [5, 50, 95])]
    json.dump(esc, open(rl.ESCOLHA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("escolha gravada em", rl.ESCOLHA)
    print({k: v for k, v in esc.items() if k.startswith("fala_pares")})
    return 0


def cmd_p99(a):
    """batido relativo: o corte sai da distribuicao de pares ao acaso (percentil), nao de um numero fixo.
    Proxy de "obvio": o Reel pertence a um grupo de discussao com muitos perfis (muita gente ja disse); controle: Reel sem grupo e sem obra.
    Compara a contagem de perfis distintos acima do corte relativo (espaco centrado) com a regra fixa (cosseno cru >= 0,90, 5 perfis)."""
    rng = random.Random(a.semente)
    D = carregar()
    N = len(D["cods"])
    perfil = np.array(D["perfil"])
    _, perf_id = np.unique(perfil, return_inverse=True)
    T = rl.ajustar(D["ini"], k=0)
    Xc = rl.aplicar(D["ini"], T)
    Xr = rl.norm(D["ini"])
    # nulo: pares ao acaso de perfis diferentes
    ii = np.array([rng.randrange(N) for _ in range(40000)])
    jj = np.array([rng.randrange(N) for _ in range(40000)])
    m = perf_id[ii] != perf_id[jj]
    nulo_c = np.einsum("ij,ij->i", Xc[ii[m]], Xc[jj[m]])
    nulo_r = np.einsum("ij,ij->i", Xr[ii[m]], Xr[jj[m]])
    # tamanho do grupo em perfis distintos
    mem = {}
    for i in range(N):
        for g in D["grupos"][i]:
            mem.setdefault(g, set()).add(perfil[i])
    gsize = {g: len(v) for g, v in mem.items()}
    pos = [i for i in range(N) if D["grupos"][i] and max(gsize[g] for g in D["grupos"][i]) >= a.perfis_grupo]
    ctl = [i for i in range(N) if not D["grupos"][i] and not D["obras"][i]]
    pos = rng.sample(pos, min(len(pos), a.n))
    ctl = rng.sample(ctl, min(len(ctl), a.n))
    qs = pos + ctl
    y = np.r_[np.ones(len(pos)), np.zeros(len(ctl))]
    print("obvio (grupo com >= %d perfis): %d; controle (sem grupo e sem obra): %d; nulo: %d pares de perfis diferentes" % (a.perfis_grupo, len(pos), len(ctl), int(m.sum())))

    def contagem(X, qidx, t):
        out = np.zeros(len(qidx))
        for b in range(0, len(qidx), 500):
            idx = qidx[b:b + 500]
            S = X[idx] @ X.T
            for r, i in enumerate(idx):
                S[r, perf_id == perf_id[i]] = -9
            for r in range(len(idx)):
                out[b + r] = len(set(perf_id[S[r] >= t].tolist()))
        return out
    res = []
    c_fixo = contagem(Xr, qs, 0.90)
    res.append(("fixo cru >= 0,90", 0.90, auc_d(c_fixo[y == 1], c_fixo[y == 0])[0], c_fixo))
    for q in (99.0, 99.5, 99.9):
        t = float(np.percentile(nulo_c, q))
        c = contagem(Xc, qs, t)
        res.append(("relativo centrado, percentil %.1f do nulo" % q, t, auc_d(c[y == 1], c[y == 0])[0], c))
    print("| regra | corte | AUC (obvio contra controle) | perfis acima do corte: obvio (mediana) | controle (mediana) |")
    for nome, t, au, c in res:
        print("| %s | %.3f | %.4f | %d | %d |" % (nome, t, au, np.median(c[y == 1]), np.median(c[y == 0])))
    # O proxy de "obvio" NAO valida nenhuma regra (AUC abaixo de 0,5 ate na regra fixa: Reel sem grupo e generico e tem muito vizinho).
    # Por isso a regra relativa e definida pela propria amostra ao acaso: corte = percentil 99,9 dos pares ao acaso (espaco centrado);
    # a parte e "obvia" quando tem mais perfis acima do corte do que 90% de uma amostra ao acaso de Reels usados como consulta.
    amostra = rng.sample(range(N), min(N, a.n))
    t = float(np.percentile(nulo_c, 99.9))
    ca = contagem(Xc, amostra, t)
    minimo = int(np.percentile(ca, 90)) + 1
    esc = rl.escolha() or {}
    esc["batido_relativo"] = {"corte_cos_centrado": round(t, 4), "percentil_do_nulo": 99.9, "perfis_minimos": minimo,
                              "contagem_amostra_p50_p90_p99": [float(x) for x in np.percentile(ca, [50, 90, 99])],
                              "regra": "obvia quando perfis distintos acima do corte >= %d (acima do p90 de %d Reels ao acaso)" % (minimo, len(amostra)),
                              "proxy_obvio_auc": {r[0]: round(r[2], 4) for r in res},
                              "nota": "o proxy (grupo de discussao com muitos perfis contra Reel sem grupo e sem obra) nao valida nenhuma regra, nem a fixa"}
    # novidade ("diz quase o mesmo que um Reel"): cosseno centrado acima do percentil 99,99 dos pares ao acaso (consulta contra a ficha)
    Tc = rl.carregar("ficha")
    Xcf = rl.aplicar(D["fic"], Tc)
    i2 = np.array([rng.randrange(N) for _ in range(300000)])
    j2 = np.array([rng.randrange(N) for _ in range(300000)])
    m2 = perf_id[i2] != perf_id[j2]
    nulo_x = np.einsum("ij,ij->i", Xc[i2[m2]], Xcf[j2[m2]])
    esc["novidade"] = {"limiar_centrado": round(float(np.percentile(nulo_x, 99.99)), 4), "regra": "percentil 99,99 do cosseno centrado entre pares ao acaso (fala contra ficha)",
                       "equivale_ao_cru": "o 0,90 cru dos vizinhos mais proximos equivale a cerca de 0,27 (fala) e 0,34 (ficha) centrados"}
    json.dump(esc, open(rl.ESCOLHA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("novidade: limiar centrado %.3f" % esc["novidade"]["limiar_centrado"])
    print("batido relativo: corte %.3f (p99,9 do nulo), obvia com >= %d perfis; amostra ao acaso p50/p90/p99 = %s" % (
        t, minimo, [float(x) for x in np.percentile(ca, [50, 90, 99])]))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("tabela")
    s.add_argument("--n", type=int, default=2000)
    s.add_argument("--semente", type=int, default=SEMENTE)
    s.set_defaults(f=cmd_tabela)
    s = sp.add_parser("p99")
    s.add_argument("--n", type=int, default=800)
    s.add_argument("--perfis-grupo", dest="perfis_grupo", type=int, default=6)
    s.add_argument("--semente", type=int, default=SEMENTE)
    s.set_defaults(f=cmd_p99)
    a = ap.parse_args(argv)
    return a.f(a) or 0


if __name__ == "__main__":
    sys.exit(main())

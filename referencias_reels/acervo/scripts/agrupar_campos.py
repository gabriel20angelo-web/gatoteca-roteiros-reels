"""agrupar_campos.py (OS O2 AGRUPAR): agrupa por sentido os campos das fichas livres (KMeans, semente 1612).

Le passada_livre\\fichas_livres.jsonl, limpeza\\natureza.jsonl e acervo\\camadas\\ (comercial, porta, quem_fala).
Vetoriza as cadeias DISTINTAS (com peso = repeticoes) com o modelo do vetores_acervo.py (prefixo "passage: ").
Grava so em acervo\\_construcao\\onda2\\grupos\\ (<campo>.json e <campo>_raros.json) e em _trabalho_tmp\\acervo_geral\\o2\\.
Uso: agrupar_campos.py [--rodada N]   (N grava o sha256 dos 18 arquivos em _trabalho_tmp\\...\\sha_rodada_N.txt)
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse
import collections
import hashlib
import json
import os
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BASE = _os.path.normpath(_BASE + "/referencias_reels")
FICHAS = os.path.join(BASE, "passada_livre", "fichas_livres.jsonl")
NATUREZA = os.path.join(BASE, "limpeza", "natureza.jsonl")
CAMADAS = os.path.join(BASE, "acervo", "camadas")
SAIDA = os.path.join(BASE, "acervo", "_construcao", "onda2", "grupos")
TMP = _os.path.normpath(_BASE + "/_trabalho_tmp/acervo_geral/o2")
SEMENTE = 1612
LIMITE_KB = 120

CAMPOS = [("temas_livres", 100), ("forma_livre", 40), ("tela_x_fala", 15), ("publico", 25), ("exemplo_central", 30),
          ("abordagem_livre", 20), ("legenda_rotulos", 20), ("pergunta_plantada", 25), ("crenca_contestada", 25)]
CRUZA = {"publico", "legenda_rotulos", "crenca_contestada"}
CAMADAS_CRUZA = ("comercial", "porta", "quem_fala")


def norm(s):
    return " ".join(str(s).split())


def cadeias_da_ficha(v):
    if v is None:
        return []
    itens = v if isinstance(v, list) else [v]
    out = []
    for x in itens:
        if isinstance(x, (dict, list)):
            x = json.dumps(x, ensure_ascii=False, sort_keys=True)
        x = norm(x)
        if x:
            out.append(x)
    return out


def ler_jsonl(caminho):
    with open(caminho, "r", encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if linha:
                yield json.loads(linha)


def camada_ultima(nome):
    d = {}
    for o in ler_jsonl(os.path.join(CAMADAS, nome + ".jsonl")):
        v = o.get("valor")
        d[o["codigo"]] = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return d


def carregar_tudo():
    fichas = list(ler_jsonl(FICHAS))
    nat = {}
    for o in ler_jsonl(NATUREZA):
        nat[o["codigo"]] = (o.get("perfil"), o.get("natureza"))
    camadas = {n: camada_ultima(n) for n in CAMADAS_CRUZA}
    return fichas, nat, camadas


def vetores(campo, cadeias):
    os.makedirs(TMP, exist_ok=True)
    h = hashlib.md5("\n".join(cadeias).encode("utf-8")).hexdigest()
    arq = os.path.join(TMP, "vet_%s_%s.npy" % (campo, h[:12]))
    if os.path.isfile(arq):
        return np.load(arq)
    import vetores_acervo as va
    v = va.codifica(cadeias, "passage: ", avisa=True)
    np.save(arq, v)
    return v


def top(cont, n):
    return [[k, c] for k, c in sorted(cont.items(), key=lambda kv: (-kv[1], str(kv[0])))[:n]]


def montar(campo, k_pedido, fichas, nat, camadas, n_rep, corte, cache):
    if campo not in cache:
        peso = collections.Counter()
        reels = collections.defaultdict(set)  # cadeia -> codigos
        for fi in fichas:
            for c in cadeias_da_ficha(fi.get(campo)):
                peso[c] += 1
                reels[c].add(fi["id"])
        cads = sorted(peso)
        X = vetores(campo, cads)
        from sklearn.cluster import KMeans
        k = min(k_pedido, len(cads))
        w = np.array([peso[c] for c in cads], dtype=np.float64)
        km = KMeans(n_clusters=k, random_state=SEMENTE, n_init=3).fit(X, sample_weight=w)
        inercias = {k: float(km.inertia_)}
        for kk in sorted({max(2, k // 2), min(len(cads), int(k * 1.5))} - {k}):
            if kk <= len(cads):
                inercias[kk] = float(KMeans(n_clusters=kk, random_state=SEMENTE, n_init=1).fit(X, sample_weight=w).inertia_)
        cache[campo] = (peso, reels, cads, X, km, k, inercias)
    peso, reels, cads, X, km, k, inercias = cache[campo]
    cent = km.cluster_centers_
    dist = np.linalg.norm(X - cent[km.labels_], axis=1)
    grupos = []
    for g in range(k):
        idx = np.flatnonzero(km.labels_ == g)
        if not len(idx):
            continue
        cods = set()
        for i in idx:
            cods |= reels[cads[i]]
        perf = collections.Counter(nat.get(c, ("?", "?"))[0] for c in cods)
        natu = collections.Counter(nat.get(c, ("?", "?"))[1] for c in cods)
        prox = sorted(idx, key=lambda i: (dist[i], cads[i]))[:n_rep]
        gr = {"n": int(sum(peso[cads[i]] for i in idx)), "n_distintas": int(len(idx)), "n_reels": len(cods),
              "n_perfis": len(perf), "perfis_top3": top(perf, 3), "naturezas_top2": top(natu, 2),
              "representantes": [cads[i][:corte] for i in prox]}
        if campo in CRUZA:
            gr["cruzamento_os04"] = {n: top(collections.Counter(camadas[n].get(c, "sem_camada") for c in cods), 6)
                                     for n in CAMADAS_CRUZA}
        grupos.append(gr)
    grupos.sort(key=lambda g: -g["n"])
    for i, g in enumerate(grupos, 1):
        g["grupo"] = i
        ordem = ["grupo"] + [x for x in g if x != "grupo"]
        grupos[i - 1] = {x: g[x] for x in ordem}
    longe = sorted(range(len(cads)), key=lambda i: (-dist[i], cads[i]))[:30]
    raros = [{"cadeia": cads[i][:corte], "peso": int(peso[cads[i]]), "distancia": round(float(dist[i]), 4)} for i in longe]
    total = int(sum(peso.values()))
    meta = {"campo": campo, "total_cadeias": total, "cadeias_distintas": len(cads), "k": k, "k_pedido": k_pedido,
            "inercia_por_k": {str(a): round(b, 2) for a, b in inercias.items()}}
    return {"meta": meta, "grupos": grupos}, {"meta": meta, "raros": raros}


def gravar(caminho, obj):
    """JSON compacto: uma linha para o meta e uma linha por grupo (legivel e pequeno)."""
    d = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    lista = "grupos" if "grupos" in obj else "raros"
    linhas = ['{"meta":' + d(obj["meta"]) + ',"%s":[' % lista]
    linhas.append(",\n".join(d(x) for x in obj[lista]))
    linhas.append("]}")
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas) + "\n")


def principal():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--rodada", type=int)
    a = ap.parse_args()
    os.makedirs(SAIDA, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    fichas, nat, camadas = carregar_tudo()
    print("fichas: %d" % len(fichas), flush=True)
    cache = {}
    n_rep, corte = 6, 100
    while True:
        total_bytes = 0
        for campo, k in CAMPOS:
            g, r = montar(campo, k, fichas, nat, camadas, n_rep, corte, cache)
            gravar(os.path.join(SAIDA, campo + ".json"), g)
            gravar(os.path.join(SAIDA, campo + "_raros.json"), r)
            total_bytes += os.path.getsize(os.path.join(SAIDA, campo + ".json"))
            print("%s: %s" % (campo, json.dumps(g["meta"], ensure_ascii=False)), flush=True)
        print("grupos\\ %d bytes com %d representantes e corte %d" % (total_bytes, n_rep, corte), flush=True)
        if total_bytes < LIMITE_KB * 1000:
            break
        if n_rep > 4:
            n_rep -= 1
        elif corte > 70:
            corte = max(70, corte - 10)
        else:
            print("AVISO: acima do limite mesmo no minimo")
            break
    with open(os.path.join(TMP, "parametros_ultima.json"), "w", encoding="utf-8") as f:
        json.dump({"n_rep": n_rep, "corte": corte, "bytes": total_bytes}, f)
    if a.rodada:
        linhas = []
        for campo, _ in CAMPOS:
            for suf in ("", "_raros"):
                p = os.path.join(SAIDA, campo + suf + ".json")
                with open(p, "rb") as f:
                    linhas.append("%s %s" % (hashlib.sha256(f.read()).hexdigest(), os.path.basename(p)))
        with open(os.path.join(TMP, "sha_rodada_%d.txt" % a.rodada), "w", encoding="utf-8") as f:
            f.write("\n".join(linhas) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(principal())

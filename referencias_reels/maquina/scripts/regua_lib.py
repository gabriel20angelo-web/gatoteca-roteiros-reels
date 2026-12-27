"""regua_lib.py: a regua da semelhanca por sentido (17/12, OS_CAMINHOS_LIGAR passo 3).

So algebra em CPU. O e5-small comprime tudo entre 0,85 e 0,92 (o "fundo comum" do portugues de psicologia).
Esta biblioteca tira o fundo comum: centra no vetor medio dos Reels e remove as primeiras componentes
principais, renormaliza, e guarda a transformacao em arquivo para a consulta passar pela mesma conta.

Espacos: "fala" (vetores da transcricao do acervo) e "ficha" (vetores de tese + frase + crenca).
Arquivo: maquina\\cache\\regua\\transform_<espaco>.npz (mu, V das k componentes, k).
Uso: carregar(espaco) -> T ou None; aplicar(X, T) -> vetores normalizados; sem T devolve X normalizado.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import json
import os

import numpy as np

MAQ = _os.path.normpath(_BASE + "/referencias_reels/maquina")
PASTA = os.path.join(MAQ, "cache", "regua")
ESCOLHA = os.path.join(PASTA, "escolha.json")   # combinacao escolhida pela AUC (gravada por regua_gabarito.py)


def norm(X):
    X = np.asarray(X, dtype=np.float32)
    n = np.linalg.norm(X, axis=-1, keepdims=True)
    n[n == 0] = 1.0
    return X / n


def ajustar(X, k=2, branquear=0, eps=0.0):
    """T = {mu, V, k, d, s}. k componentes principais removidas; branquear=d>0: projeta nas d componentes e divide por sqrt(lambda+eps)."""
    X = np.asarray(X, dtype=np.float32)
    mu = X.mean(0)
    Z = X - mu
    # PCA por covariancia (384x384): barato
    C = (Z.T @ Z) / max(1, len(Z) - 1)
    w, v = np.linalg.eigh(C.astype(np.float64))
    ordem = np.argsort(-w)
    w, v = w[ordem], v[:, ordem]
    T = {"mu": mu, "k": int(k), "d": int(branquear), "eps": float(eps)}
    T["V"] = v[:, :max(k, 0)].T.astype(np.float32) if k > 0 else np.zeros((0, X.shape[1]), dtype=np.float32)
    if branquear:
        T["W"] = v[:, :branquear].T.astype(np.float32)
        T["s"] = (1.0 / np.sqrt(w[:branquear] + eps)).astype(np.float32)
    T["lambdas"] = w[:8].astype(np.float32)
    T["var_k"] = float(w[:max(k, 1)].sum() / w.sum())
    return T


def aplicar(X, T=None):
    X = np.asarray(X, dtype=np.float32)
    if T is None:
        return norm(X)
    Z = X - T["mu"]
    if T.get("d"):
        Z = (Z @ T["W"].T) * T["s"]
    elif T["k"] > 0:
        Z = Z - (Z @ T["V"].T) @ T["V"]
    return norm(Z)


def gravar(T, espaco):
    os.makedirs(PASTA, exist_ok=True)
    np.savez(os.path.join(PASTA, "transform_%s.npz" % espaco), **{k: np.asarray(v) for k, v in T.items()})


def carregar(espaco):
    p = os.path.join(PASTA, "transform_%s.npz" % espaco)
    if not os.path.isfile(p):
        return None
    z = np.load(p)
    T = {k: z[k] for k in z.files}
    T["k"], T["d"], T["eps"] = int(T["k"]), int(T["d"]), float(T["eps"])
    return T


def escolha():
    """combinacao escolhida ({"nome","fala","ficha","fusao_palavras",...}) ou None."""
    try:
        with open(ESCOLHA, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------ ranking de producao (consulta contra o acervo)
ACERVO = _os.path.normpath(_BASE + "/referencias_reels/acervo")
_cache = {}


def _tfidf(codigos_texto):
    from sklearn.feature_extraction.text import TfidfVectorizer
    cods = [c for c, _ in codigos_texto]
    v = TfidfVectorizer(strip_accents="unicode", lowercase=True, token_pattern=r"(?u)\b[^\W\d_]{4,}\b", min_df=2, max_df=0.08,
                        sublinear_tf=True, dtype=np.float32)
    return cods, v, v.fit_transform([t for _, t in codigos_texto])


def preparar(va):
    """carrega vetores do acervo, transformacoes (do arquivo; ajusta e grava se faltar) e tf-idf, uma vez por processo."""
    if "ok" in _cache:
        return _cache
    import sqlite3
    fala_m, fala_meta = va.carregar("transcricao")
    fic_m, fic_meta = va.carregar("ficha")
    if fala_m is None or fic_m is None:
        raise RuntimeError("sem vetores do acervo")
    f_uid, c_uid = fala_meta["uids"], fic_meta["uids"]
    f_cod = np.array([u.partition("#")[0] for u in f_uid])
    ini = np.array([u.endswith("#ini") for u in f_uid])
    Tf, Tc = carregar("fala"), carregar("ficha")
    if Tf is None:
        Tf = ajustar(fala_m[ini], k=0)
        gravar(Tf, "fala")
    if Tc is None:
        Tc = ajustar(fic_m, k=0)
        gravar(Tc, "ficha")
    con = sqlite3.connect("file:" + os.path.join(ACERVO, "acervo.sqlite").replace("\\", "/") + "?mode=ro", uri=True)
    perfil, texto = {}, []
    for c, p, t in con.execute("SELECT codigo, perfil, transcricao FROM reel"):
        perfil[c] = p
        if t and t.strip():
            texto.append((c, t))
    con.close()
    cods_t, vec, M = _tfidf(texto)
    cod_ordem = sorted(set(f_cod.tolist()) | {u.partition("#")[0] for u in c_uid} | set(cods_t))
    pos = {c: i for i, c in enumerate(cod_ordem)}
    _cache.update({
        "ok": True, "Tf": Tf, "Tc": Tc, "fala": aplicar(fala_m, Tf), "fic": aplicar(fic_m, Tc),
        "f_cod": f_cod, "f_uid": f_uid, "f_ini": np.flatnonzero(np.r_[True, f_cod[1:] != f_cod[:-1]]),
        "c_cod": np.array([u.partition("#")[0] for u in c_uid]), "perfil": perfil, "vec": vec, "M": M, "t_cod": np.array(cods_t),
        "ordem": cod_ordem, "pos": pos})
    return _cache


def ranking(texto, va, threads=None):
    """({codigo: (escore em [0,1], uid da melhor janela de fala)}, avisos). Escore = media dos postos (percentis) de
    fala (consulta contra as janelas de fala, melhor por Reel), cruz (consulta contra a ficha: tese, frase, crenca) e palavras raras (tf-idf),
    os dois primeiros no espaco centrado. A escolha vem de escolha.json (combinacao de maior AUC no gabarito)."""
    from scipy.stats import rankdata
    P = preparar(va)
    q = va.codifica([texto], "query: ", threads=threads)[0]
    esc = escolha() or {}
    usa = set(esc.get("espacos") or ["fala", "cruz", "palavras"])
    listas, bruto = [], {}
    sf = P["fala"] @ aplicar(q, P["Tf"]) if True else None
    cod, ini = P["f_cod"], P["f_ini"]
    mx = np.maximum.reduceat(sf, ini)
    arg = np.array([a + int(np.argmax(sf[a:(ini[k + 1] if k + 1 < len(ini) else len(sf))])) for k, a in enumerate(ini)])
    cods_f = cod[ini]
    melhor_uid = {c: P["f_uid"][b] for c, b in zip(cods_f, arg)}
    if "fala" in usa:
        listas.append((cods_f, rankdata(mx) / len(mx)))
    bruto["fala"] = dict(zip(cods_f.tolist(), mx.tolist()))
    sc = P["fic"] @ aplicar(q, P["Tc"])
    cods_c = P["c_cod"]
    if "cruz" in usa:
        listas.append((cods_c, rankdata(sc) / len(sc)))
    bruto["cruz"] = dict(zip(cods_c.tolist(), sc.tolist()))
    if "palavras" in usa:
        qv = P["vec"].transform([texto])
        st = np.asarray((P["M"] @ qv.T).todense()).ravel()
        listas.append((P["t_cod"], rankdata(st) / len(st)))
    soma, n = {}, {}
    for cs, pr in listas:
        for c, r in zip(cs.tolist(), pr.tolist()):
            soma[c] = soma.get(c, 0.0) + r
            n[c] = n.get(c, 0) + 1
    out = {c: (soma[c] / n[c], melhor_uid.get(c, c + "#ficha")) for c in soma}
    _cache["ultimo_bruto"] = bruto
    _cache.setdefault("bruto_por_texto", {})[texto] = bruto
    return out, []


def ranking_refazer_bruto(texto):
    """volta o 'ultimo bruto' para o da consulta dada (o ranking e memorizado; o batido relativo e as marcas leem o ultimo)."""
    b = _cache.get("bruto_por_texto", {}).get(texto)
    if b is not None:
        _cache["ultimo_bruto"] = b


def batido_relativo(perfis_de=None):
    """(numero de perfis distintos acima do corte relativo, minimo para dizer 'obvia', corte) da ultima consulta.
    Corte e minimo vem de escolha.json["batido_relativo"] (percentil 99,9 dos pares ao acaso; p90 de uma amostra ao acaso)."""
    esc = (escolha() or {}).get("batido_relativo")
    b = _cache.get("ultimo_bruto")
    if not esc or not b:
        return None
    t = esc["corte_cos_centrado"]
    perfil = _cache["perfil"]
    ps = set()
    for c, v in b["fala"].items():   # a mesma conta da calibracao (cosseno centrado da fala)
        if v >= t:
            ps.add(perfil.get(c, c))
    return len(ps), esc["perfis_minimos"], t


def acima_do_corte(codigo):
    """True se este Reel esta acima do corte relativo na ultima consulta (marca BATIDO? da linha)."""
    esc = (escolha() or {}).get("batido_relativo")
    b = _cache.get("ultimo_bruto")
    if not esc or not b:
        return None
    return b["fala"].get(codigo, -1) >= esc["corte_cos_centrado"]


def bruto_de(codigo):
    b = _cache.get("ultimo_bruto") or {}
    return b.get("fala", {}).get(codigo), b.get("cruz", {}).get(codigo)


def centrado_para(texto_consulta_vec, textos_vec):
    """semelhanca (cosseno no espaco da ficha, centrado) entre um vetor de consulta e vetores de textos tipo ficha."""
    Tc = carregar("ficha")
    return aplicar(np.asarray(textos_vec), Tc) @ aplicar(np.asarray(texto_consulta_vec), Tc)

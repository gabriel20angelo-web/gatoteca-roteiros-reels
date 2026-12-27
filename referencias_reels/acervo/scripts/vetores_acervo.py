"""vetores_acervo.py (OS 11): vetores do acervo para busca por sentido, duplicata por vetor e vizinhos.

Modelo local intfloat/multilingual-e5-small (384 dimensoes, prefixo "passage: " nas unidades, "query: " na pergunta),
no processador, 0 token. Duas fontes, em arquivos separados (acervo\\vetores\\):
  transcricao.npy/.json  um vetor do comeco da fala por Reel (uid <codigo>#ini, as 200 primeiras palavras) e um por
                         janela de 150 palavras do resto (<codigo>#w<n>, n >= 1; a ultima janela curta recua para
                         as ultimas 150 palavras, onde moram o fecho e a chamada)
  ficha.npy/.json        um vetor por ficha livre: tese + em_uma_frase + crenca_contestada (<codigo>#ficha)
O .json guarda uid e hash do texto de cada linha; o .npy e float16, na ordem do .json. Incremental: so codifica a
unidade nova ou de texto mudado; rodar de novo sem mudanca nao codifica nada e regrava o mesmo .npy.
feitos.txt: codigos cujas unidades estao todas calculadas (a etapa "vetorizado" do registro\\etapas.tsv).

Uso (calculo: sempre sob vaga de memoria, ver OS 11):
  vetores_acervo.py [--fonte transcricao|ficha|ambas] [--max-novas N] [--amostra N] [--threads T]
  vetores_acervo.py --calibrar            distribuicao do cosseno do comeco contra os pares da camada duplica
  vetores_acervo.py --derivar [--limiar X]  grava as camadas duplica_vetor, vizinhos_fala, vizinhos_tese e feitos.txt
  vetores_acervo.py --teste "pergunta"    as 10 unidades mais proximas (nas duas fontes)
Como biblioteca (achar.py importa): carregar(fonte), codifica(textos, prefixo), ranking_sentido(texto, fontes).
So le o banco; so grava dentro de acervo\\vetores\\ e acervo\\camadas\\ (ou em _trabalho_tmp com --amostra).
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # o modelo ja esta no cache: sem tentar a rede
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io  # noqa: E402

MODELO = "intfloat/multilingual-e5-small"
VETORES = os.path.join(io.ACERVO, "vetores")
AMOSTRA_DIR = _os.path.normpath(_BASE + "/_trabalho_tmp/acervo_geral/vetores_amostra")
PAL_INI = 200
PAL_JANELA = 150
PAL_MIN_ULTIMA = 50
MAX_TOKENS = 320
LIMIAR_DUP = 0.97  # cosseno do comeco da fala; calibrado na OS 11 (ver o relatorio)
N_VIZ = 10
FONTES = ("ficha", "transcricao")

_modelo = {}


# ---------------------------------------------------------------- unidades
def hash_de(txt):
    return hashlib.md5(txt.encode("utf-8")).hexdigest()[:12]


def _ordem(uid):
    cod, _, suf = uid.partition("#")
    k = 0 if suf in ("ini", "ficha") else int(suf[1:])
    return (cod, k)


def unidades_da_fala(codigo, texto):
    pal = (texto or "").split()
    if not pal:
        return []
    out = [(codigo + "#ini", " ".join(pal[:PAL_INI]))]
    n = len(pal)
    if n > PAL_INI:
        k, ini = 1, PAL_JANELA
        while ini < n:
            fim = min(n, ini + PAL_JANELA)
            if fim - ini < PAL_MIN_ULTIMA:
                ini = max(0, n - PAL_JANELA)
                fim = n
            out.append(("%s#w%d" % (codigo, k), " ".join(pal[ini:fim])))
            k += 1
            ini = fim
    return out


def ler_banco():
    """(falas, fichas): falas = {codigo: transcricao}, fichas = {codigo: texto da ficha}."""
    ultimo = None
    for _ in range(5):
        try:
            con = io.abrir_banco()
            falas = {c: t for c, t in con.execute("SELECT codigo, transcricao FROM reel WHERE tem_transcricao=1") if t and t.strip()}
            fichas = {}
            for c, a, b, d in con.execute("SELECT codigo, tese, em_uma_frase, crenca_contestada FROM ficha_livre"):
                partes = [" ".join(str(x).split()) for x in (a, b, d) if x and str(x).strip()]
                if partes:
                    fichas[c] = "\n".join(partes)
            con.close()
            return falas, fichas
        except sqlite3.Error as ex:
            ultimo = ex
            time.sleep(10)
    raise SystemExit("banco ilegivel (reconstrucao em curso?): %s" % ultimo)


def todas_unidades():
    falas, fichas = ler_banco()
    fala = []
    for c, t in falas.items():
        fala += unidades_da_fala(c, t)
    fala.sort(key=lambda u: _ordem(u[0]))
    ficha = sorted(((c + "#ficha", t) for c, t in fichas.items()), key=lambda u: _ordem(u[0]))
    return {"transcricao": fala, "ficha": ficha}


# ---------------------------------------------------------------- modelo
def _threads(n=None):
    return n or max(2, min(8, (os.cpu_count() or 4) - 4))


def modelo(threads=None):
    if "m" not in _modelo:
        import torch
        from transformers import AutoModel, AutoTokenizer
        torch.set_num_threads(_threads(threads))
        _modelo["m"] = (AutoTokenizer.from_pretrained(MODELO), AutoModel.from_pretrained(MODELO).eval())
    return _modelo["m"]


def codifica(textos, prefixo, lote=32, threads=None, avisa=False):
    """Vetores normalizados (float32) de uma lista de textos; prefixo "query: " ou "passage: " (exigencia do e5)."""
    import torch
    tok, mod = modelo(threads)
    ordem = sorted(range(len(textos)), key=lambda i: len(textos[i]))
    saida = np.zeros((len(textos), mod.config.hidden_size), dtype=np.float32)
    t0 = time.time()
    for k in range(0, len(ordem), lote):
        idx = ordem[k:k + lote]
        enc = tok([prefixo + textos[i] for i in idx], truncation=True, max_length=MAX_TOKENS, padding=True, return_tensors="pt")
        with torch.inference_mode():
            h = mod(**enc).last_hidden_state
        m = enc["attention_mask"].unsqueeze(-1).float()
        v = torch.nn.functional.normalize((h * m).sum(1) / m.sum(1), dim=-1)
        saida[idx] = v.numpy()
        if avisa and (k // lote) % 25 == 0:
            print("  %d/%d (%.0f s)" % (k + len(idx), len(textos), time.time() - t0), flush=True)
    return saida


# ---------------------------------------------------------------- arquivos
def caminhos(fonte, pasta=None):
    pasta = pasta or VETORES
    return os.path.join(pasta, fonte + ".npy"), os.path.join(pasta, fonte + ".json")


def carregar(fonte, pasta=None):
    """(matriz float32, meta) ou (None, None) se nao existe."""
    npy, js = caminhos(fonte, pasta)
    if not (os.path.isfile(npy) and os.path.isfile(js)):
        return None, None
    with open(js, "r", encoding="utf-8") as f:
        meta = json.load(f)
    return np.load(npy).astype(np.float32), meta


def _gravar(fonte, uids, hashes, mat, esperado, pasta):
    os.makedirs(pasta, exist_ok=True)
    npy, js = caminhos(fonte, pasta)
    meta = {"modelo": MODELO, "dim": int(mat.shape[1]), "n": len(uids), "esperado": esperado,
            "completo": len(uids) == esperado, "uids": uids, "hashes": hashes}
    with open(npy + ".tmp", "wb") as f:
        np.save(f, mat)
    with open(js + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False)
    os.replace(npy + ".tmp", npy)
    os.replace(js + ".tmp", js)


def atualizar(fonte, unidades, max_novas=None, pasta=None, threads=None):
    """Calcula so o que falta (uid ou hash novo). Devolve (novas calculadas, total esperado, total no arquivo, segundos)."""
    npy, js = caminhos(fonte, pasta)
    antigos = {}
    if os.path.isfile(npy) and os.path.isfile(js):
        mat = np.load(npy)
        with open(js, "r", encoding="utf-8") as f:
            meta = json.load(f)
        if meta.get("modelo") == MODELO:
            for i, (u, h) in enumerate(zip(meta["uids"], meta["hashes"])):
                antigos[(u, h)] = mat[i]
    hashes = [hash_de(t) for _, t in unidades]
    falta = [i for i, (u, _) in enumerate(unidades) if (u, hashes[i]) not in antigos]
    lote_total = falta[:max_novas] if max_novas else falta
    novos = {}
    t0 = time.time()
    print("%s: %d unidades; a calcular agora: %d de %d faltando" % (fonte, len(unidades), len(lote_total), len(falta)), flush=True)
    passo = 400
    if lote_total:
        t1 = time.time()
        modelo(threads)
        print("  modelo carregado em %.1f s; %d threads" % (time.time() - t1, _threads(threads)), flush=True)
        t0 = time.time()
    for k in range(0, len(lote_total), passo):
        bloco = lote_total[k:k + passo]
        v = codifica([unidades[i][1] for i in bloco], "passage: ", threads=threads)
        for i, vi in zip(bloco, v):
            novos[i] = vi
        print("  %d/%d (%.0f s)" % (len(novos), len(lote_total), time.time() - t0), flush=True)
        if len(novos) % 2000 < passo and k + passo < len(lote_total):
            _salvar_estado(fonte, unidades, hashes, antigos, novos, pasta)
    seg = time.time() - t0
    n = _salvar_estado(fonte, unidades, hashes, antigos, novos, pasta)
    return len(novos), len(unidades), n, seg


def _salvar_estado(fonte, unidades, hashes, antigos, novos, pasta):
    uids, hs, linhas = [], [], []
    for i, (u, _) in enumerate(unidades):
        if i in novos:
            v = novos[i]
        elif (u, hashes[i]) in antigos:
            v = antigos[(u, hashes[i])]
        else:
            continue
        uids.append(u)
        hs.append(hashes[i])
        linhas.append(v)
    if not linhas:
        return 0
    mat = np.asarray(linhas, dtype=np.float16)
    _gravar(fonte, uids, hs, mat, len(unidades), pasta or VETORES)
    return len(uids)


def sha(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


# ---------------------------------------------------------------- busca por sentido (usada pelo achar.py)
_cache = {}


def _fonte(fonte):
    if fonte not in _cache:
        mat, meta = carregar(fonte)
        if mat is None:
            _cache[fonte] = None
        else:
            _cache[fonte] = (mat, [u.partition("#")[0] for u in meta["uids"]], meta["uids"], meta["completo"])
    return _cache[fonte]


def ranking_sentido(texto, fontes=("transcricao", "ficha"), threads=None):
    """({codigo: (similaridade, uid da melhor unidade)}, avisos). A janela vale pelo melhor por Reel."""
    avisos, dados = [], []
    for f in fontes:
        d = _fonte(f)
        if d is None:
            avisos.append("sem vetores de %s (rode vetores_acervo.py)" % f)
        else:
            if not d[3]:
                avisos.append("vetores de %s incompletos" % f)
            dados.append(d)
    if not dados:
        return None, avisos
    q = codifica([texto], "query: ", threads=threads)[0]
    melhor = {}
    for mat, cods, uids, _ in dados:
        sims = mat @ q
        # melhor por codigo: os codigos estao agrupados (ordem de codigo), entao reduceat basta
        cods_arr = np.asarray(cods)
        ini = np.flatnonzero(np.r_[True, cods_arr[1:] != cods_arr[:-1]])
        mx = np.maximum.reduceat(sims, ini)
        for j, a in enumerate(ini):
            c = cods[a]
            b = a + int(np.argmax(sims[a:(ini[j + 1] if j + 1 < len(ini) else len(sims))]))
            s = float(mx[j])
            if c not in melhor or s > melhor[c][0]:
                melhor[c] = (s, uids[b])
    return melhor, avisos


# ---------------------------------------------------------------- derivados
def _camada_lista(faceta):
    d = {}
    for o in io.ler_camada(faceta):
        v = o.get("valor")
        d[o["codigo"]] = list(v) if isinstance(v, list) else []
    return d


def _pares_texto():
    pares = set()
    for c, lst in _camada_lista("duplica").items():
        for o in lst:
            pares.add((min(c, o), max(c, o)))
    return pares


def _vetores_do_comeco(pasta=None):
    mat, meta = carregar("transcricao", pasta)
    if mat is None:
        raise SystemExit("sem vetores de transcricao")
    idx = [i for i, u in enumerate(meta["uids"]) if u.endswith("#ini")]
    return [meta["uids"][i].partition("#")[0] for i in idx], mat[idx], mat, meta


def _blocos_cos(X, bloco=1000):
    for a in range(0, len(X), bloco):
        yield a, X[a:a + bloco] @ X.T


def calibrar(saida):
    cods, X, _, _ = _vetores_do_comeco()
    pos = {c: i for i, c in enumerate(cods)}
    texto = [(a, b) for a, b in _pares_texto() if a in pos and b in pos]
    cos_texto = np.array([float(X[pos[a]] @ X[pos[b]]) for a, b in texto]) if texto else np.array([])
    limiares = [0.85, 0.88, 0.90, 0.92, 0.94, 0.95, 0.96, 0.97, 0.98, 0.99]
    total = {t: 0 for t in limiares}
    for a, S in _blocos_cos(X):
        for t in limiares:
            total[t] += _conta_sup(S, a, t)
    linhas = ["Calibracao do limiar de duplica_vetor (cosseno do comeco da fala, %d Reels com vetor)" % len(cods),
              "pares da camada duplica (texto) com os dois Reels vetorizados: %d" % len(texto)]
    if len(cos_texto):
        qs = [0, 1, 5, 10, 25, 50, 75, 90, 100]
        linhas.append("cosseno dos pares do texto, percentis %s: %s" % (qs, [round(float(np.percentile(cos_texto, q)), 4) for q in qs]))
    linhas.append("limiar | pares por vetor | desses, tambem no texto | so por vetor | pares do texto que o limiar perde")
    for t in limiares:
        acordo = int((cos_texto >= t).sum()) if len(cos_texto) else 0
        linhas.append("%.2f | %d | %d | %d | %d" % (t, total[t], acordo, total[t] - acordo, len(cos_texto) - acordo))
    with open(saida, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(linhas) + "\n")
    print("\n".join(linhas))


def _conta_sup(S, a, t):
    """Pares (i, j) com j > i global dentro do bloco S (linhas a..a+n, colunas 0..N)."""
    n, N = S.shape
    cols = np.arange(N)[None, :]
    lin = (np.arange(n) + a)[:, None]
    return int(((S >= t) & (cols > lin)).sum())


def derivar(limiar):
    cods, X, mat_t, meta_t = _vetores_do_comeco()
    if not meta_t["completo"]:
        raise SystemExit("vetores de transcricao incompletos: termine o calculo antes de derivar")
    mat_f, meta_f = carregar("ficha")
    if mat_f is None or not meta_f["completo"]:
        raise SystemExit("vetores de ficha ausentes ou incompletos")
    data = None
    # 1. duplica_vetor
    dup = {c: [] for c in cods}
    simd = {}
    for a, S in _blocos_cos(X):
        n = len(S)
        for r in range(n):
            S[r, a + r] = -1
        ii, jj = np.nonzero(S >= limiar)
        for i, j in zip(ii, jj):
            ci, cj = cods[a + i], cods[j]
            dup[ci].append(cj)
            simd[(ci, cj)] = float(S[i, j])
    tdup = _camada_lista("duplica")

    def excluir(c):
        return set(dup.get(c, [])) | set(tdup.get(c, [])) | {c}
    linhas = []
    for c in cods:
        lst = sorted(set(dup[c]))
        obs = "cosseno do comeco >= %.2f" % limiar + ("; sim=" + ";".join("%.3f" % simd[(c, o)] for o in lst) if lst else "")
        linhas.append({"codigo": c, "valor": lst, "obs": obs})
    r1 = io.gravar_camada("duplica_vetor", linhas, meio="script", versao="v1", data=data)
    # 2. vizinhos_fala: centroide das unidades da fala de cada Reel
    cod_u = np.array([u.partition("#")[0] for u in meta_t["uids"]])
    ini = np.flatnonzero(np.r_[True, cod_u[1:] != cod_u[:-1]])
    soma = np.add.reduceat(mat_t, ini, axis=0)
    cent_cods = [str(cod_u[a]) for a in ini]
    soma /= np.linalg.norm(soma, axis=1, keepdims=True)
    r2 = _vizinhos("vizinhos_fala", cent_cods, soma, excluir, "centroide das unidades da fala")
    # 3. vizinhos_tese: vetor da ficha
    cods_f = [u.partition("#")[0] for u in meta_f["uids"]]
    r3 = _vizinhos("vizinhos_tese", cods_f, mat_f, excluir, "vetor da ficha (tese, frase, crenca)")
    # 4. feitos.txt
    falas, fichas = ler_banco()
    tem_f = set(cods_f)
    tem_t = set(cods)
    feitos = sorted(c for c in falas if c in tem_t and (c not in fichas or c in tem_f))
    os.makedirs(VETORES, exist_ok=True)
    with open(os.path.join(VETORES, "feitos.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(feitos) + "\n")
    com_dup = sum(1 for c in cods if dup[c])
    print("duplica_vetor: %d Reels, %d com duplicata, %d pares dirigidos; camada %s" % (len(cods), com_dup, sum(len(v) for v in dup.values()), r1))
    print("vizinhos_fala %s; vizinhos_tese %s; feitos.txt: %d codigos" % (r2, r3, len(feitos)))


def _vizinhos(faceta, cods, X, excluir, rotulo):
    k = N_VIZ + 40
    linhas = []
    for a, S in _blocos_cos(X):
        n = len(S)
        for r in range(n):
            S[r, a + r] = -2
        topo = np.argpartition(-S, k, axis=1)[:, :k]
        for r in range(n):
            c = cods[a + r]
            ex = excluir(c)
            cand = sorted(topo[r], key=lambda j: (-S[r, j], cods[j]))
            esc = [j for j in cand if cods[j] not in ex][:N_VIZ]
            linhas.append({"codigo": c, "valor": [cods[j] for j in esc],
                           "obs": "%s; sim=%s" % (rotulo, ";".join("%.3f" % S[r, j] for j in esc))})
    return io.gravar_camada(faceta, linhas, meio="script", versao="v1")


# ---------------------------------------------------------------- linha de comando
def principal(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Vetores do acervo (OS 11).")
    ap.add_argument("--fonte", choices=("transcricao", "ficha", "ambas"), default="ambas")
    ap.add_argument("--max-novas", type=int, help="calcula no maximo N unidades nesta rodada (grava e devolve)")
    ap.add_argument("--amostra", type=int, help="N unidades por fonte, em _trabalho_tmp (medida de velocidade)")
    ap.add_argument("--threads", type=int)
    ap.add_argument("--calibrar", action="store_true")
    ap.add_argument("--derivar", action="store_true")
    ap.add_argument("--limiar", type=float, default=LIMIAR_DUP)
    ap.add_argument("--teste")
    a = ap.parse_args(argv)
    if a.calibrar:
        calibrar(_os.path.normpath(_BASE + "/_trabalho_tmp/acervo_geral/os11_calibracao.txt"))
        return 0
    if a.derivar:
        derivar(a.limiar)
        return 0
    if a.teste:
        r, av = ranking_sentido(a.teste)
        for x in av:
            print("AVISO: " + x)
        for c, (s, u) in sorted(r.items(), key=lambda kv: -kv[1][0])[:10]:
            print("%.3f  %s" % (s, u))
        return 0
    un = todas_unidades()
    fontes = FONTES if a.fonte == "ambas" else (a.fonte,)
    pasta = None
    if a.amostra:
        pasta = AMOSTRA_DIR
        for f in fontes:
            un[f] = sorted(un[f], key=lambda u: hash_de(u[0]))[: a.amostra]
            un[f].sort(key=lambda u: _ordem(u[0]))
    for f in fontes:
        novas, esperado, no_arquivo, seg = atualizar(f, un[f], a.max_novas, pasta, a.threads)
        vel = novas / seg if seg > 0 and novas else 0
        print("%s: calculadas %d em %.1f s (%.1f unidades/s); no arquivo %d de %d" % (f, novas, seg, vel, no_arquivo, esperado))
        npy, _ = caminhos(f, pasta)
        if os.path.isfile(npy):
            print("  %s  %d bytes  sha256 %s" % (npy, os.path.getsize(npy), sha(npy)))
    return 0


if __name__ == "__main__":
    sys.exit(principal())

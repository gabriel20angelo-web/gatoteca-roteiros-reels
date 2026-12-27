# -*- coding: utf-8 -*-
"""Conferidor anti-cópia (camada léxica, PLANO §5.3).
BARRA se: (a) maior sequência comum >= 9 palavras fora de CIT com fonte;
(b) contenção de 5-gramas >= 5% contra algum Reel/roteiro; (c) 1ª frase com contenção >= 50% de algum gancho.
Entrada: texto puro (arquivo .txt ou - para stdin) ou ficha JSON (blocos; CIT com fonte é exceção).
Uso: conferir_copia.py <arquivo|-> [--excluir-perfil P] [--proprios PASTA] [--dados PASTA] [--saida arq.json]
Módulo: conferir(entrada, excluir_perfil=None) -> dict
"""
import json, os, re, sys, unicodedata, pickle, argparse, collections

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))  # referencias_reels
DADOS = os.path.join(RAIZ, 'dados')
CACHE = os.path.join(RAIZ, 'maquina', 'cache')
PROPRIOS = os.path.join(RAIZ, 'maquina', 'roteiros_proprios')
N = 5
LIM_RUN, LIM_CONT, LIM_GANCHO = 9, 0.05, 0.50


def norm(s):  # igual ao protótipo
    s = unicodedata.normalize('NFD', (s or '').lower())
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.findall(r"[a-z0-9]+", s)


def grams(w, n=N):
    return set(tuple(w[k:k + n]) for k in range(len(w) - n + 1))


def primeira_frase(s):
    for f in re.split(r'(?<=[.!?])\s+', (s or '').strip()):
        if len(norm(f)) >= 4:
            return f
    return s or ''


def maior_run(a, b):
    best = 0
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0] * (len(b) + 1)
        for j, y in enumerate(b, 1):
            if x == y:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best:
                    best = cur[j]
        prev = cur
    return best


def _assinatura(pastas):
    sig = []
    for p in pastas:
        if os.path.isdir(p):
            for r, _d, fs in os.walk(p):
                for f in sorted(fs):
                    fp = os.path.join(r, f)
                    st = os.stat(fp)
                    sig.append((fp, st.st_size, int(st.st_mtime)))
    return sig


def _ler_proprios(pasta):
    docs = []
    if not os.path.isdir(pasta):
        return docs
    for r, _d, fs in os.walk(pasta):
        for f in sorted(fs):
            fp = os.path.join(r, f)
            try:
                if f.endswith('.txt') or f.endswith('.md'):
                    t = open(fp, encoding='utf-8').read()
                elif f.endswith('.json'):
                    j = json.load(open(fp, encoding='utf-8'))
                    t = ' '.join(b.get('texto', '') for b in j.get('blocos', []))
                else:
                    continue
            except Exception:
                continue
            if len(norm(t)) >= 20:
                docs.append({'perfil': '_proprio', 'id': 'proprio:' + f, 'tipo': 'proprio', 'texto': t, 'gancho': primeira_frase(t)})
    return docs


def carregar_corpus(dados=DADOS, proprios=PROPRIOS):
    os.makedirs(CACHE, exist_ok=True)
    arq = os.path.join(CACHE, 'indice_5gramas.pkl')
    sig = _assinatura([dados, proprios])
    if os.path.exists(arq):
        try:
            c = pickle.load(open(arq, 'rb'))
            if c['sig'] == sig:
                return c
        except Exception:
            pass
    docs = []
    for a in sorted(os.listdir(dados)):
        if not a.endswith('.jsonl'):
            continue
        for lin in open(os.path.join(dados, a), encoding='utf-8'):
            try:
                r = json.loads(lin)
            except Exception:
                continue
            p, c = r.get('perfil', ''), r.get('codigo', '')
            t = r.get('transcricao') or ''
            if len(norm(t)) >= 10:
                ocr = ' '.join(' '.join(v) for _k, v in sorted((r.get('ocr_quadros') or {}).items(), key=lambda kv: float(kv[0])))
                docs.append({'perfil': p, 'id': '%s/%s' % (p, c), 'tipo': 'fala', 'texto': t,
                             'gancho': primeira_frase(t), 'gancho2': ' '.join([r.get('gancho_tela') or '', ocr[:200]]).strip()})
            lg = r.get('legenda_post') or ''
            if len(norm(lg)) >= N:
                docs.append({'perfil': p, 'id': '%s/%s#legenda' % (p, c), 'tipo': 'legenda', 'texto': lg, 'gancho': primeira_frase(lg)})
    docs += _ler_proprios(proprios)
    idx = collections.defaultdict(list)
    for i, d in enumerate(docs):
        d['w'] = norm(d['texto'])
        d['g'] = grams(d['w'])
        for x in d['g']:
            idx[x].append(i)
        d['gw'] = norm(d['gancho'])
        d['gw2'] = norm(d.get('gancho2', ''))
    c = {'sig': sig, 'docs': docs, 'idx': dict(idx)}
    pickle.dump(c, open(arq, 'wb'))
    return c


def _contencao3(a, b):
    """fração dos 3-gramas de a presentes em b."""
    ga = grams(a, 3)
    return (len(ga & grams(b, 3)) / len(ga)) if ga else 0.0


def blocos_da_entrada(entrada):
    """-> (lista de (texto, é_cit_com_fonte), texto da 1ª frase)"""
    if isinstance(entrada, dict):
        bl = []
        for b in entrada.get('blocos', []):
            cit = b.get('b') == 'CIT' and bool((b.get('fonte') or '').strip() if isinstance(b.get('fonte'), str) else b.get('fonte'))
            bl.append((b.get('texto', ''), cit))
        return bl
    return [(entrada, False)]


def conferir(entrada, excluir_perfil=None, corpus=None):
    c = corpus or carregar_corpus()
    docs, idx = c['docs'], c['idx']
    bl = blocos_da_entrada(entrada)
    livres = [norm(t) for t, cit in bl if not cit]
    g_in = set()
    for w in livres:
        g_in |= grams(w)
    cont = collections.Counter()
    for x in g_in:
        for j in idx.get(x, ()):
            if excluir_perfil and docs[j]['perfil'] == excluir_perfil:
                continue
            cont[j] += 1
    melhor_cont, doc_cont = 0.0, None
    for j, n in cont.items():
        f = n / len(g_in)
        if f > melhor_cont:
            melhor_cont, doc_cont = f, j
    # maior sequência: nos 15 candidatos de mais 5-gramas em comum
    melhor_run, doc_run = 0, None
    for j, _n in cont.most_common(15):
        for w in livres:
            r = maior_run(w, docs[j]['w'])
            if r > melhor_run:
                melhor_run, doc_run = r, j
    # gancho: 1ª frase do texto livre
    ini = ''
    for t, cit in bl:
        if not cit and norm(t):
            ini = primeira_frase(t)
            break
    wi = norm(ini)
    gmax, doc_g = 0.0, None
    if len(wi) >= 6:
        for j, d in enumerate(docs):
            if d['tipo'] != 'fala' or (excluir_perfil and d['perfil'] == excluir_perfil):
                continue
            for hw in (d['gw'], d['gw2']):
                if len(hw) >= 6:
                    v = max(_contencao3(wi, hw), _contencao3(hw, wi))
                    if v > gmax:
                        gmax, doc_g = v, j
    motivos = []
    if melhor_run >= LIM_RUN:
        motivos.append('sequencia_comum_%d_palavras>=%d' % (melhor_run, LIM_RUN))
    if melhor_cont >= LIM_CONT:
        motivos.append('contencao_5gramas_%.1f%%>=5%%' % (melhor_cont * 100))
    if gmax >= LIM_GANCHO:
        motivos.append('gancho_%.0f%%>=50%%' % (gmax * 100))
    d = lambda j: docs[j]['id'] if j is not None else None
    return {'barra': 'sim' if motivos else 'nao', 'motivos': motivos,
            'reel_mais_proximo': d(doc_cont if doc_cont is not None else doc_run),
            'maior_sequencia': melhor_run, 'reel_maior_sequencia': d(doc_run),
            'contencao_5gramas': round(melhor_cont, 4), 'reel_contencao': d(doc_cont),
            'gancho_contencao': round(gmax, 3), 'reel_gancho': d(doc_g)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('entrada')
    ap.add_argument('--excluir-perfil')
    ap.add_argument('--dados', default=DADOS)
    ap.add_argument('--proprios', default=PROPRIOS)
    ap.add_argument('--saida')
    a = ap.parse_args()
    raw = sys.stdin.read() if a.entrada == '-' else open(a.entrada, encoding='utf-8').read()
    ent = raw
    if a.entrada.endswith('.json'):
        ent = json.loads(raw)
    res = conferir(ent, a.excluir_perfil, carregar_corpus(a.dados, a.proprios))
    s = json.dumps(res, ensure_ascii=False, indent=1)
    if a.saida:
        open(a.saida, 'w', encoding='utf-8').write(s)
    print(s)
    sys.exit(1 if res['barra'] == 'sim' else 0)


if __name__ == '__main__':
    main()

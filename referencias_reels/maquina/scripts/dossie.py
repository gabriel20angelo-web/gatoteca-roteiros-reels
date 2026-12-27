# -*- coding: utf-8 -*-
"""C2: dossiê da pauta (PLANO §5.1 passo 2, §9). 0 token, sem vetores: mediadores só por tesauro e PMI.

Uso: dossie.py <pauta_dir> [--teto 10000] [--sem-pesquisa]
Lê <pauta_dir>\\sorteio.json (formato fixo, ver ler_sorteio) e escreve dossie.md + dossie_meta.json na pauta.
Seções (as 6 sempre existem): 0 REGRAS DA PEÇA (nunca cortada) · 1 SEMENTES · 2 PONTE · 3 MATERIAL PARA O FORMATO ·
4 HISTÓRICO (CTX-3) · 5 NÃO USAR. Teto ~10 mil tokens (palavras x 1,3): corta as linhas de MENOR nota, nunca as regras
nem os títulos. Sementes de ficha entram ABSTRATAS (tese, esqueleto com resumo...); nunca a transcrição nem blocos[].texto.
Vault Teoria só pelos scripts e bancos; a pasta "Perguntas do Gabriel" nunca é aberta (trava do sortear.py).

Formato do sorteio.json (fixado aqui e escrito pelo roteiro_do_dia.py):
  {"sorteio_id": "...", "receita": "raposa", "linha": "raposa|allos", "itens": [{"colecao", "id", "titulo", ...}, ...],
   "sementes": ["id", ...]}   (também aceita a lista que o `sortear.py lote` devolve, o dict cru do `sortear.py` e o formato
   de teste {"sementes": [...]}); item "tema-dele:<hash>" é o tema dado por ele (texto no titulo)."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse, collections, hashlib, io, json, math, os, pickle, re, subprocess, sys, time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ficha_lib as L          # noqa: E402
import sortear as S            # noqa: E402  (trava da pasta proibida, caminhos e PD_ARQ)
import lente_lib as LL         # noqa: E402

MAQ = os.path.abspath(os.path.join(AQUI, '..'))
PY = sys.executable
CACHE = os.path.join(MAQ, 'cache')
NAV = S.NAV
NAV_PD = r'C:\Users\gabri\transcricoes-allos\_processamento\navegacao'
TMP = _os.path.normpath(_BASE + "/_trabalho_tmp")
TETO_PADRAO = 10000
# O5 degrau 3: a lente diz como a ponte e o pool trabalham (ponte_entre_sementes.estrategia). Padrao = o comportamento de sempre.
ESTRAT_PADRAO = {'nome': 'jung_pmi', 'tesauros': ['temas', 'pd', 'jung'], 'pool': ['fichas', 'verbetes_jung', 'pd'],
                 'pesquisa': ['jung', 'pd'], 'regras_do_dossie': 'padrao'}
EST = dict(ESTRAT_PADRAO)
LENTE_NOME = None
LJ = None
FICHAS = os.path.join(MAQ, 'fichas')

STOP = set('''a o as os um uma uns umas de do da dos das em no na nos nas por para com sem sobre entre ate ao aos que se
e ou mas como mais menos muito muita muitos muitas ja nao sim ele ela eles elas eu voce voces nos me te lhe seu sua seus suas
meu minha isso isto esse essa esses essas este esta estes estas aquele aquela quando onde qual quais quem tambem so ainda
ser sao era foi ter tem tinha ha vai vao fazer faz pode podem depois antes cada outro outra outros outras mesmo mesma
fica ficar vez coisa coisas parte quer disso nisso dele dela deles delas desse dessa aqui ali la tudo todo toda todos todas
entao assim porque pois pra pro pela pelo pelas pelos num numa sua uns tipo forma aquilo seja sao ate'''.split())


def lg(*a):
    print(*a, file=sys.stderr)


# ------------------------------------------------------------------ texto e termos
def norm_tokens(txt):
    return L.tokens(txt)


def stems(txt):
    """stem (prefixo de 6) -> palavra inteira vista, para mostrar legível."""
    out = {}
    for t in norm_tokens(txt):
        if len(t) < 4 or t in STOP or t.isdigit():
            continue
        out.setdefault(t[:6], t)
    return out


def limpa_pd(t):
    t = re.sub(r'\[▶ (\d+:\d\d:\d\d)\]\(https?://[^)]*\)', r'(▶ \1)', t)
    t = re.sub(r'\[\[([^\]|]*)\|([^\]]*)\]\]', r'\2', t)
    t = re.sub(r'\[\[([^\]]*)\]\]', r'\1', t)
    return re.sub(r'\s+', ' ', t).strip()


def corta_pal(s, n):
    p = (s or '').split()
    return s.strip() if len(p) <= n else ' '.join(p[:n]) + ' …'


# ------------------------------------------------------------------ vocabulários (tesauros)
_V = {}


def tesauro_temas():
    """frase normalizada -> (slug, rótulo) a partir de vocab\\temas.tsv (rótulo + sinônimos)."""
    if 'temas' in _V:
        return _V['temas']
    d, rot = {}, {}
    p = os.path.join(L.VOCAB_DIR, 'temas.tsv')
    for i, l in enumerate(io.open(p, encoding='utf-8')):
        if i == 0 or not l.strip():
            continue
        c = l.rstrip('\n').split('\t')
        slug, rotulo = c[0], c[1] if len(c) > 1 else c[0]
        rot[slug] = rotulo
        for f in [rotulo] + (c[3].split('|') if len(c) > 3 else []):
            k = ' '.join(norm_tokens(f))
            if k and len(k) >= 4:
                d.setdefault(k, slug)
    _V['temas'] = (d, rot)
    return _V['temas']


def tesauro_pd():
    if 'pd' in _V:
        return _V['pd']
    d = {}
    p = os.path.join(S.IA_PD, 'Tesauro.md')
    if os.path.exists(p):
        for l in io.open(p, encoding='utf-8'):
            m = re.match(r'^- \*\*(.+?)\*\* → (.*)$', l.strip())
            if not m:
                continue
            k = ' '.join(norm_tokens(re.sub(r'\(.*?\)', '', m.group(1))))
            if not k or len(k) < 4:
                continue
            notas = re.findall(r'\[\[([^\]|]+)', m.group(2))
            if notas:
                d[k] = notas[0].strip()
    _V['pd'] = d
    return d


def lexico_jung():
    """(um, par, N, lex) do amplitude.py (cache de coocorrência) e regex por conceito."""
    if 'jung' in _V:
        return _V['jung']
    S.trava(NAV)
    if NAV not in sys.path:
        sys.path.insert(0, NAV)
    import amplitude as A
    um, par, N, lex = A.coocorrencia()
    rx = {}
    for k, ps in lex.items():
        if k.startswith('_'):
            continue
        rx[k] = re.compile('|'.join('(?:%s)' % p for p in ps), re.I | re.U)
    _V['jung'] = (um, par, N, rx)
    return _V['jung']


def tags_de(txt, extra_temas=(), extra_autores=()):
    """tags canônicas: T:<slug de tema> (tesauro da linha Reels), J:<conceito de Jung> (léxico do Teoria),
    P:<nota do PD> (Tesauro do PD), A:<slug de autor>."""
    toks = norm_tokens(txt)
    grams = set()
    for n in (1, 2, 3, 4):
        for i in range(len(toks) - n + 1):
            grams.add(' '.join(toks[i:i + n]))
    out = set()
    ts = EST['tesauros']
    if 'temas' in ts:
        dt, _ = tesauro_temas()
        for g in grams:
            if g in dt:
                out.add('T:' + dt[g])
    if 'pd' in ts:
        for g, nota in tesauro_pd().items():
            if g in grams:
                out.add('P:' + nota)
    if 'jung' in ts:
        _, _, _, rx = lexico_jung()
        for k, r in rx.items():
            if r.search(txt):
                out.add('J:' + k)
    for s in extra_temas:
        out.add('T:' + s)
    for s in extra_autores:
        out.add('A:' + s)
    return out


def termos_de(txt, extra_temas=(), extra_autores=()):
    st = stems(txt)
    tg = tags_de(txt, extra_temas, extra_autores)
    return set(st) | tg, st, tg


# ------------------------------------------------------------------ sorteio
def ler_sorteio(pauta):
    p = os.path.join(pauta, 'sorteio.json')
    sj = json.load(io.open(p, encoding='utf-8'))
    if isinstance(sj, list):
        sj = sj[0] if sj else {}
    itens = []
    for it in sj.get('itens') or sj.get('escolhidos') or []:
        itens.append(it if isinstance(it, dict) else {'id': str(it)})
    vistos = {i.get('id') for i in itens}
    for k in ('sementes', 'ids'):
        for x in sj.get(k) or []:
            i = x if isinstance(x, str) else x.get('id')
            if i and i not in vistos:
                itens.append({'id': i}); vistos.add(i)
    for k in ('id', 'id_a', 'id_b'):
        if isinstance(sj.get(k), str) and sj[k] not in vistos:
            itens.append({'id': sj[k]}); vistos.add(sj[k])
    linha = sj.get('linha') or ('allos' if sj.get('receita') == 'allos' else 'raposa')
    return {'sorteio_id': sj.get('sorteio_id') or os.path.basename(os.path.normpath(pauta)), 'receita': sj.get('receita'),
            'linha': linha, 'lente': sj.get('lente') or linha, 'pilar': sj.get('pilar'), 'itens': itens}


def configurar_lente(nome):
    """Liga a lente no dossie: estrategia da ponte (sem campo legivel = jung_pmi de hoje) e, se a lente tem colecoes de
    sorteio, o sortear.py na mesma lente (as colecoes gc:/obr: e a trava do vault Teoria)."""
    global EST, LENTE_NOME, LJ
    LENTE_NOME = nome
    LJ = LL.ler_json(nome) if nome in LL.lentes_existentes() else None
    EST = dict(ESTRAT_PADRAO)
    est = LL.campo(LJ, 'ponte_entre_sementes', 'estrategia')
    if isinstance(est, dict) and est.get('nome') in ('jung_pmi', 'posicao_editorial', 'nenhuma'):
        for k in ('nome', 'tesauros', 'pool', 'pesquisa', 'pergunta', 'regras_do_dossie'):
            if k in est:
                EST[k] = est[k]
    if LJ is not None and LL.campo(LJ, 'lastro', 'colecoes_do_sorteio'):
        S.carregar_lente(nome)


# ------------------------------------------------------------------ sementes
def carregar_ficha(i):
    p = os.path.join(FICHAS, i + '.json')
    return json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else None


_DADOS = {}


def transcricao_de(f):
    if not _DADOS:
        _DADOS.update(L.carregar_dados())
    return (_DADOS.get(f.get('codigo')) or {}).get('transcricao') or ''


def sem_corrida_da_fala(txt, fala, lim=6):
    """se txt tiver sequência >= lim palavras igual à fala (transcrição), corta nela (a ficha abstrata não carrega a fala)."""
    if not fala or not txt:
        return txt
    wf = norm_tokens(fala)
    grams = set(tuple(wf[k:k + lim]) for k in range(len(wf) - lim + 1))
    palavras = txt.split()
    nt = [norm_tokens(p) for p in palavras]
    flat, idx = [], []
    for i, ts in enumerate(nt):
        for t in ts:
            flat.append(t); idx.append(i)
    for k in range(len(flat) - lim + 1):
        if tuple(flat[k:k + lim]) in grams:
            return ' '.join(palavras[:max(idx[k] + lim // 2, 1)]) + ' …'
    return txt


def texto_abstrato(f):
    """texto da ficha para termos e semelhança: só campos abstratos (nunca blocos[].texto)."""
    _, rot = tesauro_temas()
    p = [f.get(k) or '' for k in ('tese', 'em_uma_frase', 'crenca_contestada', 'virada', 'exemplo_central')]
    p += [b.get('resumo') or '' for b in f.get('blocos') or []]
    p += [rot.get(t, t) for t in f.get('temas') or []]
    p += [a.get('nome') or a.get('slug', '') for a in f.get('autores') or []]
    p += [o.get('titulo') or o.get('slug', '') for o in f.get('obras') or []]
    p += [(f.get('forma_central') or '').split('|', 1)[-1]]
    return ' . '.join(x for x in p if x)


def semente_ficha(it):
    f = carregar_ficha(it['id'])
    if not f:
        raise SystemExit('semente %s: sem ficha em maquina\\fichas (so a Onda B cria); sem ela nao ha ficha abstrata' % it['id'])
    fala = transcricao_de(f) if f.get('origem') == 'referencia' else ''
    sg = lambda s: sem_corrida_da_fala(s or '', fala)
    _, rot = tesauro_temas()
    L_ = ['ficha de referência `%s` (perfil %s; razão %s, alcance %s; %s palavras, %s s)' % (
        f['id'], f.get('perfil'), f.get('razao'), f.get('alcance'), f.get('palavras'), f.get('duracao_s'))]
    for rotulo, k in (('tese', 'tese'), ('em uma frase', 'em_uma_frase'), ('crença contestada', 'crenca_contestada'),
                      ('virada', 'virada'), ('exemplo central', 'exemplo_central')):
        if f.get(k):
            L_.append('- %s: %s' % (rotulo, sg(f[k])))
    if f.get('forma_central'):
        L_.append('- forma central: ' + sg(f['forma_central']))
    if f.get('autores') or f.get('obras'):
        L_.append('- autores e obras: ' + '; '.join(
            '%s (%s)' % (a.get('nome') or a.get('slug'), a.get('papel', '')) for a in f.get('autores') or []) + ' | ' +
            '; '.join(o.get('titulo') or o.get('slug', '') for o in f.get('obras') or []))
    L_.append('- abordagens: %s · temas: %s · público: %s' % (', '.join(f.get('abordagens') or []) or '—',
              ', '.join(rot.get(t, t) for t in f.get('temas') or []) or '—', f.get('publico') or '—'))
    esq = []
    for b in f.get('blocos') or []:
        esq.append('%s %s-%s%%: %s' % (b.get('b'), round((b.get('ini') or 0)), round((b.get('fim') or 0)), sg(b.get('resumo') or '')))
    L_.append('- esqueleto de blocos (resumo transformado): ' + ' | '.join(esq))
    return {'tipo': 'ficha', 'id': f['id'], 'ficha': f, 'linhas': L_, 'texto': texto_abstrato(f),
            'temas': f.get('temas') or [], 'autores': [a.get('slug') for a in f.get('autores') or [] if a.get('slug')],
            'titulo': f.get('em_uma_frase') or f['id'], 'perfil_pesquisa': None}


def _verbetes_modulo():
    S.trava(NAV)
    if NAV not in sys.path:
        sys.path.insert(0, NAV)
    import verbetes as V
    return V


def limpa_verbete(corpo):
    c = corpo.split('<!-- FICHA-GERADA-INICIO')[0]
    c = re.sub(r'\((?:[A-Z]{2}\d{4,5}(?:[^)]*))\)', '', c)
    c = re.sub(r'\[\[([^\]|]*)\|([^\]]*)\]\]', r'\2', c)
    c = re.sub(r'\[\[([^\]]*)\]\]', r'\1', c)
    c = re.sub(r'^#.*$', '', c, flags=re.M)
    c = re.sub(r'^Fonte:.*$', '', c, flags=re.M)
    return re.sub(r'\s+', ' ', c).strip()


_VERB = {}


def todos_verbetes():
    if not _VERB:
        V = _verbetes_modulo()
        for v in V.listar():
            _VERB[(v['familia'], v['nome'])] = v
    return _VERB


def semente_verbete(it):
    fam, nome = it['id'].split(':', 1)
    v = todos_verbetes().get((fam, nome))
    if not v:
        raise SystemExit('verbete nao achado: ' + it['id'])
    V = _verbetes_modulo()
    corpo = limpa_verbete(v['corpo'])
    L_ = ['verbete de Jung (%s): **%s**; base «%s»' % (fam, nome, v.get('base'))]
    L_.append('- primeiras linhas: ' + corta_pal(corpo, 170))
    return {'tipo': 'verbete', 'id': it['id'], 'linhas': L_, 'texto': nome + ' . ' + corta_pal(corpo, 300), 'temas': [], 'autores': [],
            'titulo': nome, 'base': v.get('base') or V.base_de(nome), 'nome': nome}


_BANCOS = {}


def semente_passagem(it):
    if not _BANCOS:
        import csv
        csv.field_size_limit(10 ** 8)
        for a in S._bancos():
            S.trava(a)
            with io.open(a, encoding='utf-8', newline='') as fh:
                for r in csv.DictReader(fh, delimiter='\t'):
                    _BANCOS.setdefault(r['id'], r)
    r = _BANCOS.get(it['id'])
    if not r:
        raise SystemExit('passagem nao achada: ' + it['id'])
    L_ = ['passagem de Jung `%s` (%s %s, %s estrelas)' % (r['id'], r.get('obra'), r.get('locus'), r.get('estrelas')),
          '- ideia: ' + (r.get('titulo') or ''), '- verbatim: «%s»' % corta_pal(r.get('verbatim') or '', 70),
          '- tema: %s · conceitos: %s' % (r.get('tema'), r.get('conceitos_lexico'))]
    return {'tipo': 'passagem', 'id': it['id'], 'linhas': L_, 'texto': (r.get('titulo') or '') + ' . ' + (r.get('tema') or ''),
            'temas': [], 'autores': [], 'titulo': r.get('titulo') or it['id'], 'tema_busca': r.get('tema') or r.get('titulo')}


def linhas_pd(tipo):
    out = {}
    p = os.path.join(S.IA_PD, S.PD_ARQ[tipo])
    for i, l in enumerate(io.open(S.trava(p), encoding='utf-8').read().split('\n'), 1):
        if not l.startswith('- '):
            continue
        iid = ''
        for part in l[2:].split(' · ')[1:]:
            m = re.match(r'^id:\s*(.*)$', part.strip())
            if m:
                iid = m.group(1).strip()
        out.setdefault(iid or 'L%d' % i, l)
    return out


def titulo_pd(l):
    m = re.search(r'\*\*(.+?)\*\*', l)
    t = m.group(1) if m else l[2:80]
    return re.sub(r'\s*\((?:\d+ fontes?|Allos)\)', '', t).strip()


def semente_pd(it):
    m = re.match(r'^pd-(\w+):(.*)$', it['id'])
    tipo, iid = m.group(1), m.group(2)
    l = linhas_pd(tipo).get(iid)
    if not l:
        raise SystemExit('item do PD nao achado: ' + it['id'])
    txt = limpa_pd(l[2:])
    L_ = ['item do PD (%s) `%s`' % (tipo, iid), '- ' + corta_pal(txt, 140)]
    return {'tipo': 'pd', 'id': it['id'], 'linhas': L_, 'texto': txt, 'temas': [], 'autores': [], 'titulo': titulo_pd(l),
            'pd_tipo': tipo, 'linha_pd': l}


def semente_tema(it):
    return {'tipo': 'tema', 'id': it['id'], 'linhas': ['tema dado por ele: «%s»' % it.get('titulo', '')], 'texto': it.get('titulo', ''),
            'temas': [], 'autores': [], 'titulo': it.get('titulo', '')}


def _arq_gc(*partes):
    return os.path.join(S.GC, *partes)


def semente_dor(it):
    """Dor do publico: nome, a quem, n de Reels e perfis. Nunca as frases (risco frase_de_dor_ao_pe_da_letra)."""
    d = next((x for x in S._gc_dor() if x['id'] == it['id']), None)
    if not d:
        raise SystemExit('dor nao achada (ou fora da lente): ' + it['id'])
    c = d['campos']
    L_ = ['dor do público `%s`: **%s**' % (d['id'], d['titulo']),
          '- a quem: %s · aparece em %s Reels de %s perfis do acervo (as frases ficam fora do dossiê)' % (
              ', '.join(c.get('a_quem') or []) or '—', c.get('n_reels'), c.get('n_perfis'))]
    return {'tipo': 'dor', 'id': d['id'], 'linhas': L_, 'texto': d['titulo'], 'temas': [], 'autores': [], 'titulo': d['titulo']}


def semente_norma(it):
    n = next((x for x in S._gc_norma() if x['id'] == it['id']), None)
    if not n:
        raise SystemExit('item de norma nao achado: ' + it['id'])
    num = n['id'].split(':', 1)[1]
    ato, trecho = '', ''
    sec = False
    with io.open(S.trava(_arq_gc('norma', n['campos']['arquivo'])), encoding='utf-8') as f:
        for l in f:
            if l.startswith('## '):
                sec = l[3:].split(' ', 1)[0] == num
                continue
            if sec and l.startswith('- Ato:') and not ato:
                ato = l[6:].strip()
            if sec and l.startswith('- Trecho:') and not trecho:
                trecho = l[9:].strip().strip('"')
    L_ = ['item de norma `%s`: **%s**' % (n['id'], n['titulo']),
          '- ato: %s · situação: %s' % (ato or '—', n['campos']['situacao'])]
    if trecho:
        L_.append('- trecho do ato (até 120 palavras): «%s»' % corta_pal(trecho, 120))
    return {'tipo': 'norma', 'id': n['id'], 'linhas': L_, 'texto': n['titulo'], 'temas': [], 'autores': [], 'titulo': n['titulo']}


def semente_pdgc(it):
    n = next((x for x in S._gc_pd() if x['id'] == it['id']), None)
    if not n:
        raise SystemExit('item do pd da gestao nao achado (ou fora da lente): ' + it['id'])
    num = re.search(r'(\d+)$', n['id']).group(1)
    campos, sec = {}, False
    with io.open(S.trava(_arq_gc('pd_conferido.md')), encoding='utf-8') as f:
        for l in f:
            if l.startswith('## '):
                sec = bool(re.match(r'^## Item %s\.' % num, l))
                continue
            m = re.match(r'^- \*\*(.+?):?\*\* (.*)$', l.rstrip()) if sec else None
            if m and m.group(1) not in campos:
                campos[m.group(1)] = m.group(2)
    L_ = ['item do pd da gestão `%s`: **%s**' % (n['id'], n['titulo'])]
    if campos.get('O que o R2 disse'):
        L_.append('- o que o vídeo disse: ' + corta_pal(campos['O que o R2 disse'], 60))
    if campos.get('Vídeo e minuto'):
        L_.append('- vídeo e minuto: ' + corta_pal(campos['Vídeo e minuto'], 40))
    if campos.get('Trecho literal'):
        L_.append('- trecho literal: ' + corta_pal(campos['Trecho literal'], 80))
    if campos.get('Situação'):
        L_.append('- situação: ' + corta_pal(campos['Situação'], 30))
    if campos.get('Pode ir a público?'):
        L_.append('- pode ir a público? ' + corta_pal(campos['Pode ir a público?'], 40))
    return {'tipo': 'pdgc', 'id': n['id'], 'linhas': L_, 'texto': n['titulo'], 'temas': [], 'autores': [], 'titulo': n['titulo']}


def semente_obra(it):
    o = next((x for x in S._obr_obra() if x['id'] == it['id']), None)
    if not o:
        raise SystemExit('obra nao achada: ' + it['id'])
    cods = []
    with io.open(os.path.join(S.OBRAS, 'mencoes.tsv'), encoding='utf-8') as f:
        for l in f:
            c = l.rstrip('\n').split('\t')
            if len(c) > 4 and c[0] == 'obra' and c[4] == o['id'] and c[1] not in cods:
                cods.append(c[1])
    L_ = ['obra do acervo `%s`: **%s**' % (o['id'], o['titulo']),
          '- %s menções em %s Reels · códigos de Reels que a citam: %s' % (
              o['campos'].get('mencoes'), o['campos'].get('reels'), ', '.join(cods[:5]) or '—')]
    return {'tipo': 'obra', 'id': o['id'], 'linhas': L_, 'texto': o['titulo'], 'temas': [], 'autores': [], 'titulo': o['titulo']}


def carregar_semente(it):
    i = it['id']
    if i.startswith('gc-dor:'):
        return semente_dor(it)
    if i.startswith('gc-norma:'):
        return semente_norma(it)
    if i.startswith('gc-pd:'):
        return semente_pdgc(it)
    if i.startswith('obr-'):
        return semente_obra(it)
    if i.startswith('tema-dele:') or it.get('colecao') == 'tema-dele':
        return semente_tema(it)
    if i.startswith('pd-'):
        return semente_pd(it)
    if re.match(r'^(conceito|simbolo|tema-clinico|heuristica|tensao|cotejo):', i):
        return semente_verbete(it)
    if re.match(r'^(CO|EP|HE|TC)\d{5}$', i):
        return semente_passagem(it)
    if carregar_ficha(i):
        return semente_ficha(it)
    raise SystemExit('semente de tipo desconhecido ou sem ficha: ' + i)


# ------------------------------------------------------------------ pesquisa (scripts dos dois vaults, com cache)
def _cache_run(chave, cmd, cwd, saida):
    os.makedirs(CACHE, exist_ok=True)
    h = hashlib.sha1(chave.encode('utf-8')).hexdigest()[:16]
    c = os.path.join(CACHE, 'c2_pesq_%s.md' % h)
    if os.path.exists(c) and time.time() - os.path.getmtime(c) < 3 * 86400:
        return io.open(c, encoding='utf-8').read()
    os.makedirs(TMP, exist_ok=True)
    tmp = os.path.join(TMP, 'c2_%s.md' % h)
    r = subprocess.run([PY, '-X', 'utf8'] + cmd + ['--saida', tmp], cwd=cwd, capture_output=True, text=True, encoding='utf-8', timeout=240)
    if not os.path.exists(tmp):
        lg('pesquisa falhou (%s): %s' % (chave, (r.stderr or r.stdout)[-300:]))
        return ''
    t = io.open(tmp, encoding='utf-8').read()
    io.open(c, 'w', encoding='utf-8').write(t)
    return t


def pesquisa_jung(q, rapido=False):
    cmd = [os.path.join(NAV, 'pesquisa.py'), q] + (['--rapido'] if rapido else [])
    return _cache_run('jung|%s|%s' % (q, rapido), cmd, NAV, None)


def pesquisa_pd(q):
    return _cache_run('pd|' + q, [os.path.join(NAV_PD, 'pesquisa_pd.py'), q], NAV_PD, None)


def secoes_md(md):
    """{título da seção '## ' ou '### ': [linhas]} em ordem."""
    out, cur = collections.OrderedDict(), None
    for l in md.split('\n'):
        if l.startswith('## ') or l.startswith('### '):
            cur = l.lstrip('#').strip(); out[cur] = []
        elif cur is not None:
            out[cur].append(l)
    return out


def entradas(linhas):
    """agrupa '- ...' com as linhas de continuação '  ↳ ...'."""
    out, cur = [], None
    for l in linhas:
        if l.startswith('- '):
            cur = [l]; out.append(cur)
        elif cur is not None and l.startswith('  '):
            cur.append(l.strip())
    return [' '.join(x) for x in out]


def itens_jung(md, rotulo):
    """-> lista de (nota, texto) a partir do pacote do pesquisa.py"""
    sec = secoes_md(md)
    out = []
    corpus = next((v for k, v in sec.items() if k.startswith('a pergunta inteira')), [])
    for r, e in enumerate(entradas(corpus)):
        out.append((8.0 - 0.3 * r, '%s trecho de Jung: %s' % (rotulo, corta_pal(re.sub(r'^- ', '', e), 75))))
    mapa = next((v for k, v in sec.items() if k.startswith('Amplitude')), [])
    for l in mapa:
        if l.startswith('**Mapa:**') or l.startswith('Obras que ela'):
            out.append((7.0, '%s amplitude: %s' % (rotulo, corta_pal(l.replace('**', ''), 70))))
    outras = next((v for k, v in sec.items() if k.startswith('Um trecho de cada obra')), [])
    for r, e in enumerate(entradas(outras)[:5]):
        out.append((5.5 - 0.2 * r, '%s outra obra: %s' % (rotulo, corta_pal(re.sub(r'^- ', '', e), 60))))
    contra = next((v for k, v in sec.items() if k.startswith('Contrapontos')), [])
    for r, e in enumerate(entradas(contra)[:3]):
        out.append((5.0 - 0.2 * r, '%s contraponto/cautela: %s' % (rotulo, corta_pal(re.sub(r'^- ', '', e), 55))))
    return out


def itens_pd(md):
    sec = secoes_md(md)
    out = []
    pesos = {'Dicas': 6.5, 'Teses (com o contraponto)': 7.0, 'Falas-modelo': 4.5, 'Erros comuns': 5.0, 'Citações': 5.5}
    for k, v in sec.items():
        if k in pesos:
            for r, e in enumerate(entradas(v)[:4]):
                out.append((pesos[k] - 0.2 * r, 'PD %s: %s' % (k.split(' (')[0].lower(), corta_pal(limpa_pd(re.sub(r'^- ', '', e)), 60))))
    ampl = next((v for k, v in sec.items() if k.startswith('4. Amplitude')), [])
    for r, l in enumerate([x for x in ampl if x.startswith('- ') or x.startswith('O tema aparece')][:5]):
        out.append((5.2 - 0.2 * r, 'PD amplitude (1 trecho por vídeo): ' + corta_pal(limpa_pd(l.lstrip('- ')), 55)))
    return out


def tema_busca_de(s):
    if s['tipo'] == 'verbete':
        return s['base'] or s['nome']
    if s['tipo'] == 'passagem':
        return s['tema_busca']
    if s['tipo'] == 'pd':
        return s['titulo']
    if s['tipo'] == 'tema':
        return s['titulo']
    return None


# ------------------------------------------------------------------ pool de mediadores (tesauro: T:, J:, P:, A:)
def _pool_padrao():
    return list(EST['pool']) == ['fichas', 'verbetes_jung', 'pd'] and list(EST['tesauros']) == ['temas', 'pd', 'jung']


def assinatura_pool():
    sig = [len(os.listdir(FICHAS))]
    sig += [max(os.path.getmtime(os.path.join(FICHAS, f)) for f in os.listdir(FICHAS) if f.endswith('.json'))]
    if 'verbetes_jung' in EST['pool'] or 'jung' in EST['tesauros']:
        vd = os.path.join(S.VAULT_TEORIA, 'Verbetes do corpus')
        mt, n = 0, 0
        for r, _d, fs in os.walk(S.trava(vd)):
            for f in fs:
                n += 1; mt = max(mt, os.path.getmtime(os.path.join(r, f)))
        sig += [n, mt]
    if 'pd' in EST['pool'] or 'pd' in EST['tesauros']:
        for t, a in S.PD_ARQ.items():
            if t in ('ideia', 'tese', 'conceito'):
                sig.append(os.path.getmtime(os.path.join(S.IA_PD, a)))
    sig.append(os.path.getmtime(os.path.join(L.VOCAB_DIR, 'temas.tsv')))
    if not _pool_padrao():
        sig.append(json.dumps({'pool': EST['pool'], 'tesauros': EST['tesauros']}, sort_keys=True))
        for p_ in EST['pool']:
            fn = S._funcao(p_)
            if fn:
                sig.append((p_, S.sha_da_lista(fn())))
    return sig


def construir_pool():
    os.makedirs(CACHE, exist_ok=True)
    pc = os.path.join(CACHE, 'c2_pool.pkl' if _pool_padrao() else 'c2_pool_%s.pkl' % LENTE_NOME)
    sig = assinatura_pool()
    if os.path.exists(pc):
        try:
            d = pickle.load(open(pc, 'rb'))
            if d['sig'] == sig:
                return d['docs']
        except Exception:
            pass
    docs = []
    pl = EST['pool']
    for fp in sorted(os.listdir(FICHAS)) if 'fichas' in pl else []:
        if not fp.endswith('.json'):
            continue
        f = json.load(io.open(os.path.join(FICHAS, fp), encoding='utf-8'))
        t, _, _ = termos_de(texto_abstrato(f), f.get('temas') or [], [a.get('slug') for a in f.get('autores') or [] if a.get('slug')])
        docs.append({'key': f['id'], 'tipo': 'ficha', 'titulo': f.get('em_uma_frase') or f['id'], 'termos': t})
    for (fam, nome), v in (todos_verbetes().items() if 'verbetes_jung' in pl else []):
        txt = nome + ' . ' + corta_pal(limpa_verbete(v['corpo']), 220)
        t, _, _ = termos_de(txt)
        docs.append({'key': 'verbete:%s:%s' % (fam, nome), 'tipo': 'verbete (%s)' % fam, 'titulo': nome, 'termos': t, 'base': v.get('base')})
    for tipo in ('ideia', 'tese', 'conceito') if 'pd' in pl else ():
        for iid, l in linhas_pd(tipo).items():
            txt = limpa_pd(l[2:])
            t, _, _ = termos_de(txt)
            docs.append({'key': 'pd-%s:%s' % (tipo, iid), 'tipo': 'PD ' + tipo, 'titulo': corta_pal(titulo_pd(l), 18), 'termos': t,
                         'resumo': corta_pal(txt, 40)})
    rot_lente = {'gc:norma': 'norma', 'gc:pd': 'pd da gestão', 'gc:dor': 'dor', 'obr:obra': 'obra'}
    for p_ in pl:
        if p_ in rot_lente:
            for x in S._funcao(p_)():
                t, _, _ = termos_de(x['titulo'])
                docs.append({'key': x['id'], 'tipo': rot_lente[p_], 'titulo': corta_pal(x['titulo'], 18), 'termos': t})
    pickle.dump({'sig': sig, 'docs': docs}, open(pc, 'wb'))
    return docs


def idf_de(docs):
    df = collections.Counter()
    for d in docs:
        df.update(d['termos'])
    n = float(len(docs))
    return {t: math.log((n + 1) / (c + 0.5)) for t, c in df.items()}, n


def peso(t, idf, n):
    w = idf.get(t, math.log(n + 1))
    return w * (2.0 if t[:2] in ('T:', 'J:', 'P:', 'A:') else 1.0)


def cos(a, b, idf, n):
    com = a & b
    if not com:
        return 0.0, com
    num = sum(peso(t, idf, n) ** 2 for t in com)
    da = sum(peso(t, idf, n) ** 2 for t in a)
    db = sum(peso(t, idf, n) ** 2 for t in b)
    return num / math.sqrt(da * db), com


def rotulo_termo(t, mapa_stems, rot_temas):
    if t.startswith('T:'):
        return 'tema «%s»' % rot_temas.get(t[2:], t[2:])
    if t.startswith('J:'):
        return 'conceito de Jung «%s»' % t[2:]
    if t.startswith('P:'):
        return 'nota do PD «%s»' % t[2:]
    if t.startswith('A:'):
        return 'autor %s' % t[2:]
    return mapa_stems.get(t, t)


# ------------------------------------------------------------------ ponte
def pmi_par(a, b, um, par, N):
    k = par.get((a, b)) or par.get((b, a)) or 0
    if not k or not um.get(a) or not um.get(b):
        return None, 0
    return math.log((k * N) / float(um[a] * um[b])), k


def bloco_b_lente(pilar):
    """bloco b das estrategias sem PMI de Jung: 3 linhas fixas (posicao_editorial) ou 1 (nenhuma). Notas altas: nao saem no corte."""
    perg = EST.get('pergunta') or ''
    if EST['nome'] == 'posicao_editorial':
        pos = (((LJ or {}).get('extras') or {}).get('posicao_editorial') or {}).get('valor') or ''
        return [(9.0, 'Pilar sorteado: %s' % (pilar or '(sem pilar no sorteio)')),
                (9.0, 'Posição editorial da lente: %s' % pos),
                (9.0, 'Pergunta da ponte: %s' % perg)]
    return [(9.0, 'Pergunta da ponte: %s' % perg)]


def ponte(sa, sb, pool, idf, n, pilar=None):
    """-> linhas [(nota, texto)] da PONTE"""
    _, rot = tesauro_temas()
    ta, sta, tga = termos_de(sa['texto'], sa['temas'], sa['autores'])
    tb, stb, tgb = termos_de(sb['texto'], sb['temas'], sb['autores'])
    mapa = dict(sta); mapa.update(stb)
    linhas = []
    # a) termos em comum
    comum = sorted(ta & tb, key=lambda t: -peso(t, idf, n))
    tags_c = [t for t in comum if t[:2] in ('T:', 'J:', 'P:', 'A:')]
    pal_c = [t for t in comum if t[:2] not in ('T:', 'J:', 'P:', 'A:')]
    linhas.append((9.0, 'Termos em comum pelo tesauro dos dois vaults: ' + (
        '; '.join(rotulo_termo(t, mapa, rot) for t in tags_c[:8]) or '(nenhum conceito ou tema canônico em comum)')))
    linhas.append((8.0, 'Palavras em comum (por peso): ' + (', '.join(rotulo_termo(t, mapa, rot) for t in pal_c[:12]) or '(nenhuma)')))
    # b) PMI do Jung (jung_pmi) ou a posicao editorial / pergunta da lente
    if EST['nome'] != 'jung_pmi':
        linhas += bloco_b_lente(pilar)
        ja = jb = None
    else:
        linhas += _bloco_b_jung(ta, tb)
    return _ponte_cd(sa, sb, pool, idf, n, ta, tb, mapa, rot, linhas)


def _bloco_b_jung(ta, tb):
    linhas = []
    um, par, N, _rx = lexico_jung()
    ja = sorted(t[2:] for t in ta if t.startswith('J:'))
    jb = sorted(t[2:] for t in tb if t.startswith('J:'))
    linhas.append((8.5, 'Conceitos de Jung tocados por A: %s | por B: %s' % (', '.join(ja) or '—', ', '.join(jb) or '—')))
    diretos = []
    for a in ja:
        for b in jb:
            if a != b:
                p, k = pmi_par(a, b, um, par, N)
                if p is not None:
                    diretos.append((p, a, b, k))
    for p, a, b, k in sorted(diretos, reverse=True)[:3]:
        linhas.append((8.0, 'Vizinhança no corpus de Jung (PMI por trecho): «%s» e «%s» andam juntos em %d trechos (PMI %.1f)' % (a, b, k, p)))
    if ja and jb:
        cand = []
        conj = set(ja) | set(jb)
        todos = {x for (x, y) in par} | {y for (x, y) in par}
        for x in todos - conj:
            ps = []
            for c in (ja[:], jb[:]):
                best = None
                for cc in c:
                    p, k = pmi_par(cc, x, um, par, N)
                    if p is not None and k >= 25 and (best is None or p > best[0]):
                        best = (p, cc, k)
                ps.append(best)
            if ps[0] and ps[1]:
                cand.append((min(ps[0][0], ps[1][0]), x, ps[0], ps[1]))
        for m, x, pa, pb in sorted(cand, reverse=True)[:3]:
            linhas.append((7.5, 'Conceito mediador no corpus de Jung: «%s» (liga «%s» PMI %.1f, %d trechos; e «%s» PMI %.1f, %d trechos; nota = a menor, %.1f)' % (
                x, pa[1], pa[0], pa[2], pb[1], pb[0], pb[2], m)))
    elif not (ja or jb):
        linhas.append((6.0, 'Sem conceito do léxico de Jung em nenhum dos dois lados: ponte pelo tesauro e pelas palavras, não pelo PMI.'))
    return linhas


def _ponte_cd(sa, sb, pool, idf, n, ta, tb, mapa, rot, linhas):
    # c) mediadores: 5 itens com sobreposição alta com A e com B (nota = a menor)
    chaves = {sa['id'], sb['id']}
    bases = {s.get('base') for s in (sa, sb) if s['tipo'] == 'verbete'}
    cands = []
    for d in pool:
        if d['key'] in chaves or (d.get('base') and d['base'] in bases):
            continue
        xa, ca = cos(ta, d['termos'], idf, n)
        xb, cb = cos(tb, d['termos'], idf, n)
        if xa > 0 and xb > 0:
            cands.append((min(xa, xb), xa, xb, d, ca & cb))
    cands.sort(key=lambda x: -x[0])
    vistos_t = set()
    escolhidos = []
    for c in cands:
        k = (c[3]['tipo'], c[3]['titulo'])
        if k in vistos_t:
            continue
        vistos_t.add(k); escolhidos.append(c)
        if len(escolhidos) == 5:
            break
    for r, (m, xa, xb, d, com) in enumerate(escolhidos):
        sh = sorted(com, key=lambda t: -peso(t, idf, n))[:5]
        extra = (' — ' + d['resumo']) if d.get('resumo') else ''
        linhas.append((6.8 - 0.3 * r, 'Mediador %d [%s] «%s»%s (nota %.2f = menor entre A %.2f e B %.2f; liga por: %s)' % (
            r + 1, d['tipo'], d['titulo'], extra, m, xa, xb, ', '.join(rotulo_termo(t, mapa, rot) for t in sh) or '—')))
    if not escolhidos:
        linhas.append((6.0, 'Mediadores: nenhum item com sobreposição com os dois lados (ponte fraca: considerar sem_ponte).'))
    # d) contraste das teses
    def tese_de(s):
        if s['tipo'] == 'ficha':
            f = s['ficha']
            vira = next((b for b in f.get('blocos') or [] if b.get('b') == 'VIRA'), None)
            return '%s%s' % (f.get('tese') or '', (' | vira no bloco VIRA a %s%% (%s)' % (round(vira.get('ini') or 0), corta_pal(vira.get('resumo') or '', 25))) if vira else
                             (' | virada: ' + corta_pal(f.get('virada') or '', 25) if f.get('virada') else ''))
        if s['tipo'] == 'pd':
            return corta_pal(limpa_pd(s['linha_pd'][2:]), 45)
        return corta_pal(s['texto'], 45)
    linhas.append((8.5, 'Contraste das teses. A: ' + corta_pal(tese_de(sa), 60)))
    linhas.append((8.5, 'Contraste das teses. B: ' + corta_pal(tese_de(sb), 60)))
    return linhas


# ------------------------------------------------------------------ material e formatos
RULES = [  # (regex sobre a linha do exige, tag)
    (r'trecho verbatim|verbatim', 'verbatim'),
    (r'contraponto', 'contraponto'),
    (r'cren[çc]a', 'crenca'),
    (r'3 ou mais itens|itens paralelos', 'itens'),
    (r'perguntas com resposta|gabarito', 'gabarito'),
    (r'objeto, imagem|outro domínio|analogia', 'objeto'),
    (r'personagem', 'personagem'),
    (r'caso concreto|exemplo concreto|cena com situa', 'caso'),
    (r'aplica[çc][ãa]o', 'aplicacao'),
    (r'tese escrita', 'tese'),
    (r'fonte|obra|autor|estudo|acervo', 'fonte'),
]
NOME_TAG = {'verbatim': 'trecho verbatim com fonte', 'contraponto': 'contraponto do acervo', 'crenca': 'crença comum',
            'itens': '3 ou mais itens paralelos', 'gabarito': '3 ou mais respostas com fonte', 'objeto': 'objeto de analogia',
            'personagem': 'personagem possível', 'caso': 'caso ou exemplo concreto', 'aplicacao': 'aplicação prática',
            'tese': 'tese', 'fonte': 'fonte identificável (autor, obra ou estudo)'}


def material(sementes, itens_pesq):
    """o que EXISTE de fato nas sementes e nos pacotes (tags)."""
    m = {}
    txt = ' '.join(t for _n, t in itens_pesq)
    for s in sementes:
        f = s.get('ficha')
        if f:
            blocos = [b.get('b') for b in f.get('blocos') or []]
            if f.get('autores') or f.get('obras'):
                m['fonte'] = 'ficha com autor/obra: ' + '; '.join(a.get('nome') or a.get('slug') for a in f.get('autores') or [])[:80]
            if f.get('crenca_contestada'):
                m['crenca'] = 'crença contestada na ficha: ' + corta_pal(f['crenca_contestada'], 14)
            if f.get('exemplo_central'):
                m['caso'] = 'exemplo central: ' + corta_pal(f['exemplo_central'], 12)
                m['objeto'] = m['caso']
            if f.get('tese'):
                m['tese'] = 'tese da ficha'
            if blocos.count('ITEM') >= 3:
                m['itens'] = '%d blocos ITEM na ficha' % blocos.count('ITEM')
            if any(b in blocos for b in ('PERS', 'ENCEN', 'CENA')):
                m['personagem'] = 'blocos PERS/ENCEN/CENA na ficha'
                m.setdefault('caso', m['personagem'])
            if 'APLIC' in blocos:
                m['aplicacao'] = 'bloco APLIC na ficha'
        if s['tipo'] in ('verbete', 'passagem'):
            m['tese'] = m.get('tese') or 'verbete/passagem de Jung'
    if re.search(r'trecho de Jung: \[CW', txt) or any(s['tipo'] == 'passagem' for s in sementes):
        m['verbatim'] = 'trecho de Jung com locus e verbatim (pacote do pesquisa.py)'
        m['fonte'] = m.get('fonte') or 'Jung com locus'
        m['gabarito'] = 'trechos de Jung com locus' if len(re.findall(r'trecho de Jung: \[CW', txt)) >= 3 else None
    obras = set(re.findall(r'outra obra: \[(CW[\d/]+|[^\]§ ]+)', txt))
    if len(obras) >= 3:
        m['itens'] = 'trechos em %d obras de Jung' % (len(obras) + 1)
    if 'contraponto/cautela' in txt:
        m['contraponto'] = 'contrapontos e cautelas nos trechos de Jung'
    for s in sementes:
        if s['tipo'] == 'norma':
            m['fonte'] = 'item de norma com ato e situação'
            m['verbatim'] = 'trecho do ato no item de norma'
        if s['tipo'] == 'pdgc':
            m['fonte'] = 'item do pd da gestão com vídeo e minuto'
            m['verbatim'] = 'trecho literal do item do pd da gestão'
        if s['tipo'] == 'obra':
            m['fonte'] = 'obra com menções no acervo'
        if s['tipo'] == 'pd':
            m['verbatim'] = 'item do PD com fonte e minuto'
            m['fonte'] = 'item do PD com fonte e minuto'
            if s['pd_tipo'] == 'tese' and 'contraponto:' in s['linha_pd']:
                m['contraponto'] = 'tese do PD com contraponto'
            if s['pd_tipo'] == 'tese':
                m['crenca'] = m.get('crenca') or 'contraponto da tese do PD = a crença'
    if 'PD dicas:' in txt:
        m['aplicacao'] = 'dicas do PD'
    if len(re.findall(r'PD (?:dicas|teses|citações|erros comuns):', txt)) >= 3:
        m['itens'] = m.get('itens') or 'itens do PD'
        m['gabarito'] = 'itens do PD com fonte e minuto'
    return {k: v for k, v in m.items() if v}


def compativeis(mat):
    fj = os.path.join(MAQ, 'formatos', 'formatos.json')
    if not os.path.exists(fj):
        return [(5.0, 'formatos.json não existe: pule a checagem de formato.')]
    F = json.load(io.open(fj, encoding='utf-8'))
    linhas = []
    for cod, v in F.items():
        e, c = v.get('escrito') or {}, v.get('calculado') or {}
        if not c.get('gera_maquina') or not e.get('exige'):
            continue
        ver, nao = [], []
        for ex in e['exige']:
            tag = next((t for rx, t in RULES if re.search(rx, ex, re.I)), None)
            (ver if tag else nao).append((tag, ex))
        tem = list(dict.fromkeys(NOME_TAG[t] for t, _ in ver if t in mat))
        falta = list(dict.fromkeys(NOME_TAG[t] for t, _ in ver if t not in mat))
        aviso = ' [AMOSTRA INSUFICIENTE]' if c.get('amostra') == 'insuficiente' else ''
        if c.get('amostra') == 'pequena':
            aviso = ' [amostra pequena]'
        sit = 'COMPATÍVEL' if not falta else 'FALTA ' + '; '.join(falta)
        nota = (7.5 if not falta else 5.5) - 0.3 * len(falta)
        linhas.append((nota, '%s (%s): %s%s. Razão mediana %s | alcance mediano %s (n=%s). Itens do `exige` que a escrita cumpre por si: %d.' % (
            cod, c.get('nome'), sit, aviso, c.get('razao_mediana'), c.get('alcance_mediano'), c.get('n'), len(nao))))
    return linhas


# ------------------------------------------------------------------ histórico (CTX-3) e NÃO USAR
def historico_linhas(linha):
    p = os.path.join(MAQ, 'historico_%s.jsonl' % linha)
    h = [json.loads(l) for l in io.open(p, encoding='utf-8') if l.strip()] if os.path.exists(p) else []
    h = h[-5:]
    if not h:
        return [(9.0, 'Sem peças anteriores da linha %s no histórico (maquina\\historico_%s.jsonl ainda não existe): sem aviso de dominância; o 1º roteiro abre o histórico.' % (linha, linha))]
    out = []
    for x in h:
        out.append((6.0, '%s [%s]: formato %s, forma central %s, abertura «%s», fecho «%s»' % (
            x.get('id'), x.get('status'), x.get('formato'), x.get('forma_central'), x.get('abertura_molde'), x.get('fecho_formula'))))
    for campo in ('formato', 'forma_central', 'abertura_molde', 'fecho_formula'):
        c = collections.Counter(x.get(campo) for x in h if x.get(campo))
        for v, n in c.items():
            if n >= 2:
                out.append((9.0, 'AVISO DE DOMINÂNCIA (CTX-3): %s «%s» em %d das últimas %d peças; com esta passaria de 2. Conferir se o contexto pede; repete com motivo, nunca por cota nem rodízio.' % (campo, v, n, len(h))))
    return out


def nao_usar(sementes, ta_tb, pool_fichas, idf, n):
    """ganchos e exemplos centrais das fichas de referência mais próximas (as sementes de ficha primeiro)."""
    linhas = []
    usados = set()
    cand = []
    for s in sementes:
        if s['tipo'] == 'ficha':
            cand.append((9.0, s['ficha'], 'semente'))
            usados.add(s['id'])
    prox = []
    for d in pool_fichas:
        if d['key'] in usados:
            continue
        x, _ = cos(ta_tb, d['termos'], idf, n)
        prox.append((x, d['key']))
    for x, k in sorted(prox, reverse=True)[:5]:
        cand.append((7.0 + min(x, 1), carregar_ficha(k), 'próxima %.2f' % x))
    for nota, f, rot in cand:
        fala = transcricao_de(f) if f.get('origem') == 'referencia' else ''
        gancho = corta_pal(f.get('gancho_fala') or '', 5)
        bl = f.get('blocos') or [{}]
        linhas.append((nota, '%s [%s] gancho de fala (até 5 palavras): «%s» · gancho de tela: %s · 1º bloco: %s %s · exemplo central: %s' % (
            f['id'], rot, gancho, corta_pal(f.get('gancho_tela') or '—', 8), bl[0].get('b'), sem_corrida_da_fala(corta_pal(bl[0].get('resumo') or '', 18), fala),
            sem_corrida_da_fala(corta_pal(f.get('exemplo_central') or '—', 12), fala))))
    return linhas


# ------------------------------------------------------------------ montagem, teto e corte
REGRAS = [
    'Estas são as regras desta peça (nunca cortadas do dossiê); as regras completas da linha vão no prompt de sistema.',
    '1. Comece pela PONTE: uma frase de leigo que une as duas sementes, ou {"sem_ponte": "<motivo>"} se não houver ponte honesta (ROT-6: se a ideia precisa deformar para caber, está errada).',
    '2. A tese nova não é a de A nem a de B. Formato: escolha entre os compatíveis da seção 3, com o motivo tirado do material que existe.',
    '3. Cada afirmação com fonte leva o id e o verbatim do pacote (Jung: locus; PD: fonte e minuto). Nada de citação sem fonte conferida (D5); sem fonte, paráfrase atribuída.',
    '4. Este dossiê traz só o ABSTRATO das fichas de referência (tese, esqueleto, resumos). Não há fala delas aqui e nada deve ser copiado ou parafraseado de perto; a seção 5 lista o que NÃO usar.',
    '5. Material público: não citar nome de professor nem caso clínico do PD; os itens do PD servem de substância, não de fala. Vício (CTX-3): o histórico da seção 4 só avisa; decida pelo contexto.',
]


def riscos_da_lente():
    rb = ((((LJ or {}).get('pontos') or {}).get('pesos_e_riscos') or {}).get('riscos_barrados')) or {}
    out = []
    for nome, c in rb.items():
        if not isinstance(c, dict):
            continue
        if c.get('estado') in ('pronto', 'proposto') and isinstance(c.get('valor'), dict) and c['valor'].get('regra'):
            out.append('%s (%s)' % (nome, c['valor']['regra']))
        elif c.get('proposta'):
            out.append('%s (%s)' % (nome, c['proposta']))
    return out


def regras_da_peca():
    tipo = EST.get('regras_do_dossie') or 'padrao'
    if tipo == 'padrao' or tipo not in ('gestao', 'gatoteca'):
        return REGRAS
    r = list(REGRAS)
    perg = EST.get('pergunta') or ''
    r[1] = ('1. Comece pela PONTE: responda à pergunta da lente ("%s") numa frase, ou {"sem_ponte": "<motivo>"} se não houver ponte '
            'honesta (ROT-6: se a ideia precisa deformar para caber, está errada).' % perg)
    if tipo == 'gestao':
        r[3] = ('3. Cada afirmação sobre norma leva o id do item de norma ou do pd da gestão, com a fonte (ato e artigo, ou vídeo e minuto). '
                'Nada de afirmação de norma sem item conferido (D5); sem fonte, não afirme.')
        r[5] = '5. Riscos barrados desta lente (a conferência barra): %s. Vício (CTX-3): o histórico da seção 4 só avisa; decida pelo contexto.' % (
            '; '.join(riscos_da_lente()) or '(a lente não lista)')
    else:
        r[3] = ('3. Cada afirmação sobre a obra leva o nome da obra e o id (obr-...) ou o Reel de que veio; sem fonte, paráfrase atribuída. '
                'Nada de citação sem fonte conferida (D5).')
        r[5] = '5. Spoiler: %s. Vício (CTX-3): o histórico da seção 4 só avisa; decida pelo contexto.' % (
            '; '.join(riscos_da_lente()) or 'a lente não fixa nível de spoiler: avise antes de contar o fim')
    return r


def secao_estrutura(pauta, lente):
    """## 6. ESTRUTURA SORTEADA (de _vicio_1712, escrita depois do montar(): fora do teto). Sem estrutura.json, vazio."""
    p = os.path.join(pauta, 'estrutura.json')
    if not os.path.exists(p):
        return '', None
    j = json.load(io.open(p, encoding='utf-8'))
    if isinstance(j, list):
        j = j[0] if j else {}
    est = j.get('estrutura') or {}
    if not est:
        return '', None
    out = ['', '## 6. ESTRUTURA SORTEADA (moldes do catálogo permitidos pela lente %s; a forma, não o tema)' % lente]
    for d, v in est.items():
        como = (j.get('como') or {}).get(d) or ''
        ex = (j.get('exemplo_reel') or {}).get(d) or ''
        out.append('- %s: **%s**%s%s' % (d, v, (' — ' + como) if como else '', (' (exemplo no acervo: %s)' % ex) if ex else ''))
    out.append('')
    return '\n'.join(out), est


def montar(secs, teto):
    """secs: lista de (titulo, [(nota, texto, fixo)]). Corta as linhas de menor nota até caber no teto (tokens = palavras x 1,3)."""
    def render(s):
        out = []
        for t, ls in s:
            out.append('## ' + t)
            out += [x[1] for x in ls]
            out.append('')
        return '\n'.join(out)
    def tokens(s):
        return int(len(render(s).split()) * 1.3)
    cortes = []
    cur = [(t, list(ls)) for t, ls in secs]
    while tokens(cur) > teto:
        pior = None
        for si, (t, ls) in enumerate(cur):
            for li, x in enumerate(ls):
                if x[2]:
                    continue
                if pior is None or (x[0], -li) < (pior[0], -pior[2]):
                    pior = (x[0], si, li)
        if pior is None:
            break
        _, si, li = pior
        cortes.append((cur[si][0], cur[si][1][li][0], corta_pal(cur[si][1][li][1], 12)))
        del cur[si][1][li]
    return render(cur), tokens(cur), cortes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pauta')
    ap.add_argument('--teto', type=int, default=TETO_PADRAO)
    ap.add_argument('--sem-pesquisa', action='store_true', help='pula pesquisa.py e pesquisa_pd.py (só para depurar)')
    a = ap.parse_args()
    t0 = time.time()
    sj = ler_sorteio(a.pauta)
    configurar_lente(sj['lente'])
    sem = [carregar_semente(it) for it in sj['itens'][:2]]
    if not sem:
        raise SystemExit('sorteio.json sem sementes')
    if len(sem) == 1:
        sem.append({'tipo': 'tema', 'id': 'tema-vazio', 'linhas': [], 'texto': '', 'temas': [], 'autores': [], 'titulo': ''})
    sa, sb = sem[0], sem[1]
    # pacotes dos vaults: pesq = [(semente 'A'|'B', nota, texto)]
    pesq = []
    if not a.sem_pesquisa:
        for rot, s, outro in (('A', sa, sb), ('B', sb, sa)):
            q = tema_busca_de(s)
            if not q:
                continue
            if s['tipo'] in ('verbete', 'passagem', 'tema') and 'jung' in EST['pesquisa']:
                pesq += [(rot, n_, t) for n_, t in itens_jung(pesquisa_jung(q), rot)]
                if outro['tipo'] == 'ficha' and outro['temas']:
                    _, rt = tesauro_temas()
                    qb = '%s %s' % (q, rt.get(outro['temas'][0], outro['temas'][0]))
                    pesq += [(rot, n_ - 1.0, t.replace('trecho de Jung', 'trecho de Jung (busca da ponte «%s»)' % qb))
                             for n_, t in itens_jung(pesquisa_jung(qb, rapido=True), rot)[:6] if 'trecho de Jung' in t]
            elif s['tipo'] == 'pd' and 'pd' in EST['pesquisa']:
                pesq += [(rot, n_, t) for n_, t in itens_pd(pesquisa_pd(q))]
    # pool e ponte
    pool = construir_pool()
    idf, n = idf_de(pool)
    lp = ponte(sa, sb, pool, idf, n, ((sj.get('pilar') or {}).get('nome') if isinstance(sj.get('pilar'), dict) else sj.get('pilar')))
    mat = material(sem, [(n_, t) for _r, n_, t in pesq])
    lf = compativeis(mat)
    lh = historico_linhas(sj['linha'])
    ta_tb, _, _ = termos_de(sa['texto'] + ' . ' + sb['texto'], sa['temas'] + sb['temas'], sa['autores'] + sb['autores'])
    ln = nao_usar(sem, ta_tb, [d for d in pool if d['tipo'] == 'ficha'], idf, n)
    # seções
    sec1 = []
    for rot, s in (('A', sa), ('B', sb)):
        for i, l in enumerate(s['linhas']):
            sec1.append((10.0 if i == 0 else 9.5, ('### Semente %s: ' % rot if i == 0 else '') + l, i <= 1 or s['tipo'] == 'tema'))
        sec1 += [(n_, t, False) for r_, n_, t in pesq if r_ == rot]
    for it in sj['itens'][2:]:
        if str(it.get('id', '')).startswith('gc-data:'):
            d = next((x for x in S._gc_data() if x['id'] == it['id']), None)
            if d:
                sec1.append((9.0, 'Gancho de calendário: %s (%s; próxima ocorrência %s)' % (
                    d['titulo'], d['campos'].get('quando'), d['campos'].get('proxima') or '—'), False))
    secs = [
        ('0. REGRAS DA PEÇA', [(10.0, r, True) for r in regras_da_peca()]),
        ('1. SEMENTES (linha %s, sorteio %s, receita %s)' % (sj['linha'], sj['sorteio_id'], sj.get('receita') or '—'), sec1),
        ('2. PONTE (tesauro e PMI; sem vetores nesta prova)' if EST['nome'] == 'jung_pmi' else
         '2. PONTE (tesauro e %s da lente; sem vetores nesta prova)' % ('posição editorial' if EST['nome'] == 'posicao_editorial' else 'pergunta'),
         [(x, t, False) for x, t in lp]),
        ('3. MATERIAL PARA O FORMATO (o que existe de fato e os formatos compatíveis pelo `exige`)',
         [(8.0, 'Existe: ' + '; '.join('%s [%s]' % (NOME_TAG[k], v) for k, v in mat.items()), False)] + [(x, t, False) for x, t in lf]),
        ('4. HISTÓRICO CTX-3 (últimas 5 peças da linha %s)' % sj['linha'], [(x, t, False) for x, t in lh]),
        ('5. NÃO USAR (ganchos e exemplos centrais das referências mais próximas)', [(x, t, False) for x, t in ln]),
    ]
    txt, tok, cortes = montar(secs, a.teto)
    # sementes de ficha: a linha de seed 'ficha' deve ter vindo inteira
    sec6, est6 = secao_estrutura(a.pauta, sj['lente'])
    io.open(os.path.join(a.pauta, 'dossie.md'), 'w', encoding='utf-8').write(
        '# Dossiê da pauta %s\n\n%s%s' % (os.path.basename(os.path.normpath(a.pauta)), txt, sec6))
    meta = {'pauta': a.pauta, 'sorteio_id': sj['sorteio_id'], 'linha': sj['linha'], 'sementes': [s['id'] for s in sem],
            'tokens_estimados': tok, 'teto': a.teto, 'linhas_cortadas': len(cortes), 'cortes': cortes[:40],
            'material': list(mat), 'segundos': round(time.time() - t0, 1)}
    if est6:
        meta['estrutura'] = est6
    json.dump(meta, io.open(os.path.join(a.pauta, 'dossie_meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('dossie.md: ~%d tokens (teto %d), %d linhas cortadas, %.1f s' % (tok, a.teto, len(cortes), time.time() - t0))


if __name__ == '__main__':
    main()

# -*- coding: utf-8 -*-
"""Sorteio comum aos dois vaults (plano §4, ordem A3). Uniforme, secrets.SystemRandom, log auditavel.

Uso:
  sortear.py um <col>                      sortear.py par <colA> <colB>      sortear.py par <col>
  sortear.py tema "<texto>" <col>          sortear.py lote N <receita>
  sortear.py --tamanhos                    sortear.py --conferir <sorteio_id>
  sortear.py --trava-teste <caminho>
Opcoes: --abordagem <slug> (filtra fichas)  --log <arquivo> (padrao maquina\\sorteios.tsv)  --peso <campo>  --de-novo <sorteio_id>  --saida <arquivo.json>
Colecao pode ser uniao: pd:ideia|pd:tese|pd:conceito
Receitas: raposa allos conversa jung-par passagem
Lente (O5 degrau 3): --lente <nome> le acervo\\lentes\\<nome>\\lente.json: receitas, colecoes permitidas (lastro.colecoes_do_sorteio) e trava
do vault Teoria quando a lente nao usa Jung. Sem --lente, tudo como antes. Filtro de colecao na spec: <col>@pilar=<nome>
(so itens com o pilar em campos.pilares); gc:pilar@elegivel (pilares com 1 dor e 1 item de lastro). Modo ligado (receita da lente
gestao-clinica): pilar pelo peso, dor e lastro do mesmo pilar, data do calendario se estiver na janela. --hoje AAAA-MM-DD fixa o dia.
"""
import sys, os, io, re, glob, json, hashlib, secrets, datetime, argparse, sqlite3
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lente_lib as LL   # noqa: E402
RAIZ = os.path.dirname(AQUI)                       # ...\maquina
REELS = os.path.dirname(RAIZ)                      # ...\referencias_reels
DADOS = os.path.join(REELS, 'dados')
FICHAS = os.path.join(RAIZ, 'fichas')
LOG_PADRAO = os.path.join(RAIZ, 'sorteios.tsv')
NAV = r'C:\Users\gabri\_PASSADAS_CONCEITO_HEURISTICA\navegacao'
SEPARADO = r'C:\Users\gabri\_PASSADAS_CONCEITO_HEURISTICA\separado'
VAULT_TEORIA = r'G:\Meu Drive\Obsidian\Teoria'
VAULT_PD = r'G:\Meu Drive\Obsidian\Prática deliberada'
IA_PD = os.path.join(VAULT_PD, '00 - Para a IA')
PROIBIDA = 'perguntas do gabriel'
ABORDAGEM = None                                   # filtro --abordagem <slug> (so vale para colecoes de fichas)
COLS_LOG9 = ['data_hora', 'sorteio_id', 'colecao', 'filtro', 'tamanho', 'posicao', 'id', 'titulo', 'sha256']
COLS_LOG = COLS_LOG9 + ['marca']   # marca vazia = valido; 'descartado: erro tecnico' = sorteio feito mas a tentativa falhou (continua no log)

RECEITAS = {
    'raposa': ('par', ['ref', 'jung:verbete']),
    'allos': ('par', ['ref', 'pd:ideia|pd:tese|pd:conceito']),
    'conversa': ('par', ['ref']),
    'jung-par': ('par', ['jung:verbete']),
    'passagem': ('par', ['jung:passagem', 'ref']),
}
FAMILIAS_VERBETE = ['conceito', 'simbolo', 'tema-clinico', 'heuristica', 'tensao', 'cotejo']
AVISOS = []
LENTE = None          # lente ativa (carregar_lente); None = comportamento de sempre
EXTRA_TRAVA = []      # pastas que a lente ativa nao usa (vault Teoria e navegacao, se a lente nao usa Jung)
HOJE = None           # datetime.date; None = hoje (so o --hoje muda)
GC = os.path.join(REELS, 'acervo', 'lastro', 'gestao-clinica')
OBRAS = os.path.join(REELS, 'acervo', 'obras')
SQLITE = os.path.join(REELS, 'acervo', 'acervo.sqlite')


def trava(caminho):
    """Recusa, antes de ler, qualquer caminho que passe pela pasta proibida do vault Teoria (e, com uma lente que
    nao usa Jung, qualquer caminho do vault Teoria e da navegacao de Jung)."""
    n = os.path.normpath(str(caminho))
    if PROIBIDA in n.lower().replace('\\', '/'):
        raise PermissionError('CAMINHO RECUSADO (pasta proibida do vault Teoria): %s' % caminho)
    c = os.path.normcase(n)
    for pasta in EXTRA_TRAVA:
        p = os.path.normcase(os.path.normpath(pasta))
        if c == p or c.startswith(p + os.sep):
            raise PermissionError('CAMINHO RECUSADO (a lente %s nao usa Jung nem o vault Teoria): %s' % (LENTE['nome'], caminho))
    return caminho


def abrir(caminho, enc='utf-8'):
    return io.open(trava(caminho), encoding=enc, newline=None)


def aviso(msg):
    AVISOS.append(msg)
    print('AVISO: ' + msg, file=sys.stderr)


# ---------------------------------------------------------------- colecoes
# cada colecao devolve lista de dicts {id, titulo, peso(dict de campos numericos)} ordenada por id

def _verbetes(familias):
    trava(VAULT_TEORIA)
    if NAV not in sys.path:
        sys.path.insert(0, NAV)
    import verbetes
    trava(verbetes.DIR)
    out = []
    for v in verbetes.listar(familias):
        trava(v['caminho'])
        out.append({'id': '%s:%s' % (v['familia'], v['nome']), 'titulo': v['nome'], 'campos': {'palavras': v['palavras']}})
    return out


def _linhas_tsv(caminho):
    with abrir(caminho) as f:
        cab = f.readline().rstrip('\n').split('\t')
        for l in f:
            l = l.rstrip('\n').split('\t')
            if len(l) < len(cab):
                l += [''] * (len(cab) - len(l))
            yield dict(zip(cab, l))


def _bancos():
    trava(SEPARADO)
    arqs = []
    for pas in sorted(os.listdir(SEPARADO)):
        if not pas.startswith('PASSADA_'):
            continue
        d = os.path.join(SEPARADO, pas)
        for a in sorted(os.listdir(d)):
            if a.endswith('.tsv') and '_por_tema' not in a:
                arqs.append(os.path.join(d, a))
    return arqs


def _passagem():
    vistos, out = set(), []
    for a in _bancos():
        for r in _linhas_tsv(a):
            try:
                est = int(r.get('estrelas') or 0)
            except ValueError:
                est = 0
            if r.get('voz', '').strip().upper() != 'JUNG' or est < 2 or r.get('dup_de', '').strip():
                continue
            if r['id'] in vistos:
                continue
            vistos.add(r['id'])
            out.append({'id': r['id'], 'titulo': r.get('titulo', ''), 'campos': {'estrelas': est}})
    return out


def _obra():
    cont = {}
    for a in _bancos():
        for r in _linhas_tsv(a):
            o = r.get('obra', '').strip()
            if o:
                cont[o] = cont.get(o, 0) + 1
    return [{'id': 'obra:' + o, 'titulo': o, 'campos': {'candidatos': n}} for o, n in cont.items()]


def _tese():
    d = trava(os.path.join(VAULT_TEORIA, 'Teses'))
    return [{'id': 'tese:' + n, 'titulo': n, 'campos': {}} for n in os.listdir(d)
            if os.path.isdir(os.path.join(d, n)) and PROIBIDA not in n.lower()]


PD_ARQ = {'ideia': 'Índice - Ideias de conteúdo.md', 'tese': 'Índice - Teses.md', 'conceito': 'Glossário de conceitos.md',
          'dica': 'Índice - Dicas clínicas.md', 'citacao': 'Índice - Citações.md'}


def _pd(tipo):
    f = os.path.join(IA_PD, PD_ARQ[tipo])
    out, vistos = [], set()
    with abrir(f) as fh:
        for i, l in enumerate(fh.read().split('\n'), 1):
            if not l.startswith('- '):
                continue
            partes = l[2:].split(' · ')
            iid = ''
            for p in partes[1:]:
                m = re.match(r'^id:\s*(.*)$', p.strip())
                if m:
                    iid = m.group(1).strip()
            if not iid:
                iid = 'L%d' % i          # linha sem id: usa a linha do arquivo (estavel enquanto o indice nao mudar)
            if iid in vistos:
                continue
            vistos.add(iid)
            out.append({'id': 'pd-%s:%s' % (tipo, iid), 'titulo': re.sub(r'\s+', ' ', partes[0])[:120], 'campos': {}})
    return out


def _fichas(origem):
    out = []
    for f in sorted(glob.glob(os.path.join(FICHAS, '*.json'))):
        try:
            j = json.load(io.open(f, encoding='utf-8'))
        except Exception:
            continue
        if j.get('origem') == origem and (not ABORDAGEM or ABORDAGEM in (j.get('abordagens') or [])):
            out.append({'id': str(j.get('id') or os.path.basename(f)[:-5]),
                        'titulo': str(j.get('titulo') or j.get('em_uma_frase') or j.get('tese') or '')[:120], 'campos': {}})
    return out


def _ref():
    fichas = _fichas('referencia')
    if fichas:
        return fichas
    if ABORDAGEM:
        aviso('filtro --abordagem %s: ainda nao ha fichas de referencia (so a Onda B as cria): populacao 0' % ABORDAGEM)
        return []
    out = []
    for f in sorted(glob.glob(os.path.join(DADOS, '*.jsonl'))):
        for l in io.open(f, encoding='utf-8'):
            l = l.strip()
            if not l:
                continue
            j = json.loads(l)
            t = j.get('transcricao') or ''
            if len(t.split()) < 40:
                continue
            tit = (j.get('legenda_post') or t).strip().split('\n')[0][:120]
            out.append({'id': 'ref-%s-%s' % (j['perfil'], j['codigo']), 'titulo': tit,
                        'campos': {'visualizacoes': j.get('visualizacoes') or 0, 'curtidas': j.get('curtidas') or 0}})
    return out


def _vazia(nome, origem=None):
    def f():
        r = _fichas(origem) if origem else []
        if not r:
            aviso('colecao "%s" ainda vazia (so existe a partir da Onda B): populacao 0' % nome)
        return r
    return f


def _abordagem():
    """Abordagens que aparecem em fichas ja fichadas (campo abordagens). Vazia, com aviso, ate a Onda B."""
    rot, vistos = {}, {}
    p = os.path.join(RAIZ, 'vocab', 'abordagens.tsv')
    if os.path.exists(p):
        for l in io.open(p, encoding='utf-8').read().split('\n')[1:]:
            c = l.split('\t')
            if len(c) > 1 and c[0]:
                rot[c[0]] = c[1]
    for f in sorted(glob.glob(os.path.join(FICHAS, '*.json'))):
        try:
            j = json.load(io.open(f, encoding='utf-8'))
        except Exception:
            continue
        for a in j.get('abordagens') or []:
            vistos[a] = rot.get(a, a)
    if not vistos:
        aviso('colecao "abordagem" ainda vazia (so existe a partir da Onda B): populacao 0')
    return [{'id': 'abordagem:' + a, 'titulo': t, 'campos': {}} for a, t in sorted(vistos.items())]


COLECOES = {
    'ref': _ref,
    'proprio': _vazia('proprio', 'proprio'),
    'gerado': _vazia('gerado', 'gerado'),
    'tema': _vazia('tema'), 'abordagem': _abordagem, 'autor': _vazia('autor'), 'obra': _vazia('obra'), 'gancho': _vazia('gancho'),
    'jung:verbete': lambda: _verbetes(FAMILIAS_VERBETE),
    'jung:passagem': _passagem, 'jung:obra': _obra, 'jung:tese': _tese,
}
for _f in FAMILIAS_VERBETE:
    COLECOES['jung:' + _f] = (lambda f=_f: _verbetes([f]))
for _t in PD_ARQ:
    COLECOES['pd:' + _t] = (lambda t=_t: _pd(t))


# ---------------------------------------------------------------- colecoes que so existem com uma lente (O5 degrau 3)
# Nao entram em COLECOES: sem --lente elas nao existem (e --tamanhos continua como era).
_MEMO = {}


def memo(f):
    def g():
        if f.__name__ not in _MEMO:
            _MEMO[f.__name__] = f()
        return _MEMO[f.__name__]
    g.__name__ = f.__name__
    return g


def _lj():
    return LENTE['lj']


def _mapa_pilares():
    """id -> lista de pilares, de lastro\\gestao-clinica\\pilares_mapa.tsv (tudo proposto; vazio = sem pilar)."""
    mp = {}
    for r in _linhas_tsv(os.path.join(GC, 'pilares_mapa.tsv')):
        mp[r['id']] = [x for x in r.get('pilares', '').split('|') if x]
    return mp


@memo
def _gc_pilar():
    pesos = _lj()['pontos']['pesos_e_riscos']['pesos_de_pilar']
    out = []
    for nome, c in pesos.items():
        if isinstance(c, dict) and 'estado' in c and isinstance(c.get('valor'), (int, float)):
            out.append({'id': 'gc-pilar:' + nome, 'titulo': nome, 'campos': {'peso': c['valor']}})
    return out


@memo
def _gc_dor():
    mp = _mapa_pilares()
    fora = LL.campo(_lj(), 'lastro', 'dores')
    fora = set((fora or {}).get('fora_ate_aprovar') or [])
    out, vistos = [], set()
    for nome_arq in ('dores.jsonl', 'dores_manual.jsonl'):
        p = os.path.join(GC, nome_arq)
        if not os.path.exists(p):
            continue
        with io.open(trava(p), encoding='utf-8-sig') as f:
            for l in f:
                l = l.strip()
                if not l or l.startswith('#'):
                    continue
                j = json.loads(l)
                if j.get('estado') not in ('r2', 'r2_sem_palavras', 'manual') or j['id'] in fora or j['id'] in vistos:
                    continue
                vistos.add(j['id'])
                iid = 'gc-dor:' + j['id']
                out.append({'id': iid, 'titulo': j.get('nome', j['id']),
                            'campos': {'pilares': mp.get(iid, []), 'a_quem': j.get('a_quem') or [],
                                       'n_reels': j.get('n_reels'), 'n_perfis': j.get('n_perfis')}})
    return out


@memo
def _gc_norma():
    mp = _mapa_pilares()
    out = []
    with abrir(os.path.join(GC, 'norma', 'INDICE.md')) as f:
        for l in f:
            m = re.match(r'^\| (\d+\.\d+) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|', l)
            if m:
                iid = 'gc-norma:' + m.group(1)
                out.append({'id': iid, 'titulo': m.group(2).strip(),
                            'campos': {'pilares': mp.get(iid, []), 'arquivo': m.group(3).strip(), 'situacao': m.group(4).strip()}})
    return out


@memo
def _gc_pd():
    mp = _mapa_pilares()
    fora = LL.campo(_lj(), 'lastro', 'itens_pd_fora')
    nums = set()
    for x in (fora or {}).get('fora') or []:
        m = re.search(r'(\d+)', str(x))
        if m:
            nums.add(int(m.group(1)))
    out = []
    with abrir(os.path.join(GC, 'pd_conferido.md')) as f:
        for l in f:
            m = re.match(r'^## Item (\d+)\. (.*)$', l.rstrip())
            if m and int(m.group(1)) not in nums:
                iid = 'gc-pd:item%s' % m.group(1)
                out.append({'id': iid, 'titulo': m.group(2).strip()[:120], 'campos': {'pilares': mp.get(iid, [])}})
    return out


MESES = {'janeiro': 1, 'fevereiro': 2, 'marco': 3, 'março': 3, 'abril': 4, 'maio': 5, 'junho': 6, 'julho': 7,
         'agosto': 8, 'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12}


def hoje():
    return HOJE or datetime.date.today()


def proxima_data(texto):
    """'1º de julho (todo ano)' -> proxima ocorrencia; 'Janeiro (todo ano)' -> dia 1 do mes (ou hoje, se ja no mes);
    com ano escrito (2026) vale o ano e, se passou, fica sem data. Devolve date ou None."""
    t = texto.lower()
    h = hoje()
    m = re.search(r'(\d{1,2})\s*[º°o]?\s+de\s+([a-zç]+)', t)
    dia, mes = None, None
    if m and m.group(2) in MESES:
        dia, mes = int(m.group(1)), MESES[m.group(2)]
    else:
        m = re.match(r'^\s*([a-zç]+)\b', t)
        if m and m.group(1) in MESES:
            dia, mes = 1, MESES[m.group(1)]
            if h.month == mes:
                return h
    if mes is None:
        return None
    ano = re.search(r'\b(20\d\d)\b', t)
    try:
        if ano:
            d = datetime.date(int(ano.group(1)), mes, dia)
            return d if d >= h else None
        d = datetime.date(h.year, mes, dia)
        return d if d >= h else datetime.date(h.year + 1, mes, dia)
    except ValueError:
        return None


@memo
def _gc_data():
    out = []
    for n, r in enumerate(_linhas_tsv(os.path.join(GC, 'calendario.tsv')), 2):
        d = proxima_data(r.get('data_ou_periodo', ''))
        if d is None:
            aviso('calendario linha %d ("%s"): sem data futura que o script leia; fica sem data' % (n, r.get('data_ou_periodo', '')[:50]))
        out.append({'id': 'gc-data:L%d' % n, 'titulo': r.get('evento', ''),
                    'campos': {'proxima': d.isoformat() if d else '', 'quando': r.get('data_ou_periodo', '')}})
    return out


@memo
def _obr_obra():
    out = []
    with io.open(os.path.join(OBRAS, 'vocabulario.jsonl'), encoding='utf-8') as f:
        for l in f:
            if not l.strip():
                continue
            j = json.loads(l)
            c = j.get('campos') or {}
            if c.get('tipo') == 'obra' and (c.get('reels') or 0) >= 2:
                out.append({'id': j['id'], 'titulo': j.get('nome', ''), 'campos': {'mencoes': c.get('mencoes'), 'reels': c.get('reels')}})
    return out


@memo
def _gat_reel_obra():
    con = sqlite3.connect('file:%s?mode=ro' % SQLITE.replace('\\', '/'), uri=True)
    try:
        cods = {r[0] for r in con.execute("select codigo from valor where faceta='natureza_v1' and valor='obra' and corrente=1")}
    finally:
        con.close()
    out = []
    for f in sorted(glob.glob(os.path.join(FICHAS, '*.json'))):
        try:
            j = json.load(io.open(f, encoding='utf-8'))
        except Exception:
            continue
        if j.get('codigo') in cods:
            out.append({'id': str(j.get('id') or os.path.basename(f)[:-5]),
                        'titulo': str(j.get('titulo') or j.get('em_uma_frase') or j.get('tese') or '')[:120], 'campos': {}})
    return out


COLECOES_LENTE = {'gc:pilar': _gc_pilar, 'gc:dor': _gc_dor, 'gc:norma': _gc_norma, 'gc:pd': _gc_pd, 'gc:data': _gc_data,
                  'obr:obra': _obr_obra, 'gat:reel-obra': _gat_reel_obra}


def _elegiveis():
    """pilares com ao menos 1 dor e 1 item de lastro (norma ou pd) no mapa."""
    com_dor = {p for it in _gc_dor() for p in it['campos']['pilares']}
    com_lastro = {p for it in _gc_norma() + _gc_pd() for p in it['campos']['pilares']}
    return com_dor & com_lastro


def _passa(it, filt):
    k, _, v = filt.partition('=')
    if k == 'pilar':
        return v in (it['campos'].get('pilares') or [])
    if k == 'elegivel':
        return it['titulo'] in _elegiveis()
    raise SystemExit('filtro de colecao desconhecido: @%s (valem @pilar=<nome> e @elegivel)' % filt)


def _funcao(nome):
    if nome in COLECOES:
        return COLECOES[nome]
    if LENTE is not None and nome in COLECOES_LENTE:
        return COLECOES_LENTE[nome]
    return None


def carregar_lente(nome):
    """Liga a lente: receitas, colecoes permitidas e trava. Para raposa e allos a receita lida tem de ser igual a de RECEITAS."""
    global LENTE, EXTRA_TRAVA
    LL.validar_nome(nome)
    lj = LL.ler_json(nome)
    if lj is None:
        raise SystemExit('lente "%s" nao tem lente.json (o sortear.py --lente precisa dele)' % nome)
    perm = LL.campo(lj, 'lastro', 'colecoes_do_sorteio')
    if not isinstance(perm, list) or not perm:
        raise SystemExit('lente "%s": falta lastro.colecoes_do_sorteio (pronto ou proposto, com valor lista)' % nome)
    rec = LL.campo(lj, 'receitas_de_sorteio', 'receita')
    if not isinstance(rec, dict) or not rec.get('nome') or rec.get('modo') not in ('par', 'um', 'ligado'):
        raise SystemExit('lente "%s": receitas_de_sorteio.receita sem nome e modo legiveis' % nome)
    receitas = {}
    if rec['modo'] == 'ligado':
        receitas[rec['nome']] = ('ligado', [rec])
    else:
        receitas[rec['nome']] = (rec['modo'], list(rec.get('colecoes') or []))
    outras = LL.campo(lj, 'receitas_de_sorteio', 'outras') or {}
    for n, v in outras.items():
        receitas[n] = (v['modo'], list(v['colecoes']))
    if nome in LL.ANTIGAS:
        for n, v in receitas.items():
            if RECEITAS.get(n) != (v[0], v[1]):
                raise SystemExit('lente "%s": a receita "%s" da lente (%s) difere da de RECEITAS no codigo (%s)' % (nome, n, v, RECEITAS.get(n)))
    est = LL.campo(lj, 'ponte_entre_sementes', 'estrategia') or {}
    tesauros = est.get('tesauros') or []
    usa_jung = 'jung' in tesauros or any(c.startswith('jung:') for c in perm)
    LENTE = {'nome': nome, 'lj': lj, 'colecoes': list(perm), 'receitas': receitas, 'usa_jung': usa_jung}
    EXTRA_TRAVA = [] if usa_jung else [VAULT_TEORIA, NAV]
    _MEMO.clear()
    return LENTE


def receitas_ativas():
    return LENTE['receitas'] if LENTE else RECEITAS


def populacao(spec):
    """spec = 'a' ou 'a|b|c' (uniao); cada parte aceita filtro '@pilar=<nome>' ou '@elegivel'. Devolve lista ordenada por id,
    sem repeticao. Com lente ativa, so as colecoes de lastro.colecoes_do_sorteio."""
    itens, vistos = [], set()
    for parte in spec.split('|'):
        nome, _, filt = parte.partition('@')
        if LENTE is not None and nome not in LENTE['colecoes']:
            raise SystemExit('colecao "%s" fora do lastro da lente %s (validas: %s)' % (nome, LENTE['nome'], ', '.join(sorted(LENTE['colecoes']))))
        fn = _funcao(nome)
        if fn is None:
            raise SystemExit('colecao desconhecida: %s (validas: %s)' % (nome, ', '.join(sorted(COLECOES))))
        for it in fn():
            if filt and not _passa(it, filt):
                continue
            if it['id'] not in vistos:
                vistos.add(it['id'])
                itens.append(it)
    itens.sort(key=lambda x: x['id'])
    return itens


def pasta_snap(log):
    return os.path.join(os.path.dirname(os.path.abspath(log)), 'sorteios_populacoes')


def guardar_snap(log, spec, itens, sha):
    """Instantaneo da lista ordenada de ids (colecoes vivas, como ref, crescem; o instantaneo prova o sorteio depois)."""
    d = pasta_snap(log)
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, sha + '.txt')
    if not os.path.exists(f):
        with io.open(f, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('\n'.join(i['id'] for i in itens))


def sha_da_lista(itens):
    return hashlib.sha256('\n'.join(i['id'] for i in itens).encode('utf-8')).hexdigest()


# ---------------------------------------------------------------- sorteio e log
RNG = secrets.SystemRandom()


def escolher(itens, peso=None, n=1):
    """n itens distintos, uniforme (ou ponderado por campo explicito). Devolve posicoes 1-based na lista ordenada."""
    pos = []
    disponiveis = list(range(len(itens)))
    for _ in range(n):
        if not disponiveis:
            break
        if peso:
            ws = [max(float(itens[i]['campos'].get(peso, 0) or 0), 0.0) for i in disponiveis]
            tot = sum(ws)
            if tot <= 0:
                raise SystemExit('peso "%s" sem valor positivo nesta colecao' % peso)
            x = RNG.random() * tot
            ac = 0.0
            esc = disponiveis[-1]
            for i, w in zip(disponiveis, ws):
                ac += w
                if x < ac:
                    esc = i
                    break
        else:
            esc = disponiveis[RNG.randrange(len(disponiveis))]
        disponiveis.remove(esc)
        pos.append(esc + 1)
    return pos


def novo_id():
    return datetime.datetime.now().strftime('%Y%m%d-%H%M%S-') + secrets.token_hex(2)


def ler_log(log):
    if not os.path.exists(log):
        return []
    rows = []
    with io.open(log, encoding='utf-8') as f:
        f.readline()
        for l in f:
            p = l.rstrip('\n').split('\t')
            if len(p) == len(COLS_LOG9):   # linha antiga, sem a coluna marca
                p.append('')
            if len(p) == len(COLS_LOG):
                rows.append(dict(zip(COLS_LOG, p)))
    return rows


def gravar_log(log, linhas):
    novo = not os.path.exists(log)
    with io.open(log, 'a', encoding='utf-8', newline='\n') as f:
        if novo:
            f.write('\t'.join(COLS_LOG) + '\n')
        for r in linhas:
            f.write('\t'.join(str(r.get(c, '')).replace('\t', ' ').replace('\n', ' ') for c in COLS_LOG) + '\n')


def sortear(modo, args, log, peso=None, de_novo=None, sid=None, grava=True, histórico=None):
    """modo: um | par | tema. Devolve dict com o sorteio e grava no log."""
    sid = sid or novo_id()
    SEM = object()
    linhas, saida, topo = [], [], {}
    agora = datetime.datetime.now().isoformat(timespec='seconds')

    def filtro_de(pw):
        f = 'uniforme' if not pw else 'peso=' + pw
        if ABORDAGEM:
            f += ';abordagem=' + ABORDAGEM
        if de_novo:
            f += ';de-novo-de=' + de_novo
        if LENTE:
            f += ';lente=' + LENTE['nome']
        return f

    def tirar(spec, n=1, rotulo=None, peso_c=SEM, na_saida=True):
        """peso_c: peso proprio desta chamada (o --peso global nao muda); na_saida=False so grava no log."""
        pw = peso if peso_c is SEM else peso_c
        pop = populacao(spec)
        if not pop:
            raise LookupError('populacao 0 em "%s" (colecao vazia)' % spec)
        sha = sha_da_lista(pop)
        if grava:
            guardar_snap(log, spec, pop, sha)
        if n > len(pop):
            raise LookupError('colecao "%s" tem so %d itens' % (spec, len(pop)))
        esc = []
        for p in escolher(pop, pw, n):
            it = pop[p - 1]
            esc.append(it)
            linhas.append({'data_hora': agora, 'sorteio_id': sid, 'colecao': spec, 'filtro': filtro_de(pw), 'tamanho': len(pop),
                           'posicao': p, 'id': it['id'], 'titulo': it['titulo'], 'sha256': sha})
            if na_saida:
                saida.append({'colecao': spec, 'tamanho': len(pop), 'posicao': p, 'id': it['id'], 'titulo': it['titulo']})
        return esc

    if modo == 'um':
        tirar(args[0])
    elif modo == 'par':
        if len(args) == 1:
            tirar(args[0], 2)
        else:
            tirar(args[0]); tirar(args[1])
    elif modo == 'tema':
        texto, col = args
        sha = hashlib.sha256(texto.encode('utf-8')).hexdigest()
        linhas.append({'data_hora': agora, 'sorteio_id': sid, 'colecao': 'tema-dele', 'filtro': 'fixado-por-ele', 'tamanho': 1,
                       'posicao': 1, 'id': 'tema-dele:' + sha[:10], 'titulo': texto, 'sha256': sha})
        saida.append({'colecao': 'tema-dele', 'tamanho': 1, 'posicao': 1, 'id': 'tema-dele:' + sha[:10], 'titulo': texto})
        tirar(col)
    elif modo == 'ligado':
        cfg = args[0]
        pil = tirar(cfg['pilar'] + '@elegivel', peso_c='peso', na_saida=False)[0]
        nome = pil['titulo']
        topo['pilar'] = {'id': pil['id'], 'nome': nome, 'peso': pil['campos'].get('peso')}
        tirar('%s@pilar=%s' % (cfg['a'], nome))
        tirar('|'.join('%s@pilar=%s' % (c, nome) for c in cfg['b'].split('|')))
        janela = int(cfg.get('janela_dias', 45))
        h = hoje()
        cand = []
        for it in populacao(cfg['data']):
            if it['campos'].get('proxima'):
                d = datetime.date.fromisoformat(it['campos']['proxima'])
                if 0 <= (d - h).days <= janela:
                    cand.append((d, it['id'], it))
        if cand:
            d, _, it = sorted(cand, key=lambda x: (x[0], x[1]))[0]
            sha = hashlib.sha256(it['id'].encode('utf-8')).hexdigest()
            linhas.append({'data_hora': agora, 'sorteio_id': sid, 'colecao': cfg['data'],
                           'filtro': 'fixado-por-data;hoje=%s;janela=%d;lente=%s' % (h.isoformat(), janela, LENTE['nome']),
                           'tamanho': 1, 'posicao': 1, 'id': it['id'], 'titulo': it['titulo'], 'sha256': sha})
            saida.append({'colecao': cfg['data'], 'tamanho': 1, 'posicao': 1, 'id': it['id'], 'titulo': it['titulo'],
                          'proxima': d.isoformat()})
    else:
        raise SystemExit('modo desconhecido: ' + modo)

    # aviso de repeticao (CTX-3): semente que ja saiu antes. Nao barra.
    antes = ler_log(log)
    repetidos = []
    for s in saida:
        if s['colecao'] == 'tema-dele':
            continue
        for r in antes:
            if r['id'] == s['id'] and r['sorteio_id'] != sid:
                repetidos.append({'id': s['id'], 'sorteio_anterior': r['sorteio_id']})
                aviso('semente %s ja saiu antes (sorteio %s). Decida: manter ou --de-novo %s' % (s['id'], r['sorteio_id'], sid))
                break
    if grava:
        gravar_log(log, linhas)
    r = {'sorteio_id': sid, 'modo': modo, 'itens': saida, 'repeticoes': repetidos}
    r.update(topo)
    return r


def conferir(sid, log):
    linhas = [r for r in ler_log(log) if r['sorteio_id'] == sid]
    if not linhas:
        print('sorteio nao encontrado: ' + sid)
        return 2
    if LENTE is None:                      # o filtro do log diz a lente do sorteio
        for r in linhas:
            m = re.search(r'lente=([a-z0-9-]+)', r['filtro'])
            if m:
                carregar_lente(m.group(1))
                break
    ok = True
    for r in linhas:
        if r['filtro'].startswith('fixado-por-data'):
            bate = hashlib.sha256(r['id'].encode('utf-8')).hexdigest() == r['sha256'] and any(i['id'] == r['id'] for i in populacao(r['colecao']))
            print('%s data fixada por data: id %s' % (r['id'], 'existe e sha OK' if bate else 'DIFERE'))
            ok &= bate
            continue
        if r['colecao'] == 'tema-dele':
            bate = hashlib.sha256(r['titulo'].encode('utf-8')).hexdigest() == r['sha256']
            print('%s tema-dele: texto %s' % (r['id'], 'OK' if bate else 'DIFERE'))
            ok &= bate
            continue
        pop = populacao(r['colecao'])
        sha = sha_da_lista(pop)
        p = int(r['posicao'])
        achou = 0 < p <= len(pop) and pop[p - 1]['id'] == r['id']
        bate = sha == r['sha256'] and len(pop) == int(r['tamanho'])
        print('%s  %s: tamanho %d (log %s)  sha %s  posicao %d -> %s' % (
            r['id'], r['colecao'], len(pop), r['tamanho'], 'OK' if bate else 'DIFERE', p, 'id confere' if achou else 'id NAO confere'))
        if not bate:
            snap = os.path.join(pasta_snap(log), r['sha256'] + '.txt')
            existe = any(i['id'] == r['id'] for i in pop)
            if os.path.exists(snap):
                ids = io.open(snap, encoding='utf-8').read().split('\n')
                sh = hashlib.sha256('\n'.join(ids).encode('utf-8')).hexdigest()
                bate = sh == r['sha256'] and len(ids) == int(r['tamanho'])
                achou = 0 < p <= len(ids) and ids[p - 1] == r['id']
                print('  populacao viva mudou (agora %d); instantaneo guardado: sha %s, posicao %d -> %s; o id ainda existe na viva: %s' % (
                    len(pop), 'OK' if bate else 'DIFERE', p, 'id confere' if achou else 'id NAO confere', existe))
            else:
                print('  (a populacao mudou e nao ha instantaneo; o id ainda existe? %s)' % existe)
        ok &= bate and achou
    print('CONFERIDO' if ok else 'NAO CONFERE')
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(add_help=True, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('modo', nargs='?')
    ap.add_argument('args', nargs='*')
    ap.add_argument('--log', default=LOG_PADRAO)
    ap.add_argument('--peso')
    ap.add_argument('--de-novo', dest='de_novo')
    ap.add_argument('--saida')
    ap.add_argument('--abordagem', help='slug de vocab\\abordagens.tsv: filtra as colecoes de fichas (ref, proprio, gerado)')
    ap.add_argument('--conferir')
    ap.add_argument('--tamanhos', action='store_true')
    ap.add_argument('--trava-teste')
    ap.add_argument('--lente', help='nome da lente (acervo\\lentes\\<nome>): receitas, colecoes e trava da lente')
    ap.add_argument('--hoje', help='AAAA-MM-DD: fixa o dia (so para o calendario do modo ligado)')
    a = ap.parse_args()
    if a.hoje:
        global HOJE
        HOJE = datetime.date.fromisoformat(a.hoje)
    if a.lente:
        carregar_lente(a.lente)
    if a.abordagem:
        global ABORDAGEM
        pv = os.path.join(RAIZ, 'vocab', 'abordagens.tsv')
        slugs = {l.split('\t')[0] for l in io.open(pv, encoding='utf-8').read().split('\n')[1:] if l.strip()} if os.path.exists(pv) else set()
        if a.abordagem not in slugs:
            print('abordagem desconhecida: %s (validas: %s)' % (a.abordagem, ', '.join(sorted(slugs))))
            return 2
        ABORDAGEM = a.abordagem
    if a.trava_teste:
        try:
            abrir(a.trava_teste)
        except PermissionError as e:
            print(e); return 4
        print('NAO recusou (erro)'); return 1
    if a.tamanhos:
        for nome in sorted(LENTE['colecoes'] if LENTE else COLECOES):
            fn = _funcao(nome)
            if fn is None:
                print('%-16s (sem carregador)' % nome)
                continue
            print('%-16s %d' % (nome, len(fn())))
        return 0
    if a.conferir:
        return conferir(a.conferir, a.log)
    if not a.modo:
        ap.print_help(); return 1
    resultados = []
    try:
        if a.modo == 'lote':
            n, rec = int(a.args[0]), a.args[1]
            if rec not in receitas_ativas():
                raise SystemExit('receita desconhecida: %s (%s)' % (rec, ', '.join(receitas_ativas())))
            lote = novo_id()
            m, ar = receitas_ativas()[rec]
            for i in range(1, n + 1):
                r = sortear(m, ar, a.log, a.peso, a.de_novo, sid='%s-L%02d' % (lote, i))
                r['receita'] = rec
                resultados.append(r)
        elif a.modo in receitas_ativas():
            m, ar = receitas_ativas()[a.modo]
            r = sortear(m, ar, a.log, a.peso, a.de_novo); r['receita'] = a.modo; resultados.append(r)
        else:
            resultados.append(sortear(a.modo, a.args, a.log, a.peso, a.de_novo))
    except LookupError as e:
        print(json.dumps({'populacao': 0, 'erro': str(e), 'avisos': AVISOS}, ensure_ascii=False))
        return 3
    saida = json.dumps(resultados if a.modo == 'lote' else resultados[0], ensure_ascii=False, indent=1)
    if a.saida:
        io.open(a.saida, 'w', encoding='utf-8').write(saida)
    print(saida)
    return 0


if __name__ == '__main__':
    sys.exit(main())

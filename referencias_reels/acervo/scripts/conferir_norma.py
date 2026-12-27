# Confere um roteiro contra o lastro de norma (gestão de clínica): barra a frase que afirma regra sem item que a sustente.
# uso: conferir_norma.py <roteiro.txt|.md> [--lastro amplo|estrito] [--json] [--pasta PASTA_NORMA] [--hoje AAAA-MM-DD] [--tudo]
#      conferir_norma.py --teste [--lastro amplo|estrito] [--pasta PASTA_NORMA]
# Só lê. Saída por frase: PASSA (item), AVISO (motivo), BARRA (motivo). Código de saída 1 se houver BARRA.
import sys, os, re, json, math, datetime, unicodedata, argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import norma_io

# Padrão provisório, PROPOSTO, à espera da resposta do Gabriel: orientação do CFP (nota técnica, manual, posicionamento) vale como lastro?
# 'amplo'   = item de orientação passa com AVISO "o CFP orienta, não obriga"; barra se a frase disser obrigatório/proibido/a lei.
# 'estrito' = só item de norma (lei, resolução em vigor) sustenta; o que casa só com orientação barra.
# Para trocar o padrão, mude só esta linha.
LASTRO_PADRAO = 'amplo'

# Parâmetros do casamento por palavra (o vocabulário e os padrões ficam nos .tsv da pasta de norma, não aqui).
IDF_MIN = 1.0        # palavra só conta como informativa se for rara o bastante entre os itens
SCORE_MIN = 4.5      # soma do peso das palavras informativas em comum para o item ser candidato
PALAVRAS_MIN = 2     # e no mínimo 2 palavras informativas em comum
ANCORA_IDF_MIN = 1.0 # e uma dessas palavras tem de estar no título, na Regra ou no vocabulário à mão do item (não só no "Permite afirmar")
BONUS_ATO = 6.0     # item citado pelo número do ato entra como candidato
NP_RAZAO = 0.6       # fração do peso de uma cláusula de "Não permite afirmar" que a frase tem de repetir, em item casado por palavra
NP_RAZAO_FORA = 0.9  # idem, em item que a frase não casou: tem de repetir quase a cláusula inteira
NP_PALAVRAS_MIN = 2   # palavras informativas de uma cláusula "Não permite" que a frase repete, em item casado
NP_PALAVRAS_FORA = 3  # idem, em item que a frase não casou
GRUPO_TOPO = 0.85     # o veredito de classe (norma, orientação, a conferir) olha os itens com pelo menos 85% da nota do primeiro
CORTE_RELATIVO = 0.5  # só ficam os candidatos com pelo menos metade da nota do primeiro
MESES_ACESSO_VELHO = 12

STOP = set('''a o as os um uma uns umas de do da dos das em no na nos nas por pelo pela pelos pelas para pra com sem sob sobre entre
e ou mas que se ao aos as ser sao foi era eram sera ter tem tinha ha mais menos muito muita muitos ja nao nem tambem so ate como
quando onde quem qual quais isso isto esse essa esses essas este esta estes estas seu sua seus suas meu minha nosso nossa voce voces
eu ele ela eles elas lhe me te ainda entao porque pois assim aqui ali la todo toda todos todas cada outro outra outros outras mesmo
mesma sempre nunca depois antes vai vao pode podem deve devem fazer faz feito dizer diz disse sao esta estao tudo nada algo
quer querem coisa coisas gente fica ficam deixa deixar vez vezes forma jeito caso casos partir parte
seja sejam haja exista existe existam valha valham possa possam tenha tenham havia fala falar'''.split())

MESES = {'janeiro': 1, 'fevereiro': 2, 'marco': 3, 'abril': 4, 'maio': 5, 'junho': 6, 'julho': 7, 'agosto': 8,
         'setembro': 9, 'outubro': 10, 'novembro': 11, 'dezembro': 12}
PAL_NUM = {'um': 1, 'uma': 1, 'dois': 2, 'duas': 2, 'tres': 3, 'quatro': 4, 'cinco': 5, 'seis': 6, 'sete': 7, 'oito': 8,
           'nove': 9, 'dez': 10, 'onze': 11, 'doze': 12, 'treze': 13, 'quinze': 15, 'vinte': 20, 'trinta': 30,
           'quarenta': 40, 'cinquenta': 50, 'sessenta': 60, 'noventa': 90}
UNIDADES = {'ano': 'ano', 'anos': 'ano', 'mes': 'mes', 'meses': 'mes', 'dia': 'dia', 'dias': 'dia', 'hora': 'hora',
            'horas': 'hora', 'semana': 'semana', 'semanas': 'semana', 'vez': 'vez', 'vezes': 'vez', 'real': 'real',
            'reais': 'real', 'tipo': 'tipo', 'tipos': 'tipo', 'modalidade': 'modalidade', 'modalidades': 'modalidade',
            'anuidade': 'anuidade', 'anuidades': 'anuidade', 'bloco': 'bloco', 'blocos': 'bloco', 'item': 'item',
            'itens': 'item', '%': '%'}
RE_UNID = r'(anos?|meses|mes|dias?|horas?|semanas?|vezes|vez|reais|real|tipos?|modalidades?|anuidades?|blocos?|itens|item)'
RE_NUM = r'\d[\d.]*(?:,\d+)?'
RE_ATO = re.compile(r'\b(?:resolucao|res\.?|lei complementar|lei|lc|decreto-lei|decreto|instrucao normativa|in|rn|medida provisoria|portaria|nota tecnica|ade)\s*'
                    r'(?:cfp|rfb|ans|anpd|cgsn|cofis|cd/anpd)?\s*(?:n[º°o]?\.?\s*)?(' + RE_NUM + r')(?:\s*/\s*(\d{4}|\d{2}))?')
RE_NO = re.compile(r'\bn[º°]\s*(' + RE_NUM + r')(?:\s*/\s*(\d{4}|\d{2}))?')
RE_FORTE = re.compile(r'\b(obrigat\w*|obrigad\w*|obriga\w*|proibid\w*|proibe\w*|vedad\w*|veda\w*|ilegal|crime|a lei|por lei)\b')
RE_OBRIG_POS = re.compile(r'\b(obrigat\w*|obrigad\w*|obriga\w*|exige\w*|precisa\w*|deve\w*|(tem|tem|vai ter|vao ter|ter|terao|tera) (que|de))\b')
RE_NEGACAO = re.compile(r'\b(nao|nem|nunca|dispensa\w*|sem|fim d[oa])\b')
RE_NEG_OBRIG = re.compile(r'\b(nao (e obrigat\w*|precisa\w*|tem (que|de)|ha obrig\w*)|dispensa\w*|nao exige\w*)')
RE_ITEM_NEG = re.compile(r'\b(nao|fim d[oa]|dispensa\w*|nada de|nem)\b')
RE_ITEM_POS = re.compile(r'\b(obrigat\w*|obrigad\w*|obriga\w*|exige\w*|precisa\w*|tem (que|de)|e preciso)\b')


def sem_acento(s):
    """Minúscula e sem acento; mantém º e °, que servem para achar "nº"."""
    s = unicodedata.normalize('NFD', s.lower())
    return ''.join(c for c in s if unicodedata.category(c) != 'Mn')


def radicais(texto):
    """Lista de radicais (5 letras) das palavras de conteúdo."""
    out = []
    for w in re.findall(r'[a-z]{3,}', sem_acento(texto)):
        if w in STOP:
            continue
        if w.endswith('s') and len(w) > 4:
            w = w[:-1]
        out.append(w[:5] if len(w) > 5 else w)
    return out


def nega(frase):
    """True se a frase tem negação que nega o conteúdo ("não pode deduzir"); "não importa", "não só" etc. não contam."""
    t = sem_acento(frase)
    t = re.sub(r'\bnao\s+(importa|adianta|so|apenas|esqueca|basta|quer dizer|e so)\b', ' ', t)
    return bool(RE_NEGACAO.search(t))


def para_numero(s):
    """'13.787' -> '13787'; '100,00' -> '100'; '0,33' -> '0.33'."""
    s = s.strip('.')
    if re.fullmatch(r'\d{1,3}(\.\d{3})+(,\d+)?', s):
        s = s.replace('.', '')
    s = s.replace(',', '.')
    try:
        f = float(s)
    except ValueError:
        return None
    return str(int(f)) if f == int(f) else str(f)


def chave_ato(num, ano):
    n = para_numero(num)
    if n is None or '.' in n:
        return None
    a = None
    if ano:
        a = int(ano)
        if a < 100:
            a += 2000 if a < 50 else 1900
    return (int(n), a)


def extrair_atos(t):
    """t já sem acento. Devolve (conjunto de chaves (número, ano|None), texto com os atos apagados)."""
    chaves = set()
    def sub(m):
        k = chave_ato(m.group(1), m.group(2))
        if k:
            chaves.add(k)
        return ' '
    t = RE_ATO.sub(sub, t)
    t = RE_NO.sub(sub, t)
    return chaves, t


def extrair_numeros(texto):
    """Devolve (atos, pares (número, unidade), soltos). Atos e números saem separados; data e R$ viram números."""
    t = sem_acento(texto)
    atos, t = extrair_atos(t)
    pares, soltos = set(), set()
    def data(m):
        for i, g in enumerate(m.groups()):
            if g:
                n = int(g)
                soltos.add(str(n + 2000 if (i == 2 and n < 100) else n))
        return ' '
    t = re.sub(r'\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b', data, t)
    def dinheiro(m):
        n = para_numero(m.group(1))
        if n:
            pares.add((n, 'real')); soltos.add(n)
        return ' '
    t = re.sub(r'r\$\s*(' + RE_NUM + ')', dinheiro, t)
    def num_unid(m):
        n = para_numero(m.group(1))
        u = m.group(2)
        u = UNIDADES.get(u, u)
        if n:
            pares.add((n, u)); soltos.add(n)
        return ' '
    t = re.sub('(' + RE_NUM + r')\s*' + RE_UNID + r'\b', num_unid, t)
    def pct(m):
        n = para_numero(m.group(1))
        if n:
            pares.add((n, '%')); soltos.add(n)
        return ' '
    t = re.sub('(' + RE_NUM + r')\s*(?:%|por cento)', pct, t)
    def pal_unid(m):
        p, u = m.group(1), UNIDADES.get(m.group(2), m.group(2))
        if p in ('um', 'uma') and u not in ('ano', 'mes', 'semana'):
            return m.group(0)
        pares.add((str(PAL_NUM[p]), u)); soltos.add(str(PAL_NUM[p]))
        return ' '
    t = re.sub(r'\b(' + '|'.join(PAL_NUM) + r')\s+' + RE_UNID + r'\b', pal_unid, t)
    for mes, n in MESES.items():
        if re.search(r'\b' + mes + r'\b', t):
            soltos.add(str(n))
    for m in re.finditer(RE_NUM, t):
        n = para_numero(m.group(0))
        if n:
            soltos.add(n)
    return atos, pares, soltos


def ler_tsv(caminho):
    """Linhas de dados de um .tsv, sem comentário (#) e sem a linha de cabeçalho."""
    linhas = []
    if not os.path.exists(caminho):
        return linhas
    for i, ln in enumerate(open(caminho, encoding='utf-8').read().split('\n')):
        if not ln.strip() or ln.startswith('#'):
            continue
        linhas.append(ln.split('\t'))
    return linhas[1:]


class Lastro:
    def __init__(self, pasta):
        self.pasta = pasta
        self.itens = norma_io.ler_itens(pasta)
        self.por_id = {it['id']: it for it in self.itens}
        extra = {}
        for c in ler_tsv(os.path.join(pasta, 'palavras_por_item.tsv')):
            if len(c) >= 2:
                extra[c[0].strip()] = extra.get(c[0].strip(), '') + ' ' + c[1]
        self.padroes = []
        for c in ler_tsv(os.path.join(pasta, 'padroes_afirmacao.tsv')):
            if len(c) >= 3 and c[0] in ('afirma', 'ignora'):
                self.padroes.append((c[0], c[1], re.compile(c[2])))
        df = {}
        for it in self.itens:
            base_txt = ' '.join([it['titulo'], it['regra'], it['permite'], extra.get(it['id'], '')])
            it['pool'] = set(radicais(base_txt))
            # âncora: só título, Regra e vocabulário à mão; item só é candidato se a frase repete uma palavra daqui
            it['ancora'] = set(radicais(' '.join([it['titulo'], it['regra'], extra.get(it['id'], '')])))
            for r in it['pool']:
                df[r] = df.get(r, 0) + 1
            num_txt = ' '.join([it['titulo'], it['regra'], it['ato']] + it['trechos'] + [it['permite']])
            it['atos'], it['pares'], it['soltos'] = extrair_numeros(num_txt)
            # número de ato citado no cabeçalho de outro item não vale: só ato, título e regra
            it['atos'] = extrair_atos(sem_acento(' '.join([it['ato'], it['titulo'], it['regra']])))[0]
            tit = sem_acento(it['titulo'])
            it['negativo'] = bool(RE_ITEM_NEG.search(tit))
            it['positivo'] = bool(RE_ITEM_POS.search(re.sub(r'\b(nao|nem)\s+\w+', ' ', tit)))
        n = len(self.itens)
        self.n = n
        self.df = df
        self.cl_np = {}
        for it in self.itens:
            cl = []
            for linha, txt in zip(it['nao_permite_linhas'], it['nao_permite']):
                for c in self._clausulas(txt):
                    cl.append((linha, c))
            self.cl_np[it['id']] = cl

    def idf(self, r):
        return math.log((self.n + 1) / (self.df.get(r, 0) + 0.5))

    def _clausulas(self, txt):
        txt = re.sub(r'https?://\S+', ' ', txt)
        quoted = re.findall(r'"([^"]{8,})"', txt)
        sem_par = re.sub(r'\([^)]*\)', ' ', txt)
        partes = re.split(r';|\.\s|\bnem\b|\bou que\b|,\s*mas\b', sem_par) + quoted
        out = []
        for p in partes:
            rs = set(radicais(p))
            inf = {r for r in rs if self.idf(r) >= IDF_MIN}
            if len(inf) >= NP_PALAVRAS_MIN:
                out.append((p.strip(), inf))
        return out


def dividir_frases(texto, md=False):
    paragrafos, atual = [], []
    for ln in texto.split('\n'):
        l = ln.strip()
        if md:
            if l.startswith('#') or l.startswith('---') or l.startswith('|'):
                if atual: paragrafos.append(' '.join(atual)); atual = []
                continue
            l = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', l)
            l = re.sub(r'^[-*>]+\s+|^\d+\.\s+', '', l)
            l = l.replace('**', '').replace('__', '').replace('`', '')
        if not l:
            if atual: paragrafos.append(' '.join(atual)); atual = []
            continue
        atual.append(l)
    if atual:
        paragrafos.append(' '.join(atual))
    frases = []
    for p in paragrafos:
        p = re.sub(r'\b(art|arts|inc|par|nº|n|dr|dra|sr|sra|etc|res|cfp|crp|tel)\.', lambda m: m.group(1) + '\u0001', p, flags=re.I)
        p = re.sub(r'(?<=\d)\.(?=\d)', '\u0002', p)
        for f in re.split(r'(?<=[.!?…])\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ"“(\d])', p):
            f = f.replace('\u0001', '.').replace('\u0002', '.').strip()
            if len(f) >= 8:
                frases.append(f)
    return frases


def afirma(L, frase):
    """Ids dos padrões que mostram que a frase afirma regra (depois de tirar o que o ignora)."""
    t = frase.lower()
    for tipo, pid, rx in L.padroes:
        if tipo == 'ignora':
            t = rx.sub(' ', t)
    return [pid for tipo, pid, rx in L.padroes if tipo == 'afirma' and rx.search(t)]


def meses_desde(iso, hoje):
    a = datetime.date.fromisoformat(iso)
    return (hoje.year - a.year) * 12 + (hoje.month - a.month) - (1 if hoje.day < a.day else 0)


def avaliar(L, frase, lastro, hoje):
    pids = afirma(L, frase)
    r = {'frase': frase, 'afirma': bool(pids), 'padroes': pids, 'veredito': None, 'motivos': [], 'itens': []}
    if not pids:
        return r
    sr = set(radicais(frase))
    atos_f, pares_f, soltos_f = extrair_numeros(frase)
    # 1. ato citado por número: tem de existir no lastro
    todos_atos = set()
    for it in L.itens:
        todos_atos |= it['atos']
    def ato_em(it, k):
        return any(k[0] == a[0] and (k[1] is None or a[1] is None or k[1] == a[1]) for a in it['atos'])
    faltam = [k for k in sorted(atos_f, key=lambda x: (x[0], x[1] or 0)) if not any(ato_em(it, k) for it in L.itens)]
    # 2. candidatos
    cand = []
    for it in L.itens:
        comuns = [x for x in sr & it['pool'] if L.idf(x) >= IDF_MIN]
        score = sum(L.idf(x) for x in comuns)
        por_ato = any(ato_em(it, k) for k in atos_f)
        ancora = [x for x in sr & it['ancora'] if L.idf(x) >= ANCORA_IDF_MIN]
        if (score >= SCORE_MIN and len(comuns) >= PALAVRAS_MIN and ancora) or por_ato:
            cand.append((score + (BONUS_ATO if por_ato else 0), it, por_ato))
    cand.sort(key=lambda x: (-x[0], x[1]['id']))
    if cand:
        cand = [c for c in cand if c[0] >= CORTE_RELATIVO * cand[0][0]]
    ids = ', '.join(c[1]['id'] for c in cand[:4])
    barras = []
    if faltam:
        barras.append('ato %s não está no lastro' % ', '.join('nº %d%s' % (k[0], '/%d' % k[1] if k[1] else '') for k in faltam))
    if not cand:
        barras.append('sem item correspondente no lastro de norma')
    r['itens'] = [c[1]['id'] for c in cand[:4]]
    # 3. "Não permite afirmar": de qualquer item (a frase pode repetir o que o item proíbe sem ter sido casada por palavra).
    #    A cláusula é uma afirmação proibida; se a frase nega o que a cláusula afirma ("não pode deduzir"), não bate.
    id_cand = {c[1]['id'] for c in cand}
    ordem = [c[1] for c in cand] + [it for it in L.itens if it['id'] not in id_cand]
    f_nega = nega(frase)
    for it in ordem:
        achou = False
        razao = NP_RAZAO if it['id'] in id_cand else NP_RAZAO_FORA
        minimo = NP_PALAVRAS_MIN if it['id'] in id_cand else NP_PALAVRAS_FORA
        for linha, (txt, inf) in L.cl_np[it['id']]:
            em = inf & sr
            if len(em) >= minimo and sum(L.idf(x) for x in em) / sum(L.idf(x) for x in inf) >= razao:
                if f_nega and not RE_NEGACAO.search(sem_acento(txt)):
                    continue
                barras.append('bate no "Não permite afirmar" do item %s (%s, linha %d): %s' % (it['id'], it['arquivo'], linha, txt[:90]))
                achou = True
                break
        if achou and len(barras) >= 3:
            break
    # 4. números: todo número da frase tem de estar no mesmo item casado
    def numeros_ok(it):
        if not all(p in it['pares'] for p in pares_f):
            return False
        livres = soltos_f - {p[0] for p in pares_f}
        return livres <= it['soltos']
    ok_num = [c for c in cand if numeros_ok(c[1])]
    if cand and not ok_num and (pares_f or soltos_f):
        top = cand[0][1]
        falta = sorted([('%s %s' % p) for p in pares_f if p not in top['pares']] +
                       [n for n in sorted(soltos_f - {p[0] for p in pares_f}) if n not in top['soltos']])
        barras.append('número da frase (%s) não aparece no item %s%s' % (', '.join(falta) or 'unidade diferente', top['id'],
                      '' if len(cand) == 1 else ' nem nos outros casados (%s)' % ids))
    cand_uso = ok_num if (pares_f or soltos_f) else cand
    # 5. polaridade (item que nega x frase que obriga, e o inverso)
    fs = sem_acento(frase)
    if cand_uso:
        top = cand_uso[0][1]
        if top['negativo'] and not top['positivo'] and RE_OBRIG_POS.search(fs) and not RE_NEGACAO.search(fs):
            barras.append('contradiz o item %s ("%s")' % (top['id'], top['titulo'][:70]))
        elif top['positivo'] and not top['negativo'] and RE_NEG_OBRIG.search(fs):
            barras.append('contradiz o item %s ("%s")' % (top['id'], top['titulo'][:70]))
    # 6. peso do lastro
    avisos = []
    if cand_uso and not barras:
        grupo = [c for c in cand_uso if c[0] >= GRUPO_TOPO * cand_uso[0][0]]   # só os itens quase tão bons quanto o primeiro sustentam
        classes = {c[1]['classe'] for c in grupo}
        sust = [c[1] for c in grupo]
        melhor = 'norma' if 'norma' in classes else ('a_conferir' if 'a_conferir' in classes else 'orientacao')
        usados = [it for it in sust if it['classe'] == melhor] or sust
        ids_uso = ', '.join(it['id'] for it in usados[:3])
        if melhor == 'orientacao':
            if lastro == 'estrito':
                barras.append('só orientação sustenta (item %s); no lastro estrito só norma vale' % ids_uso)
            elif RE_FORTE.search(fs):
                barras.append('diz obrigatório, proibido ou a lei, e só orientação sustenta (item %s): o CFP orienta, não obriga' % ids_uso)
            else:
                avisos.append('o CFP orienta, não obriga: diga assim (item %s)' % ids_uso)
        elif melhor == 'a_conferir':
            avisos.append('item a conferir (%s): trecho lido pela busca ou situação não confirmada' % ids_uso)
        for it in usados:
            if it['acesso_data'] and meses_desde(it['acesso_data'], hoje) > MESES_ACESSO_VELHO:
                avisos.append('envelhecido: item %s acessado em %s' % (it['id'], it['acesso_data']))
        r['itens'] = [it['id'] for it in usados[:3]]
    if barras:
        r['veredito'] = 'BARRA'; r['motivos'] = barras
    elif avisos:
        r['veredito'] = 'AVISO'; r['motivos'] = avisos
    else:
        r['veredito'] = 'PASSA'
    return r


def conferir_texto(L, texto, lastro, hoje, md=False):
    return [avaliar(L, f, lastro, hoje) for f in dividir_frases(texto, md)]


def linha_saida(r):
    it = ', '.join(r['itens'])
    if r['veredito'] == 'PASSA':
        return 'PASSA | %s | item %s' % (r['frase'][:110], it)
    return '%s | %s | %s' % (r['veredito'], r['frase'][:110], '; '.join(r['motivos']))


def rodar_teste(L, lastros, hoje, pasta):
    gab = ler_tsv(os.path.join(pasta, 'teste_conferir_norma.tsv'))
    gab = [g for g in gab if len(g) >= 2]
    todos_ok = True
    for lastro in lastros:
        tab = {'PASSA': [0, 0, 0], 'BARRA': [0, 0], 'NEUTRA': [0, 0]}  # PASSA: total, não barrou, PASSA estrito
        falhas = []
        for g in gab:
            frase, esp = g[0], g[1].strip()
            r = avaliar(L, frase, lastro, hoje)
            v = r['veredito'] if r['afirma'] else 'neutra'
            if esp == 'PASSA':
                tab['PASSA'][0] += 1
                if v in ('PASSA', 'AVISO'): tab['PASSA'][1] += 1
                else: falhas.append((esp, v, frase, r['motivos']))
                if v == 'PASSA': tab['PASSA'][2] += 1
            elif esp == 'BARRA':
                tab['BARRA'][0] += 1
                if v == 'BARRA': tab['BARRA'][1] += 1
                else: falhas.append((esp, v, frase, r['motivos']))
            else:
                tab['NEUTRA'][0] += 1
                if v != 'neutra':
                    tab['NEUTRA'][1] += 1
                    falhas.append((esp, v, frase, r['motivos']))
        aceite = tab['BARRA'][1] == tab['BARRA'][0] and tab['PASSA'][1] >= 13 and tab['NEUTRA'][1] <= 1
        todos_ok = todos_ok and aceite
        print('--lastro %s%s' % (lastro, ' (padrão proposto)' if lastro == LASTRO_PADRAO else ''))
        print('classe   | total | acertos | meta')
        print('deve passar (não barrar) | %d | %d (PASSA estrito %d) | >= 13' % (tab['PASSA'][0], tab['PASSA'][1], tab['PASSA'][2]))
        print('deve barrar | %d | %d | todas' % tuple(tab['BARRA']))
        print('neutra, com aviso ou veredito | %d | %d | no máximo 1' % tuple(tab['NEUTRA']))
        print('aceite:', 'PASSOU' if aceite else 'NÃO PASSOU')
        for esp, v, frase, mot in falhas:
            print('  erro: esperado %s, veio %s | %s | %s' % (esp, v, frase[:90], '; '.join(mot)[:150]))
    return todos_ok


def main():
    ap = argparse.ArgumentParser(description='Confere um roteiro contra o lastro de norma da gestão de clínica.')
    ap.add_argument('roteiro', nargs='?')
    ap.add_argument('--lastro', choices=('amplo', 'estrito'), default=None,
                    help='amplo (padrão provisório, PROPOSTO: orientação do CFP passa com aviso) ou estrito (só norma sustenta). Padrão atual: ' + LASTRO_PADRAO)
    ap.add_argument('--json', action='store_true', help='saída em JSON, para o gerador ler')
    ap.add_argument('--teste', action='store_true', help='roda o gabarito teste_conferir_norma.tsv')
    ap.add_argument('--pasta', default=norma_io.PASTA_NORMA, help='pasta de norma (padrão: a do acervo; use uma cópia para testar)')
    ap.add_argument('--hoje', default=None, help='AAAA-MM-DD, para o aviso de envelhecido (padrão: hoje)')
    ap.add_argument('--tudo', action='store_true', help='mostra também as frases que não afirmam regra')
    a = ap.parse_args()
    hoje = datetime.date.fromisoformat(a.hoje) if a.hoje else datetime.date.today()
    L = Lastro(a.pasta)
    if a.teste:
        lastros = [a.lastro] if a.lastro else ['amplo', 'estrito']
        sys.exit(0 if rodar_teste(L, lastros, hoje, a.pasta) else 1)
    if not a.roteiro:
        ap.error('informe o roteiro ou use --teste')
    lastro = a.lastro or LASTRO_PADRAO
    texto = open(a.roteiro, encoding='utf-8', errors='replace').read()
    res = conferir_texto(L, texto, lastro, hoje, md=a.roteiro.lower().endswith('.md'))
    cont = {'PASSA': 0, 'AVISO': 0, 'BARRA': 0}
    for r in res:
        if r['veredito']:
            cont[r['veredito']] += 1
    if a.json:
        print(json.dumps({'roteiro': a.roteiro, 'lastro': lastro, 'frases': len(res), 'contagem': cont,
                          'itens': [r for r in res if r['afirma'] or a.tudo]}, ensure_ascii=False, indent=1))
    else:
        for r in res:
            if r['afirma']:
                print(linha_saida(r))
            elif a.tudo:
                print('-      | %s' % r['frase'][:110])
        print('frases %d | afirmam regra %d | PASSA %d | AVISO %d | BARRA %d | --lastro %s' % (
            len(res), sum(1 for r in res if r['afirma']), cont['PASSA'], cont['AVISO'], cont['BARRA'], lastro))
    sys.exit(1 if cont['BARRA'] else 0)


if __name__ == '__main__':
    main()

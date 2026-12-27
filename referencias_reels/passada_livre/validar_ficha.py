"""Validador das fichas livres da passada (P1). validar(pasta) -> (validos, total, erros, {id: ficha}).
Lê entrada.jsonl e saida.jsonl da pasta do lote. Uma linha da saida = uma ficha com o campo id."""
import json, os, re, sys, unicodedata

CAMPOS_TEXTO = ['tese', 'em_uma_frase', 'crenca_contestada', 'virada', 'exemplo_central', 'forma_livre', 'gancho',
                'pergunta_plantada', 'tela_x_fala', 'acrescenta']
CAMPOS_LISTA = ['temas_livres', 'conceitos', 'abordagem_livre', 'autores', 'obras', 'legenda_rotulos', 'blocos']
CAMPOS = ['id'] + CAMPOS_TEXTO + CAMPOS_LISTA + ['bloco_que_paga', 'publico']
CHECAR_COPIA = ['em_uma_frase', 'forma_livre', 'gancho', 'tela_x_fala', 'acrescenta']
ROTULOS = {'ABRE', 'EXPANDE', 'FONTE', 'PERG', 'CTA', 'PUBLI', 'TAGS'}
TELA = ('repete', 'completa', 'contradiz', 'nada')
N_COPIA = 6


def ler(p):
    with open(p, encoding='utf-8-sig') as f:
        return f.read()


def sem_acento(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')


def palavras(s):
    return re.findall(r'[0-9a-zà-ÿ]+', s.lower())


def copias(texto_fonte, frase, n=N_COPIA):
    """Primeira sequência de n palavras da frase que aparece igual na fonte, ou ''."""
    pf, pt = palavras(frase), palavras(texto_fonte)
    if len(pf) < n:
        return ''
    gr = {tuple(pt[i:i + n]) for i in range(len(pt) - n + 1)}
    for i in range(len(pf) - n + 1):
        if tuple(pf[i:i + n]) in gr:
            return ' '.join(pf[i:i + n])
    return ''


def fonte_total(e):
    return ' '.join([e.get('transcricao', ''), e.get('texto_tela', ''), ' '.join(e.get('legenda_paragrafos', []))])


def nome_aparece(nome, fonte_norm):
    toks = [t for t in re.findall(r'[0-9a-z]+', sem_acento(nome.lower())) if len(t) >= 3]
    if not toks:
        return False
    return max(toks, key=len) in fonte_norm


def conferir(f, e, erros):
    for c in CAMPOS:
        if c not in f:
            erros.append('falta o campo "%s"' % c)
    if erros:
        return
    for c in CAMPOS_TEXTO:
        if not isinstance(f[c], str):
            erros.append('"%s" deve ser texto' % c)
    for c in CAMPOS_LISTA:
        if not isinstance(f[c], list):
            erros.append('"%s" deve ser lista' % c)
    if erros:
        return
    for c in ('tese', 'em_uma_frase', 'forma_livre', 'gancho'):
        if not f[c].strip():
            erros.append('"%s" está vazio' % c)
    if not 1 <= len(f['temas_livres']) <= 4 or not all(isinstance(x, str) and x.strip() for x in f['temas_livres']):
        erros.append('temas_livres deve ter de 1 a 4 textos não vazios')
    if len(f['conceitos']) > 4:
        erros.append('conceitos tem mais de 4 itens')
    for c in ('conceitos', 'abordagem_livre', 'autores', 'obras', 'temas_livres'):
        if not all(isinstance(x, str) for x in f[c]):
            erros.append('"%s" deve ser lista de textos' % c)
    if f['publico'] not in ('leigo', 'psicólogo'):
        erros.append('publico deve ser "leigo" ou "psicólogo"')
    # tela_x_fala
    t = f['tela_x_fala'].strip().lower()
    if not t.startswith(TELA):
        erros.append('tela_x_fala deve começar por repete, completa, contradiz ou nada')
    elif not (e.get('texto_tela') or '').strip() and not t.startswith('nada'):
        erros.append('o Reel não tem texto de tela: tela_x_fala deve ser "nada | sem texto na tela"')
    # blocos
    bl = f['blocos']
    ok_blocos = True
    if not 3 <= len(bl) <= 10:
        erros.append('blocos deve ter de 3 a 10 itens (tem %d)' % len(bl))
        ok_blocos = False
    ant = -1
    for k, b in enumerate(bl, 1):
        if not isinstance(b, dict) or not all(x in b for x in ('n', 'inicio_pct', 'faz')):
            erros.append('bloco %d: precisa de n, inicio_pct e faz' % k)
            ok_blocos = False
            continue
        if b['n'] != k:
            erros.append('bloco %d: "n" deve ser %d' % (k, k))
        p = b['inicio_pct']
        if not isinstance(p, (int, float)) or isinstance(p, bool) or not 0 <= p <= 100:
            erros.append('bloco %d: inicio_pct deve ser número de 0 a 100' % k)
            ok_blocos = False
            continue
        if k == 1 and p != 0:
            erros.append('o primeiro bloco deve começar em 0')
        if p <= ant:
            erros.append('bloco %d: inicio_pct %s não é maior que o do bloco anterior' % (k, p))
        if k > 1 and p >= 100:
            erros.append('bloco %d: inicio_pct deve ser menor que 100' % k)
        ant = p
        if not isinstance(b['faz'], str) or not b['faz'].strip():
            erros.append('bloco %d: "faz" vazio' % k)
        else:
            c = copias(fonte_total(e), b['faz'])
            if c:
                erros.append('bloco %d: copia 6 palavras seguidas do texto ("%s"); reescreva com palavras suas' % (k, c))
    # pergunta e bloco que paga
    bq = f['bloco_que_paga']
    if not isinstance(bq, dict) or 'bloco' not in bq or 'pos_pct' not in bq:
        erros.append('bloco_que_paga deve ser {"bloco": n ou null, "pos_pct": número ou null}')
    elif not f['pergunta_plantada'].strip():
        if bq['bloco'] is not None or bq['pos_pct'] is not None:
            erros.append('pergunta_plantada vazia: bloco_que_paga deve ser {"bloco": null, "pos_pct": null}')
    else:
        if not ok_blocos or not isinstance(bq['bloco'], int) or isinstance(bq['bloco'], bool) or not 1 <= bq['bloco'] <= len(bl):
            erros.append('bloco_que_paga.bloco deve ser o número (1 a %d) de um bloco' % len(bl))
        elif bq['pos_pct'] != bl[bq['bloco'] - 1]['inicio_pct']:
            erros.append('bloco_que_paga.pos_pct deve ser o inicio_pct do bloco %d (%s)' % (bq['bloco'], bl[bq['bloco'] - 1]['inicio_pct']))
    # legenda
    npar = len(e.get('legenda_paragrafos', []))
    lr = f['legenda_rotulos']
    if len(lr) != npar:
        erros.append('legenda_rotulos tem %d itens; a legenda tem %d parágrafos' % (len(lr), npar))
    if any(x not in ROTULOS for x in lr):
        erros.append('legenda_rotulos só aceita ABRE, EXPANDE, FONTE, PERG, CTA, PUBLI, TAGS')
    # autores e obras
    fn = sem_acento(fonte_total(e).lower())
    for c in ('autores', 'obras'):
        for nome in f[c]:
            if isinstance(nome, str) and not nome_aparece(nome, fn):
                erros.append('%s: "%s" não aparece no texto do Reel (use o nome como aparece, ou tire)' % (c, nome))
    # cópia nos demais campos livres
    for c in CHECAR_COPIA:
        x = copias(fonte_total(e), f[c])
        if x:
            erros.append('"%s" copia 6 palavras seguidas do texto ("%s")' % (c, x))
    # aspas retas
    s = json.dumps(f, ensure_ascii=False)
    if '«' in s or '»' in s:
        erros.append('há aspas angulares; use aspas retas')


def validar(d):
    entradas = [json.loads(l) for l in ler(os.path.join(d, 'entrada.jsonl')).splitlines() if l.strip()]
    p = os.path.join(d, 'saida.jsonl')
    if not os.path.exists(p):
        return 0, len(entradas), ['saida.jsonl não existe nesta pasta'], {}
    achados, erros, validos = {}, [], {}
    for k, l in enumerate(ler(p).splitlines(), 1):
        if not l.strip():
            continue
        try:
            o = json.loads(l)
        except ValueError as ex:
            erros.append('saida.jsonl linha %d: não é JSON (%s)' % (k, ex))
            continue
        if not isinstance(o, dict) or 'id' not in o:
            erros.append('saida.jsonl linha %d: esperava um objeto com "id"' % k)
            continue
        achados[str(o['id'])] = o
    for e in entradas:
        i = str(e['id'])
        if i not in achados:
            erros.append('item "%s": sem linha na saida.jsonl' % i)
            continue
        er = []
        conferir(achados[i], e, er)
        if er:
            erros.append('item "%s":' % i)
            erros += ['  - ' + x for x in er]
        else:
            validos[i] = achados[i]
    ids = {str(e['id']) for e in entradas}
    for i in achados:
        if i not in ids:
            erros.append('item "%s": id que não está na entrada' % i)
    return len(validos), len(entradas), erros, validos


if __name__ == '__main__':
    v, t, er, _ = validar(sys.argv[1])
    print('validos %d/%d' % (v, t))
    for x in er[:60]:
        print(x)

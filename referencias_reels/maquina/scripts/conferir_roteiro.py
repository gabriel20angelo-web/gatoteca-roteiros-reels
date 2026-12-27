"""C3: conferência por script (0 token) da ficha gerada. PLANO §5.3.

Uso: conferir_roteiro.py <ficha.json | pauta_dir> [--lente <nome> | --linha <nome>] [--modo sem_vicios|preferencias] [--saida arq.json] [--historico arq.jsonl]
--modo sem_vicios (PADRÃO, OS_F_GERADOR 17/12): só as checagens duras (esquema, citação, cópia, Prática deliberada pública, duração, norma);
sem legenda, TXT-2, ROT-4, vícios CTX-3 nem fala indireta. --modo preferencias: o de antes, mas a régua de legenda e o "Comenta PALAVRA" (REL-4)
só valem onde a lente pedir (lente_lib: regua_legenda; raposa e allos pedem).
Barra (exit 1): esquema/vocabulário (validar_ficha), cópia (conferir_copia), citação (Jung: id e verbatim no banco do Teoria;
citação fora dos acervos sem fonte, D5), conferir_pd --publico (graves), duração (Raposa > 179,5 s), maiúscula do texto de tela
(TXT-2), legenda (REL-4: 2.000 a 2.200 caracteres, palavra-chave nos 125 primeiros, "Comenta <palavra>", sem hashtag), CTA no
fecho da Raposa (ROT-4). Só avisa: vícios (histórico da linha em maquina\\historico_<linha>.jsonl, cacoetes), fonte externa a
conferir, Allos acima de 180 s, fala indireta na Raposa (fecho com conselho; sem seu/sua/a gente ligado a mecanismo). Com pauta_dir grava conferencia.json (lido por escrever.py --corrigir)."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse, csv, functools, glob, importlib.util, json, os, re, subprocess, sys, tempfile
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ficha_lib as L
import validar_ficha as V
import conferir_copia as CC
import lente_lib as LL

MAQ = os.path.abspath(os.path.join(AQUI, '..'))
PY = sys.executable
BANCOS = r'C:\Users\gabri\_PASSADAS_CONCEITO_HEURISTICA\separado'
CONFERIR_PD = r'C:\Users\gabri\transcricoes-allos\_processamento\navegacao\conferir_pd.py'
MAIUSC = _os.path.normpath(_BASE + "/ferramentas_allos/checar_maiusculas.py")
CACOETES = r'C:\Users\gabri\ferramentas_producao\anti_vicio\cacoetes.txt'
CONFERIR_NORMA = os.path.join(os.path.abspath(os.path.join(AQUI, '..', '..')), 'acervo', 'scripts', 'conferir_norma.py')
TMP = _os.path.normpath(_BASE + "/_trabalho_tmp")
PAL_S = 2.86
RX_ID_JUNG = re.compile(r'^(CO|EP|HE|TC)\d{5}$')
RX_ASPAS = re.compile(r'«([^«»]+)»|“([^“”]+)”|"([^"\n]+)"')


@functools.lru_cache(maxsize=None)
def cfg_lente(nome):
    """Regras de conferência da lente (lente.json; para raposa e allos, o que o código tinha antes quando a lente.json não responde)."""
    return LL.carregar(nome)


def norm(s):
    return ' '.join(L.tokens(s))


def banco_jung():
    """id -> verbatim normalizado. Nunca a pasta "Perguntas do Gabriel" (o caminho é filtrado antes de ler)."""
    out = {}
    for nome in ('PASSADA_CONCEITUAL/conceito.tsv', 'PASSADA_EPISTEMOLOGICA/epistemologia.tsv',
                 'PASSADA_HEURISTICA/heuristica.tsv', 'PASSADA_HEURISTICA/tema_clinico.tsv'):
        p = os.path.join(BANCOS, nome)
        if 'perguntas do gabriel' in p.lower() or not os.path.exists(p):
            continue
        csv.field_size_limit(10 ** 8)
        with open(p, encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f, delimiter='\t'):
                out[r['id']] = norm(r.get('verbatim', ''))
    return out


def fala(f):
    return '\n'.join(b.get('texto', '') for b in f.get('blocos') or [])


def checar_citacoes(f, barras, avisos):
    fontes = f.get('fontes') or []
    jung = None
    ok_verbatim = []   # verbatim normalizados de fontes verificadas
    for i, fo in enumerate(fontes):
        fid, vb = fo.get('id', ''), norm(fo.get('verbatim', ''))
        if RX_ID_JUNG.match(fid):
            jung = jung if jung is not None else banco_jung()
            achado = jung.get(fid)
            if achado is None:
                barras.append({'tipo': 'citacao', 'onde': f'fontes[{i}]', 'msg': f'id de Jung inexistente nos bancos: {fid}'})
            elif not vb or vb not in achado:
                barras.append({'tipo': 'citacao', 'onde': f'fontes[{i}]', 'msg': f'verbatim não achado no banco para {fid}: {fo.get("verbatim", "")[:60]}'})
            else:
                ok_verbatim.append(vb)
        elif fid.startswith('ref-') or fid.startswith('rap-') or fid.startswith('all-'):
            ok_verbatim.append(vb)   # ficha de referência/própria: o verbatim é conferido pelo validador da ficha de origem
        else:
            ok_verbatim.append(vb)
            avisos.append({'tipo': 'fonte_externa', 'onde': f'fontes[{i}]', 'msg': f'fonte {fid}: acervo não conferível por script; o Gabriel confere antes de publicar (D5)'})
    # cada trecho entre aspas da fala precisa estar numa fonte; CIT com fonte é marcado para a checagem de cópia
    for b in f.get('blocos') or []:
        t = b.get('texto', '')
        trechos = [next(g for g in m.groups() if g) for m in RX_ASPAS.finditer(t)]
        for tr in trechos:
            nt = norm(tr)
            if len(nt.split()) < 6:
                continue
            if not any(nt in v or v in nt for v in ok_verbatim if v):
                barras.append({'tipo': 'citacao', 'onde': f'blocos[{b.get("ordem")}]',
                               'msg': 'citação entre aspas sem fonte conferida (D5: paráfrase atribuída): ' + tr[:70]})
        if b.get('b') == 'CIT':
            nt = norm(t)
            fid = next((fo.get('id') for fo in fontes if norm(fo.get('verbatim', '')) and norm(fo.get('verbatim', '')) in nt), None)
            if fid:
                b['fonte'] = fid
            elif trechos:
                pass   # já barrado acima


def checar_copia(f, barras, avisos):
    r = CC.conferir(f, None)
    f.setdefault('checagens', {})['copia'] = {k: r[k] for k in ('barra', 'motivos', 'reel_mais_proximo', 'maior_sequencia',
                                                              'contencao_5gramas', 'gancho_contencao')}
    if r['barra'] == 'sim':
        barras.append({'tipo': 'copia', 'onde': 'blocos', 'msg': '; '.join(r['motivos']) + f" (mais próximo: {r.get('reel_mais_proximo')})"})
    return r


def checar_pd(f, barras, avisos):
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as t:
        t.write(fala(f) + '\n')
        nome = t.name
    try:
        r = subprocess.run([PY, '-X', 'utf8', CONFERIR_PD, nome, '--publico'], capture_output=True, text=True, encoding='utf-8')
    finally:
        os.unlink(nome)
    saida = r.stdout
    def secao(titulo):
        m = re.search(r'== %s ==\n(.*?)(?=\n== |\nVEREDITO|\Z)' % titulo, saida, re.S)
        return [l.strip() for l in (m.group(1).splitlines() if m else []) if l.strip() and l.strip() != '(nada)']
    for l in secao('GRAVES'):
        barras.append({'tipo': 'publico', 'onde': 'fala', 'msg': 'conferir_pd --publico: ' + l[:200]})
    for l in secao('AVISOS'):
        avisos.append({'tipo': 'publico', 'onde': 'fala', 'msg': l[:200]})
    f.setdefault('checagens', {})['publico'] = 'ok' if not secao('GRAVES') else 'falhou'


def checar_norma(f, linha, barras, avisos):
    """O5 D3: lente com conferidores.conferidor_de_norma (gestao-clinica) liga acervo\\scripts\\conferir_norma.py ao roteiro.
    BARRA da frase = barra regra_sem_item_de_norma; AVISO = aviso. Lentes sem o campo (raposa, allos) nao passam por aqui."""
    c = LL.campo(LL.ler_json(linha), 'conferidores', 'conferidor_de_norma')
    cmd = (c or {}).get('comando') if isinstance(c, dict) else None
    if not cmd or 'conferir_norma.py' not in cmd:
        return
    m = re.search(r'--lastro\s+(amplo|estrito)', cmd)
    texto = '\n\n'.join((b.get('texto') or '').strip() for b in f.get('blocos') or [] if (b.get('texto') or '').strip())
    os.makedirs(TMP, exist_ok=True)
    tmp = os.path.join(TMP, 'conf_norma_%s.txt' % re.sub(r'[^A-Za-z0-9_.-]', '_', str(f.get('id') or 'roteiro')))
    open(tmp, 'w', encoding='utf-8').write(texto + '\n')
    r = subprocess.run([PY, '-X', 'utf8', CONFERIR_NORMA, tmp, '--json'] + (['--lastro', m.group(1)] if m else []),
                       capture_output=True, text=True, encoding='utf-8')
    try:
        j = json.loads(r.stdout)
    except Exception:
        avisos.append({'tipo': 'norma', 'onde': 'fala', 'msg': 'conferir_norma.py nao rodou (%s)' % (r.stderr or r.stdout)[:120]})
        return
    for it in j.get('itens') or []:
        ver = it.get('veredito')
        if ver == 'BARRA':
            barras.append({'tipo': 'regra_sem_item_de_norma', 'onde': 'fala', 'msg': '%s | %s' % (it['frase'][:110], '; '.join(it.get('motivos') or []))})
        elif ver == 'AVISO':
            avisos.append({'tipo': 'norma', 'onde': 'fala', 'msg': '%s | %s' % (it['frase'][:110], '; '.join(it.get('motivos') or []))})


def checar_duracao(f, linha, barras, avisos):
    n = len(fala(f).split())
    d = round(n / PAL_S, 1)
    f.setdefault('checagens', {})['duracao_s_estimada'] = d
    c = cfg_lente(linha)
    teto = c['teto_duracao_s']
    if teto is None or d <= teto:
        return
    if c['teto_modo'] == 'barra':
        barras.append({'tipo': 'duracao', 'onde': 'fala', 'msg': f'{n} palavras = {d} s > {teto} s (ROT-8)'})
    else:
        quem = '3 min (teto do Instagram)' if teto == 180 else f'{teto} s'
        avisos.append({'tipo': 'duracao', 'onde': 'fala', 'msg': f'{d} s passa de {quem}'})


def ruim_maiuscula(t):
    """Mesma regra de E:\\PerfilGabriel\\ferramentas_allos\\checar_maiusculas.py (ruim): o script dele roda na importação, então a regra vai copiada."""
    t = t.strip()
    if not t or t.startswith('...') or t.startswith('…'):
        return False
    c = t.lstrip('«"“(\'–—-…. ')[:1]
    return bool(c and c.isalpha() and c.islower())


def checar_maiusculas(f, barras):
    for campo in ('gancho_tela',):
        t = f.get(campo) or ''
        if t and ruim_maiuscula(t):
            barras.append({'tipo': 'maiuscula', 'onde': campo, 'msg': 'texto de tela começa em minúscula (TXT-2): ' + t[:50]})


def checar_legenda(f, barras):
    leg = f.get('legenda') or {}
    texto = leg.get('texto') or '\n\n'.join(b.get('texto', '') for b in leg.get('blocos') or [])
    n = len(texto)
    if not 2000 <= n <= 2200:
        barras.append({'tipo': 'legenda', 'onde': 'legenda.texto', 'msg': f'{n} caracteres; a régua (REL-4) é 2.000 a 2.200'})
    pk = (leg.get('palavra_chave_125') or '').strip()
    if not pk:
        barras.append({'tipo': 'legenda', 'onde': 'palavra_chave_125', 'msg': 'palavra-chave não informada'})
    elif norm(pk) not in norm(texto[:125]):
        barras.append({'tipo': 'legenda', 'onde': 'legenda.texto', 'msg': f'palavra-chave "{pk}" fora dos primeiros 125 caracteres'})
    if not re.search(r'(?i)\bcomenta\s+\S+', texto):
        barras.append({'tipo': 'legenda', 'onde': 'legenda.texto', 'msg': 'falta "Comenta <palavra> que eu te mando o vídeo"'})
    if '#' in texto:
        barras.append({'tipo': 'legenda', 'onde': 'legenda.texto', 'msg': 'hashtag na legenda (REL-4: sem hashtag)'})


RX_ANGULAR = re.compile(r'[«»“”‘’]')


def checar_aspas(f, barras):
    """Regra dura (sem vícios): aspas retas em todo texto da fala; nunca « » nem aspas curvas."""
    for b in f.get('blocos') or []:
        m = RX_ANGULAR.search(b.get('texto', ''))
        if m:
            barras.append({'tipo': 'aspas', 'onde': f'blocos[{b.get("ordem")}]', 'msg': f'aspa não reta ({m.group(0)}): use " "'})


def checar_rot4(f, linha, barras):
    if not cfg_lente(linha)['sem_cta']:
        return
    for b in f.get('blocos') or []:
        if b.get('b') in ('CTA', 'PUBLI'):
            barras.append({'tipo': 'rot4', 'onde': f'blocos[{b.get("ordem")}]', 'msg': 'fecho da Raposa sem CTA (ROT-4): bloco ' + b['b']})


def historico(linha, arq=None):
    p = arq or os.path.join(MAQ, f'historico_{linha}.jsonl')
    if not os.path.exists(p):
        return []
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def abertura(f):
    b = (f.get('blocos') or [{}])[0].get('texto', '')
    return ' '.join(b.lower().split()[:3])


def fecho(f):
    b = (f.get('blocos') or [{}])[-1].get('texto', '')
    return ' '.join(b.lower().split()[:3])


def checar_vicios(f, linha, avisos, arq=None):
    """CTX-3: só avisa, nunca barra; pede conferir o contexto, não troca por rodízio."""
    h = historico(linha, arq)[-5:]
    campos = {'formato': f.get('formato'), 'forma_central': (f.get('forma_central') or '').split(' ')[0].rstrip(':—-'),
              'abertura_molde': abertura(f), 'fecho_formula': fecho(f)}
    f.setdefault('checagens', {})['vicios'] = []
    for c, v in campos.items():
        if not v:
            continue
        n = sum(1 for x in h if x.get(c) == v)
        if n + 1 > 2:   # mais de 2 das últimas 5 peças contando a atual (CTX-3, números provisórios)
            m = f'{c} "{v}" aparece em {n} das últimas {len(h)} peças da linha (com esta passa de 2): conferir se o contexto pede'
            avisos.append({'tipo': 'vicio', 'onde': c, 'msg': m})
            f['checagens']['vicios'].append(m)
    fl = fala(f).lower()
    canais = cfg_lente(linha)['canais_cacoete']
    for l in open(CACOETES, encoding='utf-8') if os.path.exists(CACOETES) else []:
        if l.startswith('#') or not l.strip():
            continue
        p = l.rstrip('\n').split('\t')
        if len(p) >= 3 and p[0] in canais and re.search(p[2], fl):
            m = f'cacoete "{p[1]}" na fala (aviso CTX-3, confira o contexto)'
            avisos.append({'tipo': 'vicio', 'onde': 'fala', 'msg': m})
            f['checagens']['vicios'].append(m)


RX_CONSELHO = re.compile(r'(?i)\b(?:parar de|pare de|pergunte|tente|tenta|fa[çc]a|comece|deixe|aprenda|lembre(?:-se)?|permita|observe|experimente|escolha|busque|procure|respire|perdoe|aceite|confie|n[ãa]o (?:tente|force|insista|espere)|voc[êe] (?:precisa|deve|tem que)|[ée] preciso|o (?:único|melhor) jeito)\b')
RX_SEU = re.compile(r'(?i)\b(?:seu|sua|seus|suas|a gente)\b')
RX_MEC = re.compile(r'(?i)\b(?:c[ée]rebro|mente|mem[óo]ria|corpo|cabe[çc]a|sistema|h[áa]bito|aten[çc][ãa]o|instinto|rea[çc][ãa]o|rotina|lembran[çc]a|emo[çc][ãa]o|cren[çc]a|pensamento)\b')


def checar_fala_indireta(textos, linha, avisos):
    """Preferência do Gabriel (11/12): Raposa fala de modo indireto (3ª pessoa + mecanismo em "seu/a gente"); fecho é laço, sem conselho. Só avisa."""
    if not cfg_lente(linha)['fala_indireta']:
        return
    textos = [t for t in textos if t and t.strip()]
    if not textos:
        return
    fecho_txt = ' '.join(textos[-3:])
    m = RX_CONSELHO.search(fecho_txt)
    if m:
        avisos.append({'tipo': 'fala_indireta', 'onde': 'fecho', 'msg': f'fecho com conselho/instrução ("{m.group(0)}"): o fecho da Raposa é laço, sem conselho (preferência 11/12); confira o contexto'})
    achou = any(RX_SEU.search(fr) and RX_MEC.search(fr) for t in textos for fr in re.split(r'(?<=[.!?])\s+', t))
    if not achou:
        avisos.append({'tipo': 'fala_indireta', 'onde': 'fala', 'msg': 'nenhum "seu/sua/a gente" ligado a mecanismo (cérebro, memória, corpo...): falta pôr o mecanismo em quem assiste (preferência 11/12)'})


def conferir(f, linha, historico_arq=None, modo='sem_vicios'):
    barras, avisos = [], []
    v = V.validar(f, {}, L.VOCAB_DIR)
    for x in v['falhas']:
        barras.append({'tipo': x['tipo'], 'onde': x['onde'], 'msg': x['msg']})
    for a in v['avisos']:
        if not a.startswith('esqueleto (sem fichado_por)'):
            avisos.append({'tipo': 'validador', 'onde': '-', 'msg': a})
    checar_citacoes(f, barras, avisos)     # marca CIT com fonte antes da cópia
    checar_copia(f, barras, avisos)
    if cfg_lente(linha)['publico_pd']:
        checar_pd(f, barras, avisos)
    checar_duracao(f, linha, barras, avisos)
    checar_norma(f, linha, barras, avisos)
    if modo == 'sem_vicios':
        checar_aspas(f, barras)
        checar_rot4(f, linha, barras)   # trava da lente (regra_de_fecho.sem_cta da lente.json: raposa); vale nos dois modos
    else:
        checar_maiusculas(f, barras)
        if cfg_lente(linha)['regua_legenda']:
            checar_legenda(f, barras)
        checar_rot4(f, linha, barras)
        checar_vicios(f, linha, avisos, historico_arq)
        checar_fala_indireta([b.get('texto', '') for b in f.get('blocos') or []], linha, avisos)
    f['checagens']['avisos'] = [a['msg'] for a in avisos]
    f['checagens']['citacoes'] = 'ok' if not [b for b in barras if b['tipo'] == 'citacao'] else 'falhou'
    return {'id': f.get('id'), 'barra': 'sim' if barras else 'nao', 'barras': barras, 'avisos': avisos}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('alvo')
    ap.add_argument('--lente', '--linha', dest='lente', help='nome da lente (pasta em acervo\\lentes\\); --linha é sinônimo')
    ap.add_argument('--saida')
    ap.add_argument('--historico')
    ap.add_argument('--modo', choices=('sem_vicios', 'preferencias'), default='sem_vicios')
    a = ap.parse_args()
    pauta = a.alvo if os.path.isdir(a.alvo) else None
    caminho = os.path.join(a.alvo, 'ficha.json') if pauta else a.alvo
    f = json.load(open(caminho, encoding='utf-8'))
    linha = a.lente or f.get('linha')
    linha = LL.validar_nome(linha if linha and linha != '—' else 'raposa')
    res = conferir(f, linha, a.historico, a.modo)
    s = json.dumps(res, ensure_ascii=False, indent=1)
    destino = a.saida or (os.path.join(pauta, 'conferencia.json') if pauta else None)
    if destino:
        open(destino, 'w', encoding='utf-8').write(s)
    if pauta:
        json.dump(f, open(caminho, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)   # checagens gravadas na ficha
    print(s)
    sys.exit(1 if res['barra'] == 'sim' else 0)


if __name__ == '__main__':
    main()

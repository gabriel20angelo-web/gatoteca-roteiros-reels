"""OS M2: lista dos Reels do topo de cada perfil para a biblioteca de moldes.

Uso: python -I -X utf8 selecionar_topo.py [--teto 8]

Lê dados/<perfil>.jsonl e seguidores.json; grava selecao.tsv, selecao.jsonl,
SELECAO.md, selecao_proprios.tsv e selecao_proprios.jsonl nesta pasta.
Nenhuma chamada de IA. Rodar de novo com as mesmas fontes dá os mesmos arquivos.

Razão: a mesma definição do moldes/agregar.py (views dividido pela mediana de
views do perfil), mais a versão com a mediana da janela de 60 dias para cada lado.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
import argparse, collections, csv, datetime, glob, json, os, re, statistics as st

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
DADOS = os.path.join(RAIZ, 'dados')
SEGUIDORES = os.path.join(RAIZ, 'seguidores.json')
PROPRIOS = _os.path.normpath(_BASE + "/producao/analise_instagram/2026-12-10_coleta_completa/dados")

MIN_PALAVRAS = 40      # Reel com fala
MIN_DIAS = 15          # maduro: dias entre a publicação e a coleta
MAX_DURACAO = 180.0    # acima disso a transcrição foi cortada nos 3 min
JANELA_DIAS = 60       # para cada lado
JANELA_MIN = 20        # Reels na janela para valer a mediana da janela
SEMELHANCA = 0.6       # fração de trechos de 4 palavras em comum (repostagem)

COLUNAS = ['perfil', 'codigo', 'url', 'data', 'duracao_s', 'palavras', 'views', 'razao',
           'razao_janela', 'alcance', 'seguidores', 'base_da_razao']


def dia(s):
    try:
        return datetime.date.fromisoformat((s or '')[:10])
    except ValueError:
        return None


def trechos(texto):
    p = re.findall(r'\w+', (texto or '').lower())
    return {' '.join(p[i:i + 4]) for i in range(max(0, len(p) - 3))}


def parecido(a, b):
    if not a or not b:
        return False
    return len(a & b) / min(len(a), len(b)) >= SEMELHANCA


def num(x, casas=3):
    return '' if x is None else f'{x:.{casas}f}'


def gravar(nome, texto):
    with open(os.path.join(AQUI, nome), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(texto)


def ler_perfil(arq):
    """Devolve os Reels do arquivo (código repetido: vale a última linha) e as linhas ruins."""
    reels = {}; ruins = 0
    with open(arq, encoding='utf-8') as fh:
        for l in fh:
            if not l.strip():
                continue
            try:
                r = json.loads(l)
            except ValueError:
                ruins += 1; continue
            reels[r['codigo']] = r
    return [reels[c] for c in sorted(reels)], ruins


NATUREZA = os.path.join(RAIZ, 'limpeza', 'natureza.jsonl')
FORA = collections.Counter()   # Reels com fala, maduros, até 3 min, tirados por fora_de_roteiro (por natureza)


def ler_fora():
    fora = {}
    if os.path.exists(NATUREZA):
        for l in open(NATUREZA, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                if r.get('fora_de_roteiro'):
                    fora[(r['perfil'], r['codigo'])] = r.get('natureza')
    return fora


def selecionar(teto):
    fora_rot = ler_fora()
    seg = {}
    if os.path.exists(SEGUIDORES):
        seg = {k: (v or {}).get('seguidores') for k, v in json.load(open(SEGUIDORES, encoding='utf-8')).items()}
    linhas = []; textos = []; quadro = []
    for arq in sorted(glob.glob(os.path.join(DADOS, '*.jsonl'))):
        perfil = os.path.basename(arq)[:-len('.jsonl')]
        coleta = datetime.date.fromtimestamp(os.path.getmtime(arq))
        reels, ruins = ler_perfil(arq)
        q = collections.OrderedDict(perfil=perfil, coleta=coleta.isoformat(), total=len(reels), ruins=ruins,
                                    base=0, com_fala=0, maduros=0, inteiros=0, acima_de_1=0,
                                    repostagens=0, escolhidos=0, mediana=None)
        for r in reels:
            r['_dia'] = dia(r.get('data'))
            r['_pal'] = len((r.get('transcricao') or '').split())
            r['_maduro'] = r['_dia'] is not None and (coleta - r['_dia']).days >= MIN_DIAS
        # população da mediana: Reels maduros com views (o imaturo ainda não fechou as views)
        base = [r for r in reels if r['_maduro'] and r.get('visualizacoes') is not None]
        q['base'] = len(base)
        mediana = st.median([r['visualizacoes'] for r in base]) if base else None
        q['mediana'] = mediana
        cand = []
        for r in reels:
            v = r.get('visualizacoes')
            if r['_pal'] < MIN_PALAVRAS:
                continue
            q['com_fala'] += 1
            if not r['_maduro'] or v is None:
                continue
            q['maduros'] += 1
            if (r.get('duracao_s') or 0) > MAX_DURACAO:
                continue
            q['inteiros'] += 1
            if (perfil, r['codigo']) in fora_rot:
                FORA[fora_rot[(perfil, r['codigo'])]] += 1
                continue
            if not mediana:
                continue
            razao = round(v / mediana, 3)
            jan = [b['visualizacoes'] for b in base if abs((b['_dia'] - r['_dia']).days) <= JANELA_DIAS]
            mj = st.median(jan) if len(jan) >= JANELA_MIN else None
            razao_j = round(v / mj, 3) if mj else None
            usada = razao_j if razao_j is not None else razao
            if usada <= 1:
                continue
            q['acima_de_1'] += 1
            cand.append((-usada, -v, r['codigo'], r, razao, razao_j))
        cand.sort(key=lambda c: c[:3])
        escolhidos = []
        for _, _, _, r, razao, razao_j in cand:
            if len(escolhidos) >= teto:
                break
            t = trechos(r.get('transcricao'))
            if any(parecido(t, e[0]) for e in escolhidos):
                q['repostagens'] += 1; continue
            escolhidos.append((t, r, razao, razao_j))
        q['escolhidos'] = len(escolhidos)
        s = seg.get(perfil)
        for _, r, razao, razao_j in escolhidos:
            v = r['visualizacoes']
            linhas.append([perfil, r['codigo'], r.get('url') or '', r['_dia'].isoformat(),
                           num(r.get('duracao_s'), 1), str(r['_pal']), str(v), num(razao), num(razao_j),
                           num(v / s) if s else '', '' if s is None else str(s),
                           'janela' if razao_j is not None else 'perfil'])
            textos.append({'id': f'{perfil}/{r["codigo"]}', 'texto': (r.get('transcricao') or '').strip()})
        quadro.append(q)
    return linhas, textos, quadro


def motivo(q):
    if q['total'] == 0:
        return 'arquivo vazio'
    if q['com_fala'] == 0:
        return f'nenhum Reel com {MIN_PALAVRAS} palavras ou mais'
    if q['maduros'] == 0:
        return f'nenhum Reel com fala e {MIN_DIAS} dias ou mais na data da coleta ({q["coleta"]})'
    if q['inteiros'] == 0:
        return 'todos os Reels maduros passam de 3 min (transcrição cortada)'
    return 'nenhum Reel com razão acima de 1'


def relatorio(linhas, quadro, teto):
    palavras = [int(l[5]) for l in linhas]
    por = collections.Counter(l[0] for l in linhas)
    fora = [q for q in quadro if q['escolhidos'] == 0]
    L = ['# Seleção dos Reels do topo (OS M2)', '',
         f'Gerado por `selecionar_topo.py` (teto por perfil: {teto}). Fonte: `dados\\<perfil>.jsonl` e `seguidores.json`.', '',
         f'- Total na lista: {len(linhas)} Reels de {len(por)} perfis ({len(quadro)} perfis lidos).',
         f'- Mediana de palavras da lista: {num(st.median(palavras), 1) if palavras else "-"}.',
         f'- Perfis com o teto cheio ({teto}): {sum(1 for n in por.values() if n == teto)}; com menos: {sum(1 for n in por.values() if n < teto)}; de fora: {len(fora)}.',
         f'- Razão pela janela de {JANELA_DIAS} dias: {sum(1 for l in linhas if l[11] == "janela")} Reels; pela mediana do perfil inteiro: {sum(1 for l in linhas if l[11] == "perfil")}.',
         f'- Com alcance (perfil com seguidores no `seguidores.json`): {sum(1 for l in linhas if l[9])} Reels; sem: {sum(1 for l in linhas if not l[9])}.',
         f'- Repostagens puladas (quase iguais a um já escolhido do mesmo perfil): {sum(q["repostagens"] for q in quadro)}.',
         f'- Reels com fala e maduros deixados de fora por passarem de 3 min: {sum(q["maduros"] - q["inteiros"] for q in quadro)}.',
         f'- Fora por `fora_de_roteiro` (natureza; entre os com fala, maduros e até 3 min, antes da razão): {sum(FORA.values())} ({", ".join(f"{k} {v}" for k, v in sorted(FORA.items()))}).',
         '', '## Regras aplicadas', '',
         '- Exclui os Reels com `fora_de_roteiro` verdadeiro em `limpeza\\natureza.jsonl` (a mediana do perfil continua pelos maduros todos).',
         f'- Fala: {MIN_PALAVRAS} palavras ou mais na transcrição. Maduro: {MIN_DIAS} dias ou mais entre a publicação e a coleta.',
         '- Data da coleta: o dado não traz; vale a data de modificação do arquivo do perfil (coluna "coleta" abaixo).',
         f'- Transcrição cortada: não há marca no dado; sai todo Reel com mais de {MAX_DURACAO:.0f} s.',
         f'- Repostagem: {SEMELHANCA:.0%} ou mais dos trechos de 4 palavras do texto menor aparecem no outro.',
         '- Mediana: views dos Reels maduros do perfil (com ou sem fala). `razao` = views ÷ mediana do perfil inteiro; '
         f'`razao_janela` = views ÷ mediana dos Reels a até {JANELA_DIAS} dias de distância, só quando a janela tem {JANELA_MIN} ou mais (senão vazia).',
         '- A ordem e o corte "acima de 1" usam a razão da janela quando ela existe, senão a do perfil (`base_da_razao` diz qual).',
         '', '## Por perfil', '',
         '| perfil | coleta | Reels | com fala | maduros | até 3 min | razão acima de 1 | repostagens puladas | na lista | mediana de views | seguidores |',
         '|---|---|---|---|---|---|---|---|---|---|---|']
    segs = {l[0]: l[10] for l in linhas}
    for q in quadro:
        L.append(f'| {q["perfil"]} | {q["coleta"]} | {q["total"]} | {q["com_fala"]} | {q["maduros"]} | {q["inteiros"]} | '
                 f'{q["acima_de_1"]} | {q["repostagens"]} | {q["escolhidos"]} | '
                 f'{num(q["mediana"], 0) if q["mediana"] is not None else "-"} | {segs.get(q["perfil"]) or "-"} |')
    L += ['', '## Perfis que ficaram de fora', '']
    L += [f'- {q["perfil"]}: {motivo(q)}.' for q in fora] or ['Nenhum.']
    ruins = sum(q['ruins'] for q in quadro)
    if ruins:
        L += ['', f'Linhas que não fecham como JSON (puladas): {ruins}.']
    return '\n'.join(L) + '\n'


def proprios():
    """Reels do próprio Gabriel: todos os que têm transcrição, com as views."""
    pasta = os.path.join(PROPRIOS, 'transcricoes_postados')
    if not os.path.isdir(pasta):
        return None

    def tabela(nome):
        arq = os.path.join(PROPRIOS, nome)
        if not os.path.exists(arq):
            return {}
        with open(arq, encoding='utf-8-sig', newline='') as fh:
            return {r['post_id']: r for r in csv.DictReader(fh)}

    met = tabela('metricas-por-post.csv'); inv = tabela('inventario.csv')
    linhas = []; textos = []
    for arq in sorted(glob.glob(os.path.join(pasta, '*.txt'))):
        post = os.path.basename(arq)[:-4].split('_')[-1]
        texto = ' '.join(open(arq, encoding='utf-8-sig').read().split())
        if not texto:
            continue
        m = met.get(post, {}); i = inv.get(post, {})
        url = i.get('url', '')
        cod = re.search(r'/(?:reel|p)/([^/?]+)', url)
        codigo = cod.group(1) if cod else post
        linhas.append(['proprio', codigo, url, (i.get('data_hora_America_Recife') or '')[:10],
                       i.get('duracao_segundos', ''), str(len(texto.split())), m.get('Views', ''),
                       post, m.get('formato') or i.get('formato', ''), m.get('trial_status') or i.get('trial_status', '')])
        textos.append({'id': f'proprio/{codigo}', 'texto': texto})
    cab = ['perfil', 'codigo', 'url', 'data', 'duracao_s', 'palavras', 'views', 'post_id', 'formato', 'trial_status']
    gravar('selecao_proprios.tsv', '\n'.join('\t'.join(x) for x in [cab] + linhas) + '\n')
    gravar('selecao_proprios.jsonl', ''.join(json.dumps(t, ensure_ascii=False) + '\n' for t in textos))
    return len(linhas), sum(1 for l in linhas if l[6])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--teto', type=int, default=8, help='máximo de Reels por perfil')
    a = ap.parse_args()
    linhas, textos, quadro = selecionar(a.teto)
    gravar('selecao.tsv', '\n'.join('\t'.join(x) for x in [COLUNAS] + linhas) + '\n')
    gravar('selecao.jsonl', ''.join(json.dumps(t, ensure_ascii=False) + '\n' for t in textos))
    gravar('SELECAO.md', relatorio(linhas, quadro, a.teto))
    print(f'selecao: {len(linhas)} Reels de {len({l[0] for l in linhas})} perfis')
    p = proprios()
    print('proprios: pasta não achada' if p is None else f'proprios: {p[0]} com transcrição, {p[1]} com views')


if __name__ == '__main__':
    main()

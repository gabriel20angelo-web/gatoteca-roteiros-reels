"""Junta todos os anotados_*.jsonl e gera MOLDES.md (só tabelas, sem conclusões).

Uso: python -I -X utf8 agregar.py
"""
import json, glob, os, statistics as st, collections

AQUI = os.path.dirname(os.path.abspath(__file__))
VOCAB = json.load(open(os.path.join(AQUI, 'vocabulario.json'), encoding='utf-8'))
POUCO = 5  # abaixo disso a linha leva aviso de amostra pequena

reels = {}
for f in sorted(glob.glob(os.path.join(AQUI, 'anotados_*.jsonl'))):
    for l in open(f, encoding='utf-8'):
        if l.strip():
            r = json.loads(l); reels[r['codigo']] = r  # código repetido: vale o último arquivo
reels = [r for r in reels.values() if r.get('blocos')]

# mediana de views por perfil, para a razão (views / mediana do perfil)
por_perfil = collections.defaultdict(list)
for r in reels:
    if r.get('visualizacoes') is not None:
        por_perfil[r['perfil']].append(r['visualizacoes'])
med_perfil = {p: st.median(v) for p, v in por_perfil.items()}
for r in reels:
    v = r.get('visualizacoes'); m = med_perfil.get(r['perfil'])
    r['razao'] = (v / m) if (v is not None and m) else None


SEG = {}
_sj = os.path.join(AQUI, '..', 'seguidores.json')
if os.path.exists(_sj):
    SEG = {k: (v or {}).get('seguidores') for k, v in json.load(open(_sj, encoding='utf-8')).items()}
for r in reels:
    v = r.get('visualizacoes'); s_ = SEG.get(r['perfil'])
    r['alcance'] = (v / s_) if (v is not None and s_) else None


def med(xs, fmt='{:,.0f}'):
    xs = [x for x in xs if x is not None]
    return fmt.format(st.median(xs)).replace(',', '.') if xs else '-'


def aviso(n):
    return ' (amostra pequena)' if n < POUCO else ''


def colapsar(seq):
    out = []
    for b in seq:
        if out and out[-1] == b:
            continue
        out.append(b)
    return out


def esqueleto_codigo(r):
    seq = [('ITEM+' if b['b'] == 'ITEM' else b['b']) for b in r['blocos']]
    return ' > '.join(colapsar(seq))


def esqueleto_funcao(r):
    seq = [VOCAB.get(b['b'], {}).get('funcao', '?') for b in r['blocos'] if b['b'] not in ('CTA', 'PUBLI')]
    return ' > '.join(colapsar(seq))


def abertura(r, n):
    return ' > '.join(b['b'] for b in r['blocos'][:n])


def tabela_padrao(titulo, chave, minimo=2):
    g = collections.defaultdict(list)
    for r in reels:
        g[chave(r)].append(r)
    linhas = sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    out = [f'\n## {titulo}\n', '| padrão | n | mediana de views | mediana da razão (views ÷ mediana do perfil) | mediana do alcance (views ÷ seguidores) | perfis |', '|---|---|---|---|---|---|']
    raros = 0
    for k, rs in linhas:
        if len(rs) < minimo:
            raros += 1; continue
        perfis = len({r['perfil'] for r in rs})
        out.append(f'| {k} | {len(rs)}{aviso(len(rs))} | {med([r.get("visualizacoes") for r in rs])} | '
                   f'{med([r["razao"] for r in rs], "{:.2f}")} | {med([r["alcance"] for r in rs], "{:.2f}")} | {perfis} |')
    out.append(f'\nPadrões com menos de {minimo} Reels (fora da tabela): {raros}.')
    return out


L = ['# Moldes de roteiro dos Reels de referência', '',
     f'Gerado por `agregar.py` a partir de {len(reels)} Reels anotados ({", ".join(os.path.basename(f) for f in sorted(glob.glob(os.path.join(AQUI, "anotados_*.jsonl"))))}).',
     'Nota: razão = desempenho dentro do próprio perfil (views ÷ mediana do perfil); alcance = o quanto passou da própria base (views ÷ seguidores).',
     'Perfil pequeno com alcance alto vale mais; perfil gigante também vale, mas passar da base é mais fácil.',
     'Só tabelas, sem conclusões. Views brutas misturam perfis de tamanhos muito diferentes; a "razão" (views ÷ mediana do perfil) compara cada Reel com o próprio perfil.',
     f'Toda linha com menos de {POUCO} Reels leva "(amostra pequena)": não serve para conclusão sozinha.', '']

L.append('\n## Perfis\n')
L.append('| perfil | seguidores | Reels anotados | mediana de views | blocos por Reel (mediana) |')
L.append('|---|---|---|---|---|')
for p in sorted(por_perfil, key=lambda p: -len(por_perfil[p])):
    rs = [r for r in reels if r['perfil'] == p]
    L.append(f'| @{p} | {SEG.get(p) if SEG.get(p) is not None else "-"} | {len(rs)} | {med(por_perfil[p])} | {med([len(r["blocos"]) for r in rs], "{:.0f}")} |')

# frequência, duração e posição de cada bloco
cont = collections.Counter(); pres = collections.defaultdict(set)
dur_s = collections.defaultdict(list); dur_pct = collections.defaultdict(list); pos = collections.defaultdict(list)
for r in reels:
    D = r.get('duracao_s') or 0
    for b in r['blocos']:
        cont[b['b']] += 1; pres[b['b']].add(r['codigo'])
        pct = b['fim'] - b['ini']
        dur_pct[b['b']].append(pct); dur_s[b['b']].append(pct * D / 100); pos[b['b']].append(b['ini'])
L.append('\n## Frequência, duração e posição de cada bloco\n')
L.append('Duração estimada pela fração de palavras × duração do vídeo. Posição = início do bloco em % do vídeo.\n')
L.append('| bloco | nome | função | registro | ocorrências | Reels com o bloco | % dos Reels | duração (s, mediana) | duração (% do vídeo, mediana) | posição de início (mediana) | mediana de views dos Reels com o bloco | razão (mediana) | alcance (mediana) |')
L.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for b, n in cont.most_common():
    rs = [r for r in reels if r['codigo'] in pres[b]]
    v = VOCAB.get(b, {})
    L.append(f'| {b} | {v.get("nome", "?")} | {v.get("funcao", "?")} | {v.get("registro", "?")} | {n} | {len(rs)}{aviso(len(rs))} | '
             f'{100 * len(rs) / len(reels):.0f}% | {med(dur_s[b], "{:.1f}")} | {med(dur_pct[b], "{:.0f}")}% | {med(pos[b], "{:.0f}")}% | '
             f'{med([r.get("visualizacoes") for r in rs])} | {med([r["razao"] for r in rs], "{:.2f}")} |')
faltam = [b for b in VOCAB if b not in cont]
if faltam:
    L.append(f'\nBlocos do vocabulário que não apareceram: {", ".join(faltam)}.')

# o que vem depois de cada bloco (pares)
pares = collections.Counter()
for r in reels:
    s = colapsar([b['b'] for b in r['blocos']])
    pares.update(zip(s, s[1:]))
L.append('\n## Pares mais comuns (bloco > bloco seguinte)\n')
L.append('| par | vezes |'); L.append('|---|---|')
for (a, b), n in pares.most_common(30):
    L.append(f'| {a} > {b} | {n} |')

# fechamento
L += tabela_padrao('Primeiro bloco', lambda r: abertura(r, 1), 1)
L += tabela_padrao('Abertura de 2 blocos', lambda r: abertura(r, 2))
L += tabela_padrao('Abertura de 3 blocos', lambda r: abertura(r, 3))
L += tabela_padrao('Último bloco de conteúdo (sem CTA e PUBLI)',
                   lambda r: ([b['b'] for b in r['blocos'] if b['b'] not in ('CTA', 'PUBLI')] or ['(só CTA/PUBLI)'])[-1], 1)
L += tabela_padrao('Esqueleto por função (sem CTA e PUBLI; repetições juntadas)', esqueleto_funcao)
L += tabela_padrao('Esqueleto por bloco (repetições juntadas; itens seguidos = ITEM+)', esqueleto_codigo)

open(os.path.join(AQUI, 'MOLDES.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print(f'MOLDES.md gerado com {len(reels)} Reels')

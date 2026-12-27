"""Parte calculada das fichas de formato (plano 6). Saida: maquina/formatos/formatos_calc.json e <COD>.md (bloco calculado).
Uso: python -X utf8 formatos_calc.py
"""
import json, glob, os, statistics as st, collections
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, '..', '..'))
SAIDA = os.path.join(RAIZ, 'maquina', 'formatos')
os.makedirs(SAIDA, exist_ok=True)
POUCO, MIN = 5, 3
FORM = json.load(open(os.path.join(RAIZ, 'maquina', 'vocab', 'formatos.json'), encoding='utf-8'))
NOME2COD = {v['nome']: k for k, v in FORM.items()}
VOC = json.load(open(os.path.join(RAIZ, 'moldes', 'vocabulario.json'), encoding='utf-8'))
SEG = {k: (v or {}).get('seguidores') for k, v in json.load(open(os.path.join(RAIZ, 'seguidores.json'), encoding='utf-8')).items()}

reels = {}
for f in sorted(glob.glob(os.path.join(RAIZ, 'moldes', 'anotados_*.jsonl'))):
    for l in open(f, encoding='utf-8'):
        if l.strip():
            r = json.loads(l); reels[r['codigo']] = r
reels = {k: r for k, r in reels.items() if r.get('blocos')}
cat = {}
for l in open(os.path.join(RAIZ, 'categorias', 'reels_categorizados.jsonl'), encoding='utf-8'):
    if l.strip():
        r = json.loads(l); cat[r['codigo']] = r

pp = collections.defaultdict(list)
for r in reels.values():
    if r.get('visualizacoes') is not None: pp[r['perfil']].append(r['visualizacoes'])
medp = {p: st.median(v) for p, v in pp.items()}
for r in reels.values():
    v = r.get('visualizacoes'); m = medp.get(r['perfil']); s = SEG.get(r['perfil'])
    r['razao'] = v / m if v is not None and m else None
    r['alcance'] = v / s if v is not None and s else None
    c = cat.get(r['codigo'], {})
    r['cod'] = NOME2COD.get(c.get('formato'))
    r['gancho_tipo'] = c.get('tipo_gancho')

def med(xs, nd=2):
    xs = [x for x in xs if x is not None]
    return round(st.median(xs), nd) if xs else None
def esq(r):
    out = []
    for b in r['blocos']:
        c = 'ITEM+' if b['b'] == 'ITEM' else b['b']
        if not out or out[-1] != c: out.append(c)
    return ' > '.join(out)
def esqf(r):
    out = []
    for b in r['blocos']:
        if b['b'] in ('CTA', 'PUBLI'): continue
        c = VOC.get(b['b'], {}).get('funcao', '?')
        if not out or out[-1] != c: out.append(c)
    return ' > '.join(out)
def faixa(p):
    s = SEG.get(p)
    return 'sem dado' if s is None else ('<10 mil' if s < 10000 else '10 a 100 mil' if s < 100000 else '>100 mil')
def pos(r, cod):
    return [b['ini'] for b in r['blocos'] if b['b'] == cod]

RAZ_G = med([r['razao'] for r in reels.values()]); ALC_G = med([r['alcance'] for r in reels.values()], 4)
res = {'_global': {'n': len(reels), 'razao_mediana': RAZ_G, 'alcance_mediano': ALC_G,
                   'regra_marca': 'bom nas duas = razao >= 1 e alcance >= mediana global; so razao; so alcance; nenhuma (n>=2)'}}
sem_cod = [k for k, r in reels.items() if not r['cod']]
for cod, info in FORM.items():
    rs = [r for r in reels.values() if r['cod'] == cod]
    n = len(rs)
    d = {'codigo': cod, 'nome': info['nome'], 'gera_maquina': info['gera_maquina'], 'n': n,
         'amostra': 'insuficiente' if n < MIN else ('pequena' if n < POUCO else 'ok'),
         'razao_mediana': med([r['razao'] for r in rs]), 'alcance_mediano': med([r['alcance'] for r in rs], 4),
         'duracao_s_mediana': med([r.get('duracao_s') for r in rs], 0), 'blocos_mediana': med([len(r['blocos']) for r in rs], 0),
         'perfis': len({r['perfil'] for r in rs})}
    for nm, c in (('vira', 'VIRA'), ('cta', 'CTA')):
        ps = [p for r in rs for p in pos(r, c)[:1]]
        d[nm] = {'reels_com': sum(1 for r in rs if pos(r, c)), 'pct_reels': round(100 * sum(1 for r in rs if pos(r, c)) / n) if n else 0,
                 'posicao_pct_mediana': med(ps, 0)}
    d['primeiro_bloco'] = collections.Counter(r['blocos'][0]['b'] for r in rs).most_common(3)
    d['gancho_tipo'] = collections.Counter(r['gancho_tipo'] for r in rs if r['gancho_tipo']).most_common(3)
    def tabela(chave):
        g = collections.defaultdict(list)
        for r in rs: g[chave(r)].append(r)
        esqs = []
        for k, x in sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            if len(x) < 2: continue
            rz, al = med([r['razao'] for r in x]), med([r['alcance'] for r in x], 4)
            a, b = (rz is not None and rz >= 1), (al is not None and al >= ALC_G)
            marca = 'bom nas duas' if a and b else 'so razao' if a else 'so alcance' if b else 'nenhuma'
            esqs.append({'esqueleto': k, 'n': len(x), 'amostra_pequena': len(x) < POUCO, 'razao_mediana': rz, 'alcance_mediano': al,
                         'marca': marca, 'faixas_seguidores': dict(collections.Counter(faixa(r['perfil']) for r in x)),
                         'exemplos': [r['codigo'] for r in sorted(x, key=lambda r: -(r['razao'] or 0))[:3]]})
            if len(esqs) == 5: break
        return esqs, sum(1 for x in g.values() if len(x) == 1)
    d['esqueletos'], d['esqueletos_unicos'] = tabela(esq)
    d['esqueletos_funcao'], d['esqueletos_funcao_unicos'] = tabela(esqf)
    d['faixas_seguidores'] = dict(collections.Counter(faixa(r['perfil']) for r in rs))
    d['exemplos'] = [r['codigo'] for r in sorted(rs, key=lambda r: -(r['razao'] or 0))[:5]]
    res[cod] = d
res['_global']['reels_sem_formato'] = len(sem_cod)
json.dump(res, open(os.path.join(SAIDA, 'formatos_calc.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

def md(d):
    L = [f'## Parte calculada (script `formatos_calc.py`; regenerada a cada lote)', '',
         f'- Reels anotados: {d["n"]} em {d["perfis"]} perfis. Amostra: {d["amostra"]}' + (' (amostra insuficiente: nao serve para conclusao)' if d['amostra'] == 'insuficiente' else ' (amostra pequena)' if d['amostra'] == 'pequena' else '') + '.',
         f'- Desempenho, as DUAS medidas juntas: razao mediana (views / mediana do perfil) = {d["razao_mediana"]}; alcance mediano (views / seguidores) = {d["alcance_mediano"]}. Referencia global: razao {RAZ_G}, alcance {ALC_G}.',
         f'- Duracao mediana: {d["duracao_s_mediana"]} s; blocos por Reel (mediana): {d["blocos_mediana"]}.',
         f'- VIRA: em {d["vira"]["pct_reels"]}% dos Reels, comeca em {d["vira"]["posicao_pct_mediana"]}% do video (mediana). CTA: em {d["cta"]["pct_reels"]}%, comeca em {d["cta"]["posicao_pct_mediana"]}%.',
         f'- Primeiro bloco mais comum: {", ".join(f"{a} ({b})" for a, b in d["primeiro_bloco"])}. Tipo de gancho (categorias): {", ".join(f"{a} ({b})" for a, b in d["gancho_tipo"]) or "-"}.',
         f'- Faixa de seguidores dos perfis de origem: {", ".join(f"{a}: {b}" for a, b in d["faixas_seguidores"].items())}.',
         f'- Ids de exemplo (para ele ler; nunca para a IA copiar): {", ".join(d["exemplos"]) or "-"}.', '',
         '### Esqueletos mais comuns (repetidos em 2 ou mais Reels)', '']
    def tab(es, un):
        if not es:
            L.append('Nenhum esqueleto se repete (amostra insuficiente).\n')
        else:
            L.extend(['| esqueleto | n | razao mediana | alcance mediano | marca | faixa de seguidores | exemplos |', '|---|---|---|---|---|---|---|'])
            for e in es:
                L.append(f'| {e["esqueleto"]} | {e["n"]}{" (amostra pequena)" if e["amostra_pequena"] else ""} | {e["razao_mediana"]} | {e["alcance_mediano"]} | {e["marca"]} | {", ".join(f"{a}: {b}" for a, b in e["faixas_seguidores"].items())} | {", ".join(e["exemplos"])} |')
            L.append('')
        L.append(f'Esqueletos que aparecem uma vez so: {un}.\n')
    tab(d['esqueletos'], d['esqueletos_unicos'])
    L.extend(['### Esqueletos por funcao (sem CTA e PUBLI; repeticoes juntadas)', ''])
    tab(d['esqueletos_funcao'], d['esqueletos_funcao_unicos'])
    L.append('Marca: "bom nas duas" = razao >= 1 e alcance >= mediana global; "so razao" / "so alcance" = vai bem so nessa medida.')
    return '\n'.join(L)

for cod in FORM:
    d = res[cod]
    p = os.path.join(SAIDA, f'{cod}.md')
    escrita = ''
    if os.path.exists(p):
        t = open(p, encoding='utf-8').read()
        i = t.find('<!-- ESCRITA -->')
        escrita = t[i:] if i >= 0 else ''
    cab = f'# Formato {cod} - {d["nome"]}\n\n' + ('Gera na maquina: sim.\n\n' if d['gera_maquina'] else 'Gera na maquina: nao (depende de insumo dele).\n\n')
    open(p, 'w', encoding='utf-8').write(cab + md(d) + '\n\n' + (escrita or '<!-- ESCRITA -->\n'))
print('ok', {c: res[c]['n'] for c in FORM}, 'sem formato:', len(sem_cod))

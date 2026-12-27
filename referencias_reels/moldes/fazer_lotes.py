"""Divide em lotes (~60) os Reels de dados/ que ainda não estão na amostra, em outro lote ou num anotados_*.

Rodar de novo depois de nova coleta: só os Reels novos entram, num lote com número seguinte.
Uso: python -I -X utf8 fazer_lotes.py [tamanho=60]
"""
import json, glob, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(AQUI)
TAM = int(sys.argv[1]) if len(sys.argv) > 1 else 60

rows = [json.loads(l) for f in sorted(glob.glob(os.path.join(BASE, 'dados', '*.jsonl')))
        for l in open(f, encoding='utf-8') if l.strip()]
cat = {}
for l in open(os.path.join(BASE, 'categorias', 'reels_categorizados.jsonl'), encoding='utf-8'):
    r = json.loads(l); cat[r['codigo']] = r

feitos = set(json.load(open(os.path.join(AQUI, 'amostra_codigos.json'), encoding='utf-8')))
for f in glob.glob(os.path.join(AQUI, 'anotados_*.txt')) + glob.glob(os.path.join(AQUI, 'lote_*.txt')):
    feitos |= set(re.findall(r'^[@=]+ ?([A-Za-z0-9_-]{8,})', open(f, encoding='utf-8').read(), re.M))

resto = [r for r in rows if r['codigo'] not in feitos]
if not resto:
    print('nada novo para lotear'); sys.exit()
nums = [int(m) for f in glob.glob(os.path.join(AQUI, 'lote_*.txt')) for m in re.findall(r'lote_(\d+)', f)]
prox = max(nums, default=0) + 1
n_lotes = max(1, round(len(resto) / TAM))
# reparte em rodízio por perfil, para cada lote ter perfis variados e tamanho parecido
resto.sort(key=lambda r: (r['perfil'], -(r.get('visualizacoes') or 0)))
lotes = [[] for _ in range(n_lotes)]
for i, r in enumerate(resto):
    lotes[i % n_lotes].append(r)

for k, lote in enumerate(lotes):
    nome = os.path.join(AQUI, f'lote_{prox + k:02d}.txt')
    with open(nome, 'w', encoding='utf-8') as o:
        o.write(f'# {os.path.basename(nome)}: {len(lote)} Reels. Método: METODO.md (mesma pasta).\n')
        o.write(f'# Saída: anotados_lote_{prox + k:02d}.txt no formato compacto, depois posicionar.py.\n\n')
        for r in lote:
            c = cat.get(r['codigo'], {})
            pal = len(r['transcricao'].split())
            o.write(f"== {r['codigo']} | @{r['perfil']} | {r.get('visualizacoes')} views | {r.get('duracao_s')} s | {pal} palavras"
                    f" | formato: {c.get('formato', '?')} | gancho: {c.get('tipo_gancho', '?')}\n")
            tela = (r.get('gancho_tela') or '').replace('\n', ' / ')[:200]
            if tela:
                o.write(f'TELA: {tela}\n')
            o.write(r['transcricao'].strip() + '\n\n')
    print(f'{os.path.basename(nome)}: {len(lote)} Reels, {sum(len(r["transcricao"].split()) for r in lote)} palavras')

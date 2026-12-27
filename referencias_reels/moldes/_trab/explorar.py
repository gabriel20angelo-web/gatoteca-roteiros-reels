import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import json, glob, collections, statistics as st
D=_os.path.normpath(_BASE + "/referencias_reels/")
rows=[]
for f in glob.glob(D+'dados/*.jsonl'):
    for l in open(f,encoding='utf-8'):
        if l.strip(): rows.append(json.loads(l))
cat={}
for l in open(D+'categorias/reels_categorizados.jsonl',encoding='utf-8'):
    r=json.loads(l); cat[r['codigo']]=r
print('total',len(rows),'unicos',len({r['codigo'] for r in rows}))
print('sem transcricao',sum(1 for r in rows if not (r.get('transcricao') or '').strip()))
print('com cat',sum(1 for r in rows if r['codigo'] in cat))
print('keys',sorted(rows[0].keys()))
pp=collections.Counter(r['perfil'] for r in rows); print(pp)
w=[len((r.get('transcricao') or '').split()) for r in rows]
print('palavras med',st.median(w),'min',min(w),'max',max(w))
d=[r.get('duracao_s') or 0 for r in rows]; print('dur med',st.median(d),min(d),max(d))
print(collections.Counter(c['formato'] for c in cat.values()).most_common())
print(collections.Counter(c['tipo_gancho'] for c in cat.values()).most_common())
print('views none', sum(1 for r in rows if r.get('visualizacoes') is None))

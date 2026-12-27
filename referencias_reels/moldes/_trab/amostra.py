import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import json, glob, collections, random
D=_os.path.normpath(_BASE + "/referencias_reels/")
M=D+'moldes/'
random.seed(1112)
rows=[]
for f in sorted(glob.glob(D+'dados/*.jsonl')):
    for l in open(f,encoding='utf-8'):
        if l.strip(): rows.append(json.loads(l))
cat={}
for l in open(D+'categorias/reels_categorizados.jsonl',encoding='utf-8'):
    r=json.loads(l); cat[r['codigo']]=r
quota={'rafaelcenson':9,'psimyrelaferracini':9,'felipetelespsi':8,'nataliadadaltopsi':8,'psicologa.estefanieribeiro':6,'nathsalgadopsi':5,'byrebeccalopez_':3,'_edfran':3}
por=collections.defaultdict(list)
for r in rows:
    if len(r['transcricao'].split())>900: continue  # muito longos fora da amostra de leitura
    por[r['perfil']].append(r)
sel=[]; formatos=collections.Counter()
for p,q in quota.items():
    L=sorted(por[p],key=lambda r:(r.get('visualizacoes') or 0))
    n=len(L)
    # pegar em faixas de views, preferindo formato ainda pouco visto
    for i in range(q):
        a=int(i*n/q); b=max(a+1,int((i+1)*n/q))
        faixa=L[a:b]
        faixa.sort(key=lambda r:(formatos[cat.get(r['codigo'],{}).get('formato','?')],random.random()))
        r=faixa[0]; sel.append(r); formatos[cat.get(r['codigo'],{}).get('formato','?')]+=1
# garantir formatos ausentes
todos={c['formato'] for c in cat.values()}
for f in todos-set(formatos):
    cands=[r for r in rows if cat.get(r['codigo'],{}).get('formato')==f and r not in sel and len(r['transcricao'].split())<=900]
    if cands: sel.append(cands[0]); formatos[f]+=1
print(len(sel)); print(formatos.most_common())
cods=[r['codigo'] for r in sel]
json.dump(cods,open(M+'amostra_codigos.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
with open(M+'_trab/amostra_leitura.txt','w',encoding='utf-8') as o:
    for i,r in enumerate(sel):
        c=cat.get(r['codigo'],{})
        o.write(f"### {i+1} | {r['codigo']} | @{r['perfil']} | {r.get('visualizacoes')} views | {r.get('duracao_s')} s | {len(r['transcricao'].split())} pal | {c.get('formato','?')} | gancho: {c.get('tipo_gancho','?')}\n")
        if r.get('gancho_tela'): o.write(f"TELA: {r['gancho_tela']}\n")
        o.write(r['transcricao'].strip()+"\n\n")

"""B0: fichar Reels (esqueleto -> ficha) com uma chamada `claude -p` por lote.

Uso: fichar.py [--lote N] [--so-lote I] [--ids a,b] [--simular] [--tamanho 10]
 Lê maquina\\fichas\\_esqueletos\\*.json, grava maquina\\fichas\\<id>.json, log de uso em maquina\\chamadas.tsv.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse, datetime, glob, json, os, re, subprocess, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha_lib as L
import aplicar_vocab as V
import validar_ficha as VF

ESQ = os.path.join(L.MAQ, 'fichas', '_esqueletos')
SAIDA = os.path.join(L.MAQ, 'fichas')
PROMPT = os.path.join(L.MAQ, 'prompts', 'fichar.md')
SISTEMA = os.path.join(L.MAQ, 'prompts', '_fichar_sistema.txt')
CHAMADAS = os.path.join(L.MAQ, 'chamadas.tsv')
MODELO, EFFORT = 'sonnet', 'medium'
GUIA = r'C:\Users\gabri\ferramentas_producao\esquemas\GUIA_ESTRUTURAL_ESQUEMAS.md'


USO = r'C:\Users\gabri\ferramentas_producao\uso.py'
PY = _sys.executable


def uso_ok(lim5=70, limsem=85):
    """Lê uso.py (2 leituras se passar do teto). True se pode seguir."""
    for tent in (1, 2):
        s = subprocess.run([PY, '-X', 'utf8', USO], capture_output=True, text=True, encoding='utf-8').stdout
        m = re.search(r'5h (\d+)%.*semana (\d+)%', s)
        if not m:
            print('uso.py ilegível:', s[:200], flush=True); return False
        c5, sem = int(m.group(1)), int(m.group(2))
        print(f'  uso: 5h {c5}% semana {sem}%', flush=True)
        if c5 <= lim5 and sem <= limsem:
            return True
        if tent == 1:
            import time; time.sleep(20)
    return False


def tsv(nome):
    rows = []
    for i, l in enumerate(open(os.path.join(L.VOCAB_DIR, nome), encoding='utf-8')):
        if i and l.strip():
            rows.append(l.rstrip('\n').split('\t'))
    return rows


def formas():
    out = []
    for l in open(GUIA, encoding='utf-8'):
        if l.startswith('### ') and l[4:7].isupper() and l[7] == '-':
            out.append(l[4:].strip())
    return out


def montar_sistema():
    t = open(PROMPT, encoding='utf-8').read()
    t += '\nLISTA temas (slug = rótulo):\n' + '\n'.join(f'{r[0]} = {r[1]}' for r in tsv('temas.tsv'))
    t += '\n\nLISTA abordagens (slug = rótulo):\n' + '\n'.join(f'{r[0]} = {r[1]}' for r in tsv('abordagens.tsv'))
    t += '\n\nLISTA formas (ID Nome; ou UNI):\n' + '\n'.join(formas()) + '\n'
    open(SISTEMA, 'w', encoding='utf-8').write(t)
    return t


def paragrafos(txt):
    return [p.strip() for p in (txt or '').split('\n') if p.strip()]


def item_prompt(f, aviso=None):
    texto_all = ' '.join(b['texto'] for b in f['blocos']) + ' ' + (f['legenda']['texto'] or '')
    cand_a = {a['slug']: a['nome'] for a in V.autores_em_texto(texto_all)}
    cand_o = {o['slug']: o['titulo'] for o in V.obras_em_texto(texto_all)}
    d = [f"### {f['id']}  ({f['duracao_s']} s; formato {f.get('formato')}; tema_macro {f.get('tema_macro')})",
         'candidatos autores: ' + (', '.join(f'{k}={v}' for k, v in cand_a.items()) or '(nenhum)'),
         'candidatos obras: ' + (', '.join(f'{k}={v}' for k, v in cand_o.items()) or '(nenhum)'),
         'sugestão de abordagens (confirme ou troque): ' + ', '.join(f.get('abordagens_proposta') or []),
         'BLOCOS:']
    for b in f['blocos']:
        d.append(f"[{b['ordem']}] {b['b']} {b['ini']:.0f}-{b['fim']:.0f}%: {b['texto']}")
    d.append('LEGENDA (parágrafos):')
    for i, p in enumerate(paragrafos(f['legenda']['texto']), 1):
        d.append(f'<{i}> {p}')
    if aviso:
        d.append('CORRIJA, falhou na validação: ' + aviso)
    return '\n'.join(d), cand_a, cand_o


def schema():
    item = {'type': 'object', 'required': ['id', 'tese', 'em_uma_frase', 'crenca_contestada', 'virada', 'exemplo_central',
            'forma_central', 'temas', 'conceitos', 'abordagens', 'resumos', 'autores', 'obras', 'legenda_rotulos', 'acrescenta', 'publico'],
            'properties': {
                'id': {'type': 'string'}, 'tese': {'type': 'string'}, 'em_uma_frase': {'type': 'string'},
                'crenca_contestada': {'type': 'string'}, 'virada': {'type': 'string'}, 'exemplo_central': {'type': 'string'},
                'forma_central': {'type': 'string'},
                'temas': {'type': 'array', 'items': {'type': 'string'}}, 'conceitos': {'type': 'array', 'items': {'type': 'string'}},
                'abordagens': {'type': 'array', 'items': {'type': 'string'}},
                'resumos': {'type': 'array', 'items': {'type': 'string'}},
                'autores': {'type': 'array', 'items': {'type': 'object', 'required': ['slug', 'papel'], 'properties': {
                    'slug': {'type': 'string'}, 'papel': {'enum': ['citado', 'base', 'contraponto']}, 'obra': {'type': 'string'}, 'trecho': {'type': 'string'}}}},
                'obras': {'type': 'array', 'items': {'type': 'object', 'required': ['slug', 'tipo'], 'properties': {
                    'slug': {'type': 'string'}, 'tipo': {'enum': ['livro', 'filme', 'série', 'poema', 'estudo', 'notícia', 'post']}}}},
                'legenda_rotulos': {'type': 'array', 'items': {'enum': ['ABRE', 'EXPANDE', 'FONTE', 'PERG', 'CTA', 'PUBLI', 'TAGS']}},
                'acrescenta': {'type': 'string'}, 'publico': {'enum': ['leigo', 'psicólogo']}}}
    return {'type': 'object', 'required': ['fichas'], 'properties': {'fichas': {'type': 'array', 'items': item}}}


def chamar(prompt):
    cmd = [shutil.which('claude'), '-p', '--model', MODELO, '--effort', EFFORT, '--system-prompt-file', SISTEMA,
           '--setting-sources', '', '--tools', '', '--no-session-persistence', '--output-format', 'json',
           '--json-schema', json.dumps(schema(), ensure_ascii=False)]
    r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise RuntimeError(r.stderr[:500] or r.stdout[:500])
    j = json.loads(r.stdout)
    u = j.get('usage', {})
    with open(CHAMADAS, 'a', encoding='utf-8') as f:
        f.write('\t'.join(map(str, [datetime.datetime.now().isoformat(timespec='seconds'), 'fichar.py', MODELO,
                u.get('input_tokens', 0), u.get('output_tokens', 0), u.get('cache_creation_input_tokens', 0),
                u.get('cache_read_input_tokens', 0)])) + '\n')
    so = j.get('structured_output')
    if so is None:
        so = json.loads(j['result'])
    return so['fichas'], u


def fundir(esq, ia, cand_a, cand_o):
    f = json.loads(json.dumps(esq))
    for k in ('tese', 'em_uma_frase', 'crenca_contestada', 'virada', 'exemplo_central', 'forma_central'):
        f[k] = ia[k] or None
    f['temas'], f['conceitos'], f['abordagens'] = ia['temas'], ia['conceitos'], ia['abordagens']
    f['publico'] = ia['publico']
    nomes = {}
    for a in ia['autores']:
        a = {k: v for k, v in a.items() if v not in ('', None)}
        a['nome'] = cand_a.get(a['slug'], a['slug'])
        nomes[a['slug']] = a
    f['autores'] = list(nomes.values())
    f['obras'] = []
    for o in ia['obras']:
        o = dict(o)
        o['titulo'] = cand_o.get(o['slug'], o['slug'])
        f['obras'].append(o)
    for b, r in zip(f['blocos'], ia['resumos']):
        b['resumo'] = r
    ps = paragrafos(f['legenda']['texto'])
    f['legenda']['blocos'] = [{'b': r, 'texto': p} for p, r in zip(ps, ia['legenda_rotulos'])]
    f['legenda']['acrescenta'] = ia['acrescenta'] or None
    cta = [b['texto'] for b in f['legenda']['blocos'] if b['b'] == 'CTA']
    f['legenda']['cta'] = cta[0] if cta else None
    f['fichado_por'] = {'modelo': MODELO + ' ' + EFFORT, 'data': datetime.date.today().isoformat()}
    f['vocab_versao'] = datetime.date.today().isoformat()
    return f


def checa_extra(esq, ia):
    msgs = []
    if len(ia['resumos']) != len(esq['blocos']):
        msgs.append(f"resumos deve ter {len(esq['blocos'])} itens, veio {len(ia['resumos'])}")
    if len(ia['legenda_rotulos']) != len(paragrafos(esq['legenda']['texto'])):
        msgs.append(f"legenda_rotulos deve ter {len(paragrafos(esq['legenda']['texto']))} itens, veio {len(ia['legenda_rotulos'])}")
    return msgs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tamanho', type=int, default=10)
    ap.add_argument('--so-lote', type=int, help='roda só o lote de número I (a partir de 1)')
    ap.add_argument('--ids')
    ap.add_argument('--simular', action='store_true')
    ap.add_argument('--todos', action='store_true', help='só quem ainda não tem ficha; checa uso.py antes de cada lote')
    a = ap.parse_args()
    arqs = sorted(glob.glob(os.path.join(ESQ, '*.json')))
    esqs = [json.load(open(p, encoding='utf-8')) for p in arqs]
    if a.todos:
        esqs = [e for e in esqs if not os.path.exists(os.path.join(SAIDA, e['id'] + '.json'))]
        print(f'{len(esqs)} sem ficha', flush=True)
    if a.ids:
        want = set(a.ids.split(','))
        esqs = [e for e in esqs if e['id'] in want]
    lotes = [esqs[i:i + a.tamanho] for i in range(0, len(esqs), a.tamanho)]
    montar_sistema()
    dados = L.carregar_dados()
    for n, lote in enumerate(lotes, 1):
        if a.so_lote and n != a.so_lote:
            continue
        if a.todos and not a.simular and not uso_ok():
            print(f'PARADO por cota antes do lote {n}; retomar: fichar.py --todos', flush=True)
            break
        pend = {e['id']: e for e in lote}
        avisos = {}
        for tent in (1, 2):
            if not pend:
                break
            ps, cands = [], {}
            for e in pend.values():
                p, ca, co = item_prompt(e, avisos.get(e['id']))
                ps.append(p); cands[e['id']] = (ca, co)
            prompt = 'Fiche os Reels abaixo (um objeto por Reel, no campo fichas, com o id).\n\n' + '\n\n'.join(ps)
            if a.simular:
                print(f'lote {n}: {len(prompt)} caracteres (~{int(len(prompt.split()) * 1.3)} tokens) + sistema {os.path.getsize(SISTEMA)} bytes')
                pend = {}
                break
            print(f'lote {n} tentativa {tent}: {len(pend)} Reels', flush=True)
            fichas, u = chamar(prompt)
            print('  usage:', u.get('input_tokens'), u.get('output_tokens'), 'cache_cria', u.get('cache_creation_input_tokens'), 'cache_le', u.get('cache_read_input_tokens'), flush=True)
            novos = {}
            avisos = {}
            for ia in fichas:
                e = pend.get(ia.get('id'))
                if not e:
                    continue
                m = checa_extra(e, ia)
                if m:
                    avisos[e['id']] = '; '.join(m); novos[e['id']] = e
                    continue
                f = fundir(e, ia, *cands[e['id']])
                r = VF.validar(f, dados, L.VOCAB_DIR)
                f['validado'] = {'ok': r['ok'], 'falhas': len(r['falhas'])}
                if r['ok']:
                    json.dump(f, open(os.path.join(SAIDA, e['id'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                else:
                    avisos[e['id']] = '; '.join(f"{x['tipo']} {x['onde']}: {x['msg']}" for x in r['falhas'])[:700]
                    novos[e['id']] = e
            for i in pend:
                if i not in novos and not any(os.path.exists(os.path.join(SAIDA, i + '.json')) for _ in [0]):
                    avisos[i] = 'faltou na resposta'; novos[i] = pend[i]
            pend = novos
        if pend:
            print('  FALHARAM após retentativa:', {k: avisos.get(k) for k in pend}, flush=True)


if __name__ == '__main__':
    main()

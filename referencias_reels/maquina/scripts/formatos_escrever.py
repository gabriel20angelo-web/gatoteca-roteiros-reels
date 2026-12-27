"""UMA chamada claude -p (opus medium) para a parte escrita dos 8 formatos. Uso: python -X utf8 formatos_escrever.py [--simular]"""
import json, os, subprocess, sys, datetime, re
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(AQUI, '..'))
calc = json.load(open(os.path.join(RAIZ, 'formatos', 'formatos_calc.json'), encoding='utf-8'))
FORM = json.load(open(os.path.join(RAIZ, 'vocab', 'formatos.json'), encoding='utf-8'))
cods = [c for c, v in FORM.items() if v['gera_maquina']]
def resumo(c):
    d = calc[c]
    return {'codigo': c, 'nome': d['nome'], 'definicao': FORM[c]['definicao'], 'n': d['n'], 'amostra': d['amostra'], 'razao_mediana': d['razao_mediana'],
            'alcance_mediano': d['alcance_mediano'], 'duracao_s': d['duracao_s_mediana'], 'blocos': d['blocos_mediana'], 'vira': d['vira'], 'cta': d['cta'],
            'primeiro_bloco': d['primeiro_bloco'], 'gancho_tipo': d['gancho_tipo'],
            'esqueletos_funcao': [{k: e[k] for k in ('esqueleto', 'n', 'razao_mediana', 'alcance_mediano', 'marca')} for e in d['esqueletos_funcao'][:3]]}
item = {'type': 'object', 'required': ['serve', 'exige', 'armadilhas', 'adaptacao_raposa', 'adaptacao_allos'], 'properties': {
    'serve': {'type': 'string'}, 'exige': {'type': 'array', 'items': {'type': 'string'}, 'minItems': 1},
    'armadilhas': {'type': 'array', 'items': {'type': 'string'}}, 'adaptacao_raposa': {'type': 'array', 'items': {'type': 'string'}},
    'adaptacao_allos': {'type': 'array', 'items': {'type': 'string'}}}}
schema = {'type': 'object', 'required': cods, 'properties': {c: item for c in cods}}
entrada = 'Dados calculados dos 8 formatos:\n' + json.dumps([resumo(c) for c in cods], ensure_ascii=False)
cmd = ['claude', '-p', '--model', 'opus', '--effort', 'medium', '--setting-sources', '', '--tools', '', '--no-session-persistence', '--output-format', 'json',
       '--system-prompt-file', os.path.join(RAIZ, 'prompts', 'formatos_escrita.md'), '--json-schema', json.dumps(schema)]
if '--simular' in sys.argv:
    print(' '.join(cmd[:12]), '... entrada ~', int(len(entrada.split()) * 1.3), 'tokens'); sys.exit()
p = subprocess.run(cmd, input=entrada, capture_output=True, text=True, encoding='utf-8', shell=(os.name == 'nt'))
open(os.path.join(RAIZ, 'formatos', '_saida_bruta.json'), 'w', encoding='utf-8').write(p.stdout)
j = json.loads(p.stdout); u = j.get('usage', {})
open(os.path.join(RAIZ, 'chamadas.tsv'), 'a', encoding='utf-8').write('\t'.join(map(str, [datetime.date.today(), 'formatos_escrever.py', 'opus', u.get('input_tokens'), u.get('output_tokens'), u.get('cache_creation_input_tokens'), u.get('cache_read_input_tokens')])) + '\n')
out = j.get('structured_output') or json.loads(re.sub(r'^```json|```$', '', j['result'].strip()))
json.dump(out, open(os.path.join(RAIZ, 'formatos', 'formatos_escrita.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('usage', u)

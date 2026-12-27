"""Junta a parte escrita (formatos_escrita.json) com a calculada: formatos.json e .md. Marca 'aguarda aprovacao do Gabriel'."""
import json, os
AQUI = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(AQUI, '..', 'formatos')
calc = json.load(open(os.path.join(F, 'formatos_calc.json'), encoding='utf-8')); esc = json.load(open(os.path.join(F, 'formatos_escrita.json'), encoding='utf-8'))
out = {}
for c, d in calc.items():
    if c.startswith('_'): continue
    out[c] = {'calculado': d, 'escrito': esc.get(c), 'status_escrita': 'aguarda aprovacao do Gabriel' if c in esc else 'nao se aplica (gera_maquina=false)'}
json.dump(out, open(os.path.join(F, 'formatos.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for c, e in esc.items():
    p = os.path.join(F, c + '.md'); t = open(p, encoding='utf-8').read(); t = t[:t.index('<!-- ESCRITA -->')]
    L = ['<!-- ESCRITA -->', '## Parte escrita (Opus medium, 1 chamada) - AGUARDA APROVACAO DO GABRIEL', '', '**Para que serve:** ' + e['serve'], '', '**Exige (sem isso o formato nao se faz):**']
    L += ['- ' + x for x in e['exige']] + ['', '**Armadilhas:**'] + ['- ' + x for x in e['armadilhas']] + ['', '**Adaptacao Raposa:**'] + ['- ' + x for x in e['adaptacao_raposa']] + ['', '**Adaptacao Allos:**'] + ['- ' + x for x in e['adaptacao_allos']]
    open(p, 'w', encoding='utf-8').write(t + '\n'.join(L) + '\n')

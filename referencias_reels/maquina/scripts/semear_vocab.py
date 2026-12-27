"""Semeia candidatos para os vocabulários (A1). Não decide nada: grava maquina/vocab/_sementes.txt para o juízo humano/IA."""
import json, re, glob, collections, os
B = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(B, '..', '..'))
PD = r'G:\Meu Drive\Obsidian\Prática deliberada\00 - Para a IA'
out = []
# 1. tesauro e glossário (PD)
txt = open(PD + r'\Tesauro.md', encoding='utf8').read()
out.append('## TESAURO PD')
for m in re.finditer(r'^- \*\*(.+?)\*\* → (.+)$', txt, re.M):
    out.append('%s -> %s' % (m.group(1), m.group(2)))
g = open(PD + r'\Glossário de conceitos.md', encoding='utf8').read()
out.append('## GLOSSÁRIO PD centrais')
sec = g.split('## Centrais')[1].split('\n## ')[0]
for m in re.finditer(r'^- \*\*(.+?)\*\*', sec, re.M):
    out.append(m.group(1))
# 2. nomes próprios nos dados (capitalizadas fora de início de frase)
c = collections.Counter()
for f in glob.glob(R + r'\dados\*.jsonl'):
    for l in open(f, encoding='utf8'):
        d = json.loads(l)
        for campo in ('transcricao', 'legenda_post'):
            t = d.get(campo) or ''
            for m in re.finditer(r'(?<![.!?]\s)(?<!^)\b([A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]{3,}(?:\s[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+)?)\b', t):
                c[m.group(1)] += 1
out.append('## NOMES PRÓPRIOS NOS DADOS (freq>=3)')
out += ['%s %d' % kv for kv in c.most_common() if kv[1] >= 3]
open(os.path.join(B, '..', 'vocab', '_sementes.txt'), 'w', encoding='utf8').write('\n'.join(out))
print('ok', len(out))

"""Aceite OS O4 OBRAS: contagem de mencoes antes = depois; vocabulario sem normalizados repetidos."""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import obras  # noqa: E402

ok = True
M = obras.ler_mencoes()
antes = collections.Counter(m[0] for m in M if obras.norm(m[2]))
voc = [json.loads(l) for l in open(os.path.join(obras.SAIDA, "vocabulario.jsonl"), encoding="utf-8")]
depois = collections.Counter()
for o in voc:
    depois[o["campos"]["tipo"]] += o["campos"]["mencoes"]
linhas = open(os.path.join(obras.SAIDA, "mencoes.tsv"), encoding="utf-8").read().splitlines()[1:]
tsv = collections.Counter(l.split("\t")[0] for l in linhas)
print("mencoes antes:", dict(antes), "| depois (vocabulario):", dict(depois), "| depois (mencoes.tsv):", dict(tsv))
if antes != depois or antes != tsv:
    ok = False
    print("FALHA contagem")
rep = collections.Counter((o["campos"]["tipo"], obras.norm(o["nome"])) for o in voc)
dup = [k for k, n in rep.items() if n > 1]
ids = collections.Counter(o["id"] for o in voc)
print("normalizados repetidos:", len(dup), "| ids repetidos:", sum(1 for n in ids.values() if n > 1))
if dup or any(n > 1 for n in ids.values()):
    ok = False
    print(dup[:5])
# toda variante de uma entrada aponta para um unico nome normalizado entre entradas
var = collections.defaultdict(set)
for o in voc:
    for v in o["campos"]["variantes"]:
        var[(o["campos"]["tipo"], obras.norm(v))].add(o["id"])
cruz = [k for k, s in var.items() if len(s) > 1]
print("variante em 2 entradas:", len(cruz))
if cruz:
    ok = False
print("ACEITE", "PASSOU" if ok else "FALHOU")
sys.exit(0 if ok else 1)

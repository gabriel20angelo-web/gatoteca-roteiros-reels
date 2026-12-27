"""Aceite da OS O4 DISCUSSOES (so leitura, mais o teste de ingerir)."""
import glob
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import discussoes as d  # noqa: E402

PY = sys.executable
SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "discussoes.py")
ok = True


def marca(nome, cond, det=""):
    global ok
    ok = ok and cond
    print("%s: %s %s" % ("PASSOU" if cond else "FALHOU", nome, det))


perg = d.perguntas()
camada = {o["codigo"]: o["valor"] for o in d.io.ler_camada("discussao")}
falta = [c for c in perg if c not in camada]
marca("todo Reel com pergunta tem grupo", not falta, "(%d perguntas, %d sem grupo)" % (len(perg), len(falta)))
grupos = d.ler_base()
ids = {g["grupo_id"] for g in grupos}
marca("grupos da camada existem", set(camada.values()) <= ids, "(%d grupos)" % len(ids))
pac = sorted(glob.glob(os.path.join(d.PASTA, "pacote_*.md")))
cob = []
for n in range(1, len(pac) + 1):
    cob += d.ids_do_pacote(n)
marca("pacotes cobrem todos os grupos", sorted(cob) == sorted(ids) and len(cob) == len(set(cob)), "(%d pacotes)" % len(pac))
maior = max(len(ln.rstrip("\n")) for p in pac for ln in open(p, encoding="utf-8"))
marca("maior linha < 1900", maior < 1900, "(%d)" % maior)

# teste de ingerir
teste = os.path.join(d.PASTA, "_teste")
os.makedirs(teste, exist_ok=True)
fon = d.ids_do_pacote(1)
bom = os.path.join(teste, "resposta_001.tsv")
with open(bom, "w", encoding="utf-8", newline="\n") as f:
    for g in fon:
        f.write("%s\tNome de teste %s\tpolo A teste\tpolo B teste\n" % (g, g))
r = subprocess.run([PY, "-X", "utf8", SCRIPT, "ingerir", "--pacote", "1", "--dir", teste, "--teste"], capture_output=True, text=True)
marca("ingerir aceita resposta completa", r.returncode == 0 and "aceito" in r.stdout, r.stdout.strip()[:80])
marca("estado gravou o teste", len([o for o in d.ler_nomes() if o.get("teste")]) == len(fon))
ruim = os.path.join(teste, "resposta_001.tsv")
shutil.copy(bom, os.path.join(teste, "resposta_001_completa.tsv"))
linhas = open(bom, encoding="utf-8").read().splitlines()
linhas[3] = linhas[3].rsplit("\t", 1)[0] + "\t"          # campo vazio
with open(ruim, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(linhas[:-1]) + "\n")               # e um grupo a menos
r = subprocess.run([PY, "-X", "utf8", SCRIPT, "ingerir", "--pacote", "1", "--dir", teste], capture_output=True, text=True)
marca("ingerir rejeita resposta incompleta", r.returncode != 0 and "REJEITADO" in r.stdout, r.stdout.strip()[:120])
r = subprocess.run([PY, "-X", "utf8", SCRIPT, "ingerir", "--remover-teste"], capture_output=True, text=True)
marca("teste removido do estado", not [o for o in d.ler_nomes() if o.get("teste")], r.stdout.strip())
print("ACEITE GERAL:", "PASSOU" if ok else "FALHOU")
sys.exit(0 if ok else 1)

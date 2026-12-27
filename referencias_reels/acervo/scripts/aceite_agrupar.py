"""Aceite da OS O2 AGRUPAR. Grava _trabalho_tmp\\acervo_geral\\o2\\aceite_agrupar.txt (exige as rodadas 1 e 2 de agrupar_campos.py)."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import json
import os
import sys

BASE = _os.path.normpath(_BASE + "/referencias_reels")
GR = os.path.join(BASE, "acervo", "_construcao", "onda2", "grupos")
TMP = _os.path.normpath(_BASE + "/_trabalho_tmp/acervo_geral/o2")
CAMPOS = ["temas_livres", "forma_livre", "tela_x_fala", "publico", "exemplo_central", "abordagem_livre", "legenda_rotulos",
          "pergunta_plantada", "crenca_contestada"]
out, ok = [], True


def v(cond, msg):
    global ok
    ok &= bool(cond)
    out.append(("OK    " if cond else "FALHA ") + msg)


# contagem independente
tot = {c: 0 for c in CAMPOS}
with open(os.path.join(BASE, "passada_livre", "fichas_livres.jsonl"), "r", encoding="utf-8") as f:
    for l in f:
        if not l.strip():
            continue
        o = json.loads(l)
        for c in CAMPOS:
            x = o.get(c)
            for i in (x if isinstance(x, list) else [x]):
                if i is not None and " ".join(str(i).split()):
                    tot[c] += 1
arqs = sorted(os.listdir(GR))
v(len(arqs) == 18 and all(os.path.isfile(os.path.join(GR, c + s + ".json")) for c in CAMPOS for s in ("", "_raros")),
  "18 arquivos em grupos\\ (9 grupos, 9 raros): %d achados" % len(arqs))
corte = json.load(open(os.path.join(TMP, "parametros_ultima.json")))["corte"]
for c in CAMPOS:
    g = json.load(open(os.path.join(GR, c + ".json"), encoding="utf-8"))
    soma = sum(x["n"] for x in g["grupos"])
    v(soma == tot[c], "%s: soma dos n %d = total contado a parte %d (%d grupos, k pedido %d)" % (c, soma, tot[c], len(g["grupos"]), g["meta"]["k_pedido"]))
    maior = max(len(r) for x in g["grupos"] for r in x["representantes"])
    v(maior <= corte, "%s: maior representante %d <= corte %d" % (c, maior, corte))
    r = json.load(open(os.path.join(GR, c + "_raros.json"), encoding="utf-8"))
    v(len(r["raros"]) == min(30, g["meta"]["cadeias_distintas"]), "%s_raros: %d cadeias" % (c, len(r["raros"])))
    v(all(len(x["cadeia"]) <= corte for x in r["raros"]), "%s_raros: cadeias <= corte" % c)
    if c in ("publico", "legenda_rotulos", "crenca_contestada"):
        v(all("cruzamento_os04" in x for x in g["grupos"]), "%s: cruzamento com comercial, porta e quem_fala" % c)
s1 = open(os.path.join(TMP, "sha_rodada_1.txt"), encoding="utf-8").read()
s2 = open(os.path.join(TMP, "sha_rodada_2.txt"), encoding="utf-8").read()
v(s1 == s2 and len(s1.splitlines()) == 18, "duas rodadas: sha256 igual nos 18 arquivos")
tam = sum(os.path.getsize(os.path.join(GR, c + ".json")) for c in CAMPOS)
v(tam < 120 * 1000, "soma dos .json de grupos\\ = %d bytes (< 120 KB)" % tam)
onda2 = os.path.dirname(GR)
v(sorted(os.listdir(onda2)) == ["grupos"] or "grupos" in os.listdir(onda2), "onda2\\ contem: %s" % os.listdir(onda2))
out.append("RESULTADO: " + ("ACEITE PASSOU" if ok else "ACEITE FALHOU"))
open(os.path.join(TMP, "aceite_agrupar.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
sys.exit(0 if ok else 1)

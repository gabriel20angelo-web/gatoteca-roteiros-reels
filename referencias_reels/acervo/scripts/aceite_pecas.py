"""Aceite da OS O4 PECAS. Saida: PASSOU/FALHOU por conferencia e codigo de saida."""
import os, sys, json, sqlite3, hashlib

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import pecas as P

falhas = 0


def ok(nome, cond, det=""):
    global falhas
    print(("PASSOU " if cond else "FALHOU ") + nome + (" | " + det if det else ""))
    if not cond:
        falhas += 1


con = sqlite3.connect("file:" + P.BANCO.replace("\\", "/") + "?mode=ro", uri=True)
reels = {c: t for c, t in con.execute("select codigo, transcricao from reel where tem_transcricao=1")}
pas = P.passada(con)
linhas = []
with open(P.SAIDA, encoding="utf-8") as f:
    for ln in f:
        linhas.append(json.loads(ln))

por = {}
for l in linhas:
    por.setdefault(l["codigo"], {}).setdefault(l["tipo"], []).append(l)

sem = [c for c in reels if "gancho" not in por.get(c, {}) or "fecho" not in por.get(c, {})]
ok("todo Reel com transcricao tem gancho e fecho", not sem, "Reels %d, sem gancho ou fecho %d" % (len(reels), len(sem)))

ruins = 0
for l in linhas:
    t = P.norm(l["texto"])
    if l["fonte"] == "posicao":
        bom = t and t in P.norm(reels.get(l["codigo"], ""))
    else:
        k = {"tese": "tese", "exemplo": "exemplo", "em_uma_frase": "em_uma_frase"}[l["tipo"]]
        bom = t and t == P.norm(pas.get(l["codigo"], {}).get(k) or "")
    if not bom:
        ruins += 1
ok("texto de peca e substring da transcricao ou do campo da passada", ruins == 0, "fora: %d de %d" % (ruins, len(linhas)))

chaves = [(l["codigo"], l["tipo"], l["texto"], l["inicio"]) for l in linhas]
ok("0 duplicatas (codigo, tipo, texto, inicio)", len(chaves) == len(set(chaves)), "duplicadas %d" % (len(chaves) - len(set(chaves))))
ct = [(l["codigo"], l["tipo"]) for l in linhas]
ok("1 peca por (codigo, tipo)", len(ct) == len(set(ct)))
ok("codigos da camada existem em reel", all(c in reels for c in por), "")

n_banco = con.execute("select count(*) from peca_reel").fetchone()[0]
ok("contagem camada = banco", n_banco == len(linhas), "camada %d, banco %d" % (len(linhas), n_banco))
tb = dict(con.execute("select tipo, count(*) from peca_reel group by tipo").fetchall())
tc = {}
for l in linhas:
    tc[l["tipo"]] = tc.get(l["tipo"], 0) + 1
ok("contagem por tipo camada = banco", tb == tc)
con.close()

nova, _, _ = P.montar()
a = "\n".join(json.dumps(l, ensure_ascii=False, sort_keys=True) for l in nova)
b = "\n".join(json.dumps(l, ensure_ascii=False, sort_keys=True) for l in linhas)
ok("rodar de novo da o mesmo (camada)", hashlib.md5(a.encode()).hexdigest() == hashlib.md5(b.encode()).hexdigest())
print("RESULTADO:", "PASSOU" if not falhas else "FALHOU (%d)" % falhas)
sys.exit(1 if falhas else 0)

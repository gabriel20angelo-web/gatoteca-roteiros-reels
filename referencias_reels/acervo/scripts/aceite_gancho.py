"""Aceite da OS_F_GANCHO (17/12), 0 token: camada gancho_tela_forma cortada (marcada, nao apagada).
Uso: aceite_gancho.py   Saida: linhas OK/FALHOU."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import glob, json, os, re, sqlite3, sys
A = _os.path.normpath(_BASE + "/referencias_reels/acervo")
res = []


def ok(n, c, d=""):
    res.append(bool(c))
    print(n, "OK" if c else "FALHOU", d)


con = sqlite3.connect("file:%s/acervo.sqlite?mode=ro" % A.replace("\\", "/"), uri=True)
nj = sum(1 for l in open(A + r"\camadas\gancho_tela_forma.jsonl", encoding="utf-8") if l.strip())
nv = con.execute("select count(*) from valor where faceta='gancho_tela_forma'").fetchone()[0]
ok("G1 dado no disco e no banco com a mesma contagem:", nj == nv and nj > 0, "jsonl=%d valor=%d" % (nj, nv))
nc = con.execute("select count(*) from valor where faceta='gancho_tela_forma' and corrente=1").fetchone()[0]
ok("G2 0 linha corrente da camada cortada:", nc == 0, str(nc))
# G3: busca por faceta, lentes e paginas
sys.path.insert(0, A + r"\scripts")
import achar
rr = achar.buscar("ganchos", "e", {"faceta": ["gancho_tela_forma=pergunta"], "limite": 5}, registrar=False)
av = " ".join(rr.get("avisos") or [])
ok("G3 busca por gancho_tela_forma=pergunta nao filtra (camada vazia, aviso):", "vazia" in av, av[:90])
corr = con.execute("select count(distinct codigo) from valor where faceta='gancho_tela_forma' and corrente=1").fetchone()[0]
ok("G3b nenhum codigo com a camada corrente (base de toda busca, lente e pagina):", corr == 0)
hits = []
for pasta in (A + r"\lentes", A + r"\paginas_amostra_1712", A + r"\paginas"):
    for arq in glob.glob(pasta + r"\**\*", recursive=True):
        if os.path.isfile(arq) and arq.lower().endswith((".md", ".json", ".jsonl", ".txt", ".tsv", ".html")):
            try:
                if "gancho_tela_forma" in open(arq, encoding="utf-8", errors="ignore").read():
                    hits.append(arq)
            except OSError:
                pass
ok("G4 0 ocorrencia em lentes e paginas:", not hits, str(hits[:3]))
ok("G5 BANCO.lock ausente:", not os.path.exists(A + r"\_construcao\BANCO.lock"))
print("TOTAL %d/%d" % (sum(res), len(res)))
sys.exit(0 if all(res) else 1)

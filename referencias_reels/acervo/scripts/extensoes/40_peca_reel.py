"""OS O4 PECAS: enche peca_reel a partir de acervo\\pecas\\pecas.jsonl (fonte). Linha que nao fecha e pulada."""
import os, json

ARQ = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "pecas", "pecas.jsonl")


def construir(con, io):
    if not os.path.isfile(ARQ):
        return
    linhas = []
    with open(ARQ, "rb") as f:
        bruto = f.read().decode("utf-8-sig", errors="replace")
    for ln in bruto.split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if isinstance(o, dict) and o.get("codigo"):
            linhas.append((o["codigo"], o.get("ordem"), o.get("tipo"), o.get("texto"), o.get("inicio"), o.get("fim"),
                           o.get("fonte"), o.get("tempo"), o.get("versao"), "pecas/pecas.jsonl@" + str(o.get("data"))))
    linhas.sort(key=lambda t: (t[0], t[1] or 0))
    con.executemany("INSERT INTO peca_reel VALUES (?,?,?,?,?,?,?,?,?,?)", linhas)

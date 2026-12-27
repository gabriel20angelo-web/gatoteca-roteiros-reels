"""OS O4 DISCUSSOES: enche a tabela discussao de discussoes\\grupos.jsonl (id, nome, campos JSON, versao, data).
Sem o arquivo, a tabela fica vazia. Mesmo resultado a cada rodada (ordena por id)."""
import json
import os


def construir(con, io):
    arq = os.path.join(io.ACERVO, "discussoes", "grupos.jsonl")
    if not os.path.isfile(arq):
        return
    linhas = []
    with open(arq, encoding="utf-8") as f:
        for ln in f:
            try:
                o = json.loads(ln)
            except ValueError:
                continue
            if o.get("id"):
                linhas.append(o)
    con.execute("DELETE FROM discussao")
    for o in sorted(linhas, key=lambda x: x["id"]):
        con.execute("INSERT OR REPLACE INTO discussao (id, nome, campos, versao, data) VALUES (?,?,?,?,?)",
                    (o["id"], o.get("nome"), json.dumps(o.get("campos"), ensure_ascii=False, sort_keys=True),
                     o.get("versao"), o.get("data")))

"""OS F DORES: enche a tabela dor de lastro\\gestao-clinica\\dores.jsonl (id, nome, campos JSON, versao=estado, data).
Sem o arquivo, a tabela fica vazia. Mesmo resultado a cada rodada (ordena por id)."""
import glob
import json
import os


def construir(con, io):
    linhas = {}
    for arq in sorted(glob.glob(os.path.join(io.ACERVO, "lastro", "*", "dores.jsonl"))):
        with open(arq, encoding="utf-8") as f:
            for ln in f:
                try:
                    o = json.loads(ln)
                except ValueError:
                    continue
                if o.get("id"):
                    linhas[o["id"]] = o
    con.execute("DELETE FROM dor")
    for i in sorted(linhas):
        o = linhas[i]
        campos = {k: v for k, v in o.items() if k not in ("id", "nome", "estado", "data")}
        con.execute("INSERT OR REPLACE INTO dor (id, nome, campos, versao, data) VALUES (?,?,?,?,?)",
                    (i, o.get("nome"), json.dumps(campos, ensure_ascii=False, sort_keys=True), o.get("estado"), o.get("data")))

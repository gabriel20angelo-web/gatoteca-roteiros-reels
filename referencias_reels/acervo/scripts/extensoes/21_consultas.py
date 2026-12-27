"""OS 05: enche a tabela consulta a partir de registro\\consultas.jsonl (quem grava e o achar.py).
O construtor ja a enche no passo 4; aqui a tabela e refeita do mesmo arquivo (sem duplicar), para que a extensao
valha mesmo se o construtor deixar de faze-lo. Linha que nao fecha e pulada."""
import os, json


def construir(con, io):
    arq = os.path.join(io.REGISTRO, "consultas.jsonl")
    con.execute("DELETE FROM consulta")
    if not os.path.isfile(arq):
        return
    with open(arq, "rb") as f:
        bruto = f.read().decode("utf-8-sig", errors="replace")
    for ln in bruto.split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if not isinstance(o, dict):
            continue
        con.execute("INSERT INTO consulta VALUES (?,?,?,?,?,?)",
                    (o.get("quando"), o.get("consulta"), o.get("modo"), o.get("lente"),
                     json.dumps(o.get("devolvidos") or [], ensure_ascii=False),
                     json.dumps(o.get("usados") or [], ensure_ascii=False)))

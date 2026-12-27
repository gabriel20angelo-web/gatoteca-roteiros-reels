"""OS O2 ESQUEMA: enche profissional e obra_assunto a partir das camadas <bloco>_<campo>.jsonl (campos do vocabulario v2).

Uma linha por Reel e bloco: campos = JSON {campo: valor corrente}; meio, versao e data = da linha mais recente do Reel.
Hoje as camadas nao existem: a extensao nao faz nada e nao quebra. Codigo repetido na camada: a ultima linha vale.
Mesmo resultado a cada rodada (ordena por codigo)."""
import json
import os

VOCAB = os.path.join("registro", "vocabulario_v2.json")


def _campos_do_bloco(io):
    arq = os.path.join(io.ACERVO, VOCAB)
    if not os.path.isfile(arq):
        return {}
    try:
        with open(arq, encoding="utf-8-sig") as f:
            v = json.load(f)
        return {b: list(y["campos"]) for b, y in v["blocos"].items()}
    except (ValueError, KeyError, OSError):
        return {}


def construir(con, io):
    for bloco, campos in sorted(_campos_do_bloco(io).items()):
        por_reel, arqs = {}, []
        for c in campos:
            nome = "%s_%s" % (bloco, c)
            linhas = io.ler_camada(nome)
            if not linhas:
                continue
            arqs.append(nome)
            for o in linhas:
                d = por_reel.setdefault(o["codigo"], {"campos": {}, "meio": None, "versao": None, "data": ""})
                d["campos"][c] = o.get("valor")
                if (o.get("data") or "") >= d["data"]:
                    d["meio"], d["versao"], d["data"] = o.get("meio"), o.get("versao"), o.get("data") or ""
        con.execute("DELETE FROM %s" % bloco)
        for cod in sorted(por_reel):
            d = por_reel[cod]
            con.execute("INSERT INTO %s VALUES (?,?,?,?,?,?)" % bloco,
                        (cod, json.dumps(d["campos"], ensure_ascii=False, sort_keys=True), d["meio"], d["versao"],
                         d["data"] or None, "camadas/%s_*.jsonl (%d campos)" % (bloco, len(arqs))))

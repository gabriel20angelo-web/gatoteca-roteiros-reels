"""montar_esquema_ficha.py (OS O2 ESQUEMA, passo 2): gera esquema\\ficha_leve_v2.schema.json do vocabulario_v2.json.

Uma linha de saida por Reel. Dois modos (chave "modos"): inteiro (todas as facetas e textos curtos) e
complemento (sem os campos com ja_na_ficha_livre preenchido, menos as portas dos blocos).
Valor vazio = null (ou lista vazia); "nao_se_aplica" onde o vocabulario permite. Bloco ausente = null.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha_leve_comum as C

SAIDA = os.path.join(C.ACERVO, "esquema", "ficha_leve_v2.schema.json")


def esquema_campo(nome, x):
    t = x["tipo"]
    vazio = x.get("vazio_permitido", True)
    nsa = x.get("nao_se_aplica", False)
    if t == "fechada":
        enum = C.slugs(nome, x) + ([C.NSA] if nsa else []) + ([None] if vazio else [])
        return {"enum": enum}
    if t == "lista":
        s = {"type": "array", "items": {"enum": C.slugs(nome, x)}, "maxItems": x["max"], "uniqueItems": True}
        if not vazio:
            s["minItems"] = 1
        return s
    if t == "indice":
        alt = [{"type": "integer", "minimum": 1}]
        enum = ([C.NSA] if nsa else []) + ([None] if vazio else [])
        if enum:
            alt.append({"enum": enum})
        return {"anyOf": alt}
    if t == "texto_curto":
        tipos = ["string", "null"] if vazio else ["string"]
        return {"type": tipos, "x-max_palavras": x["max_palavras"]}
    raise ValueError("tipo desconhecido em %s: %s" % (nome, t))


def esquema_modo(vocab, modo):
    props, req = {"codigo": {"type": "string", "minLength": 1}}, ["codigo"]
    blocos = {b: {"properties": {}, "required": []} for b in vocab["blocos"]}
    for n, x, b in C.campos(vocab, modo):
        if b is None:
            props[n] = esquema_campo(n, x)
            req.append(n)
        else:
            blocos[b]["properties"][n] = esquema_campo(n, x)
            blocos[b]["required"].append(n)
    for b, d in blocos.items():
        props[b] = {"type": ["object", "null"], "properties": d["properties"], "required": d["required"],
                    "additionalProperties": False, "description": vocab["blocos"][b]["cabe_se"]}
        req.append(b)
    props["sugestao"] = {"type": ["string", "null"], "x-max_palavras": C.MAX_PALAVRAS_SUGESTAO,
                         "description": "Valor que falta no vocabulario, com uma linha de porque. Nunca slug inventado."}
    props["duvida"] = {"type": "array", "description": "Opcional (gabarito): facetas em que houve hesitacao, com o segundo valor.",
                       "items": {"type": "object", "required": ["faceta", "outro"], "additionalProperties": False,
                                 "properties": {"faceta": {"type": "string", "minLength": 1},
                                                "outro": {"type": ["string", "integer", "array", "null"]}}}}
    return {"type": "object", "properties": props, "required": req, "additionalProperties": False}


def main():
    vocab = C.carregar_vocab()
    out = {"$schema": "https://json-schema.org/draft/2020-12/schema",
           "title": "ficha leve v2 (uma linha JSON por Reel)",
           "vocabulario": "registro/vocabulario_v2.json@" + str(vocab.get("data")),
           "modos": {m: esquema_modo(vocab, m) for m in ("inteiro", "complemento")}}
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=False)
        f.write("\n")
    for m, s in out["modos"].items():
        nb = sum(len(s["properties"][b]["properties"]) for b in vocab["blocos"])
        print("modo %s: %d chaves na ficha, %d campos nos blocos" % (m, len(s["properties"]), nb))
    print("gravado", SAIDA)


if __name__ == "__main__":
    main()

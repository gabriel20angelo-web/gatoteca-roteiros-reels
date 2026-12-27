"""validar_ficha_leve.py (OS O2 ESQUEMA, passo 5).

Uso: validar_ficha_leve.py <saida.jsonl> --pacote <lote.json>
Confere uma linha por codigo do pacote (sem sobra e sem falta); esquema do modo certo (esquema\\ficha_leve_v2.schema.json);
valores no vocabulario; max das listas; bloco so quando cabe; indice de frase dentro do intervalo; textos curtos dentro
de max_palavras; nenhuma sequencia de 6 palavras da fala, da tela ou da legenda do pacote.
Sai 0 se tudo certo, 1 com a lista "codigo | campo | defeito".
Importavel: validar(linhas_texto, pacote) -> lista de (codigo, campo, defeito).
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha_leve_comum as C

ESQUEMA = os.path.join(C.ACERVO, "esquema", "ficha_leve_v2.schema.json")
_ESQ = {}


def esquema():
    if not _ESQ:
        with open(ESQUEMA, encoding="utf-8") as f:
            _ESQ.update(json.load(f))
        with open(C.VOCAB, encoding="utf-8-sig") as f:
            _ESQ["_vocab"] = json.load(f)
    return _ESQ


def palavras(s):
    return re.findall(r"[0-9a-zà-ÿ]+", s.lower())


def copia(fonte, frase, n=C.N_COPIA):
    pf, pt = palavras(frase), palavras(fonte)
    if len(pf) < n or len(pt) < n:
        return ""
    gr = {tuple(pt[i:i + n]) for i in range(len(pt) - n + 1)}
    for i in range(len(pf) - n + 1):
        if tuple(pf[i:i + n]) in gr:
            return " ".join(pf[i:i + n])
    return ""


def _tipo_ok(v, t):
    return {"string": isinstance(v, str), "null": v is None, "array": isinstance(v, list),
            "object": isinstance(v, dict),
            "integer": isinstance(v, int) and not isinstance(v, bool)}.get(t, False)


def checar(v, s, caminho, erros):
    """Subconjunto de JSON Schema usado pelo esquema da ficha leve."""
    if "anyOf" in s:
        for alt in s["anyOf"]:
            e = []
            checar(v, alt, caminho, e)
            if not e:
                return
        erros.append((caminho, "valor fora do que o campo aceita: %r" % (v,)))
        return
    if "enum" in s and v not in s["enum"] and not (v is None and None in s["enum"]):
        erros.append((caminho, "valor fora da lista: %r" % (v,)))
        return
    if "type" in s:
        ts = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(_tipo_ok(v, t) for t in ts):
            erros.append((caminho, "tipo errado (esperado %s)" % "/".join(ts)))
            return
    if isinstance(v, int) and not isinstance(v, bool) and "minimum" in s and v < s["minimum"]:
        erros.append((caminho, "numero abaixo de %s" % s["minimum"]))
    if isinstance(v, str) and "minLength" in s and len(v) < s["minLength"]:
        erros.append((caminho, "texto vazio"))
    if isinstance(v, list):
        if "maxItems" in s and len(v) > s["maxItems"]:
            erros.append((caminho, "lista acima do max (%d > %d)" % (len(v), s["maxItems"])))
        if "minItems" in s and len(v) < s["minItems"]:
            erros.append((caminho, "lista vazia onde o vazio nao e permitido"))
        if s.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in v}) != len(v):
            erros.append((caminho, "item repetido na lista"))
        if "items" in s:
            for i, x in enumerate(v):
                checar(x, s["items"], "%s[%d]" % (caminho, i), erros)
    if isinstance(v, dict) and "properties" in s:
        for k in s.get("required", []):
            if k not in v:
                erros.append((caminho + "." + k if caminho else k, "campo faltando"))
        for k, x in v.items():
            if k not in s["properties"]:
                if s.get("additionalProperties") is False:
                    erros.append((caminho + "." + k if caminho else k, "campo que nao existe neste modo"))
                continue
            checar(x, s["properties"][k], caminho + "." + k if caminho else k, erros)


def _textos(ficha, esq_modo):
    """(caminho, valor, max_palavras) de cada campo de texto curto presente na ficha."""
    saida = []
    for k, s in esq_modo["properties"].items():
        if k in ficha and "x-max_palavras" in s:
            saida.append((k, ficha[k], s["x-max_palavras"]))
        if s.get("type") == ["object", "null"] and isinstance(ficha.get(k), dict):
            for k2, s2 in s["properties"].items():
                if k2 in ficha[k] and "x-max_palavras" in s2:
                    saida.append((k + "." + k2, ficha[k][k2], s2["x-max_palavras"]))
    return saida


def validar(texto, pacote, modo_inteiro=False):
    """texto: conteudo do .jsonl; pacote: dict do lote. Devolve lista de (codigo, campo, defeito)."""
    esq = esquema()
    reels = {r["codigo"]: r for r in pacote["reels"]}
    erros, vistos = [], set()
    for i, ln in enumerate(texto.split("\n")):
        ln = ln.strip()
        if not ln:
            continue
        try:
            f = json.loads(ln)
        except ValueError:
            erros.append(("linha %d" % (i + 1), "", "linha que nao e JSON"))
            continue
        cod = f.get("codigo") if isinstance(f, dict) else None
        if cod not in reels:
            erros.append((str(cod), "codigo", "codigo que nao esta no pacote (sobra)"))
            continue
        if cod in vistos:
            erros.append((cod, "codigo", "codigo repetido"))
            continue
        vistos.add(cod)
        r = reels[cod]
        modo = "inteiro" if modo_inteiro else r.get("modo", "inteiro")
        sm = esq["modos"][modo]
        e = []
        checar(f, sm, "", e)
        for c, d in e:
            erros.append((cod, c.lstrip("."), d))
        if e and any("tipo errado" in d and c == "" for c, d in e):
            continue
        # bloco so quando cabe
        for b in esq["_vocab"]["blocos"]:
            if isinstance(f.get(b), dict) and not C.cabe(b, f):
                erros.append((cod, b, "bloco fora da condicao cabe_se"))
        # indices dentro do intervalo
        nfr = len(r.get("frases", []))
        for k, s in sm["properties"].items():
            if "anyOf" in s and isinstance(f.get(k), int) and not isinstance(f.get(k), bool):
                if not (1 <= f[k] <= nfr):
                    erros.append((cod, k, "indice de frase fora do intervalo 1..%d" % nfr))
        # textos curtos: tamanho e copia
        fonte = " ".join([" ".join(x["texto"] for x in r.get("frases", [])), r.get("texto_tela", ""),
                          r.get("legenda_300", "")])
        tx = _textos(f, sm)
        if isinstance(f.get("sugestao"), str):
            tx.append(("sugestao", f["sugestao"], C.MAX_PALAVRAS_SUGESTAO))
        for campo, val, mx in tx:
            if not isinstance(val, str) or val == C.NSA:
                continue
            n = len(val.split())
            if n > mx:
                erros.append((cod, campo, "texto com %d palavras, max %d" % (n, mx)))
            c = copia(fonte, val)
            if c:
                erros.append((cod, campo, "copia de %d palavras do Reel: \"%s\"" % (C.N_COPIA, c)))
    for cod in reels:
        if cod not in vistos:
            erros.append((cod, "codigo", "codigo faltando na saida"))
    return erros


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("saida")
    ap.add_argument("--pacote", required=True)
    ap.add_argument("--modo-inteiro", action="store_true", help="forca modo inteiro em todo Reel")
    a = ap.parse_args()
    with open(a.pacote, encoding="utf-8-sig") as f:
        pac = json.load(f)
    with open(a.saida, encoding="utf-8-sig") as f:
        txt = f.read()
    er = validar(txt, pac, a.modo_inteiro)
    if er:
        print("%d defeitos:" % len(er))
        for cod, campo, d in er:
            print("%s | %s | %s" % (cod, campo, d))
        sys.exit(1)
    print("OK: %d Reels validos" % len(pac["reels"]))


if __name__ == "__main__":
    main()

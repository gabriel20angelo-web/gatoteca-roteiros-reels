"""registrar_facetas_v2.py (OS O2 ESQUEMA, passo 1): uma linha em registro\\facetas.tsv por faceta e por campo de bloco
do vocabulario_v2.json. Faceta que ja tem linha so ganha " [v2: vocabulario_v2.json#nome]" na descricao.
Campo de bloco: nome <bloco>_<campo> e vocabulario registro/vocabulario_v2.json#<bloco>.<campo>.
Idempotente. Faz .bak-AAAA-MM-DD-o2esq antes de gravar. Uso: registrar_facetas_v2.py [--so-ver]
"""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha_leve_comum as C

TSV = os.path.join(C.ACERVO, "registro", "facetas.tsv")
BAK = TSV + ".bak-2026-12-16-o2esq"
TIPO = {"fechada": "fechada", "lista": "lista", "indice": "numero", "texto_curto": "texto"}
LENTE_GC = {"publico", "risco", "comercial"}


def limpa(s):
    return " ".join(str(s).replace("\t", " ").split())


def descricao(n, x):
    d = x.get("define_indice") or x.get("define_texto") or x.get("porque") or ""
    if not d:
        d = "faceta do vocabulario v2"
    return limpa(d)


def main():
    vocab = C.carregar_vocab()
    with open(TSV, encoding="utf-8-sig", newline="") as f:
        bruto = f.read()
    linhas = [ln for ln in bruto.replace("\r\n", "\n").split("\n")]
    while linhas and not linhas[-1]:
        linhas.pop()
    cab = linhas[0].split("\t")
    idx = {n: i for i, n in enumerate(cab)}
    rows = [ln.split("\t") for ln in linhas[1:]]
    por_nome = {r[0]: r for r in rows}
    novas = alteradas = 0
    alvos = [(n, x, None) for n, x in vocab["facetas"].items()]
    for b, y in vocab["blocos"].items():
        alvos += [(n, x, b) for n, x in y["campos"].items()]
    for n, x, b in alvos:
        nome = n if b is None else "%s_%s" % (b, n)
        ref = "registro/vocabulario_v2.json#" + (n if b is None else "%s.%s" % (b, n))
        if nome in por_nome:
            r = por_nome[nome]
            marca = " [v2: vocabulario_v2.json#%s]" % n
            if "[v2:" not in r[idx["descricao"]] and r[idx["versao"]] != "v2":
                r[idx["descricao"]] = (r[idx["descricao"]] + marca).strip()
                alteradas += 1
            continue
        r = [""] * len(cab)
        r[idx["faceta"]] = nome
        r[idx["tipo"]] = TIPO[x["tipo"]]
        r[idx["vocabulario"]] = ref
        r[idx["meio"]] = "a_medir"
        r[idx["versao"]] = "v2"
        r[idx["lentes"]] = "gestao-clinica" if (b == "profissional" or (b is None and n in LENTE_GC)) else ""
        r[idx["descricao"]] = descricao(n, x)
        rows.append(r)
        por_nome[nome] = r
        novas += 1
    if "--so-ver" in sys.argv:
        print("novas %d, descricao alterada %d (nada gravado)" % (novas, alteradas))
        return
    if novas or alteradas:
        if not os.path.exists(BAK):
            shutil.copy2(TSV, BAK)
        with open(TSV, "w", encoding="utf-8", newline="") as f:
            f.write("\n".join(["\t".join(cab)] + ["\t".join(r) for r in rows]) + "\n")
    print("novas %d, descricao alterada %d" % (novas, alteradas))


if __name__ == "__main__":
    main()

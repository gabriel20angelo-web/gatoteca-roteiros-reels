"""Monta o banco do acervo (referencias_reels/acervo/acervo.sqlite) a partir das partes comprimidas.

Uso: python instalar.py
Só biblioteca padrão. Windows, Mac e Linux. Se o banco já está certo, não refaz."""
import hashlib
import json
import lzma
import os
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
ACERVO = os.path.join(RAIZ, "referencias_reels", "acervo")
PARTES = os.path.join(ACERVO, "banco_partes")
BANCO = os.path.join(ACERVO, "acervo.sqlite")
PRIMEIRO = "python -X utf8 referencias_reels/maquina/scripts/roteiro_do_dia.py --lente gatoteca --simular --sem-explorer"


def sha256_de(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def montar(m):
    temporario = BANCO + ".construindo"
    inteiro = hashlib.sha256()
    try:
        with open(temporario, "wb") as saida:
            for i, p in enumerate(m["partes"], 1):
                with open(os.path.join(PARTES, p["nome"]), "rb") as f:
                    dado = f.read()
                if hashlib.sha256(dado).hexdigest() != p["sha256"]:
                    sys.exit("A parte %s está corrompida. Baixe o repositório de novo." % p["nome"])
                aberto = lzma.decompress(dado)
                inteiro.update(aberto)
                saida.write(aberto)
                print("parte %d de %d" % (i, len(m["partes"])), flush=True)
        if inteiro.hexdigest() != m["sha256"]:
            sys.exit("O banco montado não confere com o original (sha256). Baixe o repositório de novo.")
        os.replace(temporario, BANCO)
    finally:
        if os.path.exists(temporario):
            os.remove(temporario)


def main():
    if sys.version_info < (3, 11):
        sys.exit("Precisa de Python 3.11 ou mais novo (este é %d.%d)." % sys.version_info[:2])
    with open(os.path.join(PARTES, "manifesto.json"), encoding="utf-8") as f:
        m = json.load(f)
    if os.path.exists(BANCO) and os.path.getsize(BANCO) == m["bytes"] and sha256_de(BANCO) == m["sha256"]:
        print("O banco já está montado e confere (sha256 %s)." % m["sha256"])
    else:
        montar(m)
        print("Banco montado em %s (%d bytes, sha256 %s)." % (BANCO, m["bytes"], m["sha256"]))
    try:
        import jsonschema  # noqa: F401
    except ImportError:
        print("Falta uma biblioteca para a conferência do roteiro. Rode: python -m pip install jsonschema")
    print("\nPrimeiro roteiro (sorteio e dossiê, sem gastar nada):\n  " + PRIMEIRO)


if __name__ == "__main__":
    main()

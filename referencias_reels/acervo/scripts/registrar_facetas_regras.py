# -*- coding: utf-8 -*-
"""Põe (ou atualiza) uma linha por faceta de regras.py em registro\\facetas.tsv. Reexecutável.

Faz cópia facetas.tsv.bak-AAAA-MM-DD antes, se ainda não existe a do dia. Não mexe nas outras linhas.
"""
import datetime
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io
import regras as R

CAB = ["faceta", "tipo", "vocabulario", "meio", "versao", "acerto", "custo_por_reel", "lentes", "descricao"]


def main():
    arq = os.path.join(io.REGISTRO, "facetas.tsv")
    bak = arq + ".bak-" + datetime.date.today().isoformat()
    if not os.path.isfile(bak):
        shutil.copy2(arq, bak)
        print("cópia:", bak)
    atuais = io.Fonte().tsv(arq)
    por_nome = {l["faceta"]: l for l in atuais}
    for nome, (tipo, vocab, meio, versao, desc) in R.FACETAS.items():
        antiga = por_nome.get(nome, {})
        por_nome[nome] = {"faceta": nome, "tipo": tipo, "vocabulario": vocab, "meio": meio, "versao": versao,
                          "acerto": antiga.get("acerto", ""), "custo_por_reel": "0" if meio == "regra" else antiga.get("custo_por_reel", ""),
                          "lentes": antiga.get("lentes", ""), "descricao": desc}
    ordem = [l["faceta"] for l in atuais] + [n for n in R.FACETAS if n not in {l["faceta"] for l in atuais}]
    linhas = [[por_nome[n].get(c, "") for c in CAB] for n in ordem]
    io.gravar_tsv(arq, CAB, linhas)
    print("facetas.tsv: %d linhas (%d de regras.py)" % (len(linhas), len(R.FACETAS)))


if __name__ == "__main__":
    main()

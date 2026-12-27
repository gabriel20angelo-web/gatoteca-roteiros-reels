"""Teste da regua: as 2 v1 viciadas de _teste_lentes_20261217 contra as 10 sem vicios (por script, sem IA julgar).
Para cada roteiro (.txt): cortes de 120 palavras; para cada corte, maior cosseno centrado (cruz: consulta contra tese de cada Reel),
maior cosseno centrado de fala e n de perfis acima do corte relativo. Relata a media por roteiro e se as 2 viciadas se separam
(posto das viciadas entre os 12; AUC viciadas contra sem vicios). Uso: regua_viciadas.py"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import glob
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, _os.path.normpath(_BASE + "/referencias_reels/acervo/scripts"))
import numpy as np
import regua_lib as rl
import vetores_acervo as va

BASE = _os.path.normpath(_BASE + "/producao/roteiros/_teste_lentes_20261217")
SAIDA = _os.path.normpath(_BASE + "/referencias_reels/plano/acervo_geral_1312/execucao/TESTE_REGUA_VICIADAS.md")


def cortes(txt, n=120):
    p = txt.split()
    return [" ".join(p[i:i + n]) for i in range(0, max(len(p) - n // 2, 1), n)][:8]


def medir(txt):
    cs, fa, pe = [], [], []
    for c in cortes(txt):
        rl.ranking(c, va)
        b = rl._cache["ultimo_bruto"]
        cs.append(max(b["cruz"].values()))
        fa.append(max(b["fala"].values()))
        bb = rl.batido_relativo()
        pe.append(bb[0] if bb else 0)
    return float(np.mean(cs)), float(np.mean(fa)), float(np.mean(pe)), len(cs)


def main():
    itens = [(os.path.basename(p)[:-4], "viciada v1", p) for p in sorted(glob.glob(os.path.join(BASE, "*.txt"))) if "ENTREGA" not in p and "legenda" not in p]
    itens += [(os.path.basename(p)[:-4], "sem vicios", p) for p in sorted(glob.glob(os.path.join(BASE, "sem_vicios", "*.txt")))]
    rl.preparar(va)
    linhas = []
    for nome, grupo, p in itens:
        t = open(p, encoding="utf-8", errors="replace").read()
        linhas.append((nome, grupo) + medir(t))
        print(linhas[-1], flush=True)
    out = ["# Teste da regua: 2 v1 viciadas contra 10 sem vicios (por script)", "",
           "Cada roteiro em cortes de 120 palavras; medias por corte. cruz = maior cosseno centrado contra a ficha de um Reel; fala = contra a fala; perfis = perfis distintos acima do corte relativo (fala).", "",
           "| roteiro | grupo | cruz max (media) | fala max (media) | perfis acima do corte (media) | cortes |", "|---|---|---|---|---|---|"]
    for r in sorted(linhas, key=lambda r: -r[2]):
        out.append("| %s | %s | %.3f | %.3f | %.1f | %d |" % r)
    for i, nome in ((2, "cruz"), (3, "fala"), (4, "perfis")):
        v = [r[i] for r in linhas if r[1] == "viciada v1"]
        s = [r[i] for r in linhas if r[1] == "sem vicios"]
        auc = np.mean([[1.0 if a > b else 0.5 if a == b else 0.0 for b in s] for a in v])
        out.append("")
        out.append("%s: viciadas %s | sem vicios media %.3f (min %.3f, max %.3f) | AUC viciada acima de sem vicios = %.2f" % (
            nome, ", ".join("%.3f" % x for x in v), np.mean(s), min(s), max(s), auc))
    open(SAIDA, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("gravado", SAIDA)


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""Sorteio do PROBLEMA (OS_PROBLEMA_SORTEADO, 17/12). Opcao, nunca padrao: so roda com --problema e/ou --campo.

Populacoes: um .jsonl por populacao em maquina\\populacoes\\ (montar_problemas.py).
  --problema jung_epist | teoria | pd | debate | qualquer      (a fonte)
  --campo epistemologico,clinico,conceitual,debate              (o campo; um ou varios)
Ordem do sorteio (tudo por script; a IA nao escolhe, o gosto dele nao vira peso):
  1. campo: peso FIXO declarado por ele (epistemologico 2, os outros 1), so entre os campos que tem unidade
     dentro do filtro. Sem aprendizado.
  2. populacao (so em qualquer, ou campo sem fonte): peso igual, dividido por (1 + 2 x usos nos ultimos 30).
  3. problema: uniforme dentro de (populacao, campo), peso dividido por (1 + 2 x usos nos ultimos 30);
     usado nos ultimos 10 sorteios com problema = proibido (se esgotar, a janela encolhe pelo mais antigo).
Registro: problemas_usados.tsv (uma linha por sorteio).
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import csv, datetime, json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
POPS = _os.path.normpath(_BASE + "/referencias_reels/maquina/populacoes")
LOG = os.path.join(AQUI, "problemas_usados.tsv")
ARQ = {"jung_epist": "jung_epist_problema.jsonl", "teoria": "teoria_problema.jsonl",
       "pd": "pd_problema.jsonl", "debate": "debate_problema.jsonl"}
NOME_POP = {"jung_epist": "jung:problema_epist", "teoria": "teoria:problema",
            "pd": "pd:problema", "debate": "debate:problema"}
PESO_CAMPO = {"epistemologico": 2, "clinico": 1, "conceitual": 1, "debate": 1}   # declarado por ele, fixo
JANELA_PESO, JANELA_PROIBE = 30, 10
COLS = ["data", "canal", "populacao", "campo", "id", "titulo", "tema"]


def carregar(pasta=POPS):
    pops = {}
    for k, nome in ARQ.items():
        p = os.path.join(pasta, nome)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                pops[k] = [json.loads(l) for l in f if l.strip()]
    return pops


def ler_log(caminho=LOG):
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def gravar(linha, caminho=LOG):
    novo = not os.path.exists(caminho)
    with open(caminho, "a", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, delimiter="\t")
        if novo:
            w.writeheader()
        w.writerow({c: linha.get(c, "") for c in COLS})


def _pick(rng, vals, pesos):
    return rng.choices(vals, weights=pesos)[0]


def sortear(rng, fonte, campos, log, pops=None):
    """fonte: jung_epist|teoria|pd|debate|qualquer. campos: lista (ou vazia = todos). log: linhas do problemas_usados.
    Devolve (unidade, info). Erra com mensagem clara se o filtro nao deixa nenhuma unidade."""
    pops = pops if pops is not None else carregar()
    if fonte != "qualquer" and fonte not in ARQ:
        raise SystemExit("--problema: use jung_epist, teoria, pd, debate ou qualquer")
    if fonte != "qualquer" and fonte not in pops:
        raise SystemExit("populacao %s nao existe em %s (jung_epist e teoria dependem do vault Teoria, ainda nao montados)"
                         % (NOME_POP[fonte], POPS))
    campos = [c for c in (campos or []) if c]
    for c in campos:
        if c not in PESO_CAMPO:
            raise SystemExit("--campo: %s desconhecido (use %s)" % (c, ", ".join(PESO_CAMPO)))
    usa = [fonte] if fonte != "qualquer" else list(pops)
    pool = [u for k in usa for u in pops.get(k, []) if (not campos or u["campo"] in campos)]
    if not pool:
        raise SystemExit("nenhum problema com problema=%s campo=%s (populacoes carregadas: %s)"
                         % (fonte, ",".join(campos) or "todos", ",".join(pops) or "nenhuma"))
    ult = log[-JANELA_PESO:]
    # 1. campo (peso fixo, so campos com unidade)
    cs = sorted({u["campo"] for u in pool})
    campo = _pick(rng, cs, [PESO_CAMPO[c] for c in cs])
    # 2. populacao dentro do campo (qualquer)
    pc = [u for u in pool if u["campo"] == campo]
    pnomes = sorted({u["populacao"] for u in pc})
    if len(pnomes) > 1:
        usos = {p: sum(1 for l in ult if l.get("populacao") == p) for p in pnomes}
        pop = _pick(rng, pnomes, [1 / (1 + 2 * usos[p]) for p in pnomes])
        pc = [u for u in pc if u["populacao"] == pop]
    else:
        pop = pnomes[0]
    # 3. problema: proibidos os dos ultimos 10 sorteios; janela encolhe se esgotar
    hist = [l.get("id") for l in reversed(log) if l.get("id")][:JANELA_PROIBE]
    k = len(hist)
    while k > 0 and not [u for u in pc if u["id"] not in set(hist[:k])]:
        k -= 1
    cand = [u for u in pc if u["id"] not in set(hist[:k])]
    uso_id = {}
    for l in ult:
        uso_id[l.get("id")] = uso_id.get(l.get("id"), 0) + 1
    u = _pick(rng, cand, [1 / (1 + 2 * uso_id.get(x["id"], 0)) for x in cand])
    return u, {"campo": campo, "populacao": pop, "candidatos": len(cand), "proibidos_janela": k}


def registrar(u, canal, tema, caminho=LOG):
    gravar({"data": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "canal": canal,
            "populacao": u["populacao"], "campo": u["campo"], "id": u["id"], "titulo": u["titulo"],
            "tema": tema or ""}, caminho)

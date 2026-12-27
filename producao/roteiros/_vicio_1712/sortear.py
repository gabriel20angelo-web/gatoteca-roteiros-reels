# -*- coding: utf-8 -*-
"""Sorteio da estrutura inteira de um roteiro ou ideia (ordem 17/12, vicio das IAs).

Uso:
  python -X utf8 sortear.py sortear [--canal raposa] [--n 1] [--sem-tema] [--permitir molde,gancho] [--saida x.json]
                            [--restringir molde=A,B ...] [--fora fecho=chamada ...]
  python -X utf8 sortear.py contar "<tema>"
  python -X utf8 sortear.py registrar --id ID --canal raposa --tipo longo --fonte F --tema T campo=valor ...

Desenho (ESTADO.md):
- 11 dimensoes do CATALOGO_ESTRUTURA.json. Peso uniforme por valor; molde pesa pelo veredito
  (entra 3, talvez 2, nao entra 1). Cada peso / (1 + 2 x usos nas ultimas 30 pecas do canal).
- Molde, gancho, fecho e tema usados nas ultimas 10 pecas do canal: proibidos (salvo --permitir).
  Tambem proibidos os dos ultimos 5 sorteios do SORTEIOS.tsv (cai se esgotar os valores).
- Combinacao recusada se coincide em 6+ dimensoes com qualquer peca do registro ou em 5+
  com qualquer dos ultimos 10 sorteios. Vazio nunca conta como igual.
- Regras de coerencia escritas (REGRAS abaixo): violou, refaz.
- Tema: colisao jung:verbete + pd:ideia + ref pelo sortear.py da maquina; raridade pelo achar.py
  (mais de 40 Reels = batido, sai; 15 a 40 medio; menos de 15 raro). Tema do registro sai.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse, csv, datetime, json, os, random, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(AQUI, "CATALOGO_ESTRUTURA.json")
REG = os.path.join(AQUI, "REGISTRO_USADOS.tsv")
LOG = os.path.join(AQUI, "SORTEIOS.tsv")
LOG_TEMA = os.path.join(AQUI, "sorteios_tema_log.tsv")
sys.path.insert(0, AQUI)
PY = sys.executable
MAQ = _os.path.normpath(_BASE + "/referencias_reels/maquina/scripts")
ACHAR = _os.path.normpath(_BASE + "/referencias_reels/acervo/scripts")

DIMS = ["molde", "gancho", "progressao", "exemplo_onde", "blocos", "virada",
        "voz", "fecho", "tom", "mecanismo", "ritmo"]
TRAVADAS = ["molde", "gancho", "fecho"]
TODOS_MOLDES = False   # True (ou --todos-moldes): sem o filtro de molde por canal (comportamento de antes de 17/12 fecho)
JANELA_PESO, JANELA_PROIBE, JANELA_LOG = 30, 10, 5
LIM_REG, LIM_LOG = 6, 5
BATIDO, MEDIO = 40, 15
PESO_VEREDITO = {"entra": 3, "talvez": 2, "não entra": 1}

MOLDE_PROG = {}
for m in ["SINAIS", "LISTA", "CREDLISTA", "TUT"]: MOLDE_PROG[m] = "lista"
for m in ["COMPARA", "DIST", "AUTORES"]: MOLDE_PROG[m] = "comparacao"
for m in ["HIST", "PESSOAL", "CASOREGRA", "CENA"]: MOLDE_PROG[m] = "narrativa"
for m in ["ENIGMA", "PERG"]: MOLDE_PROG[m] = "pergunta_e_resposta"
for m in ["CASOVOLTA", "FORMULA"]: MOLDE_PROG[m] = "circular"

# (texto da regra, funcao que devolve True se a combinacao VIOLA)
REGRAS = [
    ("lista: virada so sem_virada ou virada_no_fim",
     lambda c: c["progressao"] == "lista" and c["virada"] not in ("sem_virada", "virada_no_fim")),
    ("narrativa: precisa de exemplo",
     lambda c: c["progressao"] == "narrativa" and c["exemplo_onde"] == "sem_exemplo"),
    ("circular pede fecho laco_frase_aberta",
     lambda c: c["progressao"] == "circular" and c["fecho"] != "laco_frase_aberta"),
    ("laco_frase_aberta so com circular ou narrativa",
     lambda c: c["fecho"] == "laco_frase_aberta" and c["progressao"] not in ("circular", "narrativa")),
    ("gancho lista_prometida pede progressao lista",
     lambda c: c["gancho"] == "lista_prometida" and c["progressao"] != "lista"),
    ("virada_no_meio pede mais de 3 blocos",
     lambda c: c["virada"] == "virada_no_meio" and c["blocos"] == "3_ou_menos"),
    ("tom acolhedor nao combina com polemica ou indignacao",
     lambda c: c["tom"] == "acolhedor" and c["mecanismo"] in ("polemica", "indignacao")),
    ("tom lirico nao combina com humor",
     lambda c: c["tom"] == "lirico" and c["mecanismo"] == "humor"),
    ("sem_exemplo nao combina com voz terceira_pessoa_caso",
     lambda c: c["exemplo_onde"] == "sem_exemplo" and c["voz"] == "terceira_pessoa_caso"),
    ("molde fixa a progressao",
     lambda c: c["molde"] in MOLDE_PROG and c["progressao"] != MOLDE_PROG[c["molde"]]),
]


def ler_tsv(caminho):
    if not os.path.exists(caminho):
        return []
    with open(caminho, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def catalogo():
    with open(CAT, encoding="utf-8") as f:
        return json.load(f)["dimensoes"]


def registro(canal):
    linhas = ler_tsv(REG)
    linhas = sorted(enumerate(linhas), key=lambda t: (t[1].get("data") or "", t[0]))
    todas = [l for _, l in linhas]
    do_canal = [l for l in todas if (l.get("canal") or "") == canal]
    return todas, do_canal


def iguais(a, b):
    return sum(1 for d in DIMS if a.get(d) and b.get(d) and a[d] == b[d])


def violacoes(c):
    return [t for t, f in REGRAS if f(c)]


def montar_pesos(cat, recentes):
    pesos = {}
    for d in DIMS:
        usos = {}
        for l in recentes:
            v = l.get(d)
            if v:
                usos[v] = usos.get(v, 0) + 1
        pd = {}
        for v, info in cat[d].items():
            base = PESO_VEREDITO.get(info.get("veredito_ia"), 1) if d == "molde" else 1
            pd[v] = base / (1 + 2 * usos.get(v, 0))
        pesos[d] = pd
    return pesos


def escolher(rng, pd, historico):
    # historico: valores usados, do mais recente ao mais antigo (ultimos sorteios do log,
    # depois as ultimas pecas do registro). Se proibir todos esgota os valores, a janela
    # encolhe pelo mais antigo: o mais recente nunca volta antes do mais antigo.
    k = len(historico)
    while True:
        proib = set(historico[:k])
        cand = {v: p for v, p in pd.items() if v not in proib}
        if cand or k == 0:
            break
        k -= 1
    if not cand:
        cand = pd
    vals = list(cand)
    return rng.choices(vals, weights=[cand[v] for v in vals])[0]


def aplicar_restricao(cat, restringir):
    """restringir (O5 D3, filtro por canal): {"molde": [valores]} deixa so esses valores da dimensao;
    {"fecho_fora": [valores]} tira esses valores. Valor ou dimensao que nao existe no catalogo = erro.
    Sem restringir devolve o proprio catalogo (identico a antes)."""
    if not restringir:
        return cat
    novo = {d: dict(v) for d, v in cat.items()}
    for chave, vals in restringir.items():
        fora = chave.endswith('_fora')
        dim = chave[:-5] if fora else chave
        if dim not in DIMS:
            raise SystemExit('restringir: dimensao desconhecida "%s" (validas: %s)' % (dim, ', '.join(DIMS)))
        for v in vals:
            if v not in cat[dim]:
                raise SystemExit('restringir: valor "%s" nao existe na dimensao %s do catalogo' % (v, dim))
        if fora:
            novo[dim] = {v: i for v, i in novo[dim].items() if v not in vals}
        else:
            novo[dim] = {v: i for v, i in novo[dim].items() if v in vals}
        if not novo[dim]:
            raise SystemExit('restringir: a dimensao %s ficou sem valores' % dim)
    return novo


def moldes_do_canal(cat, canal):
    """OS_F_CANAL_GUIA (17/12): raposa e allos sao separados (regra dura 6). So os moldes cuja "Linha:" no catalogo cita o canal.
    Molde de outra linha (so gestao de clinica) ou "nenhuma linha" nao sai em nenhum dos dois. Outro canal: None (sem filtro aqui)."""
    if canal not in ("raposa", "allos") or TODOS_MOLDES:
        return None
    out = []
    for cod, info in cat["molde"].items():
        cf = info.get("como_funciona") or ""
        linha = cf.split("Linha:", 1)[1].lower() if "Linha:" in cf else ""
        if canal in linha:
            out.append(cod)
    return out


def sortear_estrutura(rng, cat, canal, permitir, restringir=None):
    do_canal_moldes = moldes_do_canal(cat, canal)
    if do_canal_moldes is not None:
        restringir = dict(restringir or {})
        if "molde" in restringir:
            restringir["molde"] = [m for m in restringir["molde"] if m in do_canal_moldes]
        else:
            restringir["molde"] = do_canal_moldes
    cat = aplicar_restricao(cat, restringir)
    todas, do_canal = registro(canal)
    log_todo = [l for l in ler_tsv(LOG) if l.get("canal") == canal]
    pesos = montar_pesos(cat, do_canal[-JANELA_PESO:] + log_todo[-10:])
    ult10 = do_canal[-JANELA_PROIBE:]
    log = [l for l in ler_tsv(LOG) if l.get("canal") == canal]
    ult_log = log[-JANELA_LOG:]
    hist = {d: [] for d in DIMS}
    for d in TRAVADAS:
        if d in permitir:
            continue
        hist[d] = [l[d] for l in reversed(ult_log) if l.get(d)] + \
                  [l[d] for l in reversed(ult10) if l.get(d)]
    recusas = {"coerencia": 0, "registro": 0, "log": 0}
    for tentativa in range(1, 5001):
        c = {d: escolher(rng, pesos[d], hist[d]) for d in DIMS}
        if c["molde"] in MOLDE_PROG:
            c["progressao"] = MOLDE_PROG[c["molde"]]
        if violacoes(c):
            recusas["coerencia"] += 1
            continue
        if any(iguais(c, l) >= LIM_REG for l in todas):
            recusas["registro"] += 1
            continue
        if any(iguais(c, l) >= LIM_LOG for l in log[-10:]):
            recusas["log"] += 1
            continue
        c["_tentativas"] = tentativa
        c["_recusas"] = recusas
        c["_max_igual_registro"] = max((iguais(c, l) for l in todas), default=0)
        return c
    raise SystemExit("sem combinacao valida em 5000 tentativas")


# ---------- tema ----------
_achar = None


def contar(tema):
    global _achar
    if _achar is None:
        sys.path.insert(0, ACHAR)
        import achar as _a
        _achar = _a
    # limpa o verbete: tira o parentese e o artigo ("A sombra (Jung)" contava 5; "sombra", 39)
    import re
    t = re.sub(r"\([^)]*\)", " ", tema).strip()
    t = re.sub(r"^(a|o|as|os|um|uma)\s+", "", t, flags=re.I).strip() or tema
    n = _achar.buscar("teses", t, {"limite": 1}, registrar=False)["total"]
    faixa = "batido" if n > BATIDO else ("medio" if n >= MEDIO else "raro")
    return n, faixa


def um_tema(col):
    saida = os.path.join(AQUI, "_tema_tmp.json")
    r = subprocess.run([PY, "-X", "utf8", os.path.join(MAQ, "sortear.py"), "um", col,
                        "--log", LOG_TEMA, "--saida", saida],
                       cwd=MAQ, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit("sortear da maquina falhou: " + r.stderr[-400:])
    with open(saida, encoding="utf-8") as f:
        it = json.load(f)["itens"][0]
    os.remove(saida)
    return it["titulo"]


def sortear_tema(todas):
    usados = [(l.get("tema") or "").lower() for l in todas]
    descartes = []
    for _ in range(12):
        nucleo = um_tema("jung:verbete")
        low = nucleo.lower()
        if any(low and (low in u) for u in usados if u):
            descartes.append(nucleo + " (no registro)")
            continue
        n, faixa = contar(nucleo)
        if faixa == "batido":
            descartes.append("%s (%d Reels, batido)" % (nucleo, n))
            continue
        ideia = um_tema("pd:ideia")
        ref = um_tema("ref")
        n2, f2 = contar(ideia)
        return {"nucleo": nucleo, "reels_nucleo": n, "faixa": faixa,
                "colide_com_ideia": ideia, "reels_ideia": n2, "faixa_ideia": f2,
                "colide_com_reflexao": ref, "descartados": descartes}
    raise SystemExit("12 temas seguidos batidos ou usados: " + "; ".join(descartes))


# ---------- comandos ----------
def cmd_sortear(a):
    global TODOS_MOLDES
    TODOS_MOLDES = bool(getattr(a, "todos_moldes", False))
    cat = catalogo()
    rng = random.Random(a.seed)
    permitir = set(x for x in (a.permitir or "").split(",") if x)
    restringir = {}
    for chave, lista in (("", a.restringir or []), ("_fora", a.fora or [])):
        for item in lista:
            dim, _, vals = item.partition("=")
            restringir.setdefault(dim + chave, []).extend(v for v in vals.split(",") if v)
    saidas = []
    # problema sorteado (OS_PROBLEMA_SORTEADO): opcao; rng proprio, nao mexe no sorteio de sempre
    quer_prob = bool(getattr(a, "problema", None) or getattr(a, "campo", None))
    if quer_prob:
        import problema as _prob
        rng_p = random.Random("%s-problema" % a.seed) if a.seed is not None else random.Random()
        campos_p = [x for x in (a.campo or "").split(",") if x]
        pops_p = _prob.carregar()
    for _ in range(a.n):
        c = sortear_estrutura(rng, cat, a.canal, permitir, restringir or None)
        tema = None
        if not a.sem_tema:
            tema = sortear_tema(registro(a.canal)[0])
        prob = None
        if quer_prob:
            plog = _prob.ler_log(a.problema_log or _prob.LOG)
            prob, pinfo = _prob.sortear(rng_p, a.problema or "qualquer", campos_p, plog, pops_p)
            _prob.registrar(prob, a.canal, tema["nucleo"] if tema else "", a.problema_log or _prob.LOG)
        agora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        linha = {"data": agora, "canal": a.canal}
        linha.update({d: c[d] for d in DIMS})
        linha["tema"] = tema["nucleo"] if tema else ""
        linha["reels_tema"] = str(tema["reels_nucleo"]) if tema else ""
        linha["faixa"] = tema["faixa"] if tema else ""
        linha["colisao"] = (tema["colide_com_ideia"] + " | " + tema["colide_com_reflexao"]) if tema else ""
        novo = not os.path.exists(LOG)
        with open(LOG, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(linha), delimiter="\t")
            if novo:
                w.writeheader()
            w.writerow(linha)
        res = {"estrutura": {d: c[d] for d in DIMS},
               "como": {d: cat[d][c[d]].get("como_funciona", "") for d in DIMS},
               "exemplo_reel": {d: (cat[d][c[d]].get("exemplo") or {}).get("codigo", "") for d in DIMS},
               "tema": tema, "tentativas": c["_tentativas"], "recusas": c["_recusas"],
               "max_igual_registro": c["_max_igual_registro"], "data": agora}
        imp = {"data": agora, **res["estrutura"], "tema": linha["tema"],
               "reels": linha["reels_tema"], "faixa": linha["faixa"],
               "colisao": linha["colisao"], "tentativas": c["_tentativas"],
               "max_igual_registro": c["_max_igual_registro"]}
        if prob:
            res["problema"] = {"id": prob["id"], "populacao": prob["populacao"], "campo": prob["campo"],
                               "titulo": prob["titulo"], "problema": prob["problema"], "fonte": prob["fonte"], **pinfo}
            imp["problema"] = res["problema"]
        saidas.append(res)
        print(json.dumps(imp, ensure_ascii=False))
    if a.saida:
        with open(a.saida, "w", encoding="utf-8") as f:
            json.dump(saidas, f, ensure_ascii=False, indent=1)


def cmd_contar(a):
    n, faixa = contar(a.tema)
    print("%s\t%d\t%s" % (a.tema, n, faixa))


def cmd_registrar(a):
    with open(REG, encoding="utf-8") as f:
        cab = f.readline().rstrip("\r\n").split("\t")
    linha = {k: "" for k in cab}
    linha.update({"id": a.id, "data": a.data or datetime.date.today().isoformat(),
                  "canal": a.canal, "tipo": a.tipo, "fonte": a.fonte or "", "tema": a.tema or "",
                  "exemplo_central": a.exemplo or ""})
    for kv in a.campos:
        k, v = kv.split("=", 1)
        if k not in cab:
            raise SystemExit("campo desconhecido: " + k)
        linha[k] = v
    with open(REG, "a", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, fieldnames=cab, delimiter="\t").writerow(linha)
    print("registrado", a.id)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sortear")
    s.add_argument("--canal", default="raposa")
    s.add_argument("--n", type=int, default=1)
    s.add_argument("--sem-tema", action="store_true")
    s.add_argument("--permitir", help="dimensoes liberadas da proibicao, ex.: molde,gancho")
    s.add_argument("--seed", type=int)
    s.add_argument("--restringir", action="append", metavar="DIM=V1,V2", help="so estes valores da dimensao (repetivel)")
    s.add_argument("--fora", action="append", metavar="DIM=V1,V2", help="tira estes valores da dimensao (repetivel)")
    s.add_argument("--todos-moldes", action="store_true", help="liga todos os moldes do catalogo (sem o filtro por canal)")
    s.add_argument("--problema", choices=["jung_epist", "teoria", "pd", "debate", "qualquer"],
                   help="opcao: sorteia tambem um PROBLEMA (pergunta em aberto) para colidir com o tema")
    s.add_argument("--campo", help="campos do problema, separados por virgula: epistemologico,clinico,conceitual,debate (sem a flag: todos, epistemologico peso 2)")
    s.add_argument("--problema-log", default=None, help="registro de problemas usados (padrao: problemas_usados.tsv)")
    s.add_argument("--saida")
    c = sub.add_parser("contar")
    c.add_argument("tema")
    r = sub.add_parser("registrar")
    r.add_argument("--id", required=True)
    r.add_argument("--canal", default="raposa")
    r.add_argument("--tipo", required=True)
    r.add_argument("--data")
    r.add_argument("--fonte")
    r.add_argument("--tema")
    r.add_argument("--exemplo")
    r.add_argument("campos", nargs="*", help="dimensao=valor")
    a = ap.parse_args()
    {"sortear": cmd_sortear, "contar": cmd_contar, "registrar": cmd_registrar}[a.cmd](a)


if __name__ == "__main__":
    main()

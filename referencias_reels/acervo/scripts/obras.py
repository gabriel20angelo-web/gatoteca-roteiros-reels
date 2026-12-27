"""OS O4 OBRAS: vocabulario de obras fundido e correcao de nomes proprios.

  obras.py candidatos   junta as mencoes, agrupa (normalizacao + similaridade difflib), grava
                        _construcao\\obras\\duvidas.md (so os casos ambiguos) e o resumo
  obras.py aplicar      le _construcao\\obras\\resposta.tsv (mencao<TAB>nome_padrao|manter), se existir,
                        e grava obras\\vocabulario.jsonl, esquema\\vocabulario_obras.json,
                        obras\\mencoes.tsv e a camada obra_padrao (so tipo obra). Sem resposta,
                        aplica so as fusoes certas.
Tres tipos, cada um com o seu vocabulario: obra, personagem, autor. Sem token de IA. Mesmo resultado a cada rodada.
O banco (tabela obra) e enchido por scripts\\extensoes\\65_obra.py na reconstrucao, sob BANCO.lock.
"""
import collections
import datetime
import difflib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io  # noqa: E402

RAIZ = os.path.dirname(io.ACERVO)
LIVRE = os.path.join(RAIZ, "passada_livre", "fichas_livres.jsonl")
CONSTR = os.path.join(io.ACERVO, "_construcao", "obras")
SAIDA = os.path.join(io.ACERVO, "obras")
RESPOSTA = os.path.join(CONSTR, "resposta.tsv")
VERSAO = "o4_v1"
LIM_CERTA = {"obra": 0.92, "personagem": 0.94, "autor": 0.94}
LIM_DUVIDA = 0.80
MAX_DUVIDAS = 300
ARTIGOS = {"o", "a", "os", "as", "um", "uma", "the", "an", "el", "la", "le", "les", "de", "do", "da"}


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    t = s.split()
    while len(t) > 1 and t[0] in ARTIGOS:
        t = t[1:]
    return " ".join(t)


def slug(s):
    return norm(s).replace(" ", "-")


def _itens(v):
    if v is None:
        return []
    if isinstance(v, str):
        v = [v]
    out = []
    for x in v:
        if isinstance(x, str) and x.strip():
            out.append(re.sub(r"\s+", " ", x.strip()))
    return out


def ler_mencoes():
    """Lista de (tipo, codigo, texto, fonte, slug_r1 ou None), em ordem fixa."""
    M = []
    for faceta, tipo in (("obra_assunto_obra", "obra"), ("obra_assunto_personagem", "personagem"),
                         ("obra_assunto_autor", "autor")):
        for o in io.ler_camada(faceta):
            for t in _itens(o.get("valor")):
                M.append((tipo, o["codigo"], t, faceta, None))
    for o in io.ler_camada("obras"):
        v = o.get("valor") or []
        nomes = [x.strip() for x in (o.get("obs") or "").split(";") if x.strip()]
        for i, sl in enumerate(v):
            nome = nomes[i] if len(nomes) == len(v) else sl
            M.append(("obra", o["codigo"], nome, "obras_r1", sl))
    if os.path.isfile(LIVRE):
        with open(LIVRE, encoding="utf-8") as f:
            for ln in f:
                try:
                    o = json.loads(ln)
                except ValueError:
                    continue
                c = o.get("id")
                if not c:
                    continue
                for t in _itens(o.get("obras")):
                    M.append(("obra", c, t, "ficha_livre", None))
                for t in _itens(o.get("autores")):
                    M.append(("autor", c, t, "ficha_livre", None))
    return M


def contar(M):
    """por tipo: norm -> {variantes: Counter, slug}"""
    D = {"obra": {}, "personagem": {}, "autor": {}}
    for tipo, cod, t, fonte, sl in M:
        k = norm(t)
        if not k:
            continue
        e = D[tipo].setdefault(k, {"var": collections.Counter(), "slugs": set(), "reels": set()})
        e["var"][t] += 1
        e["reels"].add(cod)
        if sl:
            e["slugs"].add(sl)
    return D


def digitos(k):
    return tuple(sorted(re.findall(r"\d+", k)))


def pares(tipo, ents):
    """Pares (a, b, ratio, motivo) de chaves parecidas. motivo: 'certa' ou 'duvida'."""
    chaves = sorted(ents)
    idx = collections.defaultdict(list)
    for k in chaves:
        for t in set(k.split()):
            if len(t) >= 4:
                idx[t[:4]].append(k)
    vistos = set()
    out = []
    for p, lst in sorted(idx.items()):
        if len(lst) > 80:
            continue
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, b = lst[i], lst[j]
                if (a, b) in vistos:
                    continue
                vistos.add((a, b))
                if digitos(a) != digitos(b):
                    continue
                ta, tb = a.split(), b.split()
                sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
                if sm.real_quick_ratio() < LIM_DUVIDA and not (set(ta) <= set(tb) or set(tb) <= set(ta)):
                    continue
                r = sm.ratio() if (sm.quick_ratio() >= LIM_DUVIDA or set(ta) <= set(tb) or set(tb) <= set(ta)) else 0
                curto, longo = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
                cont = False
                if set(curto) <= set(longo) and len(curto) < len(longo):
                    if len(curto) >= 2:
                        cont = True
                    elif tipo != "obra" and len(curto[0]) >= 4 and longo[-1] == curto[0]:
                        cont = True
                if min(len(a), len(b)) >= 6 and r >= LIM_CERTA[tipo]:
                    out.append((a, b, r, "certa"))
                elif r >= LIM_DUVIDA or cont:
                    out.append((a, b, r, "duvida"))
    return out


class UF:
    def __init__(self):
        self.p = {}

    def f(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def u(self, a, b):
        ra, rb = self.f(a), self.f(b)
        if ra != rb:
            # raiz = menor, para ser deterministico
            if rb < ra:
                ra, rb = rb, ra
            self.p[rb] = ra


def ler_resposta():
    R = {}
    if not os.path.isfile(RESPOSTA):
        return R
    with open(RESPOSTA, encoding="utf-8") as f:
        for ln in f:
            ln = ln.rstrip("\r\n")
            if not ln.strip() or ln.startswith("#") or "\t" not in ln:
                continue
            m, p = ln.split("\t", 1)
            m, p = m.strip(), p.strip()
            if m and p:
                R[m] = p
    return R


def analisar():
    M = ler_mencoes()
    D = contar(M)
    resp = ler_resposta()
    res = {}
    for tipo in D:
        ents = D[tipo]
        ps = pares(tipo, ents)
        uf = UF()
        for k in ents:
            uf.f(k)
        for a, b, r, m in ps:
            if m == "certa":
                uf.u(a, b)
        nome_forcado = {}
        manter = set()
        # respostas: chave e a mencao bruta; vale para o tipo em que ela aparece
        for m, p in sorted(resp.items()):
            km = norm(m)
            if km not in ents:
                continue
            if p.lower() == "manter":
                manter.add(km)
                continue
            kp = norm(p)
            if not kp:
                continue
            uf.f(kp)
            uf.u(km, kp)
            nome_forcado[kp] = p
        res[tipo] = {"ents": ents, "pares": ps, "uf": uf, "forcado": nome_forcado, "manter": manter}
    return M, res


def grupos(tipo, r):
    ents, uf = r["ents"], r["uf"]
    G = collections.defaultdict(list)
    for k in ents:
        G[uf.f(k)].append(k)
    for k in list(uf.p):
        if k not in ents:  # nome padrao de resposta sem mencao propria
            G[uf.f(k)]
    return G


def nome_padrao(tipo, r, ks, raiz):
    forc = [r["forcado"][k] for k in sorted(r["forcado"]) if k in r["uf"].p and r["uf"].f(k) == raiz]
    if forc:
        return forc[0]
    c = collections.Counter()
    for k in ks:
        c.update(r["ents"][k]["var"])
    # mais frequente; empate: mais longo, depois alfabetico
    return sorted(c, key=lambda t: (-c[t], -len(t), t))[0]


def duvidas_de(res):
    """Duvidas ainda abertas: pares 'duvida' cujos grupos seguem separados e que nao foram respondidos."""
    out = []
    for tipo, r in res.items():
        uf = r["uf"]
        vistos = set()
        for a, b, rt, m in r["pares"]:
            if m != "duvida" or uf.f(a) == uf.f(b):
                continue
            if a in r["manter"] or b in r["manter"]:
                continue
            ea, eb = r["ents"][a], r["ents"][b]
            na, nb = sum(ea["var"].values()), sum(eb["var"].values())
            ta = sorted(ea["var"], key=lambda t: (-ea["var"][t], t))[0]
            tb = sorted(eb["var"], key=lambda t: (-eb["var"][t], t))[0]
            par = (uf.f(a), uf.f(b))
            if par in vistos:
                continue
            vistos.add(par)
            out.append((tipo, na + nb, round(rt, 2), ta, na, tb, nb))
    out.sort(key=lambda x: (-x[1], x[0], x[3], x[5]))
    return out


def cmd_candidatos():
    M, res = analisar()
    dv = duvidas_de(res)
    os.makedirs(CONSTR, exist_ok=True)
    L = ["# Duvidas de obras e nomes proprios (OS O4 OBRAS)", "",
         "Cada linha: numero | tipo | A (mencoes) | B (mencoes) | similaridade. Sao 2 grafias que podem ser o mesmo item.",
         "Resposta: arquivo `%s`, uma linha por mencao, TSV: mencao<TAB>nome_padrao ou manter." % RESPOSTA,
         "Para fundir, escreva a mencao a corrigir, TAB, o nome padrao (pode ser a grafia da outra). Para deixar separadas: mencao, TAB, manter.",
         "Mostradas as %d mais citadas de %d duvidas abertas; as demais ficam separadas." % (min(MAX_DUVIDAS, len(dv)), len(dv)), ""]
    for i, (tipo, n, r, ta, na, tb, nb) in enumerate(dv[:MAX_DUVIDAS], 1):
        ln = "%d | %s | %s (%d) | %s (%d) | %.2f" % (i, tipo, ta[:200], na, tb[:200], nb, r)
        L.append(ln)
    with open(os.path.join(CONSTR, "duvidas.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    cert = sum(1 for r in res.values() for p in r["pares"] if p[3] == "certa")
    print("mencoes: %d; chaves: %s; pares certos: %d; duvidas abertas: %d (mostradas %d)" % (
        len(M), {t: len(r["ents"]) for t, r in res.items()}, cert, len(dv), min(MAX_DUVIDAS, len(dv))))
    return len(dv)


def cmd_aplicar():
    M, res = analisar()
    hoje = datetime.date.today().isoformat()
    voc = []
    mapa = {}  # (tipo, norm) -> (id, nome)
    usados = set()
    for tipo in ("obra", "personagem", "autor"):
        r = res[tipo]
        G = grupos(tipo, r)
        itens = []
        for raiz, ks in G.items():
            nome = nome_padrao(tipo, r, ks, raiz)
            itens.append((nome, raiz, sorted(ks)))
        itens.sort(key=lambda x: (x[0], x[1]))
        for nome, raiz, ks in itens:
            slugs = sorted({s for k in ks if k in r["ents"] for s in r["ents"][k]["slugs"]})
            base = slugs[0] if slugs else slug(nome)
            ident = base if (tipo == "obra" and slugs) else "%s-%s" % (tipo[:3], base)
            n = 2
            ident0 = ident
            while ident in usados:
                ident = "%s-%d" % (ident0, n)
                n += 1
            usados.add(ident)
            var = collections.Counter()
            reels = set()
            for k in ks:
                if k in r["ents"]:
                    var.update(r["ents"][k]["var"])
                    reels |= r["ents"][k]["reels"]
            voc.append({"id": ident, "nome": nome, "versao": VERSAO, "data": hoje,
                        "campos": {"tipo": tipo, "mencoes": sum(var.values()), "reels": len(reels),
                                   "variantes": sorted(var), "slug_r1": slugs}})
            for k in ks:
                mapa[(tipo, k)] = (ident, nome)
    os.makedirs(SAIDA, exist_ok=True)
    with open(os.path.join(SAIDA, "vocabulario.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        for o in voc:
            f.write(json.dumps(o, ensure_ascii=False, sort_keys=True) + "\n")
    with open(os.path.join(io.ACERVO, "esquema", "vocabulario_obras.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"versao": VERSAO, "entradas": [{"id": o["id"], "nome": o["nome"], "tipo": o["campos"]["tipo"],
                                                    "variantes": o["campos"]["variantes"]} for o in voc]},
                  f, ensure_ascii=False, indent=1, sort_keys=True)
    linhas = []
    for tipo, cod, t, fonte, sl in M:
        k = norm(t)
        if not k:
            continue
        ident, nome = mapa[(tipo, k)]
        linhas.append((tipo, cod, t, fonte, ident, nome))
    linhas.sort()
    with open(os.path.join(SAIDA, "mencoes.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("tipo\tcodigo\tmencao\tfonte\tid\tnome_padrao\n")
        for l in linhas:
            f.write("\t".join(l) + "\n")
    por_cod = collections.defaultdict(list)
    for tipo, cod, t, fonte, ident, nome in linhas:
        if tipo == "obra" and nome not in por_cod[cod]:
            por_cod[cod].append(nome)
    cam = [{"codigo": c, "valor": sorted(v), "meio": "script", "versao": VERSAO, "data": hoje,
            "obs": "obras.py"} for c, v in sorted(por_cod.items())]
    io.gravar_camada("obra_padrao", cam)
    # com a camada ja gravada, tira linhas de codigos que sumiram (nao deve ocorrer; so cresce)
    print("vocabulario: %d entradas; mencoes: %d; camada obra_padrao: %d Reels" % (len(voc), len(linhas), len(cam)))


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("candidatos", "aplicar"):
        print(__doc__)
        sys.exit(2)
    cmd_candidatos() if sys.argv[1] == "candidatos" else cmd_aplicar()

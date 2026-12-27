"""Radar semanal por lente (OS O5; plano secao 2.10). Banco so leitura; nao grava nada no banco.

Uso: radar.py --lente raposa [--desde AAAA-MM-DD] [--desde-disc AAAA-MM-DD] [--max 30] [--saida X.md]
 - entrou de novo: Reels com coletado_em >= --desde (padrao: data da penultima foto de views),
   que servem a lente (nota_lente.Conta), por nota.
 - subiu de views: entre a foto mais antiga e a mais recente de cada Reel (fotos\\*.jsonl), so os que servem.
 - discussoes com polo novo: grupos de discussoes\\nomes.jsonl com data >= --desde-disc
   (padrao: 7 dias antes da foto mais recente), com quantos membros servem a lente.
Saida padrao: acervo\\lentes\\<lente>\\radar_AAMM-DD... (radar_DDMM.md pela data de hoje).
"""
import argparse, datetime, glob, json, os, sqlite3, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nota_lente as N

RAIZ = N.RAIZ


def fotos():
    r = {}
    for p in sorted(glob.glob(os.path.join(RAIZ, "fotos", "*.jsonl"))):
        d = os.path.basename(p)[:-6]
        m = {}
        for ln in open(p, encoding="utf-8"):
            ln = ln.strip()
            if ln:
                j = json.loads(ln)
                if j.get("visualizacoes") is not None:
                    m[j["codigo"]] = j["visualizacoes"]
        r[d] = m
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lente", required=True)
    ap.add_argument("--desde")
    ap.add_argument("--desde-disc", dest="desde_disc")
    ap.add_argument("--max", type=int, default=30)
    ap.add_argument("--saida")
    ap.add_argument("--banco", default=N.BANCO)
    a = ap.parse_args()

    ct = N.Conta(a.lente)
    con = sqlite3.connect("file:" + a.banco.replace("\\", "/") + "?mode=ro", uri=True)
    campos = [v for k, v in ct.C.items() if k in ("natureza", "publico", "risco", "comercial", "publi",
              "assunto", "views_z", "maduro", "fator_extra") and isinstance(v, str)]
    fac = N.carregar_facetas(con, campos)
    obra = {r[0] for r in con.execute("select codigo from obra_assunto")}
    nat = ct.C["natureza"]
    res = {}
    for c, d in fac.items():
        if d.get(nat):
            r = ct.calcular(d, c in obra)
            if r:
                res[c] = r
    serve = lambda c: c in res and res[c][0] != "nao"

    F = fotos()
    datas = sorted(F)
    if len(datas) < 2:
        N.erro("preciso de duas fotos de views")
    desde = a.desde or datas[-2]
    ult = datetime.date.fromisoformat(datas[-1])
    desde_disc = a.desde_disc or (ult - datetime.timedelta(days=7)).isoformat()

    info = {r[0]: r[1:] for r in con.execute("select codigo, perfil, visualizacoes, substr(coletado_em,1,10), url, substr(coalesce(gancho_tela, legenda,''),1,70) from reel")}
    sv = lambda c: "" if res[c][1] is None else N.num(res[c][1], 1)

    novos = sorted((c for c, v in info.items() if (v[2] or "") >= desde and serve(c)),
                   key=lambda c: -(res[c][1] or 0))
    n_novos_total = sum(1 for v in info.values() if (v[2] or "") >= desde)

    # views: primeira foto em que o Reel aparece x ultima
    prim, ulti = {}, {}
    for d in datas:
        for c, v in F[d].items():
            prim.setdefault(c, (d, v))
            ulti[c] = (d, v)
    subiu = []
    for c, (d1, v1) in prim.items():
        d2, v2 = ulti[c]
        if d1 != d2 and v2 > v1 and serve(c):
            subiu.append((v2 - v1, c, d1, v1, d2, v2))
    subiu.sort(reverse=True)
    n_comp = sum(1 for c, (d1, _) in prim.items() if d1 != ulti[c][0])

    grupos = {}
    memb = {}
    for ln in open(os.path.join(RAIZ, "discussoes", "membros.tsv"), encoding="utf-8").read().splitlines()[1:]:
        p = ln.split("\t")
        memb.setdefault(p[1], []).append(p[0])
    for ln in open(os.path.join(RAIZ, "discussoes", "nomes.jsonl"), encoding="utf-8"):
        if ln.strip():
            j = json.loads(ln)
            grupos[j["grupo_id"]] = j  # a ultima linha de cada grupo vale
    discs = []
    for g, j in grupos.items():
        if j.get("data", "") >= desde_disc:
            ms = memb.get(g, [])
            ns = sum(1 for c in ms if serve(c))
            if ns:
                discs.append((ns, g, j, len(ms)))
    discs.sort(key=lambda t: -t[0])

    out = a.saida or os.path.join(RAIZ, "lentes", a.lente, "radar_" + datetime.date.today().strftime("%d%m") + ".md")
    L = [f"# Radar da lente {a.lente} ({datetime.date.today().isoformat()})", "",
         f"Lente.json versao {ct.versao_lente}. Fotos de views: {', '.join(datas)}. Banco so leitura.", ""]
    L += [f"## 1. Entrou de novo e serve (coletado desde {desde})", "",
          f"{n_novos_total} Reels novos no banco; {len(novos)} servem a lente (mostro os {min(a.max, len(novos))} de maior nota).", ""]
    if novos:
        L += ["| codigo | perfil | views | nota | serve | gancho |", "|---|---|---|---|---|---|"]
        for c in novos[:a.max]:
            i = info[c]
            L.append(f"| {c} | {i[0]} | {i[1] if i[1] is not None else ''} | {sv(c)} | {res[c][0]} | {(i[4] or '').replace('|', '/').replace(chr(10), ' ')} |")
    L += ["", f"## 2. Subiu de views entre fotos ({datas[0]} a {datas[-1]})", "",
          f"{n_comp} Reels aparecem em duas fotos ou mais; {len(subiu)} subiram e servem (mostro os {min(a.max, len(subiu))} de maior alta).", ""]
    if subiu:
        L += ["| codigo | perfil | de | para | alta | nota |", "|---|---|---|---|---|---|"]
        for dl, c, d1, v1, d2, v2 in subiu[:a.max]:
            L.append(f"| {c} | {info.get(c, ('',))[0]} | {v1} ({d1}) | {v2} ({d2}) | +{dl} | {sv(c)} |")
    L += ["", f"## 3. Discussoes com polo novo (nomeadas desde {desde_disc})", "",
          f"{len(discs)} grupos com membros que servem a lente (mostro ate 15, por numero de membros que servem).", ""]
    for ns, g, j, tot in discs[:15]:
        L.append(f"- {g} {j.get('nome','')}: {j.get('polo_a','')} x {j.get('polo_b','')} ({ns} de {tot} membros servem)")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print(a.lente, "novos", len(novos), "subiu", len(subiu), "disc", len(discs), "->", out)


if __name__ == "__main__":
    main()

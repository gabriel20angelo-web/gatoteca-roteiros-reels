"""experimentos.py (OS O4 EXPERIMENTOS, PLANO 2.9): os experimentos que o acervo ja fez sozinho.
So script, zero IA. Le o banco (so leitura; espera se existir BANCO.lock). Uma saida por experimento em
acervo\\_construcao\\experimentos\\: <experimento>.md (pagina) e <experimento>_pares.tsv (todos os pares).
Rodar duas vezes da o mesmo arquivo.

Experimentos (o que fica constante):
  fala_repostada      faceta duplica, os dois Reels no MESMO perfil (a fala e a mesma, muda a embalagem)
  frase_entre_perfis  faceta duplica, perfis DIFERENTES
  mesma_obra          camada obra_padrao (nome padronizado da obra): Reels que falam da mesma obra
  mesmo_anunciante    profissional_publi_de_quem (nome do anunciante, normalizado)
Par: lado A = o publicado antes (empate: menor codigo), lado B = o depois. Nunca o mesmo Reel dos dois lados;
cada par aparece uma vez (A, B). Grupo com mais de MAX_GRUPO Reels (obra, anunciante): entram so os MAX_GRUPO
primeiros por codigo (coluna grupo_cortado). As medidas (razao e alcance lado a lado, mais views_z) so contam
nos pares em que os dois lados sao maduros e tem 100 views ou mais (coluna maduros = 1).
"""
import collections
import itertools
import math
import os
import statistics
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io  # noqa: E402
import efeitos as ef  # noqa: E402

SAIDA = ef.SAIDA
MAX_GRUPO = 10
TOP = 25
MIN_VIEWS = 100        # lado com menos views que isso (1, 9, 10...) e leitura quebrada, nao conta nas medidas
RESSALVA = ("Ressalva: publicidade pode ter sido impulsionada, e isso nao aparece nos dados. Os pares de um mesmo "
            "grupo (obra, anunciante, fala) nao sao independentes entre si; leia como casos, nao como estatistica.")
DESCR = {
    "fala_repostada": ("A mesma fala repostada", "a fala", "mesmo perfil; muda so a embalagem e a data (caso do plano: casadosaber, 610.614 contra 130.279 views)"),
    "frase_entre_perfis": ("A mesma frase em perfis diferentes", "a frase", "perfis diferentes; a frase circula"),
    "mesma_obra": ("A mesma obra por formas diferentes", "a obra", "Reels que falam da mesma obra (nome padronizado, camada obra_padrao); a coluna duplica diz se tambem e a mesma fala"),
    "mesmo_anunciante": ("O mesmo anunciante", "o anunciante", "Reels de publi do mesmo anunciante; compare a coluna comercial e natureza de cada lado (anuncio contra relato de uso)"),
}
COLUNAS = ["experimento", "chave", "a", "b", "perfil_a", "perfil_b", "data_a", "data_b", "views_a", "views_b",
           "razao_a", "razao_b", "razao_b_sobre_a", "alcance_a", "alcance_b", "alcance_b_sobre_a",
           "z_a", "z_b", "z_b_menos_a", "maduros", "duplica", "comercial_a", "comercial_b", "natureza_a",
           "natureza_b", "grupo_n", "grupo_cortado"]


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def chave_anunciante(v):
    s = sem_acento(str(v)).lower().strip()
    for sep in (",", "(", ";"):
        s = s.split(sep)[0]
    s = s.replace(" e fesp", "").replace("-sp", "").strip().lstrip("@").strip()
    if s in ("", "nao_se_aplica", "nao", "nenhum", "nenhuma"):
        return None
    return s


def unico(con, faceta):
    d = {}
    for r in con.execute("SELECT codigo, valor FROM valor WHERE faceta=? AND corrente=1 ORDER BY codigo, ordem",
                         (faceta,)):
        if r["valor"] is not None and r["codigo"] not in d:
            d[r["codigo"]] = r["valor"]
    return d


def lado(reel, c1, c2):
    a, b = reel[c1], reel[c2]
    if (a["data"] or "9999", c1) <= (b["data"] or "9999", c2):
        return c1, c2
    return c2, c1


def razao_ln(x, y):
    if x and y and x > 0 and y > 0:
        return y / x
    return None


def linha_par(exp, chave, c1, c2, reel, duplas, com, nat, gn, cort):
    a, b = lado(reel, c1, c2)
    ra, rb = reel[a], reel[b]
    mad = 1 if (ra["maduro"] == 1.0 and rb["maduro"] == 1.0 and ra["views"] >= MIN_VIEWS and rb["views"] >= MIN_VIEWS) else 0
    z = None if ra["z"] is None or rb["z"] is None else rb["z"] - ra["z"]
    return {"experimento": exp, "chave": chave, "a": a, "b": b, "perfil_a": ra["perfil"], "perfil_b": rb["perfil"],
            "data_a": ra["data"], "data_b": rb["data"], "views_a": ra["views"], "views_b": rb["views"],
            "razao_a": ra["razao"], "razao_b": rb["razao"], "razao_b_sobre_a": razao_ln(ra["razao"], rb["razao"]),
            "alcance_a": ra["alcance"], "alcance_b": rb["alcance"],
            "alcance_b_sobre_a": razao_ln(ra["alcance"], rb["alcance"]), "z_a": ra["z"], "z_b": rb["z"],
            "z_b_menos_a": z, "maduros": mad, "duplica": 1 if (min(a, b), max(a, b)) in duplas else 0,
            "comercial_a": com.get(a, ""), "comercial_b": com.get(b, ""), "natureza_a": nat.get(a, ""),
            "natureza_b": nat.get(b, ""), "grupo_n": gn, "grupo_cortado": cort}


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return "%.4f" % v
    return str(v)


def pares_de_duplica(con, reel):
    pares = set()
    for r in con.execute("SELECT codigo, valor FROM valor WHERE faceta='duplica' AND corrente=1 AND valor IS NOT NULL"):
        c, o = r["codigo"], r["valor"]
        if c != o and c in reel and o in reel:
            pares.add((min(c, o), max(c, o)))
    return pares


def pares_de_grupos(grupos, exp, reel, duplas, com, nat):
    out, vistos = [], {}
    for chave in sorted(grupos):
        mem = sorted(set(c for c in grupos[chave] if c in reel))
        if len(mem) < 2:
            continue
        n = len(mem)
        cort = 1 if n > MAX_GRUPO else 0
        for c1, c2 in itertools.combinations(mem[:MAX_GRUPO], 2):
            if (c1, c2) in vistos:      # par ja visto por outra chave: junta as chaves, nao repete
                vistos[(c1, c2)]["chave"] += " | " + chave
                continue
            vistos[(c1, c2)] = linha_par(exp, chave, c1, c2, reel, duplas, com, nat, n, cort)
            out.append(vistos[(c1, c2)])
    return out


def pagina(exp, linhas):
    titulo, constante, como = DESCR[exp]
    bons = [r for r in linhas if r["maduros"] == 1]
    rz = [r["razao_b_sobre_a"] for r in bons if r["razao_b_sobre_a"]]
    al = [r["alcance_b_sobre_a"] for r in bons if r["alcance_b_sobre_a"]]
    zz = [r["z_b_menos_a"] for r in bons if r["z_b_menos_a"] is not None]
    md = ["# Experimento: %s" % titulo, "", "- **Fica constante:** %s. %s." % (constante, como),
          "- **Pares:** %d (maduros e com %d views ou mais nos dois lados: %d; com razao: %d; com alcance: %d; com views_z: %d)." %
          (len(linhas), MIN_VIEWS, len(bons), len(rz), len(al), len(zz)),
          "- Lado A = publicado antes, lado B = depois. Fator = B sobre A (2,0 = o depois rendeu o dobro).", ""]

    def resumo(nome, xs, usa_log=True):
        if not xs:
            return "| %s | 0 | - | - | - |" % nome
        med = statistics.median(math.log(x) for x in xs)
        mais2 = sum(1 for x in xs if x >= 2)
        menos = sum(1 for x in xs if x <= 0.5)
        return "| %s | %d | x%.2f | %d | %d |" % (nome, len(xs), math.exp(med), mais2, menos)
    md += ["| medida (B sobre A) | pares | fator mediano | B >= 2x A | B <= 0,5x A |", "|---|---|---|---|---|",
           resumo("razao (views / mediana do perfil)", rz), resumo("alcance (views / seguidores)", al)]
    md += ["| views_z (B menos A, em desvios) | %d | %s | - | - |" %
           (len(zz), "%+.2f" % statistics.median(zz) if zz else "-"), ""]
    if exp == "mesma_obra":
        md += ["Nota: o fator mediano mistura Reels de formas muito diferentes; a coluna `duplica` do TSV separa os pares que sao a mesma fala.", ""]
    if exp == "mesmo_anunciante" and len(linhas) < 15:
        md += ["Poucos pares: o anunciante so foi extraido em cerca de 50 Reels. Serve de lista de casos, nao de medida.", ""]
    md += [RESSALVA, "", "## Os %d pares de maior diferenca (razao, pares que contam)" % TOP, "",
           "| chave | A (perfil, data, views) | B (perfil, data, views) | razao A -> B | alcance A -> B | duplica | comercial A/B |",
           "|---|---|---|---|---|---|---|"]

    def dist(r):
        x = r["razao_b_sobre_a"]
        return -abs(math.log(x)) if x else 0
    for r in sorted([r for r in bons if r["razao_b_sobre_a"]], key=lambda r: (dist(r), r["a"], r["b"]))[:TOP]:
        al_ = "%s -> %s" % (fmt(r["alcance_a"]), fmt(r["alcance_b"])) if r["alcance_a"] is not None and r["alcance_b"] is not None else "-"
        md.append("| %s | %s %s %s `%s` | %s %s %s `%s` | %.2f -> %.2f | %s | %s | %s/%s |" % (
            (r["chave"] or "-")[:40], r["perfil_a"], r["data_a"], r["views_a"], r["a"], r["perfil_b"], r["data_b"],
            r["views_b"], r["b"], r["razao_a"], r["razao_b"], al_, "sim" if r["duplica"] else "nao",
            r["comercial_a"] or "-", r["comercial_b"] or "-"))
    return "\n".join(md) + "\n"


def main():
    ef.esperar_trava()
    os.makedirs(SAIDA, exist_ok=True)
    con = io.abrir_banco()
    reel = ef.carregar_medidas(con)
    com, nat = unico(con, "comercial"), unico(con, "natureza")
    dup = pares_de_duplica(con, reel)
    exps = {}
    exps["fala_repostada"] = [linha_par("fala_repostada", "", a, b, reel, dup, com, nat, 2, 0)
                              for a, b in sorted(dup) if reel[a]["perfil"] == reel[b]["perfil"]]
    exps["frase_entre_perfis"] = [linha_par("frase_entre_perfis", "", a, b, reel, dup, com, nat, 2, 0)
                                  for a, b in sorted(dup) if reel[a]["perfil"] != reel[b]["perfil"]]
    g = collections.defaultdict(list)
    for r in con.execute("SELECT codigo, valor FROM valor WHERE faceta='obra_padrao' AND corrente=1 AND valor IS NOT NULL"):
        g[r["valor"]].append(r["codigo"])
    exps["mesma_obra"] = pares_de_grupos(g, "mesma_obra", reel, dup, com, nat)
    g = collections.defaultdict(list)
    for r in con.execute("SELECT codigo, valor FROM valor WHERE faceta='profissional_publi_de_quem' AND corrente=1 AND valor IS NOT NULL"):
        k = chave_anunciante(r["valor"])
        if k:
            g[k].append(r["codigo"])
    exps["mesmo_anunciante"] = pares_de_grupos(g, "mesmo_anunciante", reel, dup, com, nat)
    con.close()
    for exp, linhas in exps.items():
        with open(os.path.join(SAIDA, exp + "_pares.tsv"), "w", encoding="utf-8", newline="") as fh:
            fh.write("\t".join(COLUNAS) + "\n")
            for r in linhas:
                fh.write("\t".join(fmt(r[c]) for c in COLUNAS) + "\n")
        with open(os.path.join(SAIDA, exp + ".md"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(pagina(exp, linhas))
        print(exp, len(linhas), "pares;", sum(1 for r in linhas if r["maduros"]), "maduros")


if __name__ == "__main__":
    main()

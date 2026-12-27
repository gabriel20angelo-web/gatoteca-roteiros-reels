# -*- coding: utf-8 -*-
"""conferir_regras.py (OS 04): aceite das facetas por regra. Só lê; grava apenas dentro de acervo\\_construcao.

  conferir_regras.py --hash A        hash das camadas de regras e dos arquivos de origem (grava regras_hash_A.json)
  conferir_regras.py --comparar A B  diz se os hashes de A e B são iguais
  conferir_regras.py --medir         grava aceite_os04.txt (distribuições, corte, idioma, natureza, autores e obras)
"""
import collections
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io
import regras as R

SAIDA = os.path.join(io.CONSTRUCAO, "aceite_os04.txt")
ORIGENS = [R.NATUREZA_ARQ,
           os.path.join(io.RAIZ, "passada_livre", "fichas_livres.jsonl"),
           os.path.join(R.VOCAB_DIR, "autores.tsv"), os.path.join(R.VOCAB_DIR, "obras.tsv"),
           os.path.join(io.RAIZ, "scripts", "_conserto_1412", "MUDANCAS.md")]


def sha(caminho):
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def hashes():
    d = {"camadas": {}, "origens": {}}
    for f in sorted(R.FACETAS):
        p = io.caminho_camada(f)
        d["camadas"][f] = sha(p) if os.path.isfile(p) else None
    for p in ORIGENS:
        d["origens"][io.rel(p)] = sha(p)
    return d


def caminho_hash(rot):
    return os.path.join(io.CONSTRUCAO, "regras_hash_%s.json" % rot)


def ler_camada_dict(f):
    return {o["codigo"]: o for o in io.ler_camada(f)}


def main():
    a = sys.argv[1:]
    if a[:1] == ["--hash"]:
        d = hashes()
        os.makedirs(io.CONSTRUCAO, exist_ok=True)
        with open(caminho_hash(a[1]), "w", encoding="utf-8") as f:
            json.dump(d, f, indent=1, sort_keys=True)
        print("hash gravado:", caminho_hash(a[1]))
        return
    if a[:1] == ["--comparar"]:
        x = json.load(open(caminho_hash(a[1]), encoding="utf-8"))
        y = json.load(open(caminho_hash(a[2]), encoding="utf-8"))
        dif_c = [k for k in x["camadas"] if x["camadas"][k] != y["camadas"].get(k)]
        dif_o = [k for k in x["origens"] if x["origens"][k] != y["origens"].get(k)]
        print("camadas iguais: %d de %d; diferentes: %s" % (len(x["camadas"]) - len(dif_c), len(x["camadas"]), dif_c))
        print("origens iguais: %d de %d; diferentes: %s" % (len(x["origens"]) - len(dif_o), len(x["origens"]), dif_o))
        return
    if a[:1] == ["--medir"]:
        medir()
        return
    print(__doc__)


def medir():
    L = []
    P = L.append
    reels = {r["codigo"]: r for r in R.carregar_reels()}
    P("# Aceite OS 04 (regras.py), medido por conferir_regras.py --medir")
    P("Reels no banco: %d" % len(reels))
    P("")
    P("## 1. Por faceta: Reels com valor, distribuição, proposto")
    for f in sorted(R.FACETAS):
        cam = ler_camada_dict(f)
        dist = collections.Counter()
        prop = 0
        com = 0
        for o in cam.values():
            v = o.get("valor")
            if v is not None:
                com += 1
            dist[json.dumps(v, ensure_ascii=False) if not isinstance(v, list) else "(lista)"] += 1
            if (o.get("obs") or "").startswith("proposto"):
                prop += 1
        P("- %s: linhas %d; com valor %d; sem valor (null) %d; proposto %d; valores %s"
          % (f, len(cam), com, len(cam) - com, prop, dict(dist.most_common(10))))
        meios = collections.Counter((o.get("meio"), o.get("versao")) for o in cam.values())
        P("    meio/versao: %s; confiança < 0,7 sem 'proposto' na obs: %d" % (
            dict(meios), sum(1 for o in cam.values() if o.get("confianca") is not None and o["confianca"] < 0.7
                             and not (o.get("obs") or "").startswith("proposto"))))
    P("")

    # 2. transcricao_cortada
    tc = ler_camada_dict("transcricao_cortada")
    verd = [c for c, o in tc.items() if o["valor"] is True]
    por_perfil = collections.Counter(reels[c]["perfil"] for c in verd)
    P("## 2. transcricao_cortada")
    P("true: %d; false: %d; null: %d" % (len(verd), sum(1 for o in tc.values() if o["valor"] is False),
                                         sum(1 for o in tc.values() if o["valor"] is None)))
    com_ritmo = sum(1 for c in verd if (reels[c]["palavras"] or 0) / 180.0 >= 0.5)
    P("dos true, com ritmo >= 0,5 palavra/s sobre 180 s (fala continuava até o corte): %d; abaixo disso (a fala pode ter acabado antes): %d"
      % (com_ritmo, len(verd) - com_ritmo))
    P("conferência: banco tem %d Reels com duracao_s > 180 e transcrição" % sum(
        1 for r in reels.values() if r["tem_transcricao"] and r["duracao_s"] is not None and r["duracao_s"] > 180))
    P("true por perfil (%d perfis): %s" % (len(por_perfil), ", ".join("%s %d" % (p, n) for p, n in por_perfil.most_common())))
    P("5 exemplos (espaçados na ordem de código):")
    ord_v = sorted(verd)
    for k in range(5):
        c = ord_v[k * len(ord_v) // 5]
        r = reels[c]
        fim = " ".join(r["transcricao"].split()[-12:])
        P("  - %s (%s): duração %.1f s; %s palavras; últimas 12: \"%s\"" % (c, r["perfil"], r["duracao_s"], r["palavras"], fim))
    # campo gravado pelo coletor novo, se existir na linha crua
    cruas = comp = difs = 0
    difl = []
    fonte = io.Fonte()
    arqs = [os.path.join(io.RAIZ, "dados", p + ".jsonl") for p in
            ("_laurampires", "ana_suy", "casadosaber", "luisacompsi", "psirafaelaguatimosim", "terapiafeminista")]
    for o in (x for arq in arqs if os.path.isfile(arq) for x in fonte.jsonl(arq)):
        if "transcricao_cortada" in o and o.get("codigo") in tc:
            cruas += 1
            v = tc[o["codigo"]]["valor"]
            if v is None or bool(o["transcricao_cortada"]) == v:
                comp += 1
            else:
                difs += 1
                difl.append(o["codigo"])
    P("linhas cruas que já trazem o campo do coletor novo: %d; concordam (ou a regra deixou null): %d; discordam: %d %s"
      % (cruas, comp, difs, difl[:10]))
    P("")

    # 3. idioma
    idi = ler_camada_dict("idioma")
    en = sorted(c for c, o in idi.items() if o["valor"] == "en")
    P("## 3. idioma")
    P("pt %d; en %d; outro %d" % tuple(sum(1 for o in idi.values() if o["valor"] == v) for v in ("pt", "en", "outro")))
    P("Reels com transcrição no banco: %d (o R3 mediu 8.972 e viu 36 com cara de inglês: 36 x %d / 8972 = %.0f esperados se a taxa fosse a mesma)"
      % (sum(1 for r in reels.values() if r["tem_transcricao"]), sum(1 for r in reels.values() if r["tem_transcricao"]),
         36.0 * sum(1 for r in reels.values() if r["tem_transcricao"]) / 8972))
    P("en por perfil: %s" % ", ".join("%s %d" % (p, n) for p, n in collections.Counter(reels[c]["perfil"] for c in en).most_common()))
    P("lista dos en (código, perfil, obs):")
    for c in en:
        P("  %s %s | %s | conf %s" % (c, reels[c]["perfil"], idi[c]["obs"], idi[c]["confianca"]))
    P("outro:")
    for c, o in sorted(idi.items()):
        if o["valor"] == "outro":
            P("  %s %s | %s" % (c, reels[c]["perfil"], o["obs"]))
    P("")

    # 4. natureza_l1
    P("## 4. natureza_l1")
    ids = set()
    lidas = 0
    for o in io.Fonte().jsonl(R.NATUREZA_ARQ):
        if o.get("codigo"):
            lidas += 1
            ids.add(o["codigo"])
    nl = ler_camada_dict("natureza_l1")
    P("origem: %d linhas, %d códigos únicos; camada natureza_l1: %d linhas; iguais: %s; códigos da camada fora do banco: %d"
      % (lidas, len(ids), len(nl), "SIM" if len(ids) == len(nl) and set(nl) == ids else "NÃO",
         sum(1 for c in nl if c not in reels)))
    P("")

    # 5. autores e obras contra a ficha livre
    P("## 5. autores e obras: regra (vocabulário) ao lado da ficha livre (campos autores e obras), sem misturar")
    voc = R.Vocabulario()
    aut = ler_camada_dict("autores")
    obr = ler_camada_dict("obras")
    formas_a = collections.defaultdict(set)
    for f, lst in voc.formas_autor.items():
        for slug, _, _ in lst:
            formas_a[slug].add(f)
    for slug_nome in voc.autores:
        formas_a[slug_nome["slug"]].add(R.norm(slug_nome["nome"]))
    formas_o = collections.defaultdict(set)
    for f, lst in voc.formas_obra.items():
        for slug, _, _, _ in lst:
            formas_o[slug].add(f)

    def contem(texto, forma):
        return re.search(r"(?<![a-z0-9])" + re.escape(forma) + r"(?![a-z0-9])", texto) is not None

    def slugs_da_ficha(nomes, formas):
        achados = set()
        for nm in nomes:
            n = " ".join(re.sub(r"[^a-z0-9 ]", " ", R.norm(nm)).split())
            if not n:
                continue
            for slug, fs in formas.items():
                for fm in fs:
                    fmn = " ".join(re.sub(r"[^a-z0-9 ]", " ", fm).split())
                    if len(fmn) >= 4 and (contem(n, fmn) or (len(n) >= 4 and contem(fmn, n))):
                        achados.add(slug)
                        break
        return achados

    fichas = {}
    for o in io.Fonte().jsonl(os.path.join(io.RAIZ, "passada_livre", "fichas_livres.jsonl")):
        if o.get("id") in reels:
            fichas[o["id"]] = o
    P("fichas livres cujo código está no banco: %d" % len(fichas))
    for nome, cam, campo, formas in (("autores", aut, "autores", formas_a), ("obras", obr, "obras", formas_o)):
        cat = collections.Counter()
        so_fora = 0
        for c, fi in fichas.items():
            S = set(cam[c]["valor"]) if c in cam and cam[c]["valor"] else set()
            nomes = [x if isinstance(x, str) else str(x) for x in (fi.get(campo) or [])]
            F = slugs_da_ficha(nomes, formas) if nomes else set()
            if nomes and not F:
                so_fora += 1
            if not S and not F:
                cat["ambos vazios (ou ficha só com nome fora do vocabulário)"] += 1
            elif S and not F:
                cat["só a regra"] += 1
            elif F and not S:
                cat["só a ficha"] += 1
            elif S == F:
                cat["ambos, mesmo conjunto"] += 1
            elif S & F:
                cat["ambos, conjuntos que se cruzam"] += 1
            else:
                cat["ambos, conjuntos disjuntos"] += 1
        com_regra = sum(1 for c in fichas if c in cam and cam[c]["valor"])
        com_ficha = sum(1 for c, fi in fichas.items() if fi.get(campo))
        P("- %s: Reels da ficha com valor da regra %d; com campo da ficha preenchido %d (destes, %d só com nomes fora do vocabulário)"
          % (nome, com_regra, com_ficha, so_fora))
        for k, v in cat.most_common():
            P("    %s: %d" % (k, v))
    P("camada autores: %d Reels (%.1f%% dos %d); obras: %d Reels (%.1f%%)" % (
        len(aut), 100.0 * len(aut) / len(reels), len(reels), len(obr), 100.0 * len(obr) / len(reels)))
    P("")
    os.makedirs(io.CONSTRUCAO, exist_ok=True)
    with open(SAIDA, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L) + "\n")
    print("gravado:", SAIDA, "(%d linhas)" % len(L))


if __name__ == "__main__":
    main()

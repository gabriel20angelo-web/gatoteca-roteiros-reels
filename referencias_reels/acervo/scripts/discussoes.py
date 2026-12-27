"""OS O4 DISCUSSOES: agrupa as perguntas de fundo dos Reels pelos vetores, prepara pacotes de nome e ingere as respostas.

Pergunta de fundo do Reel = camada pergunta_plantada (passada v2); sem ela, obra_assunto_pergunta_de_debate.
Valores vazios e "nao_se_aplica" nao contam. Codigo repetido na camada: a ultima linha vale.

  discussoes.py agrupar [--k 300]       vetoriza (modelo local: rodar sob vaga.py) e agrupa (KMeans, semente fixa);
                                        grava discussoes\\grupos_base.json, membros.tsv e a camada discussao (valor = grupo_id)
  discussoes.py pacotes --por 25        grava discussoes\\pacote_NNN.md (nenhuma linha acima de 1.900 caracteres)
  discussoes.py ingerir [--pacote N]    valida resposta_NNN.tsv (todo grupo do pacote, 3 campos nao vazios) e grava
                                        discussoes\\nomes.jsonl e discussoes\\grupos.jsonl (fonte da tabela discussao)
  discussoes.py ingerir --remover-teste apaga do estado so as linhas marcadas teste
Saida de resposta: grupo_id<TAB>nome<TAB>polo_a<TAB>polo_b. Sem token de IA aqui."""
import argparse
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io  # noqa: E402

PASTA = os.path.join(io.ACERVO, "discussoes")
BASE = os.path.join(PASTA, "grupos_base.json")
MEMBROS = os.path.join(PASTA, "membros.tsv")
NOMES = os.path.join(PASTA, "nomes.jsonl")
GRUPOS = os.path.join(PASTA, "grupos.jsonl")
EMB = os.path.join(PASTA, "_emb_perguntas.npy")
SEMENTE = 1312
MAX_LINHA = 1900
VERSAO = "d1"
FONTES = ("pergunta_plantada", "obra_assunto_pergunta_de_debate")


def hoje():
    return datetime.date.today().isoformat()


def perguntas():
    """{codigo: (texto, faceta_de_origem)}"""
    saida = {}
    for faceta in FONTES:
        ult = {}
        for o in io.ler_camada(faceta):
            ult[o["codigo"]] = o.get("valor")
        for c, v in ult.items():
            if c in saida or not isinstance(v, str):
                continue
            v = " ".join(v.split())
            if len(v) < 8 or v.lower() == "nao_se_aplica":
                continue
            saida[c] = (v, faceta)
    return saida


def agrupar(k):
    import numpy as np
    from sklearn.cluster import KMeans
    import vetores_acervo as va
    perg = perguntas()
    cods = sorted(perg)
    print("perguntas validas: %d" % len(cods), flush=True)
    os.makedirs(PASTA, exist_ok=True)
    textos = [perg[c][0] for c in cods]
    X = None
    if os.path.isfile(EMB):
        X = np.load(EMB)
        if X.shape[0] != len(cods):
            X = None
    if X is None:
        X = va.codifica(textos, "query: ", avisa=True)
        np.save(EMB, X)
    k = min(k, len(cods))
    km = KMeans(n_clusters=k, random_state=SEMENTE, n_init=3).fit(X)
    rot, cen = km.labels_, km.cluster_centers_
    cen = cen / np.linalg.norm(cen, axis=1, keepdims=True)
    membros = {}
    for i, g in enumerate(rot):
        membros.setdefault(int(g), []).append(i)
    ordem = sorted(membros, key=lambda g: (-len(membros[g]), cods[min(membros[g])]))
    ident = {g: "D%03d" % (n + 1) for n, g in enumerate(ordem)}
    grupos = []
    linhas_camada = []
    tsv = ["codigo\tgrupo_id\tfaceta_origem\tpergunta"]
    for g in ordem:
        idx = membros[g]
        sim = X[idx] @ cen[g]
        melhores = [idx[j] for j in np.argsort(-sim, kind="stable")[:12]]
        grupos.append({"grupo_id": ident[g], "n": len(idx),
                       "perguntas": [{"codigo": cods[i], "texto": textos[i][:220]} for i in melhores]})
        for i in idx:
            linhas_camada.append({"codigo": cods[i], "valor": ident[g], "meio": "script", "versao": VERSAO,
                                  "confianca": None, "obs": perg[cods[i]][1]})
            tsv.append("%s\t%s\t%s\t%s" % (cods[i], ident[g], perg[cods[i]][1], textos[i]))
    with open(BASE, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"semente": SEMENTE, "k": k, "n_perguntas": len(cods), "data": hoje(), "grupos": grupos}, f, ensure_ascii=False, indent=1)
    with open(MEMBROS, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(tsv) + "\n")
    r = io.gravar_camada("discussao", linhas_camada, data=hoje())
    print("grupos: %d; camada discussao (novas, trocadas, total): %s" % (len(grupos), r))
    reg = os.path.join(io.ACERVO, "registro", "facetas.tsv")
    with open(reg, encoding="utf-8-sig") as f:
        txt = f.read()
    if "\ndiscussao\t" not in txt:
        bak = reg + ".bak-" + hoje()
        if not os.path.exists(bak):
            with open(bak, "w", encoding="utf-8", newline="\n") as f:
                f.write(txt)
        if not txt.endswith("\n"):
            txt += "\n"
        txt += "discussao\ttexto\t\tscript\td1\t\t0\t\tgrupo da pergunta de fundo (OS O4 DISCUSSOES; nome e polos em discussoes\\grupos.jsonl)\n"
        with open(reg, "w", encoding="utf-8", newline="\n") as f:
            f.write(txt)
        print("facetas.tsv: linha da faceta discussao acrescentada")


def ler_base():
    with open(BASE, encoding="utf-8") as f:
        return json.load(f)["grupos"]


def caminho_pacote(n):
    return os.path.join(PASTA, "pacote_%03d.md" % n)


def pacotes(por):
    grupos = ler_base()
    n_pac = 0
    for i in range(0, len(grupos), por):
        n_pac += 1
        lote = grupos[i:i + por]
        n = n_pac
        topo = [
            "# Pacote %03d de nomes de discussao (%d grupos)" % (n, len(lote)),
            "INSTRUCAO: cada grupo abaixo junta perguntas de fundo de Reels parecidas. Para CADA grupo, de um nome curto (ate 6 palavras) e os dois polos da discussao no formato polo A x polo B (uma frase curta cada, opostos de verdade).",
            "SAIDA: um arquivo TSV em %s (UTF-8, sem cabecalho), uma linha por grupo, 4 colunas separadas por TAB: grupo_id, nome, polo_a, polo_b. Nenhum campo vazio; todos os %d grupos." % (os.path.join(PASTA, "resposta_%03d.tsv" % n), len(lote)),
            "Aspas retas, nunca angulares. Se o grupo for misto, nomeie pelo tema mais frequente.",
            "",
        ]
        for g in lote:
            topo.append("## %s (%d perguntas no grupo)" % (g["grupo_id"], g["n"]))
            for p in g["perguntas"]:
                topo.append("- " + p["texto"])
            topo.append("")
        with open(caminho_pacote(n), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(topo))
    print("pacotes: %d (%d grupos, %d por pacote)" % (n_pac, len(grupos), por))


def ids_do_pacote(n):
    ids = []
    with open(caminho_pacote(n), encoding="utf-8") as f:
        for ln in f:
            if ln.startswith("## D"):
                ids.append(ln[3:].split()[0])
    return ids


def validar(n, arq):
    """Devolve (linhas_ok, erros)."""
    esperados = ids_do_pacote(n)
    erros, achados = [], {}
    with open(arq, encoding="utf-8-sig") as f:
        for num, ln in enumerate(f, 1):
            ln = ln.rstrip("\r\n")
            if not ln.strip():
                continue
            c = ln.split("\t")
            if c[0].strip() == "grupo_id":
                continue
            if len(c) != 4:
                erros.append("linha %d: %d campos (esperados 4)" % (num, len(c)))
                continue
            gid = c[0].strip()
            if gid not in esperados:
                erros.append("linha %d: grupo %s fora do pacote" % (num, gid))
            elif gid in achados:
                erros.append("linha %d: grupo %s repetido" % (num, gid))
            elif not all(x.strip() for x in c[1:]):
                erros.append("linha %d: campo vazio em %s" % (num, gid))
            else:
                achados[gid] = [x.strip() for x in c[1:]]
    for g in esperados:
        if g not in achados and not any(g in e for e in erros):
            erros.append("grupo %s sem linha valida" % g)
    return achados, erros


def ler_nomes():
    if not os.path.isfile(NOMES):
        return []
    with open(NOMES, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def regravar(nomes):
    os.makedirs(PASTA, exist_ok=True)
    with open(NOMES, "w", encoding="utf-8", newline="\n") as f:
        for o in nomes:
            f.write(json.dumps(o, ensure_ascii=False, sort_keys=True) + "\n")
    por_id = {o["grupo_id"]: o for o in nomes}
    with open(GRUPOS, "w", encoding="utf-8", newline="\n") as f:
        for g in ler_base():
            o = por_id.get(g["grupo_id"])
            campos = {"n": g["n"], "exemplos": [p["texto"] for p in g["perguntas"][:3]]}
            if o:
                campos["polo_a"], campos["polo_b"] = o["polo_a"], o["polo_b"]
            reg = {"id": g["grupo_id"], "nome": o["nome"] if o else None, "campos": campos,
                   "versao": VERSAO, "data": o["data"] if o else hoje()}
            f.write(json.dumps(reg, ensure_ascii=False, sort_keys=True) + "\n")


def ingerir(so, arq_dir, teste):
    npac = len([x for x in os.listdir(PASTA) if x.startswith("pacote_") and x.endswith(".md")])
    nomes = ler_nomes()
    rc = 0
    for n in ([so] if so else range(1, npac + 1)):
        arq = os.path.join(arq_dir, "resposta_%03d.tsv" % n)
        if not os.path.isfile(arq):
            print("pacote %03d: sem resposta (pulado)" % n)
            continue
        achados, erros = validar(n, arq)
        if erros:
            rc = 1
            print("pacote %03d REJEITADO (%d erros): %s" % (n, len(erros), "; ".join(erros[:5])))
            continue
        nomes = [o for o in nomes if o["grupo_id"] not in achados]
        for gid, (nome, a, b) in sorted(achados.items()):
            o = {"grupo_id": gid, "nome": nome, "polo_a": a, "polo_b": b, "pacote": n, "data": hoje()}
            if teste:
                o["teste"] = True
            nomes.append(o)
        print("pacote %03d aceito (%d grupos)" % (n, len(achados)))
    regravar(nomes)
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modo", choices=["agrupar", "pacotes", "ingerir"])
    ap.add_argument("--k", type=int, default=300)
    ap.add_argument("--por", type=int, default=25)
    ap.add_argument("--pacote", type=int)
    ap.add_argument("--dir", default=PASTA)
    ap.add_argument("--teste", action="store_true")
    ap.add_argument("--remover-teste", action="store_true")
    a = ap.parse_args()
    if a.modo == "agrupar":
        agrupar(a.k)
    elif a.modo == "pacotes":
        pacotes(a.por)
    elif a.remover_teste:
        n0 = ler_nomes()
        n1 = [o for o in n0 if not o.get("teste")]
        regravar(n1)
        print("removidas %d linhas de teste" % (len(n0) - len(n1)))
    else:
        sys.exit(ingerir(a.pacote, a.dir, a.teste))


if __name__ == "__main__":
    main()

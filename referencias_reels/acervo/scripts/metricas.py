"""metricas.py (OS 03): fotos de desempenho datadas e as camadas views_z, razao, alcance, maduro,
conversa e duplica (texto). So script, zero IA. Contrato: acervo\\CONTRATO.md.

Uso:
  metricas.py                         grava em acervo\\fotos e acervo\\camadas
  metricas.py --amostra 300 --saida DIR   teste: grava so 300 codigos, em DIR\\fotos e DIR\\camadas
  metricas.py --calibrar              so conta pares de duplica por limiar (nao grava)

Definicoes (todas as camadas: meio "script", versao "m1", obs com a data da foto usada):
- Foto: uma por coletado_em; os valores vem da tabela reel (a leitura do dia da coleta).
- views_z: z de ln(1+views) contra os OUTROS Reels do mesmo perfil (com views e data) publicados a
  ate 60 dias antes ou depois; desvio amostral (n-1). Janela com menos de 8 Reels, sem data, ou desvio 0: null.
- razao: views / mediana de views do perfil (todos os Reels do perfil com views).
- alcance: views / seguidores (perfil.seguidores); sem seguidores: null com motivo.
- maduro: 1 se data -> coletado_em >= 15 dias, 0 se menos; null sem uma das duas datas.
- conversa: comentarios / views; se pede comentario (ISCAS), obs = "isca de comentario".
- duplica: lista de codigos com transcricao quase igual (Jaccard de trechos de 8 palavras >= LIMIAR),
  dentro e entre perfis. Menos de 8 palavras: null.
"""
import argparse
import collections
import datetime
import hashlib
import json
import math
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io  # noqa: E402

# Expressoes que pedem comentario (aplicadas em texto sem acento e minusculo: fala, tela e legenda).
ISCAS = [
    r"\bcomente\b", r"\bcomentem\b",
    r"\bcomenta (aqui|ai|abaixo|embaixo|a palavra|a sigla|eu quero|sim|quero)\b",
    r"\b(deixa|deixe|deixem) (ai |aqui )?(o seu |seu |um |o )?(comentario|nos comentarios|nos comments)",
    r"\b(escreve|escreva|digita|digite|conta|conte|manda|mande|me conta|me diz|diz|diga|responde|responda)\b[^.?!]{0,30}\b(nos|no|aqui nos|aqui no|ai nos|ai no|la nos) (comentarios|comments)",
    r"\bcomenta\b[^.?!]{0,20}\b(comentarios|aqui|abaixo|embaixo)\b",
    r"\bnos comentarios\b[^.?!]{0,25}\b(eu|te) (mando|envio|respondo)\b",
]
ISCAS_RE = [re.compile(p) for p in ISCAS]

JANELA_DIAS = 60
MIN_JANELA = 8
MADURO_DIAS = 15
SHINGLE = 8
LIMIAR = 0.6
DF_MAX = 40          # trecho que aparece em mais de 40 Reels e vinheta, nao entra como candidato
VERSAO = "m1"
FACETAS = {
    "views_z": ("numero", "log das views contra os Reels do mesmo perfil a 60 dias antes ou depois (janela >= 8); null abaixo disso"),
    "razao": ("numero", "views dividido pela mediana de views do perfil"),
    "alcance": ("numero", "views dividido pelos seguidores do perfil; null sem seguidores"),
    "maduro": ("numero", "1 se passaram 15 dias ou mais entre a publicacao e a coleta; 0 se menos"),
    "conversa": ("numero", "comentarios dividido por views; obs marca a isca de comentario"),
    "duplica": ("lista", "codigos com transcricao quase igual (Jaccard de trechos de 8 palavras >= 0,6)"),
}


def palavras(txt):
    return re.findall(r"[a-z0-9]+", io.sem_acento(txt))


def dia(s):
    try:
        return datetime.date.fromisoformat(s[:10]) if s else None
    except ValueError:
        return None


def carregar():
    con = io.abrir_banco()
    reels = [dict(r) for r in con.execute(
        "SELECT codigo, perfil, data, visualizacoes, curtidas, comentarios, legenda, texto_tela, "
        "transcricao, tem_transcricao, coletado_em, coletado_em_fonte, pasta FROM reel ORDER BY codigo")]
    seg = {r["perfil"]: r["seguidores"] for r in con.execute("SELECT perfil, seguidores FROM perfil")}
    con.close()
    return reels, seg


def fotos(reels):
    """{coletado_em: [linhas]} (so Reels com views)."""
    por = collections.defaultdict(list)
    sem_data = 0
    for r in reels:
        if r["visualizacoes"] is None:
            continue
        d = r["coletado_em"]
        if not d:
            sem_data += 1
            d = "SEMDATA"
        fonte = "coleta"
        if r["coletado_em_fonte"] and r["coletado_em_fonte"] != "campo":
            fonte = "coleta, data estimada (%s)" % r["coletado_em_fonte"]
        por[d].append({"codigo": r["codigo"], "visualizacoes": r["visualizacoes"], "curtidas": r["curtidas"],
                       "comentarios": r["comentarios"], "fonte": fonte})
    return por, sem_data


def medidas_numericas(reels, seg, hoje):
    com = [r for r in reels if r["visualizacoes"] is not None]
    por_perfil = collections.defaultdict(list)
    for r in com:
        por_perfil[r["perfil"]].append(r)
    med = {p: statistics.median(x["visualizacoes"] for x in L) for p, L in por_perfil.items()}
    out = {k: [] for k in ("views_z", "razao", "alcance", "maduro", "conversa")}

    def lin(f, r, valor, obs):
        d = {"codigo": r["codigo"], "valor": valor, "meio": "script", "versao": VERSAO, "confianca": None,
             "data": hoje, "obs": obs}
        out[f].append(d)

    for p, L in por_perfil.items():
        datados = [(dia(x["data"]), math.log1p(x["visualizacoes"]), x["codigo"]) for x in L if dia(x["data"])]
        datados.sort()
        for r in L:
            foto = "foto %s" % r["coletado_em"]
            d0 = dia(r["data"])
            # views_z
            if d0 is None:
                lin("views_z", r, None, foto + "; sem data de publicacao")
            else:
                jan = [v for (d, v, c) in datados if c != r["codigo"] and abs((d - d0).days) <= JANELA_DIAS]
                if len(jan) < MIN_JANELA:
                    lin("views_z", r, None, foto + "; janela com %d Reels (menos de %d)" % (len(jan), MIN_JANELA))
                else:
                    sd = statistics.stdev(jan)
                    if sd == 0:
                        lin("views_z", r, None, foto + "; desvio zero na janela de %d Reels" % len(jan))
                    else:
                        z = (math.log1p(r["visualizacoes"]) - statistics.fmean(jan)) / sd
                        lin("views_z", r, round(z, 4), foto + "; janela de %d Reels" % len(jan))
            # razao
            lin("razao", r, round(r["visualizacoes"] / med[p], 4) if med[p] else None,
                foto + "; mediana do perfil %s em %d Reels" % (med[p], len(L)))
            # alcance
            s = seg.get(p)
            if s:
                lin("alcance", r, round(r["visualizacoes"] / s, 6), foto + "; seguidores %s" % s)
            else:
                lin("alcance", r, None, foto + "; perfil sem seguidores")
            # maduro
            dc = dia(r["coletado_em"])
            if d0 and dc:
                n = (dc - d0).days
                lin("maduro", r, 1 if n >= MADURO_DIAS else 0, foto + "; %d dias entre publicacao e coleta" % n)
            else:
                lin("maduro", r, None, foto + "; falta data de publicacao ou de coleta")
            # conversa
            if r["comentarios"] is None or not r["visualizacoes"]:
                lin("conversa", r, None, foto + "; sem comentarios ou sem views")
            else:
                txt = io.sem_acento(" ".join(str(r[k] or "") for k in ("transcricao", "texto_tela", "legenda")))
                isca = any(rx.search(txt) for rx in ISCAS_RE)
                lin("conversa", r, round(r["comentarios"] / r["visualizacoes"], 6),
                    foto + ("; isca de comentario" if isca else ""))
    return out


def shingles(texto):
    w = palavras(texto)
    if len(w) < SHINGLE:
        return None
    return {int.from_bytes(hashlib.blake2b(" ".join(w[i:i + SHINGLE]).encode(), digest_size=8).digest(), "big")
            for i in range(len(w) - SHINGLE + 1)}


def pares_duplicados(reels, limiar):
    sh = {}
    for r in reels:
        if r["tem_transcricao"] and r["transcricao"]:
            s = shingles(r["transcricao"])
            if s:
                sh[r["codigo"]] = s
    indice = collections.defaultdict(list)
    for c, s in sh.items():
        for h in s:
            indice[h].append(c)
    cont = collections.Counter()
    for h, L in indice.items():
        if 2 <= len(L) <= DF_MAX:
            for i in range(len(L)):
                for j in range(i + 1, len(L)):
                    cont[(L[i], L[j]) if L[i] < L[j] else (L[j], L[i])] += 1
    pares = {}
    for (a, b), n in cont.items():
        inter = n
        j = inter / (len(sh[a]) + len(sh[b]) - inter)
        if j >= limiar:
            pares[(a, b)] = round(j, 4)
    return sh, pares


def camada_duplica(reels, pares, sh, hoje):
    viz = collections.defaultdict(set)
    for (a, b) in pares:
        viz[a].add(b)
        viz[b].add(a)
    linhas = []
    for r in reels:
        if not (r["tem_transcricao"] and r["transcricao"]):
            continue
        c = r["codigo"]
        if c not in sh:
            linhas.append({"codigo": c, "valor": None, "meio": "script", "versao": VERSAO, "confianca": None,
                           "data": hoje, "obs": "transcricao com menos de %d palavras" % SHINGLE})
        else:
            linhas.append({"codigo": c, "valor": sorted(viz[c]), "meio": "script", "versao": VERSAO,
                           "confianca": None, "data": hoje,
                           "obs": "Jaccard de trechos de %d palavras >= %s" % (SHINGLE, LIMIAR)})
    return linhas


def gravar_jsonl(caminho, linhas, chave="codigo"):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for o in sorted(linhas, key=lambda x: x[chave]):
            f.write(json.dumps(o, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, caminho)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--amostra", type=int, default=None)
    ap.add_argument("--saida", default=None)
    ap.add_argument("--calibrar", action="store_true")
    ap.add_argument("--data", default=datetime.date.today().isoformat())
    a = ap.parse_args()
    reels, seg = carregar()

    if a.calibrar:
        sh, pares = pares_duplicados(reels, 0.3)
        for lim in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            print("limiar %.1f: %d pares" % (lim, sum(1 for v in pares.values() if v >= lim - 1e-9)))
        return

    ph, sem_data = fotos(reels)
    num = medidas_numericas(reels, seg, a.data)
    sh, pares = pares_duplicados(reels, LIMIAR)
    num["duplica"] = camada_duplica(reels, pares, sh, a.data)

    if a.amostra:
        cod = {r["codigo"] for r in reels if r["visualizacoes"] is not None}
        cod = set(sorted(cod)[:a.amostra])
        ph = {d: [x for x in L if x["codigo"] in cod] for d, L in ph.items()}
        num = {f: [x for x in L if x["codigo"] in cod] for f, L in num.items()}

    if a.saida:
        base = os.path.abspath(a.saida)
        for d, L in ph.items():
            if L:
                gravar_jsonl(os.path.join(base, "fotos", d + ".jsonl"), L)
        for f, L in num.items():
            gravar_jsonl(os.path.join(base, "camadas", f + ".jsonl"), L)
    else:
        for d, L in ph.items():
            if L:
                gravar_jsonl(os.path.join(io.FOTOS, d + ".jsonl"), L)
        for f, L in num.items():
            io.gravar_camada(f, L)
    print("fotos:", {d: len(L) for d, L in sorted(ph.items())}, "sem data:", sem_data)
    print("camadas:", {f: len(L) for f, L in num.items()}, "pares duplica:", len(pares))
    pf = {r["codigo"]: r["perfil"] for r in reels}
    print("pares entre perfis:", sum(1 for (x, y) in pares if pf[x] != pf[y]))


if __name__ == "__main__":
    main()

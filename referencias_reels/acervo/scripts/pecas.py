"""OS O4 PECAS: camada de pecas por Reel em acervo\\pecas\\pecas.jsonl (fonte; tabela peca_reel pela extensao 40).
Gancho, fecho e chamada: pela POSICAO na transcricao (frases; tempo do segmento quando o Reel guarda segmentos,
senao tempo estimado pela posicao em caracteres, marcado tempo=estimado). Tese, exemplo e em_uma_frase: dos campos
da passada (ficha_livre; fallback nas facetas *_v1 da ficha). Sem IA. Rodar 2 vezes da o mesmo arquivo.
Uso: pecas.py --diagnostico | --gravar"""
import os, re, sys, json, sqlite3, unicodedata, shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import acervo_io as io

SAIDA = os.path.join(os.path.dirname(AQUI), "pecas", "pecas.jsonl")
BANCO = os.path.join(os.path.dirname(AQUI), "acervo.sqlite")
DATA = "2026-12-17"
VERSAO = "pecas_v1"
CTA = re.compile(r"\b(segue|seguir|me segue|link|bio|comenta|comente|compartilh|salva|salve|manda|mande|me chama|chama no|"
                 r"inscre|curso|mentoria|agenda|clique|acesse|baixa|baixe|ebook|e-book|newsletter|aula|vagas|cadastr|"
                 r"deixa (o|um) (seu )?(like|comentario)|curte|marca (um|uma|aquele|aquela)|conta pra mim|me conta)",
                 re.I)


def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def frases(txt):
    """lista de (ini_car, fim_car, texto)"""
    out = []
    pos = 0
    for m in re.finditer(r"[.?!…]+(\s+|$)", txt):
        fim = m.end()
        t = txt[pos:fim].strip()
        if t:
            out.append((pos, fim, t))
        pos = fim
    if txt[pos:].strip():
        out.append((pos, len(txt), txt[pos:].strip()))
    return out


def pecas_posicao(txt, segs, dur):
    """devolve lista de (tipo, texto, ini, fim, tempo)"""
    txt = (txt or "").strip()
    if not txt:
        return []
    ok = False
    base = txt
    offs = []
    if segs:
        textos = [str(s[2]).strip() for s in segs if len(s) >= 3 and str(s[2]).strip()]
        sg = [s for s in segs if len(s) >= 3 and str(s[2]).strip()]
        junto = " ".join(textos)
        if norm(junto) == norm(txt):
            ok = True
            base = junto
            p = 0
            for s, t in zip(sg, textos):
                offs.append((p, p + len(t), float(s[0]), float(s[1])))
                p += len(t) + 1
    fr = frases(base)
    if not fr:
        return []
    n = len(base)

    def tempo(a, b):
        if ok:
            ini = next((o[2] for o in offs if o[0] <= a < o[1] + 1), offs[0][2])
            fim = next((o[3] for o in reversed(offs) if o[0] < b), offs[-1][3])
            return round(ini, 2), round(fim, 2), "segmento"
        d = dur or 0
        return round(a / n * d, 1), round(b / n * d, 1), "estimado"

    def junta(idx):
        a = fr[idx[0]][0]
        b = fr[idx[-1]][1]
        return base[a:b].strip(), a, b

    pcs = []
    # gancho: 1a frase; se curta (<25 car.), junta a seguinte (ate 3)
    k = 1
    while k < min(8, len(fr)) and len(norm(" ".join(f[2] for f in fr[:k]))) < 15:
        k += 1
    t, a, b = junta(list(range(0, k)))
    pcs.append(("gancho", t) + tempo(a, b))
    # fecho: ultima frase; se curta junta a anterior (ate 3)
    k = 1
    while k < min(8, len(fr)) and len(norm(" ".join(f[2] for f in fr[-k:]))) < 15:
        k += 1
    t, a, b = junta(list(range(len(fr) - k, len(fr))))
    pcs.append(("fecho", t) + tempo(a, b))
    # chamada final: ultima frase com marca de chamada, nos ultimos 30% do texto
    for f in reversed(fr):
        if f[0] >= 0.7 * n and CTA.search(norm(f[2])):
            pcs.append(("chamada", f[2]) + tempo(f[0], f[1]))
            break
    return pcs


def passada(con):
    """codigo -> {tese, exemplo, em_uma_frase}"""
    d = {}
    for c, t, e, f in con.execute("select codigo, tese, exemplo_central, em_uma_frase from ficha_livre"):
        d[c] = {"tese": t, "exemplo": e, "em_uma_frase": f}
    for fac, k in (("tese_v1", "tese"), ("exemplo_central_v1", "exemplo"), ("em_uma_frase_v1", "em_uma_frase")):
        for c, v in con.execute("select codigo, valor from valor where faceta=? and corrente=1", (fac,)):
            x = d.setdefault(c, {})
            if not x.get(k) and v:
                x[k] = v
    return d


def montar():
    con = sqlite3.connect("file:" + BANCO.replace("\\", "/") + "?mode=ro", uri=True)
    reels = {c: (t, du) for c, t, du in con.execute("select codigo, transcricao, duracao_s from reel where tem_transcricao=1")}
    pas = passada(con)
    con.close()
    segs = {}
    for pasta, arq, o in io.percorrer_reels():
        if o["codigo"] in reels and o.get("segmentos") and (o["codigo"] not in segs or pasta == "dados"):
            segs[o["codigo"]] = o["segmentos"]
    linhas = []
    for c in sorted(reels):
        txt, dur = reels[c]
        if dur and dur > 180:
            dur = 180.0
        ordem = 0
        for tipo, t, ini, fim, tp in pecas_posicao(txt, segs.get(c), dur):
            ordem += 1
            linhas.append({"codigo": c, "ordem": ordem, "tipo": tipo, "texto": t, "inicio": ini, "fim": fim,
                           "fonte": "posicao", "tempo": tp, "versao": VERSAO, "data": DATA})
        p = pas.get(c, {})
        for tipo in ("tese", "exemplo", "em_uma_frase"):
            v = (p.get(tipo) or "").strip() if isinstance(p.get(tipo), str) else ""
            if v:
                ordem += 1
                linhas.append({"codigo": c, "ordem": ordem, "tipo": tipo, "texto": v, "inicio": None, "fim": None,
                               "fonte": "passada", "tempo": None, "versao": VERSAO, "data": DATA})
    return linhas, len(reels), len(segs)


def main():
    linhas, nr, ns = montar()
    cont = {}
    for l in linhas:
        k = (l["tipo"], l["fonte"], l["tempo"])
        cont[k] = cont.get(k, 0) + 1
    print("Reels com transcricao:", nr, "| com segmentos:", ns, "| linhas:", len(linhas))
    for k in sorted(cont, key=str):
        print(" ", k, cont[k])
    if "--gravar" in sys.argv:
        os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
        if os.path.isfile(SAIDA):
            bak = SAIDA + ".bak-" + DATA
            if not os.path.exists(bak):
                shutil.copy2(SAIDA, bak)
        tmp = SAIDA + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            for l in linhas:
                f.write(json.dumps(l, ensure_ascii=False, sort_keys=True) + "\n")
        os.replace(tmp, SAIDA)
        print("gravado", SAIDA)


if __name__ == "__main__":
    main()

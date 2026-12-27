"""gerar_paginas.py: paginas agregadas para um vault de conteudo (PLANO 2.7). Nenhuma nota por Reel.

Uso: gerar_paginas.py --saida PASTA [--amostra N]
Sem --amostra gera tudo (discussoes, obras com 3+ Reels, perfis, formatos, lente, efeitos).
Com --amostra N pega N paginas variadas (rodizio entre os tipos, ordem fixa).
Fontes (so leitura): acervo.sqlite (modo ro), discussoes\\, obras\\, _construcao\\experimentos\\efeitos.tsv,
lentes\\*\\lente.json. Sem token de IA. Dor: a tabela dor esta vazia, entao nao ha pagina de Dor ainda.
Anti-copia: todo trecho vindo de fala passa por seguro(): se repete 9+ palavras seguidas da
transcricao do proprio Reel, corta em 8 palavras. Links [[...]] so para paginas que saem na rodada.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse
import csv
import json
import os
import re
import sqlite3
import statistics
import unicodedata
from collections import Counter, defaultdict

ACERVO = _os.path.normpath(_BASE + "/referencias_reels/acervo")
BANCO = os.path.join(ACERVO, "acervo.sqlite")
RESSALVA = ("Ressalva: views dependem de impulsionamento e de data; leitura de tendencia, nao de causa. "
            "Pagina gerada por script, refeita a cada rodada; nao editar a mao.")


def norm(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"\w+", t)


def ngr(p, n=9):
    return {tuple(p[i:i + n]) for i in range(len(p) - n + 1)}


def med(v):
    v = [x for x in v if x is not None]
    return statistics.median(v) if v else None


def fmt(x, d=0):
    if x is None:
        return "sem dado"
    return f"{x:,.{d}f}".replace(",", ".") if d == 0 else f"{x:.{d}f}".replace(".", ",")


def nome_arq(s):
    s = re.sub(r'[\\/:*?"<>|#^\[\]]', " ", s).strip()
    return re.sub(r"\s+", " ", s)[:80].strip()


class Ctx:
    def __init__(self):
        self.db = sqlite3.connect("file:" + BANCO.replace("\\", "/") + "?mode=ro", uri=True)
        self.trans = {}
        self.emitidas = set()

    def transc(self, cod):
        if cod not in self.trans:
            r = self.db.execute("select transcricao from reel where codigo=?", (cod,)).fetchone()
            self.trans[cod] = ngr(norm(r[0] if r else ""))
        return self.trans[cod]

    def seguro(self, texto, cod, maxp=8):
        texto = (texto or "").strip().replace("\n", " ")
        if not texto:
            return ""
        if ngr(norm(texto)) & self.transc(cod):
            pal = texto.split()
            return " ".join(pal[:maxp]) + "..."
        return texto

    def link(self, stem, rotulo=None):
        if stem in self.emitidas:
            return f"[[{stem}|{rotulo}]]" if rotulo else f"[[{stem}]]"
        return rotulo or stem

    def views_z(self):
        if not hasattr(self, "_vz"):
            self._vz = {}
            for c, v in self.db.execute("select codigo,valor from valor where faceta='views_z' and corrente=1"):
                try:
                    self._vz[c] = float(v)
                except (TypeError, ValueError):
                    pass
        return self._vz

    def reels(self, cods):
        out = {}
        cods = list(cods)
        for i in range(0, len(cods), 500):
            ch = cods[i:i + 500]
            q = "select codigo,perfil,visualizacoes,data from reel where codigo in (%s)" % ",".join("?" * len(ch))
            for c, p, v, d in self.db.execute(q, ch):
                out[c] = (p, v, d)
        return out

    def tese(self, cod):
        r = self.db.execute("select em_uma_frase from ficha_livre where codigo=?", (cod,)).fetchone()
        return self.seguro(r[0], cod, 14) if r and r[0] else ""

    def gancho(self, cod):
        r = self.db.execute("select texto from peca where codigo=? and tipo='gancho' and corrente=1 order by ordem limit 1", (cod,)).fetchone()
        return self.seguro(r[0], cod) if r and r[0] else ""


def cab(tipo, titulo, extra=""):
    return f"---\ntipo: {tipo}\ngerada_por: gerar_paginas.py\n{extra}---\n# {titulo}\n\n"


def lista_reels(cx, cods, n=8):
    """Reels como codigo em texto simples (nunca link, nunca pagina)."""
    rl = cx.reels(cods)
    vz = cx.views_z()
    ordem = sorted(cods, key=lambda c: -(vz.get(c) if isinstance(vz.get(c), (int, float)) else -9))
    lin = []
    for c in ordem[:n]:
        if c not in rl:
            continue
        p, v, d = rl[c]
        z = vz.get(c)
        t = cx.tese(c) or cx.gancho(c)
        lin.append(f"- `{c}` ({p}, {fmt(v)} views, views_z {fmt(z, 2) if isinstance(z, (int, float)) else 'sem dado'}): {t}")
    return lin


# ---------- tipos ----------
def pools(cx):
    P = {}
    gr = [json.loads(l) for l in open(os.path.join(ACERVO, "discussoes", "grupos.jsonl"), encoding="utf8")]
    mem = defaultdict(list)
    with open(os.path.join(ACERVO, "discussoes", "membros.tsv"), encoding="utf8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            mem[r["grupo_id"]].append(r)
    P["discussao"] = [(g["id"], g, mem[g["id"]]) for g in sorted(gr, key=lambda g: -g["campos"]["n"])]
    # obras: mencoes tipo obra com 3+ Reels
    ob = defaultdict(set)
    nomes = {}
    with open(os.path.join(ACERVO, "obras", "mencoes.tsv"), encoding="utf8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if r["tipo"] == "obra":
                ob[r["id"]].add(r["codigo"])
                nomes[r["id"]] = r["nome_padrao"]
    P["obra"] = [(i, nomes[i], sorted(c)) for i, c in sorted(ob.items(), key=lambda kv: (-len(kv[1]), kv[0])) if len(c) >= 3]
    pf = cx.db.execute("select p.perfil,count(r.codigo) n from perfil p join reel r on r.perfil=p.perfil where r.tem_transcricao=1 group by 1 order by n desc").fetchall()
    P["perfil"] = [p for p, n in pf if n >= 5]
    P["formato"] = ["Formatos"]
    P["lente"] = sorted(d for d in os.listdir(os.path.join(ACERVO, "lentes")) if os.path.isdir(os.path.join(ACERVO, "lentes", d)))
    P["efeitos"] = ["Efeitos de atributo"]
    P["dor"] = [(i, n) for i, n in cx.db.execute("select id,nome from dor order by id")]
    if P["dor"]:
        P["dor_indice"] = ["Dores"]
    return P


def stem_de(tipo, chave, nome=""):
    return {"discussao": lambda: f"Discussao {chave}", "obra": lambda: nome_arq(f"Obra - {nome}"),
            "perfil": lambda: nome_arq(f"Perfil - {chave}"), "formato": lambda: "Formatos",
            "lente": lambda: f"Lente - {chave}", "efeitos": lambda: "Efeitos de atributo",
            "dor": lambda: nome_arq(f"Dor - {chave}"), "dor_indice": lambda: "Dores"}[tipo]()


def pag_discussao(cx, did, g, mem):
    c = g["campos"]
    cods = sorted({m["codigo"] for m in mem})
    rl = cx.reels(cods)
    perf = Counter(rl[x][0] for x in cods if x in rl)
    vz = cx.views_z()
    zs = [vz[x] for x in cods if isinstance(vz.get(x), (int, float))]
    vs = [rl[x][1] for x in cods if x in rl]
    o = cab("discussao", f"{did} {g['nome']}", f"id: {did}\nn_perguntas: {c['n']}\n")
    o += f"**A pergunta de fundo.** {c['exemplos'][0]}\n\n## Os polos\n- Polo A: {c['polo_a']}\n- Polo B: {c['polo_b']}\n\n"
    o += "Quem defende cada polo e o desempenho de cada polo: o banco nao guarda o polo por Reel; so o grupo inteiro tem medida.\n\n"
    o += f"## Desempenho do grupo\n- Perguntas no grupo: {c['n']}; Reels distintos: {len(cods)}; perfis: {len(perf)}.\n"
    o += f"- Views, mediana: {fmt(med(vs))}. views_z, mediana: {fmt(med(zs), 2)} (n={len(zs)}).\n\n"
    o += "## Perfis que fazem a pergunta\n" + "\n".join(f"- {cx.link(stem_de('perfil', p), p)}: {n} Reels" for p, n in perf.most_common(8)) + "\n\n"
    o += "## Formas da pergunta\n" + "\n".join(f"- {x}" for x in c["exemplos"]) + "\n\n"
    fo = Counter(m["faceta_origem"] for m in mem)
    o += "## De onde vieram as perguntas\n" + "\n".join(f"- {k}: {v}" for k, v in fo.most_common()) + "\n\n"
    gs = [(x, cx.gancho(x)) for x in cods]
    gs = [(x, t) for x, t in gs if t][:6]
    o += "## Ganchos usados (ate 8 palavras, com o codigo do Reel)\n" + "\n".join(f"- `{x}`: {t}" for x, t in gs) + "\n\n"
    o += "## Batido e o que ninguem disse\nNao calculado ainda (falta a conta de saturacao); o lastro por lente tambem nao esta ligado a esta pagina.\n\n"
    o += "## Reels de mais views_z\n" + "\n".join(lista_reels(cx, cods, 5)) + "\n\n" + RESSALVA + "\n"
    return o


def dist_faceta(cx, faceta, cods=None, rot=None):
    """Distribuicao (valor: n Reels) de uma faceta de bloco; cods=None conta todos os Reels."""
    q = "select valor,count(distinct codigo) from valor where faceta=? and corrente=1 and valor is not null and valor not in ('', 'null')"
    a = [faceta]
    if cods is not None:
        if not cods:
            return f"- {rot or faceta}: sem Reels\n"
        q += " and codigo in (%s)" % ",".join("?" * len(cods))
        a += list(cods)
    rows = cx.db.execute(q + " group by 1 order by 2 desc", a).fetchall()
    if not rows:
        return f"- {rot or faceta}: sem registro\n"
    return f"- {rot or faceta}: " + "; ".join(f"{v} ({n})" for v, n in rows) + "\n"


def pag_obra(cx, oid, nome, cods):
    r = cx.db.execute("select campos from obra where id=?", (oid,)).fetchone()
    campos = json.loads(r[0]) if r else {}
    rl = cx.reels(cods)
    perf = Counter(rl[x][0] for x in cods if x in rl)

    def facet(f):
        q = "select codigo,valor from valor where faceta=? and corrente=1 and codigo in (%s)" % ",".join("?" * len(cods))
        out = []
        for c, v in cx.db.execute(q, [f] + list(cods)):
            if v in (None, "", "null"):
                continue
            try:
                vv = json.loads(v) if isinstance(v, str) and v[:1] in "[{" else v
            except Exception:
                vv = v
            for t in (vv if isinstance(vv, list) else [vv]):
                if isinstance(t, str) and t.strip():
                    out.append((c, t))
        return out
    o = cab("obra", nome, f"id: {oid}\nreels: {len(cods)}\n")
    o += f"**Variantes do nome:** {'; '.join(campos.get('variantes', [nome]))}\n\n"
    o += f"Reels que falam dela: {len(cods)}; perfis: {len(perf)} ({', '.join(cx.link(stem_de('perfil', p), p) for p, _ in perf.most_common(6))}).\n\n"
    for tit, f in (("Formas de falar da obra", "obra_assunto_forma_de_falar"), ("Perguntas de debate", "obra_assunto_pergunta_de_debate"),
                   ("Cenas citadas", "obra_assunto_cena_citada"), ("Trechos citados", "obra_assunto_trecho_citado"),
                   ("Temas humanos", "obra_assunto_tema_humano")):
        itens = facet(f)
        o += f"## {tit}\n"
        if not itens:
            o += "Sem registro nos Reels desta obra.\n\n"
            continue
        cnt = Counter(t for _, t in itens)
        vis = 0
        for t, n in cnt.most_common(40):
            cod = next(c for c, tt in itens if tt == t)
            o += f"- {cx.seguro(t, cod)} ({n}x; `{cod}`)\n"
            vis += 1
            if vis >= 8:
                break
        o += "\n"
    o += "## Como os Reels tratam a obra (numero de Reels por valor)\n"
    for rot, f in (("Spoiler", "obra_assunto_spoiler"), ("Veredito", "obra_assunto_veredito"),
                   ("Estado da leitura", "obra_assunto_estado_da_leitura"), ("Porta de entrada", "obra_assunto_porta_de_entrada")):
        o += dist_faceta(cx, f, cods, rot)
    o += "\n"
    o += "## Reels\n" + "\n".join(lista_reels(cx, cods, 6)) + "\n\n" + RESSALVA + "\n"
    return o


def pag_perfil(cx, p):
    r = cx.db.execute("select tipo,publico,o_que_vende,anuncia_para_quem,favorito,seguidores,situacao,ressalva from perfil where perfil=?", (p,)).fetchone()
    cods = [c for (c,) in cx.db.execute("select codigo from reel where perfil=? and tem_transcricao=1", (p,))]
    rl = cx.reels(cods)
    vs = [rl[c][1] for c in cods if rl[c][1] is not None]
    vz = cx.views_z()
    o = cab("perfil", p, f"perfil: {p}\nreels_com_fala: {len(cods)}\n")
    o += "## Ficha\n" + "\n".join(f"- {k}: {v if v not in (None, '') else 'sem dado'}" for k, v in zip(
        ("tipo", "publico", "o que vende", "anuncia para quem", "favorito", "seguidores", "situacao", "ressalva"), r or [None] * 8)) + "\n\n"
    o += f"## Numeros\n- Reels com fala: {len(cods)}; views, mediana: {fmt(med(vs))}; views_z, mediana: {fmt(med([vz[c] for c in cods if isinstance(vz.get(c), (int, float))]), 2)}.\n\n"
    for tit, f in (("Estruturas", "estrutura"), ("Formato (ficha antiga, cobre poucos Reels)", "formato_v1"), ("Quadros fixos (titulos repetidos, propostos por regra)", "quadro")):
        q = "select valor,count(*) from valor v join reel r on r.codigo=v.codigo where v.faceta=? and v.corrente=1 and r.perfil=? and v.valor is not null group by 1 order by 2 desc limit 6"
        rows = cx.db.execute(q, (f, p)).fetchall()
        o += f"## {tit}\n" + ("\n".join(f"- {v}: {n}" for v, n in rows) if rows else "Sem registro.") + "\n\n"
    dis = defaultdict(int)
    with open(os.path.join(ACERVO, "discussoes", "membros.tsv"), encoding="utf8") as f:
        pass
    o += "## O que rende nele (maior views_z, com a tese do Reel)\n" + "\n".join(lista_reels(cx, cods, 6)) + "\n\n"
    o += "## Discussoes em que aparece\n" + (cx.extra_disc.get(p, "Nenhuma entre as paginas desta rodada.")) + "\n\n" + RESSALVA + "\n"
    return o


def pag_formato(cx):
    dp = {c: (e, d) for c, e, d in cx.db.execute("select codigo,extenso,definicao from de_para where faceta='formato_v1'")}
    vz = cx.views_z()
    o = cab("formato", "Formatos da maquina") + "Os 13 formatos da ficha antiga (formato_v1). Cobre so os Reels que a ficha antiga leu; leitura limitada.\n\n"
    for cod, (ext, df) in sorted(dp.items()):
        cods = [c for (c,) in cx.db.execute("select codigo from valor where faceta='formato_v1' and corrente=1 and valor=?", (cod,))]
        rl = cx.reels(cods)
        pf = Counter(rl[c][0] for c in cods if c in rl)
        o += f"## {cod}: {ext}\n{df}\n- Reels: {len(cods)}; perfis: {len(pf)}; views, mediana: {fmt(med([rl[c][1] for c in cods if c in rl]))}; "
        o += f"views_z, mediana: {fmt(med([vz[c] for c in cods if isinstance(vz.get(c), (int, float))]), 2)}.\n"
        o += "- Perfis: " + ", ".join(cx.link(stem_de("perfil", p), p) for p, _ in pf.most_common(4)) + "\n"
        o += "Exemplos:\n" + "\n".join(lista_reels(cx, cods, 3)) + "\n\n"
    return o + RESSALVA + "\n"


def pag_lente(cx, lente):
    d = os.path.join(ACERVO, "lentes", lente)
    lj = json.load(open(os.path.join(d, "lente.json"), encoding="utf8"))
    o = cab("lente", lente, f"lente: {lente}\n")
    o += f"Versao {lj.get('versao')} de {lj.get('data')}. Pontos da lente: {', '.join(lj.get('pontos', []))}.\n\n"
    o += "## Cobertura do bloco profissional (Reels por campo; lacunas = campo com poucos)\n"
    rows = cx.db.execute("select faceta,count(distinct codigo) from valor where faceta like 'profissional_%' and corrente=1 and valor is not null group by 1 order by 2 desc").fetchall()
    o += "\n".join(f"- {f}: {n}" for f, n in rows) + "\n\n"
    pil = cx.db.execute("select valor,count(*) from valor where faceta='profissional_pilar' and corrente=1 group by 1 order by 2 desc").fetchall()
    o += "## Pilares (Reels)\n" + "\n".join(f"- {v}: {n}" for v, n in pil) + "\n\n"
    o += "## Estagio e funcao de quem fala (Reels do bloco profissional)\n" + dist_faceta(cx, "profissional_estagio", None, "Estagio") + dist_faceta(cx, "profissional_funcao", None, "Funcao") + "\n"
    cods = [c for (c,) in cx.db.execute("select distinct codigo from valor where faceta='profissional_pilar' and corrente=1")]
    o += "## Melhores Reels do bloco pelo views_z\n" + "\n".join(lista_reels(cx, cods, 10)) + "\n\n"
    pf = Counter(p for p, _, _ in cx.reels(cods).values())
    o += "## Perfis do bloco\n" + ", ".join(f"{cx.link(stem_de('perfil', p), p)} ({n})" for p, n in pf.most_common(8)) + "\n\n"
    o += "O que entrou de novo: nao ha historico de rodadas guardado; a pagina mostra o estado de hoje.\n\n" + RESSALVA + "\n"
    return o


def pag_efeitos(cx):
    f = os.path.join(ACERVO, "_construcao", "experimentos", "efeitos.tsv")
    rows = list(csv.DictReader(open(f, encoding="utf8"), delimiter="\t"))
    fortes = sorted([r for r in rows if r["leitura"] == "forte"], key=lambda r: -abs(float(r["efeito_z"] or 0)))
    o = cab("efeitos", "Efeitos de atributo") + f"{len(rows)} valores medidos; {len(fortes)} com leitura forte. Efeito em views_z; razao e alcance ao lado.\n\n"
    o += "| faceta | valor | com | sem | perfis | efeito_z | IC | razao | alcance |\n|---|---|---|---|---|---|---|---|---|\n"
    for r in fortes[:25]:
        o += f"| {r['faceta']} | {r['valor']} | {r['n_com']} | {r['n_sem']} | {r['perfis']} | {r['efeito_z']} | {r['z_lo']} a {r['z_hi']} | {r['razao_fator']} | {r['alcance_fator'] or 'sem dado'} |\n"
    o += "\nMinimo declarado: 15 Reels com o valor em 4 perfis ou mais, so maduros. " + RESSALVA + "\n"
    return o


def pag_dor(cx, did, nome):
    r = cx.db.execute("select campos,versao,data from dor where id=?", (did,)).fetchone()
    c = json.loads(r[0])
    fr = c.get("frases") or []
    o = cab("dor", nome, f"id: {did}\ntipo_da_linha: {c.get('tipo')}\nestado: {r[1]}\nreels: {c.get('n_reels')}\nperfis: {c.get('n_perfis')}\n")
    o += "## Quem sente\n" + (", ".join(c.get("a_quem") or []) or "sem dado") + "\n\n"
    o += f"## Cobertura\n- Estado: {r[1]} (data {r[2]}); Reels: {c.get('n_reels')}; perfis: {c.get('n_perfis')}; fontes: {', '.join(c.get('fontes') or []) or 'sem dado'}.\n"
    o += f"- Regra de busca: `{c.get('regra')}`\n- Contexto: {c.get('regra_contexto')}\n\n"
    o += "## Frases em Reels (uma por Reel)\n"
    if not fr:
        o += "Sem frases no acervo para esta dor (provisorio: a regra ainda nao achou fala).\n\n"
    else:
        for x in fr:
            cod = x.get("codigo")
            t = cx.seguro(x.get("frase"), cod, 6) if cod else (x.get("frase") or "")
            o += f"- `{cod}` ({x.get('perfil')}; termo: {x.get('termo')}; origem: {x.get('origem')}): {t}\n"
        o += "\n"
    cods = [x["codigo"] for x in fr if x.get("codigo")]
    if cods:
        o += "## Estagio e funcao de quem fala (Reels das frases)\n" + dist_faceta(cx, "profissional_estagio", cods, "Estagio") + dist_faceta(cx, "profissional_funcao", cods, "Funcao") + "\n"
        o += "## Reels com mais views_z\n" + "\n".join(lista_reels(cx, cods, 6)) + "\n\n"
    o += "Lastro: acervo\\lastro\\gestao-clinica\\dores.jsonl. " + "Ligacao com polo, discussao e 'o que ninguem disse' nao existe nos dados.\n"
    return o + "\n" + RESSALVA + "\n"


def pag_dor_indice(cx):
    rows = cx.db.execute("select id,nome,versao,campos from dor order by id").fetchall()
    o = cab("dores", "Dores", f"total: {len(rows)}\n")
    for i, n, v, c in rows:
        c = json.loads(c)
        o += f"- {cx.link(stem_de('dor', i), n)} (estado {v}; {c.get('n_reels')} Reels; {len(c.get('frases') or [])} frases)\n"
    return o + "\n" + RESSALVA + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--amostra", type=int, default=0)
    ap.add_argument("--so", default="", help="so estes tipos (ex.: dor,dor_indice)")
    a = ap.parse_args()
    cx = Ctx()
    P = pools(cx)
    ordem = ["discussao", "obra", "perfil", "formato", "lente", "efeitos", "dor_indice", "dor"]
    if a.so:
        ordem = [t for t in ordem if t in a.so.split(",")]
    itens = []
    if a.amostra:
        pos = {t: 0 for t in ordem}
        while len(itens) < a.amostra:
            vazio = True
            for t in ordem:
                if len(itens) >= a.amostra:
                    break
                if pos[t] < len(P.get(t, [])):
                    itens.append((t, P[t][pos[t]]))
                    pos[t] += 1
                    vazio = False
            if vazio:
                break
    else:
        itens = [(t, x) for t in ordem for x in P.get(t, [])]
    stems = []
    for t, x in itens:
        s = stem_de(t, x[0] if t in ("discussao", "dor") else (x if t in ("perfil", "lente") else ""), x[1] if t == "obra" else "")
        stems.append(s)
        cx.emitidas.add(s)
    # discussoes por perfil (so as emitidas)
    ed = defaultdict(list)
    for t, x in itens:
        if t == "discussao":
            ps = Counter(cx.reels([m["codigo"] for m in x[2]]).get(m["codigo"], ("?",))[0] for m in x[2])
            for p, n in ps.items():
                ed[p].append(f"- {cx.link(stem_de('discussao', x[0]), x[0] + ' ' + x[1]['nome'])} ({n} Reels)")
    cx.extra_disc = {p: "\n".join(v) for p, v in ed.items()}
    os.makedirs(a.saida, exist_ok=True)
    for (t, x), s in zip(itens, stems):
        if t == "discussao":
            txt = pag_discussao(cx, *x)
        elif t == "obra":
            txt = pag_obra(cx, *x)
        elif t == "perfil":
            txt = pag_perfil(cx, x)
        elif t == "formato":
            txt = pag_formato(cx)
        elif t == "dor":
            txt = pag_dor(cx, *x)
        elif t == "dor_indice":
            txt = pag_dor_indice(cx)
        elif t == "lente":
            txt = pag_lente(cx, x)
        else:
            txt = pag_efeitos(cx)
        with open(os.path.join(a.saida, s + ".md"), "w", encoding="utf8", newline="\n") as f:
            f.write(txt)
        print(t, s)
    print("paginas:", len(itens))


if __name__ == "__main__":
    main()

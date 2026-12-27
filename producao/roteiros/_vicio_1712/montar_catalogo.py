# -*- coding: utf-8 -*-
"""Monta o catálogo das dimensões da estrutura a partir do acervo de Reels (17/12/2026).

Uso: python -X utf8 montar_catalogo.py
Lê (só leitura): acervo.sqlite, vocabulario_v2.json, DECISAO_MOLDES_IA.md.
Grava: CATALOGO_ESTRUTURA.json (o sortear.py lê) e CATALOGO_ESTRUTURA.md (para ler), nesta pasta.
Cada valor: nome, como funciona, quantos Reels do acervo têm, 1 Reel de exemplo (código, visualizações, trecho).
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import json, os, re, sqlite3
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
BANCO = _os.path.normpath(_BASE + "/referencias_reels/acervo/acervo.sqlite")
VOCAB = _os.path.normpath(_BASE + "/referencias_reels/acervo/registro/vocabulario_v2.json")
MOLDES = _os.path.normpath(_BASE + "/referencias_reels/moldes_biblioteca/m6/DECISAO_MOLDES_IA.md")

c = sqlite3.connect("file:%s?mode=ro" % BANCO, uri=True)
voc = json.load(open(VOCAB, encoding="utf-8"))["facetas"]
views = dict(c.execute("select codigo, coalesce(visualizacoes,0) from reel"))
gancho_ficha = dict(c.execute("select codigo, gancho from ficha_livre where gancho is not null and gancho != ''"))


def define(faceta, slug):
    for v in voc.get(faceta, {}).get("valores", []):
        if v.get("slug") == slug:
            return v.get("define", "")
    return ""


def norm(v):
    return (v or "").strip().replace(" ", "_")


def facet_vals(faceta):
    """codigo -> lista de valores (corrente)."""
    d = defaultdict(list)
    for cod, val in c.execute("select codigo, valor from valor where faceta=? and corrente=1", (faceta,)):
        if val and val not in ("None", "nao_se_aplica", "nenhum"):
            d[cod].append(norm(val))
    return d


def exemplo(codigos, trecho_de=None):
    if not codigos:
        return {}
    cod = max(codigos, key=lambda k: views.get(k, 0))
    t = (trecho_de or {}).get(cod) or gancho_ficha.get(cod) or ""
    return {"codigo": cod, "visualizacoes": views.get(cod, 0), "trecho": t[:160]}


def dimensao_de_faceta(faceta, defs_extra=None, pula=()):
    d = facet_vals(faceta)
    por_valor = defaultdict(set)
    for cod, vs in d.items():
        for v in vs:
            por_valor[v].add(cod)
    out = {}
    for v, cods in sorted(por_valor.items(), key=lambda x: -len(x[1])):
        if v in pula or len(cods) < 5:
            continue
        out[v] = {"como_funciona": (defs_extra or {}).get(v) or define(faceta, v), "reels": len(cods), "exemplo": exemplo(cods)}
    return out


cat = {"_fonte": "acervo.sqlite (valor, peca, ficha_livre), vocabulario_v2.json, DECISAO_MOLDES_IA.md", "dimensoes": {}}

# 1. molde (39 tipos da biblioteca m6; peso pelo veredito provisório da IA)
moldes = {}
for l in open(MOLDES, encoding="utf-8"):
    m = re.match(r"^\| (.+?) \((\w+)\) \| (entra|talvez|não entra) \| (.*?) \| (.*?) \|", l)
    if m:
        moldes[m.group(2)] = {"nome": m.group(1), "veredito_ia": m.group(3), "como_funciona": m.group(1) + ". Linha: " + m.group(4), "por_que": m.group(5)[:200]}
cat["dimensoes"]["molde"] = moldes

# 2. gancho (gancho_tipo_v1 + formas da fala que ele não tem)
DEF_G = {
    "afirmacao_forte": "Abre com uma afirmação forte ou absurda que o vídeo leva a sério.",
    "pergunta": "Abre com uma pergunta que quem assiste quer ver respondida.",
    "referencia": "Abre por uma obra, autor, frase famosa ou fato de fora (filme, livro, notícia).",
    "dentro_da_cena": "Abre no meio de uma cena em andamento, sem apresentação.",
    "promessa": "Abre prometendo o que a pessoa vai ganhar ou entender até o fim.",
    "ordem_alerta": "Abre com uma ordem ou um alerta (pare, cuidado, se você faz isso...).",
    "identificacao": "Abre descrevendo uma situação em que quem assiste se reconhece.",
    "confissao": "Abre com uma confissão de quem fala (eu já fiz, eu errei).",
    "lista_prometida": "Abre anunciando uma lista contada (3 sinais, 5 coisas).",
    "citacao": "Abre com uma citação dita em voz alta.",
}
g = dimensao_de_faceta("gancho_tipo_v1", DEF_G)
for v, bloco in dimensao_de_faceta("gancho_fala_forma", DEF_G).items():
    if v in ("confissao", "lista_prometida", "citacao"):
        g[v] = bloco
cat["dimensoes"]["gancho"] = g

# 3. progressão (faceta estrutura)
DEF_P = {
    "ideia_unica": "Uma ideia só, explicada e aprofundada do começo ao fim.",
    "lista": "Itens contados um depois do outro.",
    "comparacao": "Dois lados postos frente a frente (debate, antes e depois, X contra Y).",
    "narrativa": "Uma história contada em ordem, e a ideia sai dela.",
    "circular": "Termina onde começou: a abertura volta relida no fim.",
    "pergunta_e_resposta": "Uma cadeia de perguntas, cada resposta abrindo a próxima.",
}
p = dimensao_de_faceta("estrutura", DEF_P)
cat["dimensoes"]["progressao"] = p

# 4 a 6 e 8. pelas peças tipadas (419 Reels): onde entra o exemplo, número de blocos, virada, voz
pecas = defaultdict(list)
for cod, ordem, tipo, func, texto in c.execute("select codigo, ordem, tipo, funcao, texto from peca where corrente=1 and tipo!='livre_pct' order by codigo, ordem"):
    pecas[cod].append((tipo, func, texto or ""))
EXE = {"CASO", "EXEM", "CENA", "RELATO", "ENCEN"}
dims = {"exemplo_onde": defaultdict(set), "blocos": defaultdict(set), "virada": defaultdict(set), "voz": defaultdict(set), "fecho": defaultdict(set)}
trecho_fecho = {}
for cod, ps in pecas.items():
    n = len(ps)
    pos = [i for i, x in enumerate(ps) if x[0] in EXE]
    if not pos:
        eo = "sem_exemplo"
    elif len(pos) >= 3:
        eo = "espalhado"
    elif pos[0] <= 1:
        eo = "abertura"
    elif pos[0] >= n - 2:
        eo = "fim"
    else:
        eo = "meio"
    dims["exemplo_onde"][eo].add(cod)
    dims["blocos"]["3_ou_menos" if n <= 3 else "4_a_5" if n <= 5 else "6_a_7" if n <= 7 else "8_ou_mais"].add(cod)
    vr = [i for i, x in enumerate(ps) if x[0] == "VIRA"]
    if not vr:
        vi = "sem_virada"
    else:
        f = vr[0] / max(n - 1, 1)
        vi = "virada_na_abertura" if f < 0.25 else "virada_no_meio" if f < 0.7 else "virada_no_fim"
    dims["virada"][vi].add(cod)
    tipos = {x[0] for x in ps}
    vz = "encenacao_dialogo" if "ENCEN" in tipos else "primeira_pessoa" if "RELATO" in tipos else "terceira_pessoa_caso" if "CASO" in tipos else "voz_do_autor" if "CIT" in tipos else "segunda_pessoa"
    dims["voz"][vz].add(cod)
    fe = [x for x in ps if x[1] == "fechar"] or [ps[-1]]
    t = fe[-1][2].strip()
    trecho_fecho[cod] = t
    tl = t.lower()
    if re.search(r"(comenta|salva|segue|siga|compartilh|manda pra|link|inscrev|clica|me conta|conta aqui)", tl):
        k = "chamada"
    elif re.search(r"(próximo vídeo|proximo video|parte 2|continua)", tl):
        k = "promessa_de_continuacao"
    elif t.endswith("?"):
        k = "pergunta_ao_espectador"
    elif t and t[-1] not in ".!?\"”'":
        k = "laco_frase_aberta"
    elif re.search(r"[\"“].{8,}[\"”]", t):
        k = "citacao_final"
    elif re.search(r"^(então,? )?(da próxima vez|repara|faz|experimenta|tenta|pergunta|observa|olha|presta)", tl):
        k = "instrucao_pratica"
    elif fe[-1][0] == "REFL":
        k = "reflexao_aberta"
    elif len(t.split()) <= 14:
        k = "aforismo"
    else:
        k = "sintese_explicada"
    dims["fecho"][k].add(cod)

DEF = {
    "exemplo_onde": {"abertura": "O exemplo abre o vídeo ou vem logo depois do gancho.", "meio": "O exemplo entra no meio, depois da tese ou do problema.", "fim": "O exemplo vem no fim, como prova ou virada.", "espalhado": "Vários exemplos curtos ao longo do vídeo.", "sem_exemplo": "Sem exemplo: a ideia anda por argumento, dado ou citação."},
    "blocos": {"3_ou_menos": "3 blocos ou menos.", "4_a_5": "4 ou 5 blocos.", "6_a_7": "6 ou 7 blocos.", "8_ou_mais": "8 blocos ou mais."},
    "virada": {"sem_virada": "Sem virada: a ideia cresce em linha reta.", "virada_na_abertura": "A virada vem cedo (revelação no começo).", "virada_no_meio": "A virada vem no meio e muda a leitura do que veio antes.", "virada_no_fim": "A virada vem no fim e muda tudo de uma vez."},
    "voz": {"segunda_pessoa": "Fala com quem assiste (você).", "terceira_pessoa_caso": "Conta o caso de outra pessoa, em terceira pessoa.", "primeira_pessoa": "Quem fala conta de si (relato).", "encenacao_dialogo": "Cena encenada, com falas de personagens.", "voz_do_autor": "A citação do autor conduz o vídeo."},
    "fecho": {"chamada": "Termina pedindo uma ação (comenta, salva, manda).", "promessa_de_continuacao": "Termina prometendo a continuação.", "pergunta_ao_espectador": "Termina com uma pergunta a quem assiste.", "laco_frase_aberta": "Última frase aberta, que emenda na primeira (laço).", "citacao_final": "Termina com uma citação.", "instrucao_pratica": "Termina com um gesto prático (da próxima vez, repara...).", "reflexao_aberta": "Termina numa reflexão que deixa a questão aberta.", "aforismo": "Termina com uma frase curta de efeito.", "sintese_explicada": "Termina resumindo a ideia numa frase explicada."},
}
for dim in ("exemplo_onde", "blocos", "virada", "voz", "fecho"):
    out = {}
    for v, cods in sorted(dims[dim].items(), key=lambda x: -len(x[1])):
        out[v] = {"como_funciona": DEF[dim].get(v, ""), "reels": len(cods), "exemplo": exemplo(cods, trecho_fecho if dim == "fecho" else None)}
    cat["dimensoes"][dim] = out

# 7, 9. tom e mecanismo de atenção (facetas)
cat["dimensoes"]["tom"] = dimensao_de_faceta("tom")
cat["dimensoes"]["mecanismo"] = dimensao_de_faceta("mecanismo_de_atencao", pula=("fofura",))

# 10. ritmo (palavras por segundo do Reel)
rit = defaultdict(set)
for cod, pal, dur in c.execute("select codigo, palavras, duracao_s from reel where palavras > 20 and duracao_s > 5"):
    wps = pal / dur
    rit["lento" if wps < 2.3 else "medio" if wps < 3.0 else "rapido"].add(cod)
DEF_R = {"lento": "Menos de 2,3 palavras por segundo: pausas e frases que respiram.", "medio": "De 2,3 a 3 palavras por segundo.", "rapido": "Mais de 3 palavras por segundo: frases curtas em sequência."}
cat["dimensoes"]["ritmo"] = {v: {"como_funciona": DEF_R[v], "reels": len(cs), "exemplo": exemplo(cs)} for v, cs in rit.items()}

json.dump(cat, open(os.path.join(AQUI, "CATALOGO_ESTRUTURA.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(AQUI, "CATALOGO_ESTRUTURA.md"), "w", encoding="utf-8") as o:
    o.write("# Catálogo das dimensões da estrutura (tirado do acervo de Reels, 17/12/2026)\n\nGerado por `montar_catalogo.py`; o `sortear.py` lê o JSON. Contagem = Reels do acervo com o valor.\n")
    for dim, vals in cat["dimensoes"].items():
        o.write("\n## %s (%d valores)\n\n" % (dim, len(vals)))
        for v, b in vals.items():
            if dim == "molde":
                o.write("- **%s** (%s): %s\n" % (v, b["veredito_ia"], b["como_funciona"]))
            else:
                e = b.get("exemplo") or {}
                o.write("- **%s** (%d Reels): %s Ex.: `%s` (%s views) \"%s\"\n" % (v, b["reels"], b["como_funciona"], e.get("codigo", ""), e.get("visualizacoes", ""), (e.get("trecho", "") or "").replace("\n", " ")[:120]))
print("dimensoes:", {d: len(v) for d, v in cat["dimensoes"].items()})

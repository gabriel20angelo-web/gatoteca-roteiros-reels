# -*- coding: utf-8 -*-
"""caminhos_qualidade.py (17/12/2026, OS_CAMINHOS_QUALIDADE): conferencia por script e ficha de revisao dos roteiros do caminhos.py.
Nenhuma IA julga o roteiro: so script (0 token). A 1a revisao e dele.

  conferir --pasta <entrega> [--lente gatoteca] [--limiar N] [--sem-vetores]
        camada 1: VERDADE (citacao contra a origem), COPIA (conferir_copia), NOVIDADE (sentido x vizinhos batidos e Reels do acervo),
        COSTURA (fio, partes, abertura x fecho), FORMA (duracao, aspas retas, publico PD). Grava conferencia.json, um bloco no
        ENTREGA.txt e (se faltar) a FICHA_REVISAO.md. Codigo 1 se houver BARRA.
  ficha --pasta <entrega>             gera (ou refaz, com .bak) a FICHA_REVISAO.md
  nota --pasta <entrega> novo=N verdade=N junta=N prende=N manda=N [--obs "..."]
        grava uma linha em maquina\\caminhos_vereditos.tsv (so registro: o gosto dele NAO muda o sorteio)
  espelho                             relatorio de concentracao do gosto dele e dos caminhos escolhidos (aviso acima de 25%)
  baixar --id N --arquivo x.txt --titulo T --autor A --chaves "regex1;regex2" --lingua en
        baixa texto de dominio publico do Project Gutenberg para acervo\\lastro\\gatoteca\\obras e registra em indice.json
  simular-gosto [--n 50]              aceite: notas 5 num tipo nao mudam 50 sorteios; a exploracao aparece em todos

Funcoes para o caminhos.py importar (depois que o regente fechar): garantir_exploracao(sel, ids, rec, ja_no_roteiro, rng) e
peso_gosto(tipo) (DESLIGADO: sempre 1.0; PESO_DO_GOSTO = 0).
Marcas que a costura deve pôr no roteiro_final.md, logo abaixo do titulo de cada parte (opcionais; sem elas vale o caminho.json):
    Serve ao fio: F1, F2        (leve e media: "unico")
    Liga com: parte 2
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse
import collections
import csv
import datetime
import difflib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata

MAQ = _os.path.normpath(_BASE + "/referencias_reels/maquina")
SCRIPTS = os.path.join(MAQ, "scripts")
ACERVO_SCRIPTS = _os.path.normpath(_BASE + "/referencias_reels/acervo/scripts")
VAGAS = r"C:\Users\gabri\ferramentas_producao\memoria_vagas"
OBRAS = _os.path.normpath(_BASE + "/referencias_reels/acervo/lastro/gatoteca/obras")
TMP = _os.path.normpath(_BASE + "/_trabalho_tmp")
VEREDITOS = os.environ.get("CAMINHOS_VEREDITOS") or os.path.join(MAQ, "caminhos_vereditos.tsv")
USADOS = os.environ.get("CAMINHOS_USADOS") or os.path.join(MAQ, "caminhos_usados.tsv")
ESPELHO = os.path.join(MAQ, "espelho_gosto.md")
CONF_RESP = r"C:\Users\gabri\_PASSADAS_CONCEITO_HEURISTICA\navegacao\conferir_resposta.py"
CONF_PD = r"C:\Users\gabri\transcricoes-allos\_processamento\navegacao\conferir_pd.py"
PYTHON = _sys.executable
HOJE = datetime.date.today().isoformat()

PESO_DO_GOSTO = 0.0          # palavra dele 17/12 noite: o gosto nunca vira peso. Nao mudar sem ele mandar, consciente.
TETO_PCT = 25.0
JANELA = 30
SIM_OBRA = 0.90              # semelhanca minima da citacao com o texto de origem
LIMIAR_NOVIDADE = 0.90       # sentido (cosseno e5) acima do qual o roteiro "diz quase o mesmo" que um vizinho batido ou Reel; mesmo corte do caminhos.py (CORTE_PADRAO), confirmado na prova (ver relatorio)
LIMIAR_NOVIDADE_PALAVRAS = 0.40   # sem vetores: Jaccard das palavras de conteudo
PAL_MAX = 515
NOTAS = ("novo", "verdade", "junta", "prende", "manda")
PERGUNTAS = {"novo": "E novo? (diz algo que os outros psicologos e os meus roteiros ainda nao disseram)",
             "verdade": "E verdade? (o que e dito como fato e citacao esta certo e com fonte)",
             "junta": "As partes se juntam? (vira um roteiro so, abertura e fecho se respondem)",
             "prende": "Prende? (eu continuaria vendo)",
             "manda": "Da vontade de mandar para alguem?"}

STOP = set("""para como mais mas porque pelo pela pelos pelas uma umas uns esse essa esses essas isso aquilo aquele aquela esta este estes
estas seu sua seus suas dele dela deles delas quando onde quem qual quais entre sobre sendo ainda depois antes sempre nunca tudo todo toda todos
todas nada algo alguem outro outra outros outras mesmo mesma assim tambem apenas foram fazer feito tinha tinham havia vamos pode podem deve devem
cada ate desde contra sobre numa numa pelo isto aqui ali onde porem pois entao entre fica ficou ficam muito muita muitos muitas pouco poucos""".split())
PT_W = set("que de nao uma para com os um do da em se mas por foi era ele ela dele seu sua mais ja ao dos das nos".split())
EN_W = set("the of and to in that is was he his it for with not you had her him they have be on at by this but from".split())


# ------------------------------------------------------------------ utilidades
def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn")


def norm(s):
    """minusculas, sem acento, aspas e apostrofos unificados, so letras e digitos separados por espaco."""
    s = (s or "").replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    s = sem_acento(s).lower().replace("'", "")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def ler_json(p, padrao=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return padrao


def ler_txt(p):
    try:
        with open(p, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return None


def bak(p):
    """copia para <nome>.bak-AAAA-MM-DD (uma vez por dia) antes de sobrescrever."""
    if os.path.isfile(p):
        b = "%s.bak-%s" % (p, HOJE)
        if not os.path.exists(b):
            shutil.copy2(p, b)


def gravar(p, texto):
    bak(p)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)


def um_espaco(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def cortar(s, n):
    s = um_espaco(s)
    return s if len(s) <= n else s[:n - 3] + "..."


def palavras_conteudo(s):
    return {b for b in (norm(w) for w in re.findall(r"[^\W\d_]{5,}", s or "")) if b and b not in STOP}


def radicais(s, k=5):
    return {w[:k] for w in palavras_conteudo(s)}


def lingua(s):
    ws = norm(s).split()
    p, e = sum(1 for w in ws if w in PT_W), sum(1 for w in ws if w in EN_W)
    return "pt" if p > e else "en" if e > p else "?"


def importar(nome, pasta=SCRIPTS):
    if pasta not in sys.path:
        sys.path.insert(0, pasta)
    return __import__(nome)


class VagaOpcional:
    """vaga de memoria para o modelo de vetores (mesmo molde do caminhos.py)."""
    def __init__(self, rotulo):
        self.rotulo, self.v = rotulo, None

    def __enter__(self):
        try:
            if VAGAS not in sys.path:
                sys.path.insert(0, VAGAS)
            import vaga
            self.v = vaga.Vaga(tipo="whisper", rotulo=self.rotulo)
            self.v.__enter__()
        except Exception as ex:
            print("AVISO: sem vaga.py (%s); seguindo sem vaga" % ex)
            self.v = None
        return self

    def __exit__(self, *x):
        if self.v:
            self.v.__exit__(*x)


def ram_livre_gb():
    try:
        import psutil
        return psutil.virtual_memory().available / 2 ** 30
    except Exception:
        return 99.0


# ------------------------------------------------------------------ entrega
RX_PARTE = re.compile(r"^#{1,4}\s*Parte\s+(\d+)\b[.:\-\u2013]?\s*(.*)$", re.I)
RX_MARCA_FIO = re.compile(r"^\s*(?:Serve ao fio|Fios?)\s*:\s*(.+)$", re.I)
RX_MARCA_LIGA = re.compile(r"^\s*Liga(?: com)?\s*:\s*(.+)$", re.I)
RX_FONTES = re.compile(r"^\s*Fontes\s*:\s*(.*)$", re.I)
RX_TESE = re.compile(r"^\s*\**Tese\**\s*:\s*\**\s*(.+?)\s*$", re.I)
RX_MARCA_PROVA = re.compile(r"^\s*Prova da tese\s*:\s*(.+)$", re.I)
RX_MARCA_MOV = re.compile(r"^\s*Movimento\s*:\s*(.+)$", re.I)
RX_MARCA_CORTADA = re.compile(r"^\s*Cortada\s*:\s*(.*)$", re.I)
RX_CONTRA = re.compile(r"^\s*\**Contra o qu[e\u00ea]\**\s*:\s*\**\s*(.+?)\s*$", re.I)
RX_OUTRO_TITULO = re.compile(r"^#{1,4}\s+\S")
RX_FRASE = re.compile(r"(?<=[.;])\s+(?=[A-Z\[\"(])")
RX_ASPAS = re.compile(r'"([^"\n]+)"')


class ListaPartes(list):
    """lista de partes; .tese e a linha "Tese: ..." do documento (antes da 1a parte), ou ""."""
    tese = ""
    contra = ""


def parse_md(texto):
    partes, cur, modo = ListaPartes(), None, "fala"
    for l in (texto or "").splitlines():
        m = RX_PARTE.match(l)
        if m:
            tit = m.group(2).strip()
            mc = re.search(r"\(caminho\s+(\d+)\)\s*$", tit, re.I)
            cur = {"n": int(m.group(1)), "titulo": tit, "caminho": int(mc.group(1)) if mc else None,
                   "fala": [], "fontes": [], "marcas": {}}
            partes.append(cur)
            modo = "fala"
        elif cur is None:
            mt = RX_TESE.match(l)
            if mt and not partes and not partes.tese:
                partes.tese = mt.group(1).strip()
            mc2 = RX_CONTRA.match(l)
            if mc2 and not partes and not partes.contra:
                partes.contra = mc2.group(1).strip()
            continue
        elif RX_OUTRO_TITULO.match(l):   # "## Notas da costura" etc.: encerra a parte
            cur = None
        elif RX_FONTES.match(l):
            modo = "fontes"
            resto = RX_FONTES.match(l).group(1).strip()
            if resto:   # "Fontes: ..." em paragrafo corrido: cada frase vira um item
                cur["fontes"] += [x.strip() for x in RX_FRASE.split(resto) if x.strip()]
        elif RX_MARCA_MOV.match(l) and modo == "fala":
            cur["marcas"]["movimento"] = RX_MARCA_MOV.match(l).group(1).strip()
        elif RX_MARCA_CORTADA.match(l) and modo == "fala":
            cur["marcas"]["cortada"] = RX_MARCA_CORTADA.match(l).group(1).strip() or "sem motivo"
        elif RX_MARCA_PROVA.match(l) and modo == "fala":
            cur["marcas"]["prova"] = RX_MARCA_PROVA.match(l).group(1).strip()
        elif RX_MARCA_FIO.match(l) and modo == "fala":
            cur["marcas"]["fio"] = RX_MARCA_FIO.match(l).group(1).strip()
        elif RX_MARCA_LIGA.match(l) and modo == "fala":
            cur["marcas"]["liga"] = RX_MARCA_LIGA.match(l).group(1).strip()
        elif modo == "fontes":
            if re.match(r"^\s*[-*]\s+", l):
                cur["fontes"].append(re.sub(r"^\s*[-*]\s+", "", l).strip())
            elif l.strip() and cur["fontes"]:
                cur["fontes"][-1] += " " + l.strip()
        else:
            cur["fala"].append(l)
    for p in partes:
        p["fala_txt"] = "\n".join(x for x in (y.strip() for y in p["fala"]) if x)
    return partes


def carregar_entrega(pasta):
    e = {"pasta": pasta}
    e["md"] = ler_txt(os.path.join(pasta, "roteiro_final.md")) or ""
    e["txt"] = ler_txt(os.path.join(pasta, "roteiro_final.txt"))
    e["fio_md"] = ler_txt(os.path.join(pasta, "fio.md")) or ""
    td = os.path.join(pasta, "trabalho_tese")
    cam_t = ler_json(os.path.join(td, "caminho.json")) or {}
    e["modo_tese"] = bool(cam_t.get("modo_tese"))
    e["esqueleto"] = (ler_json(os.path.join(td, "esqueleto.json")) or ler_json(os.path.join(pasta, "esqueleto.json")) or {}) if e["modo_tese"] else {}
    if e["modo_tese"]:
        cam = cam_t
        e["partes_json"] = ler_json(os.path.join(td, "partes.json")) or []
    else:
        cam = ler_json(os.path.join(pasta, "trabalho", "caminho.json")) or ler_json(os.path.join(pasta, "caminho.json")) or {}
        e["partes_json"] = ler_json(os.path.join(pasta, "trabalho", "partes.json")) or ler_json(os.path.join(pasta, "partes.json")) or []
    e["cam"] = cam
    e["partes"] = parse_md(e["md"])
    e["tese_md"] = e["partes"].tese
    e["contra_md"] = e["partes"].contra
    e["tese"] = " ".join(str(cam.get("tese") or e["esqueleto"].get("tese") or "").split())
    if e["txt"] is None:
        e["txt"] = "\n\n".join(p["fala_txt"] for p in e["partes"])
    fios = cam.get("fios")
    if fios:
        e["fios"] = [{"id": f.get("id"), "fio": f.get("fio", "")} for f in fios]
    else:
        e["fios"] = [{"id": "unico", "fio": cam.get("fio") or ""}]
    e["densidade"] = cam.get("densidade") or "media"
    return e


def nome_roteiro(pasta):
    base = _os.path.normpath(_BASE + "/producao/roteiros")
    p = os.path.abspath(pasta)
    return os.path.relpath(p, base).replace("\\", "/") if p.lower().startswith(base.lower()) else os.path.basename(p)


# ------------------------------------------------------------------ resultado
class Camada:
    def __init__(self, nome):
        self.nome, self.barras, self.avisos, self.ok, self.medidas = nome, [], [], [], {}

    def barra(self, m):
        self.barras.append(m)

    def aviso(self, m):
        self.avisos.append(m)

    def bom(self, m):
        self.ok.append(m)

    def dado(self):
        return {"barra": bool(self.barras), "barras": self.barras, "avisos": self.avisos, "ok_n": len(self.ok), "ok": self.ok, "medidas": self.medidas}


# ------------------------------------------------------------------ VERDADE
class Obra:
    def __init__(self, entrada, pasta=OBRAS):
        self.e = entrada
        t = ler_txt(os.path.join(pasta, entrada["arquivo"])) or ""
        self.w = norm(t).split()
        self.joined = " " + " ".join(self.w) + " "
        self.pos = collections.defaultdict(list)
        for i, x in enumerate(self.w):
            self.pos[x].append(i)

    def melhor(self, quote):
        """(semelhanca 0..1, trecho achado); a citacao com reticencias vale pelo pior pedaco."""
        pedacos = [p for p in re.split(r"\s*(?:\.\.\.|\u2026|\[\.\.\.\]|\[\u2026\])\s*", quote) if len(norm(p).split()) >= 3]
        if not pedacos:
            return None, ""
        pior = (2.0, "")
        for p in pedacos:
            r = self._um(p)
            if r[0] < pior[0]:
                pior = r
        return pior

    def _um(self, q):
        qw = norm(q).split()
        n = len(qw)
        qs = " ".join(qw)
        if " " + qs + " " in self.joined:
            return 1.0, qs
        raros = sorted({x for x in qw if x in self.pos}, key=lambda x: len(self.pos[x]))[:4]
        starts = set()
        for x in raros:
            offs = [i for i, y in enumerate(qw) if y == x][:2]
            for p in self.pos[x][:60]:
                for o in offs:
                    for d in (-2, -1, 0, 1, 2):
                        starts.add(p - o + d)
        melhor = (0.0, "")
        for s in starts:
            if s < 0:
                continue
            jan = " ".join(self.w[s:s + n])
            sm = difflib.SequenceMatcher(None, qs, jan, autojunk=False)
            if sm.real_quick_ratio() < melhor[0] or sm.quick_ratio() < melhor[0]:
                continue
            r = sm.ratio()
            if r > melhor[0]:
                melhor = (r, jan)
        return melhor


def carregar_obras():
    idx = ler_json(os.path.join(OBRAS, "indice.json"), []) or []
    return [e for e in idx if os.path.isfile(os.path.join(OBRAS, e.get("arquivo", "")))]


def obras_do_texto(texto, indice):
    t = sem_acento(texto).lower()
    out = []
    for e in indice:
        for rx in e.get("chaves", []):
            if re.search(rx, t):
                out.append(e)
                break
    return out


def rodar_externo(cmd, timeout=240):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as ex:
        return 99, "nao rodou: %s" % ex


def conferir_externo(script, bullet, publico=False):
    """passa o item de fontes (citacao + locus) pelo conferidor do vault; devolve (barras, avisos, saida)."""
    os.makedirs(TMP, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8", dir=TMP) as t:
        t.write(bullet + "\n")
        nome = t.name
    try:
        cmd = [PYTHON, "-I", "-X", "utf8", script, nome] + (["--publico"] if publico else [])
        cod, saida = rodar_externo(cmd)
    finally:
        try:
            os.unlink(nome)
        except Exception:
            pass
    linhas = [l.strip() for l in saida.splitlines() if l.strip()]
    graves = [l for l in linhas if "\u26d4" in l]
    leves = [l for l in linhas if "\u26a0" in l]
    return cod, graves, leves, saida


RX_JUNG = re.compile(r"\bjung\b|\boc \d|\bcw \d|collected works", re.I)
RX_PD = re.compile(r"pr[aá]tica deliberada|\bacervo-\d|\balan-\d|\bPD\b", re.I)
RX_PROPRIO = re.compile(r"leitura nossa|nossa leitura|passo nosso|e nosso|ponte|interpretacao nossa|leitura propria|nao (?:e|de) (?:de )?jung|nao e citacao")
RX_ANO = re.compile(r"\b(1[2-9]\d\d|20[0-2]\d)\b")


def conferir_verdade(e, indice):
    c = Camada("verdade")
    obras = {}
    fio_n = norm(e["fio_md"] + " " + " ".join(f["fio"] for f in e["fios"]))
    todas_fontes = " ".join(" ".join(p["fontes"]) for p in e["partes"])
    if not e["partes"]:
        c.aviso("roteiro_final.md sem '## Parte N': verdade conferida so pelo .txt, sem fontes por parte")
    if not indice:
        c.aviso("pasta de obras vazia (acervo\\lastro\\gatoteca\\obras): citacao de livro nao conferivel por script")

    def obra(entrada):
        k = entrada["arquivo"]
        if k not in obras:
            obras[k] = Obra(entrada)
        return obras[k]

    for p in e["partes"]:
        tag = "parte %d" % p["n"]
        entradas_parte = []
        quotes_fonte = []   # (quote, bullet)
        for b in p["fontes"]:
            for e_ in obras_do_texto(b, indice):
                if e_ not in entradas_parte:
                    entradas_parte.append(e_)
            for q in RX_ASPAS.findall(b):
                if len(norm(q).split()) >= 3:
                    quotes_fonte.append((q, b))
        # 1. cada aspa da seção de fontes contra a origem
        for q, b in quotes_fonte:
            ent = obras_do_texto(b, indice)
            lq = lingua(q)
            if RX_PROPRIO.search(sem_acento(b).lower()) and not ent:
                c.aviso("%s: aspas declaradas nas fontes como leitura propria (nao citacao): \"%s\"" % (tag, cortar(q, 70)))
                continue
            if ent:
                en = ent[0]
                if lq not in ("?", en.get("lingua")):
                    c.aviso("%s: citacao em %s e a obra guardada esta em %s (traducao, nao conferivel por script): \"%s\"" % (tag, lq, en.get("lingua"), cortar(q, 70)))
                    continue
                r, achado = obra(en).melhor(q)
                if r is None:
                    continue
                if r >= SIM_OBRA:
                    c.bom("%s: \"%s\" confere com %s (%.2f)" % (tag, cortar(q, 50), en["titulo"], r))
                elif lq == "?":
                    c.aviso("%s: citacao curta de idioma incerto nao bate com %s (%.2f); pode ser traducao: \"%s\"" % (tag, en["titulo"], r, cortar(q, 70)))
                else:
                    c.barra("%s: citacao NAO confere com %s (semelhanca %.2f, minimo %.2f): \"%s\" | achado mais proximo: \"%s\"" %
                            (tag, en["titulo"], r, SIM_OBRA, cortar(q, 90), cortar(achado, 90)))
            elif RX_JUNG.search(b):
                cod, graves, leves, saida = conferir_externo(CONF_RESP, '"%s" (%s)' % (q, b))
                if cod == 99:
                    c.aviso("%s: conferir_resposta.py nao rodou: %s" % (tag, cortar(saida, 120)))
                elif cod != 0 or graves:
                    c.barra("%s: Jung, conferir_resposta.py barrou: %s | %s" % (tag, cortar(q, 70), cortar(" ; ".join(graves) or saida[-200:], 200)))
                else:
                    c.bom("%s: Jung confere \"%s\"" % (tag, cortar(q, 50)))
                    for l in leves[:2]:
                        c.aviso("%s: Jung: %s" % (tag, cortar(l, 160)))
            elif RX_PD.search(b):
                cod, graves, leves, saida = conferir_externo(CONF_PD, '"%s" (%s)' % (q, b), publico=True)
                if cod == 99:
                    c.aviso("%s: conferir_pd.py nao rodou: %s" % (tag, cortar(saida, 120)))
                elif cod != 0 or graves:
                    c.barra("%s: Pratica deliberada, conferir_pd.py barrou: %s | %s" % (tag, cortar(q, 70), cortar(" ; ".join(graves) or saida[-200:], 200)))
                else:
                    c.bom("%s: PD confere \"%s\"" % (tag, cortar(q, 50)))
                    for l in leves[:2]:
                        c.aviso("%s: PD: %s" % (tag, cortar(l, 160)))
            else:
                c.aviso("%s: nao conferivel por script (fonte fora dos acervos e sem texto de origem guardado): \"%s\"" % (tag, cortar(q, 70)))
        # 2. cada aspa da fala
        for q in RX_ASPAS.findall(p["fala_txt"]):
            nq = norm(q).split()
            if len(nq) < 3 or norm(q) in fio_n:
                continue
            lq = lingua(q)
            if lq == "?":
                lq = "pt"   # a fala dos roteiros e em portugues; citacao curta sem palavra de ligacao conta como portugues
            achou = False
            for qf, _b in quotes_fonte:   # repetida na seção de fontes: la ela e conferida
                if norm(q) and (norm(q) in norm(qf) or difflib.SequenceMatcher(None, norm(q), norm(qf)).ratio() >= SIM_OBRA):
                    achou = True
                    break
            if achou:
                continue
            mesmas = [x for x in entradas_parte if x.get("lingua") == lq]
            if mesmas:
                best = max((obra(x).melhor(q) for x in mesmas), key=lambda t: (t[0] if t[0] is not None else -1))
                if best[0] is not None and best[0] >= SIM_OBRA:
                    c.bom("%s: fala \"%s\" confere (%.2f)" % (tag, cortar(q, 50), best[0]))
                    continue
                c.barra("%s: citacao da fala NAO confere com a obra (semelhanca %.2f): \"%s\"" % (tag, best[0] or 0, cortar(q, 90)))
                continue
            if lq == "pt" and (quotes_fonte or entradas_parte):
                c.aviso("%s: fala traz traducao entre aspas (nao conferivel por script; o original esta nas fontes): \"%s\"" % (tag, cortar(q, 70)))
            elif len(nq) >= 6 and not p["fontes"]:
                c.barra("%s: citacao de %d palavras sem fonte na secao de fontes (D5): \"%s\"" % (tag, len(nq), cortar(q, 90)))
            else:
                c.aviso("%s: aspas na fala sem origem conferivel por script: \"%s\"" % (tag, cortar(q, 70)))
        # 3. anos da fala que nao aparecem em nenhuma fonte
        for ano in sorted(set(RX_ANO.findall(p["fala_txt"]))):
            if ano not in todas_fontes and ano not in e["fio_md"]:
                c.aviso("%s: o ano %s esta na fala mas em nenhuma fonte" % (tag, ano))
    c.medidas = {"citacoes_conferidas_ok": len(c.ok), "obras_guardadas": len(indice)}
    return c


# ------------------------------------------------------------------ CÓPIA
def conferir_copia(e):
    c = Camada("copia")
    try:
        cc = importar("conferir_copia")
        r = cc.conferir(e["txt"], None, cc.carregar_corpus())
    except Exception as ex:
        c.aviso("conferir_copia.py nao rodou: %s" % cortar(ex, 200))
        return c
    c.medidas = {k: r.get(k) for k in ("maior_sequencia", "contencao_5gramas", "gancho_contencao", "reel_mais_proximo", "reel_maior_sequencia")}
    if r.get("barra") == "sim":
        c.barra("copia de Reel: %s (mais proximo: %s)" % ("; ".join(r.get("motivos") or []), r.get("reel_mais_proximo")))
    else:
        c.bom("sem copia (maior sequencia %s, contencao %s)" % (r.get("maior_sequencia"), r.get("contencao_5gramas")))
    return c


# ------------------------------------------------------------------ NOVIDADE
def linhas_batidas(pasta):
    """linhas dos vizinhos_parte_N*.md marcadas BATIDO? (o texto depois do cabecalho)."""
    out = []
    trab = os.path.join(pasta, "trabalho")
    if not os.path.isdir(trab):
        return out
    for nome in sorted(os.listdir(trab)):
        if not (nome.startswith("vizinhos_parte_") and nome.endswith(".md")):
            continue
        for l in (ler_txt(os.path.join(trab, nome)) or "").splitlines():
            if "BATIDO?" in l:
                m = re.match(r"-\s*\[(\w+)\]\s*(\S+)", l)
                resto = l.split("BATIDO?", 1)[1]
                out.append({"arq": nome, "id": (m.group(2) if m else "?"), "texto": cortar(resto.strip(" |"), 700)})
    return out


def jaccard(a, b):
    x, y = palavras_conteudo(a), palavras_conteudo(b)
    return len(x & y) / float(len(x | y)) if x and y else 0.0


def conferir_novidade(e, limiar, com_vetor):
    c = Camada("novidade")
    consultas = [("roteiro", e["txt"])] + [("parte %d" % p["n"], p["fala_txt"]) for p in e["partes"] if p["fala_txt"]]
    batidas = linhas_batidas(e["pasta"])
    c.medidas = {"limiar": limiar, "modo": "sentido" if com_vetor else "palavras em comum", "batidos_n": len(batidas)}
    if com_vetor and ram_livre_gb() < 2.5:
        c.aviso("RAM livre %.1f GB < 2,5: novidade por sobreposicao de palavras, nao por sentido" % ram_livre_gb())
        com_vetor = False
        c.medidas["modo"] = "palavras em comum"
    if not com_vetor:
        limiar = LIMIAR_NOVIDADE_PALAVRAS
        c.medidas["limiar"] = limiar
        c.aviso("sem vetores: novidade medida por sobreposicao de palavras (limiar %.2f), mais grosseira que o sentido" % limiar)
    achar = importar("achar", ACERVO_SCRIPTS)
    res = []
    rl = None
    if com_vetor:
        try:
            rl = importar("regua_lib")
            esc = rl.escolha() or {}
            if rl.carregar("ficha") is None or not esc.get("novidade"):
                rl = None
            else:
                limiar = float(esc["novidade"]["limiar_centrado"])
                c.medidas["limiar"] = limiar
                c.medidas["modo"] = "sentido centrado (regua)"
        except Exception:
            rl = None
    try:
        with VagaOpcional("vetores conferir novidade") if com_vetor else _Nada():
            va = importar("vetores_acervo", ACERVO_SCRIPTS) if com_vetor else None
            if com_vetor and batidas:
                q = va.codifica([cortar(t, 1500) for _, t in consultas], "query: ", threads=3)
                m = va.codifica([b["texto"] for b in batidas], "passage: ", threads=3)
                sims_b = q @ m.T
            else:
                sims_b = None
            for i, (nome, txt) in enumerate(consultas):
                if rl is not None:   # regua: cosseno centrado da consulta contra a tese de cada Reel; corte = percentil 99,99 dos pares ao acaso
                    vq, _ = rl.ranking(" ".join(txt.split()[:120]), va)
                    br = rl._cache["ultimo_bruto"]["cruz"]
                    cod_t, s_t = max(br.items(), key=lambda kv: kv[1])
                    top = {"sim": float(s_t), "reel": "%s/%s" % (rl._cache["perfil"].get(cod_t), cod_t), "tese": "(ficha)"}
                    bb = None
                    if sims_b is not None:
                        Tc = rl.carregar("ficha")
                        qq = rl.aplicar(q[i], Tc)
                        for j, b in enumerate(batidas):
                            s2 = float(rl.aplicar(m[j], Tc) @ qq)
                            if bb is None or s2 > bb["sim"]:
                                bb = {"sim": s2, "id": b["id"], "arq": b["arq"]}
                    res.append({"alvo": nome, "reel": top, "batido": bb})
                    continue
                r = achar.buscar("teses", " ".join(txt.split()[:120]), {"sentido": com_vetor, "max_por_perfil": 1, "limite": 5, "teste": True}, registrar=False)
                top = None
                for l in r["linhas"][:5]:
                    t = um_espaco(" ".join(str(l.get(k) or "") for k in ("tese", "crenca_contestada")))
                    s = l.get("sim") if com_vetor else jaccard(txt, t)
                    if s is None:
                        s = jaccard(txt, t)
                    if top is None or s > top["sim"]:
                        top = {"sim": float(s), "reel": "%s/%s" % (l.get("perfil"), l.get("codigo")), "tese": cortar(t, 120)}
                bb = None
                for j, b in enumerate(batidas):
                    s = float(sims_b[i][j]) if sims_b is not None else jaccard(txt, b["texto"])
                    if bb is None or s > bb["sim"]:
                        bb = {"sim": s, "id": b["id"], "arq": b["arq"]}
                res.append({"alvo": nome, "reel": top, "batido": bb})
    except Exception as ex:
        c.aviso("novidade nao rodou: %s" % cortar(ex, 200))
        return c
    c.medidas["por_alvo"] = res
    maxr = max([x["reel"]["sim"] for x in res if x["reel"]] or [0])
    maxb = max([x["batido"]["sim"] for x in res if x["batido"]] or [0])
    c.medidas["maior_sim_reel"] = round(maxr, 3)
    c.medidas["maior_sim_batido"] = round(maxb, 3)
    for x in res:
        for chave, rot in (("reel", "Reel do acervo"), ("batido", "vizinho batido")):
            d = x.get(chave)
            if d and d["sim"] >= limiar:
                c.barra("obvio: %s diz quase o mesmo que %s %s (sentido %.3f >= %.2f)" %
                        (x["alvo"], rot, d.get("reel") or d.get("id"), d["sim"], limiar))
    if not c.barras:
        c.bom("nada acima do limiar (Reel %.3f, batido %.3f)" % (maxr, maxb))
    return c


class _Nada:
    def __enter__(self):
        return self

    def __exit__(self, *x):
        pass


# ------------------------------------------------------------------ LARGURA (CRITICA_DESIGN_TESE s7): medida, nao barra
LIMITE_FONTES = 5


def chave_fonte_q(f):
    t = norm(f)
    m = re.search(r"codigo ([a-z0-9]{6,})", t)
    if m:
        return m.group(1)
    t = norm(re.split(r"[(;]", f)[0])
    return t[:60]


RX_FONTE_EXT = re.compile(r"(\b1[0-9]{3}\b|\b20[0-3][0-9]\b|\u00a7|reel|vault|c\u00f3digo|\bcw\d|@)", re.I)
RX_NAO_FONTE = re.compile(r"^\s*(frase|\u00e2ngulo|angulo|exemplo|fecho|nota)", re.I)


def e_fonte_externa(f):
    """so conta como fonte a linha que aponta uma fonte de fora (ano, par\u00e1grafo, Reel, vault, CW); frase inventada, \u00e2ngulo e nota de trabalho nao."""
    return bool(RX_FONTE_EXT.search(f)) and not RX_NAO_FONTE.match(f) and "tirado" not in f.lower()


def medir_largura(e):
    """fontes distintas (linhas Fontes: do .md), nomes proprios e obras na fala, citacoes entre aspas (3+ palavras) e anos."""
    vistas = {}
    for p in e["partes"]:
        for f in p["fontes"]:
            k = chave_fonte_q(f)
            if k and e_fonte_externa(f):
                vistas.setdefault(k, f)
    fala = "\n".join(p["fala_txt"] for p in e["partes"])
    proprios = set()
    for frase in re.split(r"(?<=[.!?])\s+|\n+", fala):
        for w in re.findall(r"\b[A-Z\u00c0-\u00dd][a-z\u00e0-\u00ff]{2,}\b", " ".join(frase.split()[1:])):
            proprios.add(w)
    try:
        obras = [o.get("titulo") or o.get("arquivo") for o in obras_do_texto(fala, carregar_obras())]
    except Exception:
        obras = []
    citacoes = [q for q in RX_ASPAS.findall(fala) if len(norm(q).split()) >= 3]
    anos = sorted(set(re.findall(r"\b(1[0-9]{3}|20[0-3][0-9])\b", fala)))
    return {"fontes": len(vistas), "nomes_proprios": len(proprios), "obras": len(obras), "citacoes": len(citacoes), "anos": len(anos),
            "alvo_fontes": LIMITE_FONTES, "lista_fontes": [cortar(v, 80) for v in vistas.values()]}


def aviso_largura(c, e):
    lg = medir_largura(e)
    c.medidas["largura"] = lg
    if lg["fontes"] > LIMITE_FONTES:
        c.aviso("largura: %d fontes distintas (alvo de Reel de 3 minutos: ate %d); %d nomes proprios, %d obras, %d citacoes, %d anos" % (
            lg["fontes"], LIMITE_FONTES, lg["nomes_proprios"], lg["obras"], lg["citacoes"], lg["anos"]))


def mov_de(m):
    n = norm(m or "")
    for ini, nome in (("abertura", "abertura"), ("fecho", "fecho"), ("razao a", "razao_a"), ("razao b", "razao_b"), ("objecao", "objecao")):
        if n.startswith(ini):
            return nome
    return None


def conferir_costura_tese(e, c):
    """modo tese: as partes se casam com o esqueleto pela marca Movimento (nao pelo partes.json)."""
    esq, partes, cam = e["esqueleto"], e["partes"], e["cam"]
    tese = e.get("tese") or " ".join((e.get("tese_md") or "").split())
    c.medidas = {"densidade": "densa", "modo_tese": True, "tese": tese, "partes": [str(p["n"]) for p in partes], "movimentos": {}, "prova": {}}
    if not esq:
        c.barra("modo tese sem esqueleto.json (rode: caminhos.py teses --sortear)")
    if not tese:
        c.barra("densa sem tese: o roteiro defende o qu\u00ea? (trabalho_tese\\caminho.json com \"tese\" e a linha \"Tese:\" no roteiro_final.md)")
    elif tese.endswith("?"):
        c.barra("a tese termina em pergunta: a tese \u00e9 UMA afirma\u00e7\u00e3o")
    elif e.get("tese") and e.get("tese_md") and norm(e["tese"]).strip(" .") != norm(e["tese_md"]).strip(" ."):
        c.aviso("a tese do caminho.json difere da linha Tese: do .md (vale a do caminho.json)")
    vistos, ativas = [], []
    for p in partes:
        tag = "parte %d" % p["n"]
        if "cortada" in p["marcas"]:
            c.aviso("%s: bloco da partida cortado (Cortada: %s)" % (tag, cortar(p["marcas"]["cortada"], 80)))
            continue
        mv_txt = p["marcas"].get("movimento")
        if not mv_txt:
            c.barra("%s: sem a marca Movimento (abertura, Raz\u00e3o A, Raz\u00e3o B, Obje\u00e7\u00e3o ou fecho)" % tag)
            continue
        mv = mov_de(mv_txt)
        if mv is None or (mv in ("razao_a", "razao_b", "objecao") and esq and not esq.get(mv)):
            c.barra("%s: Movimento fora do esqueleto (\"%s\")" % (tag, cortar(mv_txt, 40)))
            continue
        vistos.append(mv)
        ativas.append((p, mv))
        c.medidas["movimentos"][str(p["n"])] = mv
        c.medidas["prova"][str(p["n"])] = p["marcas"].get("prova", "")
        if mv in ("razao_a", "razao_b", "objecao") and not p["marcas"].get("prova"):
            c.barra("parte %d: n\u00e3o diz como prova a tese (ponto paralelo?)" % p["n"])
    for mv in ("razao_a", "razao_b", "objecao"):
        if esq and esq.get(mv) and mv not in vistos:
            c.aviso("o esqueleto tem %s e o roteiro nao a traz" % mv.replace("_", " "))
    # um so distante no roteiro
    dist = [n for n, v in (cam.get("escolhas") or {}).items() if v.get("distante")]
    c.medidas["distantes"] = dist
    if len(dist) > 1:
        c.barra("mais de 1 caminho distante no roteiro (%d: partes %s); no modo tese s\u00f3 1" % (len(dist), ", ".join(dist)))
    elif len(dist) == 1 and esq.get("distante_movimento"):
        mv_d = (cam.get("movimentos") or {}).get(dist[0])
        if mv_d and norm(mv_d) != norm(esq["distante_movimento"]):
            c.aviso("o caminho distante esta em %s, mas o sorteio pediu %s" % (mv_d, esq["distante_movimento"]))
    # tese na abertura e no fecho: so aviso (o fecho mostra a tese em a\u00e7\u00e3o, n\u00e3o a repete)
    if tese and ativas:
        rt = radicais(tese)
        fe = sorted(radicais(ativas[-1][0]["fala_txt"]) & rt)
        ab = sorted(radicais(ativas[0][0]["fala_txt"]) & rt)
        c.medidas["tese_fecho"], c.medidas["tese_abertura"] = fe, ab
        if len(ativas) > 1 and not fe:
            c.aviso("o fecho n\u00e3o usa nenhuma palavra-chave da tese (aviso; o fecho mostra a tese em a\u00e7\u00e3o)")
        if len(ativas) > 1 and not ab:
            c.aviso("a abertura n\u00e3o usa nenhuma palavra-chave da tese (aviso)")
        # coesao fraca: a parte tem palavra em comum com a tese ou com a razao do seu movimento
        for p, mv in ativas:
            razao = esq.get(mv) or {}
            rad = rt | radicais(" ".join(str(razao.get(k) or "") for k in ("conceito", "angulo", "texto")))
            if mv not in ("abertura", "fecho") and rad and not (radicais(p["fala_txt"]) & rad):
                c.aviso("parte %d (%s): nenhuma palavra em comum com a tese nem com a raz\u00e3o do movimento (coes\u00e3o fraca)" % (p["n"], mv))
    aviso_largura(c, e)
    if not c.barras:
        c.bom("costura (modo tese): %d partes casadas pelo Movimento: %s" % (len(ativas), ", ".join(vistos)))
    return c


# ------------------------------------------------------------------ COSTURA
def conferir_costura(e):
    c = Camada("costura")
    cam, partes = e["cam"], e["partes"]
    esc = cam.get("escolhas") or {}
    ncam = cam.get("caminhos") or {}
    dens = e["densidade"]
    fios = e["fios"]
    ids = [f["id"] for f in fios]
    if not partes:
        c.barra("roteiro_final.md sem partes ('## Parte N'): a costura nao tem o que conferir")
        return c
    if e.get("modo_tese"):
        return conferir_costura_tese(e, c)
    esperadas = [str(p.get("n")) for p in e["partes_json"]] if e["partes_json"] else sorted(esc, key=int)
    nums = [str(p["n"]) for p in partes]
    for n in esperadas:
        if n not in nums:
            c.barra("a parte %s do caminho.json nao aparece no roteiro final" % n)
    for n in nums:
        if esperadas and n not in esperadas:
            c.aviso("a parte %s do roteiro final nao existe em partes.json (parte juntada ou nova pela costura)" % n)
    c.medidas = {"densidade": dens, "fios": ids, "partes": nums}
    todas = [p["fala_txt"] for p in partes]
    for i, p in enumerate(partes):
        tag = "parte %d" % p["n"]
        eesc = esc.get(str(p["n"]))
        marca_fio = p["marcas"].get("fio")
        marca_liga = p["marcas"].get("liga")
        # FIO a que serve
        serve = []
        if marca_fio:
            if re.search(r"\b(nenhum|nada|solto|n/?a)\b", marca_fio, re.I):
                c.barra("%s: marcada como sem fio (\"%s\"): fio solto" % (tag, cortar(marca_fio, 60)))
                continue
            serve = [x for x in ids if re.search(r"\b%s\b" % re.escape(x), marca_fio, re.I)]
            if ids != ["unico"] and not serve:
                c.barra("%s: marca \"Serve ao fio\" nao cita nenhum fio conhecido (%s): fio solto" % (tag, ", ".join(ids)))
                continue
            if ids == ["unico"]:
                serve = ["unico"]
        elif eesc:
            serve = eesc.get("fios") or (["unico"] if ids == ["unico"] else [])
        if not serve and not marca_fio:
            if not eesc:
                c.barra("%s: sem caminho escolhido no caminho.json e sem marca de fio: fio solto" % tag)
                continue
            c.barra("%s: o caminho escolhido nao declara a que fio serve: fio solto" % tag)
            continue
        if ids != ["unico"] and len(serve) < 2:
            c.barra("%s: densa exige que a parte ligue ao menos 2 fios (declara %s)" % (tag, serve or "nenhum"))
        if eesc and ids != ["unico"] and marca_fio and eesc.get("fios") and set(serve) != set(eesc["fios"]):
            c.aviso("%s: a marca do .md (%s) difere do caminho.json (%s)" % (tag, ",".join(serve), ",".join(eesc["fios"])))
        # o fio aparece no texto? palavra-chave (radical de 5 letras) do fio na fala, ou o motivo do caminho
        rad_fio = set()
        for f in fios:
            if f["id"] in serve or serve == ["unico"]:
                rad_fio |= radicais(f["fio"])
        if rad_fio and not (radicais(p["fala_txt"]) & rad_fio):
            outras = [j for j, t in enumerate(todas) if j != i]
            viz = set()
            for j in (i - 1, i + 1):
                if 0 <= j < len(todas):
                    viz |= radicais(todas[j])
            if not (radicais(p["fala_txt"]) & viz):
                c.barra("%s: nenhuma palavra do fio e nenhuma palavra em comum com as partes vizinhas na fala: fio solto" % tag)
                continue
            c.aviso("%s: a fala nao usa palavra do fio (serve ao fio so pelo caminho escolhido)" % tag)
        # LIGA com a parte anterior
        if i > 0:
            liga_ok = False
            if marca_liga:
                mm = re.findall(r"\d+", marca_liga)
                if mm and any(m in nums and m != str(p["n"]) for m in mm):
                    liga_ok = True
                else:
                    c.barra("%s: marca \"Liga com\" nao aponta para parte existente (\"%s\")" % (tag, cortar(marca_liga, 50)))
                    continue
            else:
                cp = ler_txt(os.path.join(e["pasta"], "caminhos_parte_%d.md" % p["n"])) or ""
                k = (eesc or {}).get("caminho")
                bloco = ""
                if k:
                    mb = re.search(r"^##\s*%d\.\s.*?(?=^##\s*\d+\.\s|\Z)" % int(k), cp, re.S | re.M)
                    bloco = mb.group(0) if mb else ""
                if re.search(r"(como serve e liga|liga[^\n]{0,40}(parte|antes|anterior))", bloco, re.I):
                    liga_ok = True
                elif radicais(p["fala_txt"]) & radicais(todas[i - 1]) and len(radicais(p["fala_txt"]) & radicais(todas[i - 1])) >= 1:
                    liga_ok = True
                    c.aviso("%s: sem marca \"Liga com\"; ligacao so por palavra em comum com a parte anterior" % tag)
            if not liga_ok:
                c.barra("%s: nao se liga a nenhuma parte anterior (sem marca, sem texto de ligacao no caminhos_parte_%d.md, sem palavra em comum): parte solta" % (tag, p["n"]))
    # densa: 1 distante por parte
    if dens == "densa":
        if len(ids) > 2:
            c.aviso("densa com %d fios: em Reel de 3 minutos valem no maximo 2 (3 fios pedem video longo)" % len(ids))
        for n in nums:
            dist = [k for k, v in (ncam.get(n) or {}).items() if v.get("distante")]
            if ncam and len(dist) != 1:
                c.barra("parte %s: densa exige exatamente 1 caminho distante (achei %d)" % (n, len(dist)))
        for f in fios:
            rf = radicais(f["fio"])
            ate = len(radicais(partes[-1]["fala_txt"]) & rf)
            if ate < 2:
                c.barra("fio %s: o fecho cita %d palavra(s)-chave do fio (minimo 2): fio nao fechado" % (f["id"], ate))
    # TESE (18/12, OS_EPICO_TESE): a densa defende UMA tese
    if dens == "densa":
        tese_c, tese_m = e.get("tese") or "", " ".join((e.get("tese_md") or "").split())
        tese = tese_c or tese_m
        c.medidas["tese"] = tese
        c.medidas["prova"] = {str(p["n"]): p["marcas"].get("prova", "") for p in partes}
        if not tese:
            c.barra("densa sem tese: o roteiro defende o qu\u00ea? (caminho.json com \"tese\" e a linha \"Tese:\" no roteiro_final.md)")
        else:
            if tese_c and tese_m and norm(tese_c).strip(" .") != norm(tese_m).strip(" ."):
                c.aviso("a tese do caminho.json difere da linha Tese: do .md (vale a do caminho.json)")
            if tese.endswith("?"):
                c.barra("a tese termina em pergunta: a tese \u00e9 UMA afirma\u00e7\u00e3o")
            for p in partes:
                if not p["marcas"].get("prova"):
                    c.barra("parte %d: n\u00e3o diz como prova a tese (ponto paralelo?)" % p["n"])
            rt = radicais(tese)
            comum_fecho = sorted(radicais(partes[-1]["fala_txt"]) & rt)
            comum_ab = sorted(radicais(partes[0]["fala_txt"]) & rt)
            c.medidas["tese_fecho"] = comum_fecho
            c.medidas["tese_abertura"] = comum_ab
            if len(partes) > 1 and len(comum_fecho) < 2:
                c.barra("o fecho n\u00e3o afirma a tese (%d palavra(s)-chave da tese no fecho; m\u00ednimo 2)" % len(comum_fecho))
            if len(partes) > 1 and not comum_ab:
                c.barra("a abertura n\u00e3o promete a tese (nenhuma palavra-chave da tese na abertura)")
        aviso_largura(c, e)
    # ABERTURA x FECHO: palavras-chave do fio nos dois
    rad_todos = set()
    for f in fios:
        rad_todos |= radicais(f["fio"])
    ab, fe = radicais(partes[0]["fala_txt"]) & rad_todos, radicais(partes[-1]["fala_txt"]) & rad_todos
    comuns = ab & fe
    c.medidas["abertura_fio"] = sorted(ab)
    c.medidas["fecho_fio"] = sorted(fe)
    c.medidas["comuns"] = sorted(comuns)
    if len(partes) > 1:
        if not ab:
            c.barra("a abertura nao cita nenhuma palavra-chave do fio")
        if not fe:
            c.barra("o fecho nao cita nenhuma palavra-chave do fio")
        if ab and fe and not comuns:
            c.barra("abertura (%s) e fecho (%s) nao partilham palavra-chave do fio: o fecho nao fecha o que a abertura abre" % (", ".join(sorted(ab)), ", ".join(sorted(fe))))
        elif len(comuns) < 2:
            c.aviso("abertura e fecho partilham so %d palavra(s)-chave do fio (%s)" % (len(comuns), ", ".join(sorted(comuns))))
    if not c.barras:
        c.bom("costura: %d partes, todas com fio e ligacao; abertura e fecho dividem %s" % (len(partes), ", ".join(sorted(comuns)) or "nada"))
    return c


# ------------------------------------------------------------------ FORMA
def conferir_forma(e, lente):
    c = Camada("forma")
    n = len(e["txt"].split())
    teto_pal, modo = PAL_MAX, "barra"
    cr = None
    try:
        cr = importar("conferir_roteiro")
        cfg = cr.cfg_lente(lente)
        if cfg.get("teto_duracao_s"):
            teto_pal = int(round(cfg["teto_duracao_s"] * cr.PAL_S))
            modo = cfg.get("teto_modo") or "barra"
    except Exception as ex:
        c.aviso("lente %s: conferir_roteiro/lente_lib nao carregou (%s); teto %d palavras" % (lente, cortar(ex, 100), PAL_MAX))
    c.medidas = {"palavras": n, "teto_palavras": teto_pal, "lente": lente}
    if n > teto_pal:
        (c.barra if modo == "barra" else c.aviso)("%d palavras passam do teto de %d (%.0f s a 170 por minuto)" % (n, teto_pal, n / 2.86))
    else:
        c.bom("%d palavras, teto %d" % (n, teto_pal))
    if cr is not None:
        f = {"id": "caminhos_qualidade", "blocos": [{"ordem": i + 1, "b": "FALA", "texto": t.strip()} for i, t in enumerate(re.split(r"\n\s*\n", e["txt"])) if t.strip()],
             "fontes": []}
        barras, avisos = [], []
        for nome, fn in (("aspas", lambda: cr.checar_aspas(f, barras)),
                         ("publico PD", lambda: cr.checar_pd(f, barras, avisos) if cr.cfg_lente(lente).get("publico_pd") else None),
                         ("fecho da lente", lambda: cr.checar_rot4(f, lente, barras)),
                         ("norma", lambda: cr.checar_norma(f, lente, barras, avisos))):
            try:
                fn()
            except Exception as ex:
                c.aviso("checagem %s nao rodou: %s" % (nome, cortar(ex, 140)))
        for b in barras:
            c.barra("%s: %s" % (b.get("tipo"), b.get("msg")))
        for a in avisos:
            c.aviso("%s: %s" % (a.get("tipo"), a.get("msg")))
        if not barras:
            c.bom("aspas retas, publico PD e fecho da lente sem barra (conferir_roteiro, modo sem_vicios)")
    return c


# ------------------------------------------------------------------ conferir
def lente_da(e, a):
    if a.lente:
        return a.lente
    m = re.search(r"\((\w[\w-]*),? modo", e["md"][:400])
    return (m.group(1).lower() if m else "gatoteca")


def bloco_entrega(res):
    L = ["=== CONFERENCIA POR SCRIPT (caminhos_qualidade.py, %s) ===" % res["data"],
         "Resultado: %s. Nenhuma IA leu o roteiro; so script. A 1a revisao e dele (FICHA_REVISAO.md)." % ("BARRADO" if res["barra"] else "passou (so avisos, se houver)")]
    for nome in ("verdade", "copia", "novidade", "costura", "forma"):
        d = res["camadas"].get(nome)
        if not d:
            continue
        L.append("- %s: %s (%d barra, %d aviso, %d ok)" % (nome.upper(), "BARRA" if d["barra"] else "ok", len(d["barras"]), len(d["avisos"]), d["ok_n"]))
        for b in d["barras"][:8]:
            L.append("    BARRA: " + cortar(b, 300))
        for a in d["avisos"][:6]:
            L.append("    aviso: " + cortar(a, 220))
        if len(d["avisos"]) > 6:
            L.append("    (+%d avisos em conferencia.json)" % (len(d["avisos"]) - 6))
    nv = res["camadas"].get("novidade", {}).get("medidas", {})
    if nv:
        L.append("Novidade: modo %s, limiar %s, maior sentido com Reel %s e com vizinho batido %s (limiar provisorio, calibrado na prova)." %
                 (nv.get("modo"), nv.get("limiar"), nv.get("maior_sim_reel"), nv.get("maior_sim_batido")))
    L.append("=== FIM DA CONFERENCIA ===")
    return "\n".join(L)


def gravar_bloco_entrega(pasta, bloco):
    p = os.path.join(pasta, "ENTREGA.txt")
    atual = ler_txt(p)
    rx = re.compile(r"=== CONFERENCIA POR SCRIPT.*?=== FIM DA CONFERENCIA ===\n?", re.S)
    if atual is None:
        gravar(p, bloco + "\n")
    elif rx.search(atual):
        gravar(p, rx.sub(lambda m: bloco + "\n", atual))
    else:
        gravar(p, atual.rstrip("\n") + "\n\n" + bloco + "\n")


def cmd_conferir(a):
    pasta = os.path.abspath(a.pasta)
    if not os.path.isdir(pasta):
        sys.exit("pasta nao existe: %s" % pasta)
    e = carregar_entrega(pasta)
    if not e["md"] and not e["txt"]:
        sys.exit("sem roteiro_final.md nem .txt em %s" % pasta)
    lente = lente_da(e, a)
    t0 = time.time()
    indice = carregar_obras()
    cam = {}
    cam["verdade"] = conferir_verdade(e, indice)
    cam["copia"] = conferir_copia(e)
    cam["novidade"] = conferir_novidade(e, a.limiar, not a.sem_vetores)
    cam["costura"] = conferir_costura(e)
    cam["forma"] = conferir_forma(e, lente)
    barra = any(c.barras for c in cam.values())
    res = {"data": HOJE, "pasta": pasta, "roteiro": nome_roteiro(pasta), "densidade": e["densidade"], "lente": lente, "barra": barra,
           "camadas": {k: v.dado() for k, v in cam.items()}, "tempo_s": round(time.time() - t0, 1)}
    with open(os.path.join(pasta, "conferencia.json"), "w", encoding="utf-8") as f:
        bak(os.path.join(pasta, "conferencia.json"))
        json.dump(res, f, ensure_ascii=False, indent=1)
    gravar_bloco_entrega(pasta, bloco_entrega(res))
    if not os.path.isfile(os.path.join(pasta, "FICHA_REVISAO.md")):
        gerar_ficha(pasta, res)
    print("conferir %s (%s, lente %s): %s em %.0f s" % (res["roteiro"], e["densidade"], lente, "BARRADO" if barra else "PASSOU", res["tempo_s"]))
    for nome, c in cam.items():
        print("  %-9s %s  barras=%d avisos=%d ok=%d" % (nome, "BARRA" if c.barras else "ok   ", len(c.barras), len(c.avisos), len(c.ok)))
        for b in c.barras[:5]:
            print("      BARRA: " + cortar(b, 230))
    return 1 if barra else 0


# ------------------------------------------------------------------ ficha e nota
def gerar_ficha(pasta, res=None):
    e = carregar_entrega(pasta)
    res = res or ler_json(os.path.join(pasta, "conferencia.json")) or {}
    L = ["# Ficha de revisao: %s (%s)" % (nome_roteiro(pasta), e["densidade"]),
         "",
         "Roteiro: roteiro_final.txt (a fala) e roteiro_final.md (a fala com as fontes). Ninguem alem de voce revisou: so script conferiu.",
         "Conferencia por script: %s." % ("nao rodada ainda (rode: caminhos_qualidade.py conferir --pasta ...)" if not res else
                                          ("BARRADO, ver conferencia.json" if res.get("barra") else "passou, ver os avisos em conferencia.json")),
         "",
         "Responda de 1 (nada) a 5 (muito), com uma linha livre se quiser:",
         ""]
    if e["densidade"] == "densa":   # ele le primeiro o que o roteiro afirma
        tese = e.get("tese") or e.get("tese_md") or "(SEM TESE: o roteiro nao diz o que defende)"
        T = ["Tese: %s" % tese]
        esq = e.get("esqueleto") or {}
        if e.get("modo_tese"):
            T.append("Contra o qu\u00ea: %s" % (esq.get("contra_o_que") or e.get("contra_md") or "(n\u00e3o dito)"))
            if esq.get("freio"):
                T.append("ATEN\u00c7\u00c3O: freio %s (menos de 2 teses aguentaram o veto; sem sorteio)" % esq["freio"])
            T.append("Esqueleto (distante, um s\u00f3 no roteiro: %s):" % esq.get("distante_movimento"))
            for rot, ch in (("Raz\u00e3o A", "razao_a"), ("Raz\u00e3o B", "razao_b"), ("Obje\u00e7\u00e3o", "objecao")):
                m = esq.get(ch) or {}
                rel = (" | rela\u00e7\u00e3o: %s%s" % (m["relacao"], (" (com " + m["relacao_com"] + ")") if m.get("relacao_com") else "")) if m.get("relacao") else ""
                T.append("  %s: %s | %s | grau %s%s" % (rot, cortar(m.get("conceito") or m.get("angulo") or "(vaga)", 80), cortar(m.get("fonte"), 60), m.get("grau") or "?", rel))
            fora = (esq.get("fora_no_banco") or [])[:8]
            T.append("Fora, no banco: " + ("; ".join(cortar(x, 70) for x in fora) if fora else "(nada)"))
            if esq.get("sobraram"):
                T.append("Candidatas que sobraram (ele pode pedir refaz com uma delas): " + "; ".join("%s: %s" % (x["id"], cortar(x["tese"], 60)) for x in esq["sobraram"]))
        for p in e["partes"]:
            if "cortada" in p["marcas"]:
                T.append("Parte %d: CORTADA (%s)" % (p["n"], cortar(p["marcas"]["cortada"], 70)))
            else:
                T.append("Parte %d%s: %s" % (p["n"], (" (%s)" % p["marcas"]["movimento"]) if p["marcas"].get("movimento") else "", p["marcas"].get("prova") or "(sem a marca Prova da tese)"))
        lg = medir_largura(e)
        T.append("Largura: %d fontes (alvo at\u00e9 %d)%s; %d nomes pr\u00f3prios; %d obras; %d cita\u00e7\u00f5es entre aspas; %d anos." % (
            lg["fontes"], LIMITE_FONTES, " ACIMA DO ALVO" if lg["fontes"] > LIMITE_FONTES else "", lg["nomes_proprios"], lg["obras"], lg["citacoes"], lg["anos"]))
        L[2:2] = T + [""]
    for i, k in enumerate(NOTAS, 1):
        L += ["%d. %s" % (i, PERGUNTAS[k]), "   Nota (1 a 5): ___", "   Em uma linha: ", ""]
    L += ["Para gravar (so registro; a nota NAO muda o sorteio de caminhos):",
          '    python caminhos_qualidade.py nota --pasta "%s" novo=N verdade=N junta=N prende=N manda=N --obs "..."' % pasta, ""]
    gravar(os.path.join(pasta, "FICHA_REVISAO.md"), "\n".join(L))
    print("FICHA_REVISAO.md gravada em %s" % pasta)


def cmd_ficha(a):
    gerar_ficha(os.path.abspath(a.pasta))
    return 0


CAMPOS_VER = ["data", "roteiro", "densidade", "novo", "verdade", "junta", "prende", "manda", "media", "obs", "tipos", "fontes", "conceitos", "views_z"]


def ler_vereditos():
    if not os.path.isfile(VEREDITOS):
        return []
    with open(VEREDITOS, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def cmd_nota(a):
    pasta = os.path.abspath(a.pasta)
    kv = {}
    for x in a.notas:
        if "=" not in x:
            sys.exit("use nome=N (novo, verdade, junta, prende, manda): %r" % x)
        k, v = x.split("=", 1)
        if k not in NOTAS or not v.isdigit() or not 1 <= int(v) <= 5:
            sys.exit("nota invalida %r: nomes %s, valores 1 a 5" % (x, ", ".join(NOTAS)))
        kv[k] = int(v)
    falta = [k for k in NOTAS if k not in kv]
    if falta:
        sys.exit("faltam as notas: %s" % ", ".join(falta))
    e = carregar_entrega(pasta)
    esc = e["cam"].get("escolhas") or {}
    ordem = sorted(esc, key=lambda x: int(x))
    linha = {"data": HOJE, "roteiro": nome_roteiro(pasta), "densidade": e["densidade"], "obs": um_espaco(a.obs).replace("\t", " "),
             "media": "%.2f" % (sum(kv.values()) / 5.0), "views_z": "",
             "tipos": ";".join(str(esc[k].get("tipo", "")) for k in ordem),
             "fontes": ";".join(um_espaco(esc[k].get("fonte", ""))[:60].replace(";", ",") for k in ordem),
             "conceitos": ";".join(um_espaco(esc[k].get("conceito", "")).replace(";", ",") for k in ordem)}
    linha.update({k: str(v) for k, v in kv.items()})
    novo = not os.path.isfile(VEREDITOS)
    with open(VEREDITOS, "a", encoding="utf-8", newline="") as f:
        if novo:
            f.write("\t".join(CAMPOS_VER) + "\n")
        f.write("\t".join(str(linha.get(k, "")).replace("\t", " ") for k in CAMPOS_VER) + "\n")
    n = len(ler_vereditos())
    print("nota gravada (%s): %s, media %s; %d nota(s) no registro %s" % (linha["roteiro"], kv, linha["media"], n, VEREDITOS))
    print("As notas ficam so no registro; nao mudam o sorteio.")
    fch = os.path.join(pasta, "FICHA_REVISAO.md")
    if os.path.isfile(fch):
        with open(fch, "a", encoding="utf-8", newline="\n") as f:
            f.write("\nNota gravada em %s: %s%s\n" % (HOJE, " ".join("%s=%d" % (k, kv[k]) for k in NOTAS), (" | " + linha["obs"]) if linha["obs"] else ""))
    if n % 10 == 0:
        print("%d notas: hora do espelho." % n)
        gerar_espelho(False)
    return 0


# ------------------------------------------------------------------ gosto: peso desligado e exploracao
def peso_gosto(tipo=None, vereditos=None):
    """DESLIGADO por palavra dele (17/12 noite): as notas nunca mudam o sorteio. Le as notas (para o teste mostrar que foram vistas) e devolve 1.0."""
    rows = vereditos if vereditos is not None else ler_vereditos()
    mats = []
    for r in rows:
        if tipo and tipo in (r.get("tipos") or "").split(";") and (r.get("media") or "").replace(".", "", 1).isdigit():
            mats.append(float(r["media"]))
    if not mats or PESO_DO_GOSTO == 0.0:
        return 1.0
    return 1.0 + PESO_DO_GOSTO * (sum(mats) / len(mats) - 3.0) / 2.0   # nunca alcancado: PESO_DO_GOSTO = 0


def tipos_menos_usados(ids, rec):
    cont = collections.Counter((r.get("tipo") or "").strip().lower() for r in rec[-JANELA:])
    cont = {t: cont.get(t.lower(), 0) for t in ids}
    m = min(cont.values())
    return [t for t in ids if cont[t] == m], m


def garantir_exploracao(sel, ids, rec, ja_no_roteiro, rng):
    """garante que ao menos 1 dos tipos sorteados e um tipo nunca escolhido ou o menos escolhido dos ultimos 30 do registro.
    Troca o tipo sorteado mais usado por um dos menos usados (de preferencia ainda nao usado neste roteiro).
    Devolve (novo_sel, info) com info = {"explorado": tipo, "no_lugar_de": tipo, "usos": N} ou None se ja havia."""
    menos, m = tipos_menos_usados(ids, rec)
    sel = list(sel)
    if any(t in menos for t in sel):
        return sel, None
    cand = [t for t in menos if t not in ja_no_roteiro and t not in sel] or [t for t in menos if t not in sel] or menos
    novo = rng.choice(cand)
    cont = collections.Counter((r.get("tipo") or "").strip().lower() for r in rec[-JANELA:])
    i = max(range(len(sel)), key=lambda k: (cont.get(sel[k].lower(), 0), rng.random()))
    velho = sel[i]
    sel[i] = novo
    return sel, {"explorado": novo, "no_lugar_de": velho, "usos_na_janela": m}


def cmd_simular_gosto(a):
    cq = importar("caminhos")
    ids = [t["id"] for t in cq.tipos_catalogo()]

    def rodar(semente, com_notas):
        rng = random.Random(semente)
        reg, saida, expl = [], [], []
        ver = ler_vereditos() if com_notas else []
        for i in range(a.n):
            ja = [] if i % 8 == 0 else ja
            sel = cq.sortear_tipos(rng, ids, reg[-JANELA:], ja, 4)
            # o peso do gosto (desligado) entraria aqui; a prova e que ele vale 1.0 para todos
            ws = [peso_gosto(t, ver) for t in sel]
            assert all(w == 1.0 for w in ws), "o gosto virou peso"
            sel2, info = garantir_exploracao(sel, ids, reg[-JANELA:], ja, rng)
            ja = ja + sel2
            menos, _ = tipos_menos_usados(ids, reg[-JANELA:])
            expl.append(any(t in menos for t in sel2))
            cand = [(t, rng.choice(["acervo", "roteiro", "jung", "pd", "obra"]), "c%d" % rng.randrange(12)) for t in sel2]
            t, f, cn = cq.sorteio_ponderado(rng, cand, [cq.peso_de(reg[-JANELA:], x, y, z) for x, y, z in cand], 1)[0]
            reg.append({"tipo": t, "fonte": f, "conceito": cn})
            saida.append((tuple(sel2), t))
        return saida, expl

    ja = []
    base, expl0 = rodar(a.semente, False)
    # 20 notas 5 num tipo, num arquivo temporario de vereditos
    os.makedirs(TMP, exist_ok=True)
    tmp_ver = os.path.join(TMP, "vereditos_simulacao.tsv")
    alvo = ids[0]
    with open(tmp_ver, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(CAMPOS_VER) + "\n")
        for i in range(20):
            lin = {"data": HOJE, "roteiro": "sim%d" % i, "densidade": "media", "novo": 5, "verdade": 5, "junta": 5, "prende": 5, "manda": 5, "media": "5.00",
                   "obs": "", "tipos": alvo, "fontes": "", "conceitos": "", "views_z": ""}
            f.write("\t".join(str(lin[k]) for k in CAMPOS_VER) + "\n")
    global VEREDITOS
    antigo, VEREDITOS = VEREDITOS, tmp_ver
    try:
        ja = []
        com, expl1 = rodar(a.semente, True)
        w_alvo = peso_gosto(alvo)
    finally:
        VEREDITOS = antigo
    igual = base == com
    cont0 = collections.Counter(t for _, t in base)
    cont1 = collections.Counter(t for _, t in com)
    print("simular-gosto: %d sorteios, semente %d, catalogo %d tipos" % (a.n, a.semente, len(ids)))
    print("  20 notas 5 em %s: peso_gosto(%s) = %.2f; sorteios identicos com e sem as notas: %s" % (alvo, alvo, w_alvo, "SIM" if igual else "NAO"))
    print("  escolhidos sem notas: %s" % dict(cont0.most_common(4)))
    print("  escolhidos com notas: %s" % dict(cont1.most_common(4)))
    print("  exploracao presente em %d de %d sorteios (sem notas) e %d de %d (com notas)" % (sum(expl0), a.n, sum(expl1), a.n))
    ok = igual and w_alvo == 1.0 and all(expl0) and all(expl1)
    print("ACEITE gosto: %s" % ("PASSOU" if ok else "FALHOU"))
    return 0 if ok else 1


# ------------------------------------------------------------------ espelho
def fonte_curta(s):
    s = um_espaco(s).lower()
    s = re.split(r"[,(;]", s)[0].strip()
    return s[:32]


def bloco_pct(titulo, itens, minimo=8):
    n = len(itens)
    L = ["### %s (%d itens)" % (titulo, n)]
    if not n:
        return L + ["(vazio)", ""], []
    avisos = []
    for v, k in collections.Counter(itens).most_common(8):
        pct = 100.0 * k / n
        marca = ""
        if pct > TETO_PCT and n >= minimo:
            marca = "  <-- ACIMA DE %.0f%%" % TETO_PCT
            avisos.append("%s: %r %.0f%%" % (titulo, v, pct))
        L.append("- %-34s %3d  %5.1f%%%s" % (v, k, pct, marca))
    if n < minimo:
        L.append("(amostra pequena: aviso so a partir de %d itens)" % minimo)
    return L + [""], avisos


def gerar_espelho(imprimir=True):
    vs = ler_vereditos()
    L = ["# Espelho: onde o gosto dele e os caminhos escolhidos se concentram (%s)" % HOJE, "",
         "Isto e so relatorio. As notas e o desempenho NUNCA mudam o sorteio sozinhos (peso 0). Se algo mudar, e decisao dele, consciente.", ""]
    avisos = []
    # gosto: caminhos dos roteiros de nota alta
    altas = [r for r in vs if (r.get("media") or "0").replace(".", "", 1).isdigit() and float(r["media"]) >= 4.0]
    L.append("## Gosto dele: %d nota(s) no registro, %d com media 4 ou mais" % (len(vs), len(altas)))
    L.append("")
    for campo, rot, f in (("tipos", "tipo de caminho", lambda x: x), ("fontes", "fonte", fonte_curta), ("conceitos", "conceito", lambda x: x.strip().lower())):
        itens = [f(x) for r in altas for x in (r.get(campo) or "").split(";") if x.strip()]
        b, av = bloco_pct("nas notas altas, %s" % rot, itens)
        L += b
        avisos += av
    for q in NOTAS:   # por pergunta: quem tirou 5
        cinco = [r for r in vs if r.get(q) == "5"]
        itens = [x for r in cinco for x in (r.get("tipos") or "").split(";") if x.strip()]
        if cinco:
            b, av = bloco_pct("nota 5 em '%s', tipo de caminho" % q, itens)
            L += b
            avisos += av
    # desempenho (camada 3), so relatorio
    z = []
    for r in vs:
        try:
            z.append((float(r["views_z"]), r))
        except Exception:
            pass
    L.append("## Desempenho publicado (views_z): %d roteiro(s) com valor" % len(z))
    if z:
        itens = [x for v, r in z if v >= 1.0 for x in (r.get("tipos") or "").split(";") if x.strip()]
        b, av = bloco_pct("nos de views_z >= 1, tipo de caminho", itens)
        L += b
        avisos += av
    else:
        L += ["(ainda vazio: a camada 3 enche depois de publicado)", ""]
    # caminhos escolhidos (registro de usados)
    reg = []
    if os.path.isfile(USADOS):
        with open(USADOS, encoding="utf-8", newline="") as f:
            reg = [r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE) if r.get("status") != "removido"]
    for rot, linhas in (("ultimos %d escolhidos" % JANELA, reg[-JANELA:]), ("todos os escolhidos", reg)):
        L.append("## Caminhos escolhidos: %s (%d)" % (rot, len(linhas)))
        L.append("")
        for campo, f in (("tipo", lambda x: x.strip().lower()), ("fonte", fonte_curta), ("conceito", lambda x: x.strip().lower())):
            b, av = bloco_pct("%s, %s" % (rot, campo), [f(r.get(campo) or "") for r in linhas if (r.get(campo) or "").strip()])
            L += b
            avisos += av
    L.append("## Avisos")
    L += ["- " + x for x in avisos] if avisos else ["- nada acima de %.0f%% (com amostra de 8 ou mais)" % TETO_PCT]
    texto = "\n".join(L) + "\n"
    gravar(ESPELHO, texto)
    if imprimir:
        print(texto)
    else:
        print("espelho gravado em %s (%d aviso(s))" % (ESPELHO, len(avisos)))
    return avisos


def cmd_espelho(a):
    gerar_espelho(True)
    return 0


# ------------------------------------------------------------------ baixar obras
def cmd_baixar(a):
    os.makedirs(OBRAS, exist_ok=True)
    destino = os.path.join(OBRAS, a.arquivo)
    raw = destino.replace(".txt", ".raw.txt")
    if not os.path.isfile(raw) and not os.path.isfile(destino):
        url = "https://www.gutenberg.org/cache/epub/%d/pg%d.txt" % (a.id, a.id)
        cod, saida = rodar_externo(["curl", "-s", "-L", "-m", "90", "-o", raw, url], 120)
        if cod != 0 or not os.path.isfile(raw):
            sys.exit("falhou o download: %s" % saida[:200])
    if os.path.isfile(raw):
        t = ler_txt(raw) or ""
        m1 = re.search(r"\*\*\* START OF .*?\*\*\*", t)
        m2 = re.search(r"\*\*\* END OF ", t)
        t = t[m1.end():m2.start()] if m1 and m2 else t
        gravar(destino, t.strip() + "\n")
    idx_p = os.path.join(OBRAS, "indice.json")
    idx = [x for x in (ler_json(idx_p, []) or []) if x.get("arquivo") != a.arquivo]
    idx.append({"arquivo": a.arquivo, "titulo": a.titulo, "autor": a.autor, "chaves": [x for x in a.chaves.split(";") if x], "lingua": a.lingua,
                "fonte": "Project Gutenberg #%d (dominio publico)" % a.id, "data": HOJE})
    gravar(idx_p, json.dumps(idx, ensure_ascii=False, indent=1))
    print("obra %s registrada (%d palavras)" % (a.titulo, len((ler_txt(destino) or "").split())))
    return 0


# ------------------------------------------------------------------ banco de caminhos (OS secao 4)
BANCO = _os.path.normpath(_BASE + "/producao/roteiros/_banco_caminhos")
BANCO_J = os.path.join(BANCO, "caminhos.jsonl")
LACUNAS_J = os.path.join(BANCO, "lacunas.jsonl")
BANCO_VET = os.path.join(BANCO, "vetores")
BANCO_IDEIAS = _os.path.normpath(_BASE + "/producao/roteiros/_banco_ideias_reels/BANCO_IDEIAS.md")
RX_NEG_LACUNA = re.compile(r"\b(nenhum|nenhuma|ninguem|nao (?:fala|fal|trata|traz|cita|usa|ha|tem)|os vizinhos (?:nao|so)|sem vizinho)\b", re.I)


def ler_jsonl(p):
    out = []
    if os.path.isfile(p):
        with open(p, encoding="utf-8") as f:
            for l in f:
                l = l.strip()
                if l:
                    try:
                        out.append(json.loads(l))
                    except Exception:
                        pass
    return out


def gravar_jsonl(p, linhas):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    bak(p)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        for l in linhas:
            f.write(json.dumps(l, ensure_ascii=False) + "\n")


def id_banco(roteiro, parte, k):
    import hashlib
    return hashlib.sha1(("%s|%s|%s" % (roteiro, parte, k)).encode("utf-8")).hexdigest()[:12]


def novos_do_md(pasta, parte):
    """{k: 'o que traz de novo'} do caminhos_parte_N.md."""
    t = ler_txt(os.path.join(pasta, "caminhos_parte_%d.md" % parte)) or ""
    out = {}
    for m in re.finditer(r"^##\s*(\d+)\.\s.*?(?=^##\s*\d+\.\s|\Z)", t, re.S | re.M):
        mn = re.search(r"O que traz de novo:\s*(.+)", m.group(0))
        if mn:
            out[int(m.group(1))] = um_espaco(mn.group(1))
    return out


def tema_da(e):
    m = re.search(r"^#\s*Roteiro final:\s*(.+?)(?:\s*\(|$)", e["md"], re.M)
    return um_espaco(m.group(1)) if m else ""


def ingerir_pasta(pasta, lente=None):
    """(caminhos, lacunas) desta entrega; cada caminho gerado, escolhido ou nao. Idempotente por id."""
    e = carregar_entrega(pasta)
    cam = e["cam"]
    roteiro = nome_roteiro(pasta)
    lente = lente or lente_da(e, argparse.Namespace(lente=None))
    tema = tema_da(e)
    esc = cam.get("escolhas") or {}
    fios_ids = [f["id"] for f in e["fios"]]
    novos, lac = [], []
    partes_n = set()
    for nome in os.listdir(os.path.join(pasta, "trabalho")) if os.path.isdir(os.path.join(pasta, "trabalho")) else []:
        m = re.match(r"caminhos_parte_(\d+)\.json$", nome)
        if m:
            partes_n.add(int(m.group(1)))
    partes_n |= {int(k) for k in (cam.get("caminhos") or {})}
    for n in sorted(partes_n):
        j = ler_json(os.path.join(pasta, "trabalho", "caminhos_parte_%d.json" % n))
        itens = (j.get("caminhos") if isinstance(j, dict) else j) or []
        marc = (cam.get("caminhos") or {}).get(str(n)) or {}
        por_k = {}
        for it in itens:
            por_k[int(it.get("k") or it.get("caminho"))] = dict(it)
        for k, v in marc.items():   # a marcacao gravada (serve, batido, motivo) vale por cima
            d = por_k.setdefault(int(k), {})
            for campo in ("serve", "motivo", "tipo", "fonte", "conceito", "angulo", "batido", "fios", "distante"):
                if campo in v and (v[campo] not in (None, "") or campo not in d):
                    d[campo] = v[campo]
        md_novo = novos_do_md(pasta, n)
        escolhido = (esc.get(str(n)) or {}).get("caminho")
        for k, d in sorted(por_k.items()):
            serve = str(d.get("serve", "")).lower() in ("sim", "s", "true", "1")
            if escolhido == k:
                status, motivo = "escolhido", (esc.get(str(n)) or {}).get("porque") or d.get("motivo", "")
            elif serve and not d.get("batido"):
                status, motivo = "servia_nao_sorteado", "servia a este fio e nao saiu no sorteio da parte %d; nao e juizo de qualidade" % n
            else:
                base = um_espaco(d.get("motivo"))
                status = "nao_serve_ao_fio"
                motivo = ("batido (muitos perfis ja disseram). " if d.get("batido") else "") + (base or "nao serve ao fio deste roteiro") + \
                         " (nao coube NESTE fio; nao quer dizer que e ruim)"
            novo = md_novo.get(k, "")
            reg = {"id": id_banco(roteiro, n, k), "data": HOJE, "roteiro": roteiro, "lente": lente, "tema": tema, "densidade": e["densidade"],
                   "fios": [{"id": f["id"], "fio": f["fio"]} for f in e["fios"]], "parte": n, "k": k, "tipo": d.get("tipo", ""),
                   "fontes": d.get("fonte", ""), "conceito": d.get("conceito", ""), "angulo": d.get("angulo", ""),
                   "texto": d.get("texto", ""), "traz_de_novo": novo, "status": status, "motivo": um_espaco(motivo),
                   "fios_que_liga": d.get("fios") or [], "distante": bool(d.get("distante")), "usado_em": []}
            if d.get("banco_id"):
                reg["banco_id"] = d["banco_id"]
            novos.append(reg)
            if novo and RX_NEG_LACUNA.search(sem_acento(novo)):
                lac.append({"id": "L" + reg["id"], "data": HOJE, "roteiro": roteiro, "lente": lente, "tema": tema, "parte": n,
                            "fios": fios_ids, "lacuna": novo, "origem": "traz_de_novo do caminho %d (%s)" % (k, d.get("tipo", "")), "caminho_id": reg["id"],
                            "vizinhos": viz_ids(pasta, n)})
        mx = maior_sim_vizinhos(pasta, n)
        if mx is not None:
            lac.append({"id": "V%s" % id_banco(roteiro, n, "viz"), "data": HOJE, "roteiro": roteiro, "lente": lente, "tema": tema, "parte": n,
                        "fios": fios_ids, "lacuna": "parte %d: nenhum Reel do acervo passa de sentido %.3f com ela (nao ha 'batido'); o que a parte diz ninguem repetiu" % (n, mx[0])
                        if not mx[1] else "parte %d: %d Reel(s) marcados BATIDO? (maior sentido %.3f); esta parte NAO e lacuna" % (n, mx[1], mx[0]),
                        "origem": "vizinhos_parte_%d.md" % n, "e_lacuna": mx[1] == 0, "vizinhos": viz_ids(pasta, n)})
    return novos, [x for x in lac if x.get("e_lacuna", True)]


def viz_ids(pasta, n, k=4):
    t = ler_txt(os.path.join(pasta, "trabalho", "vizinhos_parte_%d.md" % n)) or ""
    out = []
    for m in re.finditer(r"^-\s*\[(\w+)\]\s*(\S+)[^\n]*?sentido (\d\.\d+)", t, re.M):
        out.append({"fonte": m.group(1), "id": m.group(2), "sim": float(m.group(3))})
    return out[:k]


def maior_sim_vizinhos(pasta, n):
    t = ler_txt(os.path.join(pasta, "trabalho", "vizinhos_parte_%d.md" % n))
    if t is None:
        return None
    m = re.search(r"maior cosseno centrado \(fala\) (-?\d\.\d+); (\d+) perfis distintos acima do corte relativo (\d\.\d+).*?minimo para BATIDO: (\d+)", t)
    if m:   # regua ligada: 1 se a parte esta "batida" pelo corte relativo, 0 se nao (o numero e o cosseno centrado)
        return (float(m.group(1)), 1 if int(m.group(2)) >= int(m.group(4)) else 0)
    sims = [float(x) for x in re.findall(r"sentido (\d\.\d+)", t) if "(posto)" not in x]
    return (max(sims) if sims else 0.0, t.count("BATIDO?"))


def cmd_banco_ingerir(a):
    antes = ler_jsonl(BANCO_J)
    por_id = {x["id"]: x for x in antes}
    antes_l = {x["id"]: x for x in ler_jsonl(LACUNAS_J)}
    tot_n = tot_l = 0
    for p in a.pasta:
        pasta = os.path.abspath(p)
        novos, lac = ingerir_pasta(pasta, a.lente)
        for r in novos:
            velho = por_id.get(r["id"])
            if velho:   # idempotente: atualiza, mas guarda o usado_em
                r["usado_em"] = velho.get("usado_em", [])
            por_id[r["id"]] = r
        for r in lac:
            antes_l[r["id"]] = r
        # caminho do banco que foi escolhido nesta entrega: ganha usado_em
        for r in novos:
            bid = r.get("banco_id")
            if bid and r["status"] == "escolhido" and bid in por_id and r["roteiro"] not in por_id[bid]["usado_em"]:
                por_id[bid]["usado_em"].append(r["roteiro"])
        tot_n += len(novos)
        tot_l += len(lac)
        cont = collections.Counter(r["status"] for r in novos)
        print("%s: %d caminhos (%s); %d lacunas" % (nome_roteiro(pasta), len(novos), ", ".join("%s=%d" % kv for kv in sorted(cont.items())), len(lac)))
    gravar_jsonl(BANCO_J, list(por_id.values()))
    gravar_jsonl(LACUNAS_J, list(antes_l.values()))
    print("banco: %d caminhos (antes %d), %d lacunas em %s" % (len(por_id), len(antes), len(antes_l), BANCO))
    return 0


def vetores_do_banco(rows, com_vetor):
    """matriz (n,384) dos textos do banco, com cache por hash; None se sem vetores."""
    if not com_vetor:
        return None
    import hashlib
    import numpy as np
    textos = [cortar(" ".join([r.get("angulo", ""), r.get("conceito", ""), r.get("texto", "")]), 1500) for r in rows]
    hs = [hashlib.sha1(t.encode("utf-8")).hexdigest()[:16] for t in textos]
    os.makedirs(BANCO_VET, exist_ok=True)
    npy, js = os.path.join(BANCO_VET, "banco.npy"), os.path.join(BANCO_VET, "banco.json")
    cache = {}
    meta = ler_json(js)
    if meta and os.path.isfile(npy):
        mat0 = np.load(npy).astype("float32")
        cache = {h: mat0[i] for i, h in enumerate(meta["hashes"])}
    faltam = [i for i, h in enumerate(hs) if h not in cache]
    if faltam:
        if ram_livre_gb() < 2.5:
            return None
        with VagaOpcional("vetores banco de caminhos"):
            va = importar("vetores_acervo", ACERVO_SCRIPTS)
            v = va.codifica([textos[i] for i in faltam], "passage: ", threads=3)
        for j, i in enumerate(faltam):
            cache[hs[i]] = v[j]
        mat = np.stack([cache[h] for h in hs]).astype("float32")
        bak(npy)
        np.save(npy, mat.astype("float16"))
        gravar(js, json.dumps({"hashes": hs, "modelo": "intfloat/multilingual-e5-small", "data": HOJE}))
        return mat
    return np.stack([cache[h] for h in hs]).astype("float32")


def buscar_banco(consulta, k=5, lente=None, tipo=None, status=None, com_vetor=True, excluir_roteiro=None):
    """caminhos antigos mais proximos do texto, por sentido (queda para palavras). Devolve (lista, modo). Para o caminhos.py importar."""
    rows = ler_jsonl(BANCO_J)
    rows = [r for r in rows if (not lente or r.get("lente") == lente) and (not tipo or r.get("tipo") == tipo) and (not status or r.get("status") == status)
            and (not excluir_roteiro or r.get("roteiro") != excluir_roteiro)]
    if not rows:
        return [], "vazio"
    todas = ler_jsonl(BANCO_J)
    sims, modo = None, "palavras em comum"
    if com_vetor:
        try:
            import numpy as np
            mat = vetores_do_banco(todas, True)
            if mat is not None:
                with VagaOpcional("vetores consulta banco"):
                    va = importar("vetores_acervo", ACERVO_SCRIPTS)
                    q = va.codifica([cortar(consulta, 1500)], "query: ", threads=3)[0]
                pos = {r["id"]: i for i, r in enumerate(todas)}
                sims = [float(mat[pos[r["id"]]] @ q) for r in rows]
                modo = "sentido"
        except Exception as ex:
            print("AVISO banco: vetores falharam (%s); busca por palavras" % cortar(ex, 120))
    if sims is None:
        sims = [jaccard(consulta, " ".join([r.get("angulo", ""), r.get("conceito", ""), r.get("texto", "")])) for r in rows]
    ordem = sorted(range(len(rows)), key=lambda i: -sims[i])[:k]
    return [dict(rows[i], sim=round(sims[i], 3)) for i in ordem], modo


def linha_banco(r):
    return cortar("- [do banco] %s | %s %s parte %s | %s | sentido %.3f | tipo %s | fonte: %s | %s: %s | traz: %s" %
                  (r["id"], r.get("roteiro"), r.get("lente"), r.get("parte"), r.get("status"), r.get("sim", 0), r.get("tipo"),
                   cortar(r.get("fontes"), 120), r.get("angulo"), cortar(r.get("texto"), 330), cortar(r.get("traz_de_novo"), 120)), 900)


def marcar_usado_banco(banco_id, roteiro):
    """chamado quando um caminho do banco e escolhido: ganha usado_em (a penalidade de uso e a do registro de usados, como os outros)."""
    rows = ler_jsonl(BANCO_J)
    for r in rows:
        if r["id"] == banco_id and roteiro not in r.get("usado_em", []):
            r.setdefault("usado_em", []).append(roteiro)
            gravar_jsonl(BANCO_J, rows)
            return True
    return False


def cmd_banco_buscar(a):
    res, modo = buscar_banco(a.texto, a.k, a.lente, a.tipo, a.status, not a.sem_vetores)
    print("banco buscar (%s): %d resultado(s)" % (modo, len(res)))
    for r in res:
        print(linha_banco(r))
    return 0


def cmd_banco_leia(a):
    L = ["# Banco de caminhos (criado em %s, OS_CAMINHOS_QUALIDADE secao 4)" % HOJE, "",
         "Por que existe: ele disse que nao se deve desperdicar o material (\"ate os outros caminhos\"), para fazer outros tipos de roteiro no futuro.",
         "Tudo que o `caminhos.py` gera como caminho de uma parte, escolhido ou nao, fica aqui. O banco NAO ranqueia: nao diz o que e bom.", "",
         "## Arquivos",
         "- `caminhos.jsonl`: um caminho por linha: id, data, roteiro, lente, tema, densidade, fios, parte, tipo, fontes (com codigo), conceito, angulo, texto, traz_de_novo,",
         "  status (`escolhido` / `servia_nao_sorteado` / `nao_serve_ao_fio`), motivo, fios_que_liga, distante, usado_em (roteiros que reaproveitaram).",
         "  O motivo de `nao_serve_ao_fio` diz que NAO COUBE naquele fio, nao que o caminho e ruim.",
         "- `lacunas.jsonl`: o que os mapas de vizinhos acharam que ninguem disse (parte, fio, vizinhos de onde saiu).",
         "- `vetores\\`: cache dos vetores (e5-small) para a busca por sentido; refaz sozinho.", "",
         "## Comandos (maquina\\scripts)",
         "- `caminhos_qualidade.py banco ingerir --pasta <entrega> [...]` (idempotente; reingerir nao duplica; guarda `usado_em`).",
         "- `caminhos_qualidade.py banco buscar \"<texto>\" [--lente X --tipo T --status S --k 5]` (sentido; cai para palavras sem vetores).",
         "- No `caminhos.py` (apos o regente fechar): `vizinhos` ganha a 5a fonte \"do banco\" (de qualquer lente: o que sobrou na Gatoteca pode servir a Raposa);",
         "  `banco ingerir` roda sozinho ao fim da costura. Caminho do banco escolhido ganha `usado_em` e entra na penalidade de uso do registro de usados, como qualquer outro.", "",
         "## Cuidado",
         "O banco nao pode virar atalho viciado: nunca reescolher por gosto; vale o mesmo sorteio com penalidade de uso.", ""]
    gravar(os.path.join(BANCO, "LEIA.md"), "\n".join(L))
    linha = "- Banco de caminhos (todo caminho gerado pelo caminhos.py, escolhido ou nao, e as lacunas): ver `E:\\PerfilGabriel\\producao\\roteiros\\_banco_caminhos\\LEIA.md` (17/12)."
    t = ler_txt(BANCO_IDEIAS) or ""
    if "_banco_caminhos" not in t:
        gravar(BANCO_IDEIAS, t.rstrip("\n") + "\n\n" + linha + "\n")
        print("linha gravada no BANCO_IDEIAS.md")
    print("LEIA.md gravado")
    return 0


# ------------------------------------------------------------------ main
def principal(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("conferir")
    s.add_argument("--pasta", required=True)
    s.add_argument("--lente")
    s.add_argument("--limiar", type=float, default=LIMIAR_NOVIDADE)
    s.add_argument("--sem-vetores", action="store_true")
    s.set_defaults(f=cmd_conferir)
    s = sp.add_parser("ficha")
    s.add_argument("--pasta", required=True)
    s.set_defaults(f=cmd_ficha)
    s = sp.add_parser("nota")
    s.add_argument("--pasta", required=True)
    s.add_argument("--obs", default="")
    s.add_argument("notas", nargs="*")
    s.set_defaults(f=cmd_nota)
    s = sp.add_parser("espelho")
    s.set_defaults(f=cmd_espelho)
    s = sp.add_parser("baixar")
    s.add_argument("--id", type=int, required=True)
    s.add_argument("--arquivo", required=True)
    s.add_argument("--titulo", required=True)
    s.add_argument("--autor", required=True)
    s.add_argument("--chaves", required=True)
    s.add_argument("--lingua", default="en")
    s.set_defaults(f=cmd_baixar)
    s = sp.add_parser("banco")
    sb = s.add_subparsers(dest="sub", required=True)
    x = sb.add_parser("ingerir")
    x.add_argument("--pasta", nargs="+", required=True)
    x.add_argument("--lente")
    x.set_defaults(f=cmd_banco_ingerir)
    x = sb.add_parser("buscar")
    x.add_argument("texto")
    x.add_argument("--lente")
    x.add_argument("--tipo")
    x.add_argument("--status")
    x.add_argument("--k", type=int, default=5)
    x.add_argument("--sem-vetores", action="store_true")
    x.set_defaults(f=cmd_banco_buscar)
    x = sb.add_parser("leia")
    x.set_defaults(f=cmd_banco_leia)
    s = sp.add_parser("simular-gosto")
    s.add_argument("--n", type=int, default=50)
    s.add_argument("--semente", type=int, default=1217)
    s.set_defaults(f=cmd_simular_gosto)
    a = ap.parse_args(argv)
    return a.f(a) or 0


if __name__ == "__main__":
    sys.exit(principal())

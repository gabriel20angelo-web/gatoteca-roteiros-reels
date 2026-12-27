# -*- coding: utf-8 -*-
"""crivo.py (17/12/2026, OS_CRIVO): passada OPCIONAL de um roteiro pela epistemologia do Jung (v2) e, com --pd, tambem pela
Pratica deliberada (v3). Nunca roda sozinha: so com a palavra dele. O roteiro original fica intacto.

  pergunta                              imprime a pergunta que fecha todo ENTREGA.txt (funcao pergunta_crivo(), para ligar no caminhos.py)
  afirmacoes --pasta P [--base arq]     pacote para o agente extrair 3 a 6 afirmacoes centrais (trabalho\\crivo_afirmacoes.json)
  buscar --pasta P [--pd]               nos da tese de epistemologia (e, com --pd, achados da Pratica deliberada) por afirmacao
                                        -> trabalho\\crivo_vizinhos.md (o agente le) e crivo_vizinhos.json (so o script le)
  sortear --pasta P [--semente N]       fase 1: sorteia 3 movimentos (SUSTENTA, FORTALECE, CRITICA, NADA) com no por afirmacao
                                        -> trabalho\\crivo_sorteio_pacote.md (o agente marca serve/nao serve em crivo_marcas.json)
  sortear --pasta P --escolher          fase 2: entre os que servem, o sorteio escolhe (teto de 1 ou 2 toques) -> crivo.json + registro
  reescrita --pasta P                   pacote para o agente que escreve roteiro_v2.md (ou v3)
  conferir --pasta P [--vetores]        monta a subpasta crivo_v2 (ou v3) e roda caminhos_qualidade.py conferir
  banco --pasta P                       os movimentos nao escolhidos vao para o banco de caminhos (idempotente)
  vetores                               grava em cache (maquina\\cache\\crivo_nos) os vetores dos nos; rodar com vaga. A busca soma a regua centrada (fusao de postos) quando o cache existe
  contar                                distribuicao dos ultimos 30 do registro
  simular [--n 50] [--pasta P]          aceite por script: nenhum movimento acima de 40%, NADA aparece, exploracao em todas

Registro: maquina\\crivo_usados.tsv (data, roteiro, afirmacao, movimento, no, fonte, status). O agente nunca o ve.
O gosto dele nao vira peso (memoria project_pendencia_revisar_vicio_das_ias).
Variaveis de ambiente (so para teste): CRIVO_USADOS (registro), CRIVO_BANCO (pasta do banco).
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse
import collections
import csv
import datetime
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

MAQ = _os.path.normpath(_BASE + "/referencias_reels/maquina")
SCRIPTS = os.path.join(MAQ, "scripts")
PROMPTS = os.path.join(MAQ, "prompts")
TMP = _os.path.normpath(_BASE + "/_trabalho_tmp")
PYTHON = _sys.executable
BLOCOS = r"C:\Users\gabri\_PASSADAS_CONCEITO_HEURISTICA\epistemologia_tese\blocos"
MAPA_TESE = r"Teses\Epistemologia\_Mapa da tese (nós).md"
PESQUISA = r"C:\Users\gabri\_PASSADAS_CONCEITO_HEURISTICA\navegacao\pesquisa.py"
PESQUISA_PD = r"C:\Users\gabri\transcricoes-allos\_processamento\navegacao\pesquisa_pd.py"
USADOS = os.environ.get("CRIVO_USADOS") or os.path.join(MAQ, "crivo_usados.tsv")
BANCO_DIR = os.environ.get("CRIVO_BANCO") or _os.path.normpath(_BASE + "/producao/roteiros/_banco_caminhos")
HOJE = datetime.date.today().isoformat()

JANELA = 30
TETO_MOV_PCT = 40.0
LINHA_MAX = 1700            # nenhuma linha gerada passa de 1.900 caracteres
AF_MIN, AF_MAX = 3, 6
CABECALHO = ["data", "roteiro", "afirmacao", "movimento", "no", "fonte", "status"]

MOVS = ["SUSTENTA", "FORTALECE", "CRITICA", "NADA"]
MOV_DEF = {
    "SUSTENTA": "a epistemologia do Jung dá base à afirmação: mostra por que ela se sustenta, em palavras simples",
    "FORTALECE": "uma variação mais forte da ideia, que a epistemologia torna possível: a mesma afirmação, mais exata ou mais corajosa",
    "CRITICA": "a crítica epistêmica: o que a afirmação não tem como saber ou provar do jeito que foi dita; vale se for honesto, sem derrubar o roteiro",
    "NADA": "a epistemologia não tem o que dizer ali; a afirmação fica como está (vale e conta como movimento)",
}

# palavras que ampliam a busca lexical nos nos (radicais de 5 letras)
SIN = {
    "funci": ["eficac", "exito", "clinic", "cura"], "prova": ["criter", "teste", "evide"], "prova": ["criter", "teste", "evide"],
    "cienc": ["empir", "objet", "metod", "estat"], "cura": ["trans", "exito", "eficac"], "verda": ["valid", "criter"],
    "inter": ["acert", "criter", "senti"], "sonho": ["image", "compe"], "acert": ["criter", "prova"],
    "melho": ["exito", "eficac", "trans"], "medir": ["estat", "media", "numer"], "estud": ["estat", "media", "empir"],
    "dados": ["estat", "media", "empir"], "pesqu": ["estat", "empir", "media"], "inconsc": ["psiqu", "imane"],
}
STOP = set("""para como mais mas porque pelo pela pelos pelas uma umas uns esse essa esses essas isso aquilo aquele aquela esta este
estes estas seu sua seus suas dele dela deles delas quando onde quem qual quais entre sobre sendo ainda depois antes sempre nunca tudo
todo toda todos todas nada algo alguem outro outra outros outras mesmo mesma assim tambem apenas foram fazer feito tinha tinham havia
vamos pode podem deve devem cada ate desde contra numa pois entao fica ficou ficam muito muita muitos muitas pouco poucos isto aqui
ali porem quer querem vezes coisa coisas pessoa pessoas pode ser tem tens temos fazem faz diz dizem estava estavam estar certa certo certas certos dizem mostram mostra""".split())


# ------------------------------------------------------------------ utilidades
def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn")


def norm(s):
    s = sem_acento(s or "").lower().replace("'", "")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9]+", " ", s)).strip()


def um_espaco(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def cortar(s, n):
    s = um_espaco(s)
    if len(s) <= n:
        return s
    c = s[:n - 2].rsplit(" ", 1)[0]
    return (c or s[:n - 2]) + " …"


def ler_txt(p):
    try:
        with open(p, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return None


def ler_json(p, padrao=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return padrao


def bak(p):
    """copia para <nome>.bak-AAAA-MM-DD (uma vez por dia) antes de sobrescrever."""
    if os.path.isfile(p):
        b = "%s.bak-%s" % (p, HOJE)
        if not os.path.exists(b):
            shutil.copy2(p, b)


def quebrar_linhas(texto, largura=LINHA_MAX):
    """nenhuma linha passa de `largura`: quebra no espaco mais proximo."""
    out = []
    for l in texto.split("\n"):
        while len(l) > largura:
            i = l.rfind(" ", 0, largura)
            if i < largura // 2:
                i = largura
            out.append(l[:i].rstrip())
            l = l[i:].lstrip()
        out.append(l)
    return "\n".join(out)


def gravar(p, texto):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    bak(p)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(quebrar_linhas(texto).rstrip("\n") + "\n")


def _cortar_obj(o, n=1500):
    if isinstance(o, str):
        return cortar(o, n) if len(o) > n else o
    if isinstance(o, list):
        return [_cortar_obj(x, n) for x in o]
    if isinstance(o, dict):
        return {k: _cortar_obj(v, n) for k, v in o.items()}
    return o


def gravar_json(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    bak(p)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(_cortar_obj(obj), f, ensure_ascii=False, indent=1)
        f.write("\n")


def trabalho(pasta):
    t = os.path.join(os.path.abspath(pasta), "trabalho")
    os.makedirs(t, exist_ok=True)
    return t


def rodar_externo(cmd, timeout=300):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as ex:
        return 99, "nao rodou: %s" % ex


def ram_livre_gb():
    try:
        import psutil
        return psutil.virtual_memory().available / 2 ** 30
    except Exception:
        return 99.0


def importar_cq():
    if SCRIPTS not in sys.path:
        sys.path.insert(0, SCRIPTS)
    import caminhos_qualidade as cq
    return cq


def pergunta_crivo():
    """a pergunta que fecha todo ENTREGA.txt (caminhos.py e Reel epico). Ligar no caminhos.py depois que o regente soltar o arquivo."""
    return "Quer passar pelo crivo? (1) epistemologia do Jung; (2) Jung mais Prática deliberada"


# ------------------------------------------------------------------ roteiro e afirmacoes
def texto_do_roteiro(pasta, base=None):
    """o roteiro final da entrega (roteiro_final.txt, senao a fala das partes do .md, senao o maior .txt)."""
    pasta = os.path.abspath(pasta)
    if base:
        b = base if os.path.isabs(base) else os.path.join(pasta, base)
        return ler_txt(b) or "", b
    for nome in ("roteiro_final.txt", "roteiro_final.md"):
        p = os.path.join(pasta, nome)
        t = ler_txt(p)
        if t and t.strip():
            if nome.endswith(".md"):
                try:
                    cq = importar_cq()
                    partes = cq.parse_md(t)
                    if partes:
                        return "\n\n".join(x["fala_txt"] for x in partes), p
                except Exception:
                    pass
            return t, p
    cand = [os.path.join(pasta, n) for n in os.listdir(pasta) if n.lower().endswith((".txt", ".md")) and "entrega" not in n.lower()
            and "ficha" not in n.lower() and "bak" not in n.lower()]
    cand = [c for c in cand if os.path.isfile(c)]
    if cand:
        c = max(cand, key=os.path.getsize)
        return ler_txt(c) or "", c
    return "", None


def afirmacoes_validas(pasta):
    """(lista, erros) do trabalho\\crivo_afirmacoes.json."""
    j = ler_json(os.path.join(trabalho(pasta), "crivo_afirmacoes.json"))
    if isinstance(j, dict):
        j = j.get("afirmacoes")
    erros, out = [], []
    if not isinstance(j, list):
        return [], ["trabalho\\crivo_afirmacoes.json ausente ou sem lista"]
    for i, a in enumerate(j, 1):
        if isinstance(a, str):
            a = {"texto": a}
        t = um_espaco(a.get("texto"))
        if not t:
            erros.append("afirmação %d vazia" % i)
            continue
        if len(t) > 400:
            erros.append("afirmação %d com %d caracteres (máximo 400)" % (i, len(t)))
        out.append({"id": a.get("id") or "A%d" % i, "texto": t, "onde": um_espaco(a.get("onde"))})
    if not (AF_MIN <= len(out) <= AF_MAX):
        erros.append("são %d afirmações; o crivo pede de %d a %d" % (len(out), AF_MIN, AF_MAX))
    return out, erros


def cmd_afirmacoes(a):
    pasta = os.path.abspath(a.pasta)
    t = trabalho(pasta)
    if a.validar:
        af, er = afirmacoes_validas(pasta)
        print("%d afirmações; %s" % (len(af), "ok" if not er else "; ".join(er)))
        return 1 if er else 0
    texto, de = texto_do_roteiro(pasta, a.base)
    if not texto.strip():
        sys.exit("sem roteiro em %s" % pasta)
    paras = [um_espaco(p) for p in re.split(r"\n\s*\n", texto) if um_espaco(p)]
    ls = ["# Pacote do crivo: extrair as afirmações centrais", "",
          "Instruções: `maquina\\prompts\\crivo_juizo.md`, TAREFA A. Roteiro lido de: %s" % de, "",
          "Saída: `%s` (lista JSON, de %d a %d itens, cada texto com até 400 caracteres)." % (os.path.join(t, "crivo_afirmacoes.json"), AF_MIN, AF_MAX),
          'Formato: [{"id": "A1", "texto": "a afirmação em uma frase curta", "onde": "as 6 primeiras palavras do trecho"}, ...]', "",
          "## Roteiro (parágrafos numerados)", ""]
    for i, p in enumerate(paras, 1):
        ls.append("[%d] %s" % (i, p))
        ls.append("")
    gravar(os.path.join(t, "crivo_afirmacoes_pacote.md"), "\n".join(ls))
    print("pacote: %s (%d parágrafos)" % (os.path.join(t, "crivo_afirmacoes_pacote.md"), len(paras)))
    return 0


# ------------------------------------------------------------------ catalogo dos nos da tese (os blocos de trabalho da tese)
def limpa_md(s):
    s = re.sub(r"\[\[([^\]|]*)\|([^\]]*)\]\]", r"\2", s or "")
    s = re.sub(r"\[\[([^\]]*)\]\]", r"\1", s)
    return um_espaco(s.replace("*", "").replace("⭐", "").replace("✅", "").replace("🔲", "").replace("🔷", ""))


def carregar_nos():
    """[{id, familia, titulo, status, nota, formulacao, estatuto, ancoras, bloco, fonte}] a partir dos blocos da tese (fora do vault)."""
    nos, vistos = [], set()
    if not os.path.isdir(BLOCOS):
        return nos
    for nome in sorted(os.listdir(BLOCOS)):
        if not re.match(r"^\d\d_.*\.md$", nome):
            continue
        fam = ""
        cur = None
        for l in (ler_txt(os.path.join(BLOCOS, nome)) or "").splitlines():
            mf = re.match(r"^##\s+(F\d)\s*·\s*(.+?)\s*(?:\(|$)", l)
            if mf:
                fam = "%s · %s" % (mf.group(1), mf.group(2).strip())
                continue
            mn = re.match(r"^###\s+((?:N\d+(?:-[ab])?)|M\d)\s*·\s*(.+)$", l)
            if mn:
                cur = {"id": mn.group(1), "familia": fam, "bloco": nome, "formulacao": "", "estatuto": "", "ancoras": ""}
                partes = [p.strip() for p in mn.group(2).split(" · ")]
                nota, status = "", ""
                if partes and re.fullmatch(r"[A-E]", partes[-1]):
                    nota = partes.pop()
                if partes and partes[-1] in ("🟢", "🟡", "🔴"):
                    status = partes.pop()
                cur["titulo"] = limpa_md(" · ".join(partes))
                cur["nota"], cur["status"] = nota, status
                cur["_ok"] = "lápide" not in mn.group(2)
                nos.append(cur)
                continue
            if cur is not None:
                mc = re.match(r"^\*\*(Formulação|Estatuto|Âncoras)\.\*\*\s*(.*)$", l)
                if mc and not cur[{"Formulação": "formulacao", "Estatuto": "estatuto", "Âncoras": "ancoras"}[mc.group(1)]]:
                    cur[{"Formulação": "formulacao", "Estatuto": "estatuto", "Âncoras": "ancoras"}[mc.group(1)]] = limpa_md(mc.group(2))
    out = []
    for n in nos:
        if n["id"] in vistos or not n.pop("_ok", True) or not n["formulacao"]:
            continue
        vistos.add(n["id"])
        n["formulacao"] = cortar(n["formulacao"], 520)
        n["estatuto"] = cortar(n["estatuto"], 360)
        n["ancoras"] = cortar(n["ancoras"], 380)
        n["fonte"] = "tese de epistemologia do vault Teoria, %s, nó %s (texto de trabalho: blocos\\%s)" % (MAPA_TESE, n["id"], n["bloco"])
        out.append(n)
    return out


def radicais(s, k=5):
    return {w[:k] for w in norm(s).split() if len(w) >= 4 and w not in STOP}


CACHE_NOS = os.path.join(MAQ, "cache", "crivo_nos")
K_RRF = 60
TETO_MOV_REGUA = 0.30   # nenhum no anda mais que 30% da lista por causa da regua
PESO_REGUA = float(os.environ.get("CRIVO_PESO_REGUA") or 0.5)   # peso da regua na fusao; a lexical vale 1


def texto_no(n):
    return " ".join(x for x in (n["titulo"], n["formulacao"], n["estatuto"]) if x)


def _hash_nos(nos):
    return hashlib.sha1("\n".join("%s\t%s" % (n["id"], texto_no(n)) for n in nos).encode("utf-8")).hexdigest()[:16]


def _importar_va():
    acervo = _os.path.normpath(_BASE + "/referencias_reels/acervo/scripts")
    if acervo not in sys.path:
        sys.path.insert(0, acervo)
    import vetores_acervo as va
    return va


def vetores_dos_nos(nos, calcular=False):
    """matriz (nos x 384) e5-small com prefixo "passage: ", em cache no E:. Sem calcular, so le (None se faltar ou estiver velho)."""
    import numpy as np
    os.makedirs(CACHE_NOS, exist_ok=True)
    npy, js = os.path.join(CACHE_NOS, "nos.npy"), os.path.join(CACHE_NOS, "nos.json")
    h = _hash_nos(nos)
    meta = ler_json(js)
    if meta and meta.get("hash") == h and os.path.isfile(npy):
        return np.load(npy).astype("float32")
    if not calcular:
        return None
    va = _importar_va()
    mat = va.codifica([texto_no(n) for n in nos], "passage: ", threads=3, avisa=True)
    np.save(npy, np.asarray(mat, dtype="float16"))
    gravar_json(js, {"modelo": "intfloat/multilingual-e5-small", "prefixo": "passage: ", "data": HOJE, "hash": h, "ids": [n["id"] for n in nos]})
    return np.asarray(mat, dtype="float32")


_REG = {}


def semelhanca_nos(texto, nos):
    """{id: semelhanca centrada} da afirmacao com cada no, ou None se faltar cache de vetores ou regua (cai na lexical)."""
    if "x" not in _REG:
        try:
            if SCRIPTS not in sys.path:
                sys.path.insert(0, SCRIPTS)
            import regua_lib as rl
            mat = vetores_dos_nos(nos)
            ok = mat is not None and rl.carregar("ficha") is not None
            _REG["x"] = (rl, mat) if ok else None
        except Exception as ex:
            print("AVISO: regua dos nos indisponivel (%s); so lexical" % cortar(ex, 120))
            _REG["x"] = None
    if _REG["x"] is None:
        return None
    rl, mat = _REG["x"]
    if "q" not in _REG:
        _REG["q"] = {}
    if texto not in _REG["q"]:
        q = _importar_va().codifica([texto], "query: ", threads=3)
        _REG["q"][texto] = q[0]
    sims = rl.centrado_para(_REG["q"][texto], mat)
    return {n["id"]: float(s) for n, s in zip(nos, sims)}


def ranquear(texto, nos, impulso, sims=None):
    """nota lexical (titulo 3, formulacao 2, estatuto 1, ponderada pela raridade) mais o impulso vindo do pesquisa.py.
    Com sims (semelhanca centrada da regua), funde os postos (RRF) da lexical e da regua; a lexical continua dentro."""
    pont = _ranquear_lexical(texto, nos, impulso)
    if not sims:
        return pont
    pos_sem = {n["id"]: i for i, n in enumerate(sorted(nos, key=lambda n: (-sims.get(n["id"], -9.0), n["id"])))}
    fund = []
    j = 0
    while j < len(pont):   # notas lexicais iguais dividem o posto (o empate nao e informacao)
        k = j
        while k + 1 < len(pont) and abs(pont[k + 1][0] - pont[j][0]) < 1e-9:
            k += 1
        posto = (j + k) / 2.0
        for i in range(j, k + 1):
            n = pont[i][1]
            fund.append((1.0 / (K_RRF + posto) + PESO_REGUA / (K_RRF + pos_sem[n["id"]]), n))
        j = k + 1
    fund.sort(key=lambda x: (-x[0], x[1]["id"]))
    return _limitar_movimento(fund, pont)


def _limitar_movimento(fund, pont, teto=TETO_MOV_REGUA):
    """nenhum no anda mais que teto (30%) da lista em relacao ao posto lexical: coloca posto a posto, o que vence o prazo primeiro."""
    N = len(pont)
    m = int(teto * N)
    lo, hi, j = {}, {}, 0
    while j < N:   # empate lexical = faixa de postos; o movimento conta a partir da borda da faixa
        k = j
        while k + 1 < N and abs(pont[k + 1][0] - pont[j][0]) < 1e-9:
            k += 1
        for i in range(j, k + 1):
            lo[pont[i][1]["id"]], hi[pont[i][1]["id"]] = j, k
        j = k + 1
    lex = lo
    ordem_f = {n["id"]: i for i, (f, n) in enumerate(fund)}
    nota = {n["id"]: f for f, n in fund}
    por_id = {n["id"]: n for f, n in fund}
    resto, saida = set(lex), []
    for pos in range(N):
        aptos = [i for i in resto if lo[i] - m <= pos]
        if not aptos:
            aptos = list(resto)
        urg = [i for i in aptos if hi[i] + m <= pos]
        if urg:
            esc = min(urg, key=lambda i: (hi[i], i))
        else:
            esc = min(aptos, key=lambda i: (ordem_f[i], i))
        resto.discard(esc)
        saida.append(esc)
    notas = sorted(nota.values(), reverse=True)
    return [(notas[k], por_id[i]) for k, i in enumerate(saida)]


def _ranquear_lexical(texto, nos, impulso):
    qs = radicais(texto)
    ext = set(qs)
    for r in list(qs):
        ext.update(SIN.get(r, []))
    rads = {n["id"]: (radicais(n["titulo"]), radicais(n["formulacao"]), radicais(n["estatuto"])) for n in nos}
    df = collections.Counter()
    for t3 in rads.values():
        for r in set().union(*t3):
            df[r] += 1
    N = max(1, len(nos))
    pont = []
    for n in nos:
        rt, rf, re_ = rads[n["id"]]
        s = 0.0
        for r in ext:
            idf = math.log(1 + N / (1 + df.get(r, 0)))
            peso = 1.0 if r in qs else 0.6
            if r in rt:
                s += 3 * idf * peso
            elif r in rf:
                s += 2 * idf * peso
            elif r in re_:
                s += 1 * idf * peso
        s += impulso.get(n["id"], 0.0)
        pont.append((s, n))
    pont.sort(key=lambda x: (-x[0], x[1]["id"]))
    return pont


# ------------------------------------------------------------------ pesquisa.py e pesquisa_pd.py (subprocesso, 0 token)
def norm_id_no(i):
    return "N8-a" if i == "N8" else i


def rodar_pesquisa(afirmacao):
    """(saida_md, aviso). Roda o pesquisa.py do vault Teoria com a afirmacao; nao abre o vault daqui."""
    if ram_livre_gb() < 1.5:
        return "", "pouca memória livre: pesquisa.py pulado"
    os.makedirs(TMP, exist_ok=True)
    fd, saida = tempfile.mkstemp(suffix=".md", prefix="crivo_pesq_", dir=TMP)
    os.close(fd)
    cmd = [PYTHON, "-I", "-X", "utf8", PESQUISA, "epistemologia: " + cortar(afirmacao, 300), "--rapido", "--saida", saida]
    cod, so = rodar_externo(cmd, timeout=240)
    txt = ler_txt(saida) or ""
    try:
        os.unlink(saida)
    except Exception:
        pass
    if not txt:
        return "", "pesquisa.py sem saída (código %s): %s" % (cod, cortar(so, 200))
    return txt, ""


def ids_da_pesquisa(md):
    """ids de nos da tese de epistemologia que o pesquisa.py achou: {id: impulso}."""
    imp = {}
    for m in re.finditer(r"_Mapa da tese \(nós\)\s*›\s*((?:N\d+(?:-[ab])?)|M\d)\b", md):
        imp[norm_id_no(m.group(1))] = max(imp.get(norm_id_no(m.group(1)), 0), 8.0)
    for l in md.splitlines():
        if "**tese:**" in l:
            for m in re.finditer(r"\b((?:N\d+(?:-[ab])?)|M\d)\b", l):
                i = norm_id_no(m.group(1))
                imp[i] = max(imp.get(i, 0), 4.0)
    return imp


def trechos_de_jung(md, k=2):
    """os k primeiros trechos de Jung da secao 'a pergunta inteira' (para conferir antes de citar)."""
    out, dentro = [], False
    for l in md.splitlines():
        if l.startswith("### a pergunta inteira"):
            dentro = True
            continue
        if dentro and l.startswith("##"):
            break
        if dentro and l.startswith("- ["):
            out.append(cortar(l[2:], 420))
            if len(out) >= k:
                break
    return out


def rodar_pd(afirmacao, k=3):
    """k achados da Pratica deliberada (variando o tipo), como candidatos."""
    os.makedirs(TMP, exist_ok=True)
    fd, saida = tempfile.mkstemp(suffix=".md", prefix="crivo_pd_", dir=TMP)
    os.close(fd)
    cod, so = rodar_externo([PYTHON, "-I", "-X", "utf8", PESQUISA_PD, cortar(afirmacao, 300), "--saida", saida], timeout=240)
    txt = ler_txt(saida) or ""
    try:
        os.unlink(saida)
    except Exception:
        pass
    itens, tipos_vistos = [], set()
    dentro = False
    for l in txt.splitlines():
        if l.startswith("## 1."):
            dentro = True
            continue
        if dentro and l.startswith("## "):
            break
        m = re.match(r"^- \[(\w+)\]\s+(.*)$", l)
        if dentro and m and m.group(1) not in tipos_vistos:
            tipos_vistos.add(m.group(1))
            corpo = m.group(2)
            mi = re.search(r"\bid:\s*([\w.\-]+)", corpo)
            mf = re.search(r"fonte:\s*([^·]+)", corpo)
            titulo = cortar(re.split(r"\s·\s", corpo)[0], 200)
            pid = mi.group(1) if mi else "PD:" + hashlib.sha1(titulo.encode("utf-8")).hexdigest()[:8]
            fonte = "vault Prática deliberada (pesquisa_pd.py)" + (", " + um_espaco(mf.group(1)) if mf else "") + (", id %s" % mi.group(1) if mi else "") + \
                "; conferir no minuto com minuto.py; em texto público citar o estudo, nunca o nome do professor nem caso clínico"
            itens.append({"id": pid, "titulo": titulo, "familia": "Prática deliberada · %s" % m.group(1), "status": "", "nota": "",
                          "formulacao": cortar(corpo, 520), "estatuto": "", "ancoras": "", "fonte": fonte, "origem": "pd"})
            if len(itens) >= k:
                break
    return itens, ("" if txt else "pesquisa_pd.py sem saída: %s" % cortar(so, 160))


# ------------------------------------------------------------------ registro de uso (o agente nao ve)
def ler_usados(arq=None):
    p = arq or USADOS
    rows = []
    if os.path.isfile(p):
        with open(p, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                rows.append(r)
    return rows


def anexar_usados(rows, arq=None):
    p = arq or USADOS
    os.makedirs(os.path.dirname(p), exist_ok=True)
    novo = not os.path.isfile(p) or os.path.getsize(p) == 0
    with open(p, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        if novo:
            w.writerow(CABECALHO)
        for r in rows:
            w.writerow([um_espaco(r.get(c, "")).replace("\t", " ") for c in CABECALHO])


def janela_usos(rec):
    uteis = [r for r in rec if (r.get("status") or "") in ("aplicado", "nada")]
    return uteis[-JANELA:]


def contagens(rec):
    j = janela_usos(rec)
    cm = collections.Counter((r.get("movimento") or "").upper() for r in j)
    cn = collections.Counter((r.get("no") or "") for r in j if r.get("no"))
    return cm, cn


def peso_de(c):
    return 1.0 / (1.0 + 2.0 * c)


def sorteia_sem_reposicao(itens, pesos, k, rng):
    itens, pesos, out = list(itens), list(pesos), []
    while itens and len(out) < k:
        tot = sum(pesos)
        x = rng.random() * tot
        acc = 0.0
        for i, p in enumerate(pesos):
            acc += p
            if x <= acc:
                out.append(itens.pop(i))
                pesos.pop(i)
                break
        else:
            out.append(itens.pop())
            pesos.pop()
    return out


# ------------------------------------------------------------------ o sorteio de uma afirmacao
def sorteio_afirmacao(cands, rec, ja_no_roteiro, rng, n=3):
    """devolve (pares, info). pares = [{"k","movimento","no"(cand ou None)}]. info diz se a exploracao foi garantida."""
    cm, cn = contagens(rec)
    movs = sorteia_sem_reposicao(MOVS, [peso_de(cm[m]) for m in MOVS], min(n, len(MOVS)), rng)
    m_min = min(cm[m] for m in MOVS)
    menos_m = [m for m in MOVS if cm[m] == m_min]
    info = {"mov_explorado": None, "no_explorado": None}
    if not any(m in menos_m for m in movs):
        novo = rng.choice(menos_m)
        i = max(range(len(movs)), key=lambda x: (cm[movs[x]], rng.random()))
        info["mov_explorado"] = novo
        movs[i] = novo
    nao_nada = [m for m in movs if m != "NADA"]
    livres = [c for c in cands if c["id"] not in ja_no_roteiro]
    pool = livres if len(livres) >= len(nao_nada) else list(cands)
    sel = sorteia_sem_reposicao(pool, [peso_de(cn[c["id"]]) for c in pool], len(nao_nada), rng)
    resto = [c for c in cands if c not in sel]
    while len(sel) < len(nao_nada) and resto:
        sel.append(resto.pop(0))
    n_min = min(cn[c["id"]] for c in cands) if cands else 0
    menos_n = [c for c in cands if cn[c["id"]] == n_min]
    ids_sel = {c["id"] for c in sel}
    if sel and menos_n and not any(c["id"] in {x["id"] for x in menos_n} for c in sel):
        pref = [c for c in menos_n if c["id"] not in ja_no_roteiro and c["id"] not in ids_sel] or [c for c in menos_n if c["id"] not in ids_sel] or menos_n
        novo = rng.choice(pref)
        i = max(range(len(sel)), key=lambda x: (cn[sel[x]["id"]], rng.random()))
        info["no_explorado"] = novo["id"]
        sel[i] = novo
    rng.shuffle(sel)
    pares, it, k = [], iter(sel), 0
    for m in movs:
        k += 1
        pares.append({"k": k, "movimento": m, "no": (next(it) if m != "NADA" else None)})
    info["explorou"] = bool(not sel) or any(c["id"] in {x["id"] for x in menos_n} for c in sel)
    return pares, info


def escolha_afirmacao(pares, marcas, rec, ja_aplicados, rng):
    """entre os pares que servem, sorteia por peso. marcas: {k: {"serve","motivo","linha"}}. Devolve o par ou None."""
    cm, cn = contagens(rec)
    servem, pesos = [], []
    for p in pares:
        mk = marcas.get(str(p["k"])) or marcas.get(p["k"]) or {}
        if str(mk.get("serve", "")).strip().lower() not in ("sim", "s", "true", "1", "serve"):
            continue
        w = peso_de(cm[p["movimento"]])
        if p["no"]:
            w *= peso_de(cn[p["no"]["id"]])
            if p["no"]["id"] in ja_aplicados:
                w *= 0.2
        servem.append(p)
        pesos.append(w)
    if not servem:
        return None
    return sorteia_sem_reposicao(servem, pesos, 1, rng)[0]


def aplicar_teto(escolhidos, rec, max_toques, rng):
    """escolhidos: [(af_idx, par)] nao-NADA. Mantem ate max_toques, por peso; devolve o conjunto de af_idx mantidos."""
    if len(escolhidos) <= max_toques:
        return {i for i, _ in escolhidos}
    cm, cn = contagens(rec)
    pesos = [peso_de(cm[p["movimento"]]) * peso_de(cn[p["no"]["id"]]) for _, p in escolhidos]
    mant = sorteia_sem_reposicao(list(range(len(escolhidos))), pesos, max_toques, rng)
    return {escolhidos[i][0] for i in mant}


# ------------------------------------------------------------------ buscar
def cmd_buscar(a):
    pasta = os.path.abspath(a.pasta)
    t = trabalho(pasta)
    af, er = afirmacoes_validas(pasta)
    if er:
        sys.exit("afirmações inválidas: " + "; ".join(er))
    nos = carregar_nos()
    if not nos:
        sys.exit("catálogo de nós vazio (blocos em %s)" % BLOCOS)
    rec = ler_usados()
    cm, cn = contagens(rec)
    saida, md = [], ["# Vizinhos do crivo: nós da tese de epistemologia" + (" e achados da Prática deliberada" if a.pd else ""), "",
                     "Lista para marcar serve ou não serve (instruções em `maquina\\prompts\\crivo_juizo.md`). Os trechos de Jung abaixo são pistas: conferir antes de citar.", ""]
    avisos = []
    for x in af:
        pesq, aviso = ("", "pesquisa.py pulado (--sem-pesquisa)") if a.sem_pesquisa else rodar_pesquisa(x["texto"])
        if aviso:
            avisos.append("%s: %s" % (x["id"], aviso))
        imp = ids_da_pesquisa(pesq)
        pont = ranquear(x["texto"], nos, imp, None if a.sem_regua else semelhanca_nos(x["texto"], nos))
        top = [n for s, n in pont[:5]]
        top_ids = {n["id"] for n in top}
        cand = [dict(n, origem="pesquisa" if n["id"] in imp else "lexical") for n in top]
        gmin = min(cn[n["id"]] for n in nos)
        if not any(cn[n["id"]] == gmin for n in top):
            faixa = [n for s, n in pont[5:14]]
            if faixa:
                mn = min(cn[n["id"]] for n in faixa)
                escolhido = next(n for n in faixa if cn[n["id"]] == mn)
                cand.append(dict(escolhido, origem="explorador"))
        if a.pd:
            itens, av = rodar_pd(x["texto"])
            if av:
                avisos.append("%s: %s" % (x["id"], av))
            cand += itens
        for c in cand:
            c["fonte"] = cortar(c.get("fonte", ""), 600)
        saida.append({"id": x["id"], "texto": x["texto"], "candidatos": cand, "jung_trechos": trechos_de_jung(pesq), "pesquisa_ok": bool(pesq)})
        md += ["## %s. %s" % (x["id"], x["texto"]), "", "### Nós da tese de epistemologia"]
        for c in cand:
            if c.get("origem") == "pd":
                continue
            md.append("- [%s] %s · %s%s · fonte: %s · formulação: %s" % (c["id"], c["titulo"], c["status"], (" · " + c["nota"]) if c["nota"] else "",
                                                                      c["fonte"], cortar(c["formulacao"], 420)))
        pds = [c for c in cand if c.get("origem") == "pd"]
        if pds:
            md += ["", "### Achados da Prática deliberada"]
            for c in pds:
                md.append("- [%s] %s · fonte: %s" % (c["id"], cortar(c["formulacao"], 460), c["fonte"]))
        jt = saida[-1]["jung_trechos"]
        if jt:
            md += ["", "### Trechos de Jung achados (pista, conferir antes de citar)"] + ["- " + j for j in jt]
        md.append("")
    gravar_json(os.path.join(t, "crivo_vizinhos.json"), {"data": HOJE, "pd": bool(a.pd), "afirmacoes": saida})
    gravar(os.path.join(t, "crivo_vizinhos.md"), "\n".join(md))
    print("vizinhos: %d afirmações, %s nós por afirmação; %s" % (len(saida), "/".join(str(len(s["candidatos"])) for s in saida), os.path.join(t, "crivo_vizinhos.md")))
    for av in avisos:
        print("  AVISO " + av)
    return 0


# ------------------------------------------------------------------ sortear
def versao_de(vz):
    return "v3" if (vz or {}).get("pd") else "v2"


def pacote_sorteio(sorteio):
    ls = ["# Pacote do crivo: marcar serve ou não serve", "",
          "Instruções: `maquina\\prompts\\crivo_juizo.md`, TAREFA B. Para cada par abaixo, marque se o movimento SERVE a esta afirmação deste roteiro ou NÃO SERVE.",
          "Quem escolhe entre os que servem é um sorteio, não você: marque pelo que é verdadeiro e honesto, não pelo que lhe parece melhor.",
          "Saída: `trabalho\\crivo_marcas.json`, no formato:",
          '{"A1": {"1": {"serve": "sim", "motivo": "uma frase", "linha": "o que o toque diria, em até 25 palavras simples"}, "2": {"serve": "nao", "motivo": "...", "linha": ""}}, "A2": {...}}',
          "Em movimento NADA, serve = sim só se a epistemologia realmente não tem o que dizer ali sem forçar.", ""]
    for x in sorteio["afirmacoes"]:
        ls += ["## %s. %s" % (x["id"], x["texto"]), ""]
        for p in x["pares"]:
            ls.append("### %s.%d  movimento %s: %s" % (x["id"], p["k"], p["movimento"], MOV_DEF[p["movimento"]]))
            n = p.get("no")
            if n:
                ls.append("- %s: [%s] %s %s%s" % ("achado da Prática deliberada" if n.get("origem") == "pd" else "nó", n["id"], n["titulo"], n.get("status", ""), (" · " + n["nota"]) if n.get("nota") else ""))
                ls.append("- formulação: %s" % cortar(n["formulacao"], 520))
                if n.get("estatuto"):
                    ls.append("- estatuto: %s" % cortar(n["estatuto"], 360))
                if n.get("ancoras"):
                    ls.append("- âncoras: %s" % cortar(n["ancoras"], 380))
                ls.append("- fonte: %s" % cortar(n["fonte"], 600))
            else:
                ls.append("- sem nó: a pergunta é se a epistemologia tem mesmo algo a dizer aqui")
            ls.append("")
    return "\n".join(ls)


def cmd_sortear(a):
    pasta = os.path.abspath(a.pasta)
    t = trabalho(pasta)
    vz = ler_json(os.path.join(t, "crivo_vizinhos.json"))
    if not vz:
        sys.exit("rode `buscar` antes (falta trabalho\\crivo_vizinhos.json)")
    rec = ler_usados()
    if a.escolher:
        return escolher(a, pasta, t, vz, rec)
    semente = a.semente if a.semente is not None else random.SystemRandom().randrange(10 ** 9)
    rng = random.Random(semente)
    ja, afs = set(), []
    for x in vz["afirmacoes"]:
        pares, info = sorteio_afirmacao(x["candidatos"], rec, ja, rng)
        for p in pares:
            if p["no"]:
                ja.add(p["no"]["id"])
        afs.append({"id": x["id"], "texto": x["texto"], "pares": pares, "exploracao": info})
    sorteio = {"data": HOJE, "semente": semente, "versao": versao_de(vz), "afirmacoes": afs}
    gravar_json(os.path.join(t, "crivo_sorteio.json"), sorteio)
    gravar(os.path.join(t, "crivo_sorteio_pacote.md"), pacote_sorteio(sorteio))
    print("sorteio (semente %d, %s): %s" % (semente, sorteio["versao"], " | ".join("%s: %s" % (x["id"], ",".join(p["movimento"] for p in x["pares"])) for x in afs)))
    print("pacote para o agente: %s" % os.path.join(t, "crivo_sorteio_pacote.md"))
    return 0


def escolher(a, pasta, t, vz, rec):
    sorteio = ler_json(os.path.join(t, "crivo_sorteio.json"))
    marcas = ler_json(os.path.join(t, "crivo_marcas.json"))
    if not sorteio:
        sys.exit("rode `sortear` (fase 1) antes")
    if not isinstance(marcas, dict):
        sys.exit("falta trabalho\\crivo_marcas.json (o agente marca serve ou não serve)")
    rng = random.Random((sorteio.get("semente") or 0) + 7)
    max_toques = a.toques if a.toques else rng.choice([1, 2])
    ordem = list(range(len(sorteio["afirmacoes"])))
    rng.shuffle(ordem)
    escolhas, aplicados = {}, set()
    for i in ordem:
        x = sorteio["afirmacoes"][i]
        par = escolha_afirmacao(x["pares"], marcas.get(x["id"]) or {}, rec, aplicados, rng)
        escolhas[i] = par
        if par and par["no"]:
            aplicados.add(par["no"]["id"])
    com_toque = [(i, p) for i, p in escolhas.items() if p and p["movimento"] != "NADA"]
    mantidos = aplicar_teto(com_toque, rec, max_toques, rng)
    saida, linhas = [], []
    roteiro = nome_roteiro(pasta) + " (%s)" % sorteio.get("versao", "v2")
    for i, x in enumerate(sorteio["afirmacoes"]):
        par = escolhas.get(i)
        mk = (marcas.get(x["id"]) or {})
        if par is None:
            mov, no, status, motivo, linha, k = "NADA", None, "nada", "nenhum movimento serviu: fica como está", "", None
        else:
            mov, no, k = par["movimento"], par["no"], par["k"]
            m1 = mk.get(str(k)) or {}
            linha, motivo = um_espaco(m1.get("linha")), um_espaco(m1.get("motivo"))
            if mov == "NADA":
                status = "nada"
            elif i in mantidos:
                status = "aplicado"
            else:
                status = "teto"
        saida.append({"id": x["id"], "texto": x["texto"], "par": k, "movimento": mov, "no": ({"id": no["id"], "titulo": no["titulo"], "fonte": no["fonte"],
                                                                                         "formulacao": no["formulacao"], "ancoras": no.get("ancoras", "")} if no else None),
                      "linha": linha, "motivo": motivo, "status": status})
        if status in ("aplicado", "nada", "teto"):
            linhas.append({"data": HOJE, "roteiro": roteiro, "afirmacao": cortar(x["texto"], 200), "movimento": mov,
                           "no": no["id"] if no else "", "fonte": cortar(no["fonte"], 160) if no else "", "status": status})
    res = {"data": HOJE, "roteiro": roteiro, "versao": sorteio.get("versao", "v2"), "semente": sorteio.get("semente"), "max_toques": max_toques,
           "toques": sum(1 for s in saida if s["status"] == "aplicado"), "afirmacoes": saida}
    gravar_json(os.path.join(t, "crivo.json"), res)
    if not a.sem_registro:
        ja_tem = {(r.get("roteiro"), r.get("afirmacao"), r.get("movimento"), r.get("no")) for r in rec}
        novas = [r for r in linhas if (r["roteiro"], r["afirmacao"], r["movimento"], r["no"]) not in ja_tem]
        anexar_usados(novas)
        print("registro: %d linhas novas em %s" % (len(novas), USADOS))
    for s in saida:
        print("  %s: %s %s (%s)" % (s["id"], s["movimento"], s["no"]["id"] if s["no"] else "-", s["status"]))
    print("toques aplicados: %d (teto %d) -> %s" % (res["toques"], max_toques, os.path.join(t, "crivo.json")))
    return 0


def nome_roteiro(pasta):
    base = _os.path.normpath(_BASE + "/producao/roteiros")
    p = os.path.abspath(pasta)
    return os.path.relpath(p, base).replace("\\", "/") if p.lower().startswith(base.lower()) else os.path.basename(p)


# ------------------------------------------------------------------ reescrita, conferir, banco
def cmd_reescrita(a):
    pasta = os.path.abspath(a.pasta)
    t = trabalho(pasta)
    cr = ler_json(os.path.join(t, "crivo.json"))
    if not cr:
        sys.exit("rode `sortear --escolher` antes")
    vz = ler_json(os.path.join(t, "crivo_vizinhos.json")) or {"afirmacoes": []}
    texto, de = texto_do_roteiro(pasta, a.base)
    versao = cr.get("versao", "v2")
    toq = [s for s in cr["afirmacoes"] if s["status"] == "aplicado"]
    ls = ["# Pacote do crivo: escrever a versão %s" % versao, "",
          "Instruções: `maquina\\prompts\\crivo_reescrita.md`. Saída: `%s` (mesmo formato do arquivo base)." % os.path.join(pasta, "roteiro_%s.md" % versao),
          "Base lida de: %s" % de, "Limite: %s palavras na fala%s." % ("515" if a.reel else "as do original", " (Reel)" if a.reel else ""),
          "Toques permitidos: %d (e nenhum além destes). Jung nomeado no máximo uma vez, zero é o preferido." % len(toq), ""]
    if not toq:
        ls += ["Nenhum toque saiu no sorteio: o roteiro fica como está. Não reescreva; grave um `roteiro_%s.md` igual à base e diga isso no cabeçalho." % versao, ""]
    for s in toq:
        ls += ["## Toque em %s: %s" % (s["id"], s["texto"]), "- movimento %s: %s" % (s["movimento"], MOV_DEF[s["movimento"]])]
        if s["no"]:
            ls += ["- nó: [%s] %s" % (s["no"]["id"], s["no"]["titulo"]), "- formulação: %s" % cortar(s["no"]["formulacao"], 520)]
            if s["no"].get("ancoras"):
                ls.append("- âncoras (citação só com o trecho exato e o lugar): %s" % cortar(s["no"]["ancoras"], 380))
            ls.append("- fonte: %s" % cortar(s["no"]["fonte"], 600))
        if s["linha"]:
            ls.append("- linha sugerida pelo juízo: %s" % s["linha"])
        v = next((x for x in vz.get("afirmacoes", []) if x["id"] == s["id"]), None)
        if v and v.get("jung_trechos"):
            ls += ["- trechos de Jung achados (pista; conferir):"] + ["  - " + j for j in v["jung_trechos"]]
        ls.append("")
    nadas = [s for s in cr["afirmacoes"] if s["status"] in ("nada", "teto")]
    if nadas:
        ls += ["## Afirmações que ficam como estão (a epistemologia não tem o que dizer ali, ou o teto de toques)", ""]
        ls += ["- %s: %s" % (s["id"], s["texto"]) for s in nadas] + [""]
    ls += ["## Roteiro base", "", texto.strip(), ""]
    gravar(os.path.join(t, "crivo_reescrita_pacote.md"), "\n".join(ls))
    print("pacote: %s (%d toques)" % (os.path.join(t, "crivo_reescrita_pacote.md"), len(toq)))
    return 0


def cmd_conferir(a):
    pasta = os.path.abspath(a.pasta)
    versao = a.versao
    arq = os.path.join(pasta, "roteiro_%s.md" % versao)
    md = ler_txt(arq)
    if not md:
        sys.exit("falta %s" % arq)
    cq = importar_cq()
    sub = os.path.join(pasta, "crivo_%s" % versao)
    os.makedirs(os.path.join(sub, "trabalho"), exist_ok=True)
    for orig, dest in ((os.path.join(pasta, "fio.md"), os.path.join(sub, "fio.md")),
                       (os.path.join(pasta, "trabalho", "caminho.json"), os.path.join(sub, "trabalho", "caminho.json")),
                       (os.path.join(pasta, "trabalho", "partes.json"), os.path.join(sub, "trabalho", "partes.json"))):
        if os.path.isfile(orig):
            shutil.copy2(orig, dest)
    gravar(os.path.join(sub, "roteiro_final.md"), md)
    partes = cq.parse_md(md)
    txt = "\n\n".join(p["fala_txt"] for p in partes) if partes else md
    gravar(os.path.join(sub, "roteiro_final.txt"), txt)
    cmd = [PYTHON, "-I", "-X", "utf8", os.path.join(SCRIPTS, "caminhos_qualidade.py"), "conferir", "--pasta", sub]
    if not a.vetores:
        cmd.append("--sem-vetores")
    cod, so = rodar_externo(cmd, timeout=900)
    print(cortar(so, 1500) if len(so) > 1500 else so)
    print("palavras da %s: %d" % (versao, len(txt.split())))
    return cod


def cmd_banco(a):
    pasta = os.path.abspath(a.pasta)
    t = trabalho(pasta)
    sorteio = ler_json(os.path.join(t, "crivo_sorteio.json"))
    marcas = ler_json(os.path.join(t, "crivo_marcas.json")) or {}
    cr = ler_json(os.path.join(t, "crivo.json"))
    if not (sorteio and cr):
        sys.exit("faltam crivo_sorteio.json e crivo.json (rode sortear e sortear --escolher)")
    cq = importar_cq()
    versao = cr.get("versao", "v2")
    roteiro = nome_roteiro(pasta) + "#crivo-" + versao
    try:
        e = cq.carregar_entrega(pasta)
        lente = cq.lente_da(e, argparse.Namespace(lente=a.lente))
        tema = cq.tema_da(e) or nome_roteiro(pasta)
        dens = e["densidade"]
    except Exception:
        lente, tema, dens = a.lente or "raposa", nome_roteiro(pasta), "media"
    escolhido = {s["id"]: s["par"] for s in cr["afirmacoes"] if s["status"] == "aplicado"}
    caminho = os.path.join(BANCO_DIR, "caminhos.jsonl")
    antes = cq.ler_jsonl(caminho)
    por_id = {r["id"]: r for r in antes}
    novos = 0
    for n, x in enumerate(sorteio["afirmacoes"], 1):
        mx = marcas.get(x["id"]) or {}
        for p in x["pares"]:
            if escolhido.get(x["id"]) == p["k"] or not p["no"]:
                continue
            m1 = mx.get(str(p["k"])) or {}
            serve = str(m1.get("serve", "")).strip().lower() in ("sim", "s", "true", "1", "serve")
            if serve:
                status, motivo = "servia_nao_sorteado", "servia a esta afirmação e não saiu no sorteio (ou no teto de toques); não é juízo de qualidade"
            else:
                status = "nao_serve_ao_fio"
                motivo = (um_espaco(m1.get("motivo")) or "não serve a esta afirmação") + " (não coube NESTE roteiro; não quer dizer que é ruim)"
            n_ = p["no"]
            linha = um_espaco(m1.get("linha"))
            bid = cq.id_banco(roteiro, n, p["k"])
            reg = {"id": bid, "data": HOJE, "roteiro": roteiro, "lente": lente, "tema": tema, "densidade": dens,
                   "fios": [{"id": "unico", "fio": cortar(x["texto"], 200)}], "parte": n, "k": p["k"], "tipo": "crivo_" + p["movimento"].lower(),
                   "fontes": cortar(n_["fonte"], 400), "conceito": "%s · %s" % (n_["id"], n_["titulo"]),
                   "angulo": " ".join(linha.split()[:5]), "texto": linha, "traz_de_novo": "", "status": status, "motivo": cortar(motivo, 300),
                   "fios_que_liga": [], "distante": False, "usado_em": []}
            velho = por_id.get(bid)
            if velho:
                reg["usado_em"] = velho.get("usado_em", [])
            else:
                novos += 1
            por_id[bid] = reg
    os.makedirs(BANCO_DIR, exist_ok=True)
    cq.gravar_jsonl(caminho, list(por_id.values()))
    print("banco: %d caminhos (antes %d, novos %d) em %s" % (len(por_id), len(antes), novos, caminho))
    return 0


# ------------------------------------------------------------------ contar e simular
def cmd_contar(a):
    rec = ler_usados()
    j = janela_usos(rec)
    cm, cn = contagens(rec)
    print("registro %s: %d linhas, %d na janela" % (USADOS, len(rec), len(j)))
    tot = sum(cm.values()) or 1
    for m in MOVS:
        pc = 100.0 * cm[m] / tot
        print("  %-9s %2d  %.0f%%%s" % (m, cm[m], pc, "  AVISO: acima de %.0f%%" % TETO_MOV_PCT if pc > TETO_MOV_PCT and tot >= 10 else ""))
    for k, v in cn.most_common(5):
        print("  nó %-6s %d" % (k, v))
    return 0


def cmd_simular(a):
    nos = carregar_nos()
    rng = random.Random(a.semente)
    base = []
    vz = ler_json(os.path.join(os.path.abspath(a.pasta), "trabalho", "crivo_vizinhos.json")) if a.pasta else None
    if vz:
        base = [x["candidatos"] for x in vz["afirmacoes"]]
    if not base:
        base = [rng.sample(nos, 5) for _ in range(3)]
    os.makedirs(TMP, exist_ok=True)
    arq = os.path.join(TMP, "crivo_sim_usados_%d.tsv" % a.semente)
    if os.path.isfile(arq):
        os.unlink(arq)
    pre, pos = collections.Counter(), collections.Counter()
    rodadas_sem_expl, sorteios_sem_expl, sorteios, escritas = 0, 0, 0, 0
    nos_escolhidos = collections.Counter()
    nada_ofertado = 0
    for r in range(a.n):
        rec = ler_usados(arq)
        ja, pares_af, expl_rodada, ja_aplic = set(), [], True, set()
        for j in range(a.por_rodada):
            cands = base[j % len(base)]
            pares, info = sorteio_afirmacao(cands, rec, ja, rng)
            sorteios += 1
            if not info["explorou"]:
                sorteios_sem_expl += 1
                expl_rodada = False
            nada_ofertado += sum(1 for p in pares if p["movimento"] == "NADA")
            for p in pares:
                if p["no"]:
                    ja.add(p["no"]["id"])
            marcas = {str(p["k"]): {"serve": "sim" if rng.random() < (0.6 if p["movimento"] == "NADA" else 0.75) else "nao"} for p in pares}
            par = escolha_afirmacao(pares, marcas, rec, ja_aplic, rng)
            if par and par["no"]:
                ja_aplic.add(par["no"]["id"])
            pares_af.append(par)
        if not expl_rodada:
            rodadas_sem_expl += 1
        com = [(i, p) for i, p in enumerate(pares_af) if p and p["movimento"] != "NADA"]
        mant = aplicar_teto(com, rec, rng.choice([1, 2]), rng)
        linhas = []
        for i, p in enumerate(pares_af):
            mov = p["movimento"] if p else "NADA"
            pre[mov] += 1
            status = "nada" if mov == "NADA" else ("aplicado" if i in mant else "teto")
            pos[mov if status != "teto" else "(teto)"] += 1
            if p and p["no"]:
                nos_escolhidos[p["no"]["id"]] += 1
            linhas.append({"data": HOJE, "roteiro": "sim-%d" % r, "afirmacao": "af %d" % i, "movimento": mov,
                           "no": p["no"]["id"] if (p and p["no"]) else "", "fonte": "sim", "status": status})
        anexar_usados(linhas, arq)
        escritas += len(linhas)
    lidas = len(ler_usados(arq))
    tot = sum(pre.values())
    print("simulação: %d rodadas x %d afirmações = %d escolhas (sorteadas, antes do teto de toques)" % (a.n, a.por_rodada, tot))
    ok = True
    for m in MOVS:
        pc = 100.0 * pre[m] / tot
        print("  %-9s %3d  %.1f%%" % (m, pre[m], pc))
        if pc > TETO_MOV_PCT:
            ok = False
    print("  depois do teto de toques: " + ", ".join("%s=%d" % kv for kv in sorted(pos.items())))
    print("  nós mais escolhidos: " + ", ".join("%s=%d" % kv for kv in nos_escolhidos.most_common(6)))
    nada_ok = pre["NADA"] > 0
    print("NADA escolhido %d vezes e ofertado %d vezes: %s" % (pre["NADA"], nada_ofertado, "ok" if nada_ok else "FALHOU"))
    print("exploração: %d de %d sorteios com nó pouco usado entre os ofertados; %d de %d rodadas completas: %s" % (
        sorteios - sorteios_sem_expl, sorteios, a.n - rodadas_sem_expl, a.n, "ok" if sorteios_sem_expl == 0 else "FALHOU"))
    print("registro: %d linhas gravadas, %d lidas de volta em %s: %s" % (escritas, lidas, arq, "ok" if escritas == lidas else "FALHOU"))
    print("nenhum movimento acima de %.0f%%: %s" % (TETO_MOV_PCT, "ok" if ok else "FALHOU"))
    return 0 if (ok and nada_ok and sorteios_sem_expl == 0 and escritas == lidas) else 1


def cmd_vetores(a):
    nos = carregar_nos()
    if not nos:
        sys.exit("catálogo de nós vazio")
    if ram_livre_gb() < 2.5:
        print("RAM livre %.1f GB < 2,5; espere" % ram_livre_gb())
        return 1
    m = vetores_dos_nos(nos, calcular=True)
    print("vetores dos nós: %s em %s" % (tuple(m.shape), CACHE_NOS))
    return 0


def cmd_pergunta(a):
    print(pergunta_crivo())
    return 0


def principal(argv=None):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="crivo: passada opcional pela epistemologia do Jung (v2) e pela Prática deliberada (v3)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("pergunta")
    s.set_defaults(f=cmd_pergunta)
    s = sp.add_parser("afirmacoes")
    s.add_argument("--pasta", required=True)
    s.add_argument("--base")
    s.add_argument("--validar", action="store_true")
    s.set_defaults(f=cmd_afirmacoes)
    s = sp.add_parser("buscar")
    s.add_argument("--pasta", required=True)
    s.add_argument("--pd", action="store_true")
    s.add_argument("--sem-pesquisa", action="store_true", help="so o catalogo lexical (teste)")
    s.add_argument("--sem-regua", action="store_true", help="sem a semelhanca centrada (so lexical, como antes)")
    s.set_defaults(f=cmd_buscar)
    s = sp.add_parser("vetores", help="calcula e grava em cache os vetores dos nos (rodar com vaga: vaga.py rodar --tipo whisper --rotulo \"vetores nos crivo\" -- ...)")
    s.set_defaults(f=cmd_vetores)
    s = sp.add_parser("sortear")
    s.add_argument("--pasta", required=True)
    s.add_argument("--semente", type=int)
    s.add_argument("--escolher", action="store_true")
    s.add_argument("--toques", type=int)
    s.add_argument("--sem-registro", action="store_true")
    s.set_defaults(f=cmd_sortear)
    s = sp.add_parser("reescrita")
    s.add_argument("--pasta", required=True)
    s.add_argument("--base")
    s.add_argument("--reel", action="store_true")
    s.set_defaults(f=cmd_reescrita)
    s = sp.add_parser("conferir")
    s.add_argument("--pasta", required=True)
    s.add_argument("--versao", default="v2", choices=["v2", "v3"])
    s.add_argument("--vetores", action="store_true")
    s.set_defaults(f=cmd_conferir)
    s = sp.add_parser("banco")
    s.add_argument("--pasta", required=True)
    s.add_argument("--lente")
    s.set_defaults(f=cmd_banco)
    s = sp.add_parser("contar")
    s.set_defaults(f=cmd_contar)
    s = sp.add_parser("simular")
    s.add_argument("--n", type=int, default=50)
    s.add_argument("--por-rodada", type=int, default=5)
    s.add_argument("--semente", type=int, default=17)
    s.add_argument("--pasta")
    s.set_defaults(f=cmd_simular)
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(principal())

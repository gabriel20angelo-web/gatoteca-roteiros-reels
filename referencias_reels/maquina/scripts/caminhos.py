#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""caminhos.py: adensar um roteiro parte por parte (OS CAMINHOS, 17/12/2026).

Fluxo: partes -> fio -> (por parte) tipos -> vizinhos -> [agente grava caminhos_parte_N.json] -> marcar -> escolher
-> (no fim) costura feita pelo agente. Trava contra vicio: o script sorteia os TIPOS de caminho e a ESCOLHA, e guarda
o REGISTRO (maquina\\caminhos_usados.tsv) que o agente nao ve.

DENSIDADE (v2, 17/12): --densidade leve|media|densa (padrao media; gravada em caminho.json; vale a gravada nos outros comandos).
  leve : tipos sorteia 2 ou 3; vizinhos so acervo + 1 fonte sorteada (teoria, pd ou roteiros), gravada em fonte_leve.
  densa: fios --propostos fios.json sorteia 2 ou 3 fios; vizinhos por fio + secao Distantes; um tipo por parte vira DISTANTE;
         marcar exige "fios" (>= 2 ids, ex. F1,F2) em cada caminho e exatamente um caminho "distante": true por parte.
Subcomandos (todos com --pasta <trabalho>, exceto contar/simular/indexar):
  partes <roteiro.txt> --pasta P [--forcar] [--densidade D]   blocos por linha em branco -> partes.json; cria caminho.json
  fio --pasta P --texto "..."                    grava o fio (leve e media)
  fios --pasta P --propostos fios.json [--n 2|3] [--refazer] [--semente S]   (densa) sorteia 2 ou 3 entre os "serve": "sim"
  tipos --pasta P --parte N [--n 2..4] [--refazer] [--semente S]   sorteia os tipos de caminho da parte (leve 2 ou 3; media 4; densa 4 e um DISTANTE)
  vizinhos --pasta P --parte N [--por-fonte 4] [--corte 0.90] [--sem-teoria] [--sem-pd]
  marcar --pasta P --parte N (--json [ARQ] | --caminho K --serve sim|nao --motivo ... --tipo --fonte --conceito --angulo [--batido])
  escolher --pasta P --parte N (--caminho K | --auto) [--porque ...] [--semente S]
  trocar   --pasta P --parte N (--caminho K | --auto) [--porque ...]     (invalida a costura)
  costurada --pasta P                            marca a costura como feita
  estado --pasta P
  contar [--ultimas 30]                          distribuicao do registro; avisa acima de 25%
  indexar [--forcar]                             indice por sentido dos roteiros dele (usa vaga.py por dentro)
  simular [--n 50] [--semente S]                 aceite: sorteios simulados seguem os pesos e a exploracao aparece em todos
  costura --pasta P                              imprime o pedido da costura (com as marcas "Serve ao fio:" e "Liga com:" para o roteiro_final.md)
LIGADO EM 17/12 (OS_CAMINHOS_LIGAR; .bak-2026-12-17-qualidade): exploracao obrigatoria em `tipos` (garantir_exploracao), banco de
caminhos como 5a fonte do `vizinhos` (itens "do banco"), `banco ingerir` ao fim da costura (`costurada`), peso do gosto = 0 (desligado),
e a REGUA DA SEMELHANCA (regua_lib.py, escolha em cache/regua/escolha.json: espaco centrado + fusao de postos fala, ficha e palavras raras;
batido relativo ao acaso). Sem os arquivos da regua, cai no cosseno cru de antes (corte 0,90).
CRIVO (17/12, OS_LIGAR_CRIVO_REGUA): quando o roteiro fecha (todas as partes escolhidas, ou costura marcada), o script imprime a pergunta de
crivo.pergunta_crivo(); o ENTREGA.txt termina com essa pergunta. So pergunta: o crivo e opcional e nunca roda sozinho.
TESE (18/12, OS_EPICO_TESE): na densa o roteiro defende UMA tese (fios.json com "tese" ou fios --tese; sem tese ou tese em pergunta = ERRO); cada fio traz "apoia" (sem ele vira nao serve); vizinhos e tipos imprimem a tese; marcar exige "prova" em todo caminho serve sim (--prova); costura imprime o bloco UMA TESE SO e a marca "Prova da tese:"; estado cobra tese e provas.
TESE 2 (18/12, OS_EPICO_TESE_2): MODO TESE em duas fases (caminho.json com "modo_tese": true; sem ele a densa antiga roda como antes). Fase 1 = a leve de sempre; `marcar` ganha tese_candidata, contra_o_que e grau
(verbatim|conferido|de_memoria; faltando, so aviso). `teses --pasta P` junta as candidatas (T0 da partida + caminhos) e filtra (pergunta, mais de uma frase, de_memoria), roda a regua (so avisa) e grava teses.md/teses.json com o
pedido do veto (molde maquina\\prompts\\epico_veto_teses.md). `teses --sortear --pasta P [--semente S] [--refazer]` le veto_teses.json, confere ids e fontes, sorteia a tese e ate 2 razoes e grava esqueleto.json e
trabalho_tese\\ (partes.json por movimento, caminho.json modo_tese, fios_propostos.json). No modo tese: tipos por papel (razao: 5 tipos; objecao: 2), um DISTANTE no roteiro, marcar sem 2 fios e com fonte diferente do k=0, costura com o
bloco corrigido e a forma do SORTEIO.
Python: C:\\Users\\gabri\\AppData\\Local\\Python\\bin\\python.exe -X utf8
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse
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
import time

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")  # vetores so em CPU (ele pode estar jogando)

MAQ = _os.path.normpath(_BASE + "/referencias_reels/maquina")
ACERVO_SCRIPTS = _os.path.normpath(_BASE + "/referencias_reels/acervo/scripts")
VAGAS = r"C:\Users\gabri\ferramentas_producao\memoria_vagas"
TIPOS_JSON = os.path.join(MAQ, "caminhos_tipos.json")
USADOS = os.environ.get("CAMINHOS_USADOS") or os.path.join(MAQ, "caminhos_usados.tsv")  # a variavel serve so para teste
INDICE = os.path.join(MAQ, "cache", "caminhos_roteiros")
PESQ_TEORIA = r"C:\Users\gabri\_PASSADAS_CONCEITO_HEURISTICA\navegacao\pesquisa.py"
PESQ_PD = r"C:\Users\gabri\transcricoes-allos\_processamento\navegacao\pesquisa_pd.py"
PYTHON = _sys.executable
ROT = _os.path.normpath(_BASE + "/producao")
REGISTRO_VICIO = os.path.join(ROT, "roteiros", "_vicio_1712", "REGISTRO_USADOS.tsv")
RAIZES = [  # (pasta, canal, subpasta a excluir)
    (os.path.join(ROT, "roteiros"), "raposa"),
    (os.path.join(ROT, "allos_roteiros_acervo_1412"), "allos"),
    (os.path.join(ROT, "allos_conceitos_1min_1612", "roteiros"), "allos"),
]
EXCLUI_NOME = ("fontes das cita", "plano de cortes", "prova_", "sorteio", "readme")
MODOS_ACERVO = ("teses", "exemplos", "discussoes", "obras", "ganchos")
CORTE_PADRAO = 0.90   # similaridade (e5-small comprime: consulta sem sentido chega a 0.88, parte real a 0.90 a 0.92); 0.90 = diz quase o mesmo (calibrado 17/12)
LIMIAR_BATIDO = 5     # perfis acima do corte para marcar "batido"
MAX_LINHA = 700       # tamanho maximo de cada linha dos vizinhos (limite duro: 1900)
RAM_MIN_GB = 2.5
JANELA = 30           # linhas do registro que contam para os pesos
TETO_PCT = 25.0
HOJE = datetime.date.today().isoformat()
DENSIDADES = ("leve", "media", "densa")
FONTES_LEVE = ("teoria", "pd", "roteiros")   # leve: acervo + 1 destas, sorteada por parte
USADOS_FIOS = os.path.splitext(USADOS)[0] + "_fios.tsv"   # registro dos fios sorteados (densa)
USADOS_TESES = os.path.splitext(USADOS)[0] + "_teses.tsv"   # registro das teses sorteadas (modo tese)
TIPOS_PAPEL = {   # tabela do papel do movimento (CRITICA_DESIGN_TESE s5.3); todos os ids existem em caminhos_tipos.json
    "razao": ("dado_estudo", "conceito_jung", "caso_clinico_geral", "virada_historica", "palavra_origem"),
    "objecao": ("objecao_forte", "inversao_premissa"),
}
TIPOS_PASSAGEM = ("exemplo_fora", "cena_livro")   # exemplo de passagem: fora do sorteio por papel
MOV_PADRAO = {"1": "Raz\u00e3o A", "2": "Raz\u00e3o B", "3": "Obje\u00e7\u00e3o"}
RELACOES = ("evidencia", "caso", "passo_seguinte", "outra_causa", "objecao_respondida")
GRAUS = ("verbatim", "conferido", "de_memoria")
MOTIVOS_VETO = ("moral", "fato_sobre_autor", "obra_no_centro", "duas_teses", "batida")
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
_MOD = {}
JACCARD_FIO = 0.30    # dois fios "sao o mesmo" se as palavras de conteudo coincidem acima disto


# ------------------------------------------------------------------ utilitarios
def qualidade():
    """caminhos_qualidade.py (conferir, banco, exploracao); importado so quando precisa."""
    if "q" not in _MOD:
        if SCRIPTS not in sys.path:
            sys.path.insert(0, SCRIPTS)
        import caminhos_qualidade as cq
        _MOD["q"] = cq
    return _MOD["q"]


def regua():
    """regua_lib (semelhanca centrada), ou None se faltarem a escolha ou as transformacoes."""
    if "r" not in _MOD:
        try:
            if SCRIPTS not in sys.path:
                sys.path.insert(0, SCRIPTS)
            import regua_lib as rl
            ok = rl.escolha() and rl.carregar("fala") is not None and rl.carregar("ficha") is not None
            _MOD["r"] = rl if ok else None
        except Exception as ex:
            print("AVISO: regua indisponivel (%s); cosseno cru" % cortar(ex, 120))
            _MOD["r"] = None
    return _MOD["r"]


def entrega_de(pasta):
    """a pasta da entrega: o pai de \\trabalho (o --pasta do caminhos.py) ou a propria pasta."""
    p = os.path.abspath(pasta)
    return os.path.dirname(p) if os.path.basename(p).lower() in ("trabalho", "trabalho_tese") else p


def ler_json(p, padrao=None):
    if not os.path.isfile(p):
        return padrao
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def bak(p):
    """copia p para p.bak-AAAA-MM-DD (uma vez por dia) antes de sobrescrever."""
    if os.path.isfile(p):
        b = "%s.bak-%s" % (p, HOJE)
        if not os.path.exists(b):
            shutil.copy2(p, b)


def gravar_json(p, d, com_bak=False):
    if com_bak:
        bak(p)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def um_espaco(s):
    return " ".join(str(s or "").split())


def cortar(s, n):
    s = um_espaco(s)
    return s if len(s) <= n else s[: n - 3].rstrip() + "..."


def palavras(s, n):
    return " ".join(um_espaco(s).split()[:n])


def hash_de(t):
    return hashlib.md5(t.encode("utf-8")).hexdigest()[:12]


def f_partes(pasta):
    return os.path.join(pasta, "partes.json")


def f_caminho(pasta):
    return os.path.join(pasta, "caminho.json")


def carregar_partes(pasta):
    d = ler_json(f_partes(pasta))
    if d is None:
        sys.exit("sem partes.json em %s (rode: partes)" % pasta)
    out = []
    for i, x in enumerate(d, 1):  # aceita lista de textos ou de {n, texto}, reescrita a mao
        if isinstance(x, str):
            out.append({"n": i, "texto": x})
        else:
            out.append({"n": int(x.get("n", i)), "texto": x.get("texto", "")})
    return out


def carregar_caminho(pasta):
    c = ler_json(f_caminho(pasta))
    if c is None:
        c = {"fio": "", "modo": "auto", "densidade": "media", "escolhas": {}}
        gravar_json(f_caminho(pasta), c)
    c.setdefault("fio", "")
    c.setdefault("modo", "auto")
    c.setdefault("densidade", "media")
    c.setdefault("escolhas", {})
    return c


def aplicar_densidade(a, c):
    """--densidade (se dada) grava em caminho.json; sem ela vale a gravada (padrao media). Nao muda no meio do roteiro."""
    d = getattr(a, "densidade", None)
    if d and d != c.get("densidade"):
        if c.get("escolhas"):
            sys.exit("a densidade deste roteiro e %s e ja ha escolhas gravadas; nao se muda no meio" % c.get("densidade"))
        c["densidade"] = d
        salvar_caminho(a.pasta, c)
    return c.get("densidade", "media")


def aviso_tres_fios(c):
    if c.get("densidade") == "densa" and len(c.get("fios") or []) >= 3:
        return "AVISO: densa com 3 fios so cabe em video longo; Reel de ate 3 minutos leva no maximo 2 fios (escreva isto no ENTREGA.txt)."
    return ""


def erro_tese(t):
    """None se a tese vale; senao a mensagem. A tese e UMA frase afirmativa (18/12)."""
    t = um_espaco(t)
    if not t:
        return "sem tese (fios.json com \"tese\" ou --tese \"...\")"
    if t.endswith("?"):
        return "a tese e UMA afirmacao, nao uma pergunta: %s" % cortar(t, 120)
    corpo = t.rstrip(" .!?")
    if re.search(r"[.!?](\s|$)", corpo):
        return "a tese e UMA afirmacao (uma frase so; achei mais de uma): %s" % cortar(t, 120)
    return None


def tese_de(c):
    return um_espaco(c.get("tese"))


def modo_tese(c):
    return bool(c.get("modo_tese"))


def papel_de(mov):
    return "objecao" if "obje" in sem_acento(str(mov)).lower() else "razao"


def chave_fonte(s):
    """identidade de uma fonte: o codigo do Reel, se houver, senao o nome antes do primeiro parentese ou ponto e virgula."""
    t = sem_acento(um_espaco(s)).lower()
    m = re.search(r"codigo\s+([a-z0-9_-]{6,})", t)
    if m:
        return m.group(1)
    t = re.split(r"[(;]", t)[0]
    return re.sub(r"[^a-z0-9@ ]+", " ", t).strip()[:60]


def mesma_fonte(a, b):
    ka, kb = chave_fonte(a), chave_fonte(b)
    if not ka or not kb:
        return False
    return ka == kb or (len(ka) >= 8 and ka in kb) or (len(kb) >= 8 and kb in ka)


def salvar_caminho(pasta, c):
    gravar_json(f_caminho(pasta), c)


def texto_parte(partes, n):
    for p in partes:
        if p["n"] == n:
            return p["texto"]
    sys.exit("parte %s nao existe (partes: %s)" % (n, [p["n"] for p in partes]))


def nome_roteiro(pasta, c):
    return c.get("roteiro") or os.path.basename(os.path.normpath(pasta))


# ------------------------------------------------------------------ catalogo, registro e pesos
def tipos_catalogo():
    d = ler_json(TIPOS_JSON)
    if not d:
        sys.exit("falta %s" % TIPOS_JSON)
    return d["tipos"]


CAMPOS_REG = ["data", "roteiro", "parte", "tipo", "fonte", "conceito", "angulo", "modo", "status"]


def ler_registro():
    """linhas do registro, a ultima por (roteiro, parte) vence (trocar acrescenta, nao reescreve)."""
    if not os.path.isfile(USADOS):
        return []
    por = {}
    ordem = []
    with open(USADOS, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            k = (r.get("roteiro"), r.get("parte"))
            if k not in por:
                ordem.append(k)
            por[k] = r
    return [por[k] for k in ordem if por[k].get("status") != "removido"]


def acrescentar_registro(linha):
    novo = not os.path.isfile(USADOS)
    with open(USADOS, "a", encoding="utf-8", newline="") as f:
        if novo:
            f.write("\t".join(CAMPOS_REG) + "\n")
        f.write("\t".join(um_espaco(linha.get(k, "")).replace("\t", " ") for k in CAMPOS_REG) + "\n")


def recentes(reg=None, n=JANELA):
    reg = ler_registro() if reg is None else reg
    return reg[-n:]


def usos(rec, campo, valor):
    v = (valor or "").strip().lower()
    return sum(1 for r in rec if (r.get(campo) or "").strip().lower() == v) if v else 0


def peso_de(rec, tipo=None, fonte=None, conceito=None):
    """1 / produto de (1 + 2 x usos recentes) do tipo, da fonte e do conceito."""
    w = 1.0
    for campo, val in (("tipo", tipo), ("fonte", fonte), ("conceito", conceito)):
        if val:
            w /= 1.0 + 2.0 * usos(rec, campo, val)
    return w


def sorteio_ponderado(rng, itens, pesos, k):
    """k itens sem reposicao, probabilidade proporcional aos pesos."""
    itens, pesos, out = list(itens), list(pesos), []
    while itens and len(out) < k:
        tot = sum(pesos)
        x, acc, i = rng.random() * tot, 0.0, 0
        for i, w in enumerate(pesos):
            acc += w
            if x <= acc:
                break
        out.append(itens.pop(i))
        pesos.pop(i)
    return out


def sortear_tipos(rng, ids, rec, ja_no_roteiro, n):
    """n tipos distintos; fora os ja sorteados neste roteiro enquanto houver livre; peso menor para os usados nas ultimas 30."""
    livres = [t for t in ids if t not in ja_no_roteiro]
    sel = sorteio_ponderado(rng, livres, [peso_de(rec, tipo=t) for t in livres], n)
    if len(sel) < n:  # acabaram os livres: completa com os menos repetidos no roteiro
        resto = [t for t in ids if t not in sel]
        pw = [peso_de(rec, tipo=t) / (1.0 + 2.0 * ja_no_roteiro.count(t)) for t in resto]
        sel += sorteio_ponderado(rng, resto, pw, n - len(sel))
    return sel


def semente_de(a):
    s = getattr(a, "semente", None)
    return int(s) if s is not None else random.SystemRandom().randrange(1, 2 ** 31)


# ------------------------------------------------------------------ partes, fio
def cmd_partes(a):
    os.makedirs(a.pasta, exist_ok=True)
    with open(a.roteiro, encoding="utf-8") as f:
        bruto = f.read()
    blocos = [um_espaco(b) for b in re.split(r"\n\s*\n", bruto.replace("\r\n", "\n")) if um_espaco(b)]
    pj = f_partes(a.pasta)
    if os.path.isfile(pj) and not a.forcar:
        print("partes.json ja existe em %s (pode ter sido reescrito a mao); use --forcar para refazer (com .bak)." % a.pasta)
    else:
        gravar_json(pj, [{"n": i, "texto": b} for i, b in enumerate(blocos, 1)], com_bak=True)
        print("%d partes gravadas em %s" % (len(blocos), pj))
    c = carregar_caminho(a.pasta)
    c.setdefault("roteiro", os.path.splitext(os.path.basename(a.roteiro))[0])
    salvar_caminho(a.pasta, c)
    print("densidade: %s" % aplicar_densidade(a, c))
    return 0


def cmd_fio(a):
    c = carregar_caminho(a.pasta)
    c["fio"] = um_espaco(a.texto)
    salvar_caminho(a.pasta, c)
    print("fio gravado (%d caracteres)" % len(c["fio"]))
    return 0


# ------------------------------------------------------------------ tipos
def cmd_tipos(a):
    c = carregar_caminho(a.pasta)
    dens = aplicar_densidade(a, c)
    partes = carregar_partes(a.pasta)
    texto_parte(partes, a.parte)
    ts = c.setdefault("tipos_sorteados", {})
    cat = {t["id"]: t for t in tipos_catalogo()}
    tese_m = modo_tese(c)
    mov = (c.get("movimentos") or {}).get(str(a.parte), "") if tese_m else ""
    ids_cat = [t for t in TIPOS_PAPEL[papel_de(mov)] if t in cat] if tese_m else list(cat)
    if tese_m and not mov:
        sys.exit("modo tese: a parte %d nao tem movimento no caminho.json (rode: teses --sortear)" % a.parte)
    if a.n is not None and a.n not in ((2, 3) if dens == "leve" or tese_m else (3, 4)):
        sys.exit("densidade %s: --n %d nao vale (leve e modo tese: 2 ou 3; media e densa: 3 ou 4)" % (dens, a.n))
    if str(a.parte) in ts and not a.refazer:
        sel = ts[str(a.parte)]
        print("tipos ja sorteados para a parte %d (use --refazer para sortear de novo):" % a.parte)
    else:
        sem = semente_de(a)
        rng = random.Random(sem)
        n = a.n or (rng.choice((2, 3)) if dens == "leve" or tese_m else 4)
        n = min(n, len(ids_cat))
        ja = [t for k, v in ts.items() if k != str(a.parte) for t in v]
        sel = sortear_tipos(rng, ids_cat, recentes(), ja, n)
        sel, expl = qualidade().garantir_exploracao(sel, ids_cat, recentes(), ja, rng)   # palavra dele: o gosto nao vira vicio
        ts[str(a.parte)] = sel
        c.setdefault("exploracao", {})[str(a.parte)] = expl or {"ja_havia": True}
        if tese_m:  # um so DISTANTE no roteiro, no movimento que o teses --sortear sorteou
            if mov == c.get("distante_movimento"):
                c.setdefault("tipo_distante", {})[str(a.parte)] = rng.choice(sel)
        elif dens == "densa":  # um dos tipos vira DISTANTE (fora da caixa)
            c.setdefault("tipo_distante", {})[str(a.parte)] = rng.choice(sel)
        c.setdefault("sorteios", []).append({"parte": a.parte, "o_que": "tipos", "semente": sem, "data": HOJE, "densidade": dens})
        salvar_caminho(a.pasta, c)
        print("tipos sorteados para a parte %d (densidade %s, semente %d):" % (a.parte, dens, sem))
    dist = c.get("tipo_distante", {}).get(str(a.parte))
    menos, m = qualidade().tipos_menos_usados(ids_cat, recentes())
    expl_t = [t for t in sel if t in menos]
    ex = c.get("exploracao", {}).get(str(a.parte)) or {}
    if ex.get("explorado"):
        print("EXPLORACAO: o tipo %s entrou no lugar de %s (nunca escolhido ou o menos escolhido nos ultimos %d: %d uso(s))." % (
            ex["explorado"], ex["no_lugar_de"], JANELA, ex.get("usos_na_janela", m)))
    elif expl_t:
        print("EXPLORACAO: ja havia tipo pouco usado no sorteio (%s; %d uso(s) nos ultimos %d)." % (", ".join(expl_t), m, JANELA))
    else:
        print("EXPLORACAO: nenhum tipo entre os menos usados (a parte foi sorteada antes da exploracao ser ligada; use --refazer).")
    for i, t in enumerate(sel, 1):
        print("  %d. %s (%s)%s: %s" % (i, cat[t]["id"], cat[t]["nome"], "  <-- DISTANTE" if t == dist else "", cat[t]["como"]))
    if tese_m:
        print("MOVIMENTO: %s (papel %s; tipos do papel: %s)." % (mov, papel_de(mov), ", ".join(ids_cat)))
        print("TESE: %s. Caminho que nao prova a tese nao serve, por bom que seja (vai ao banco). A fonte tem de ser diferente da do k=0 (caminho da fase 1) e dos outros movimentos." % tese_de(c).rstrip(" ."))
        if mov == c.get("distante_movimento"):
            print("DISTANTE: este e o movimento sorteado para o UNICO caminho DISTANTE do roteiro (distante na fonte, nao no assunto: tambem prova a tese).")
        else:
            print("DISTANTE: nao neste movimento (o unico distante do roteiro esta em %s)." % c.get("distante_movimento"))
    elif dens == "densa":
        print("DISTANTE: o caminho deste tipo (ou outro marcado distante: true) vem de fonte com pouca semelhanca direta com a parte, mas que serve ao fio.")
        if tese_de(c):
            print("TESE: %s. Caminho que nao prova a tese nao serve, por bom que seja (vai ao banco). O DISTANTE e distante na fonte, nao no assunto: tambem prova a tese." % tese_de(c).rstrip(" ."))
        else:
            print("AVISO: caminho.json sem tese (rode: fios --tese \"...\" --refazer); o conferir vai barrar.")
    return 0


# ------------------------------------------------------------------ fios (densa)
def ler_fios_registro():
    if not os.path.isfile(USADOS_FIOS):
        return []
    with open(USADOS_FIOS, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def usos_fio(rec, texto, campo="fio"):
    """quantos fios recentes sao parecidos com este (palavras de conteudo, Jaccard)."""
    p = palavras_conteudo(texto)
    n = 0
    for r in rec:
        q = palavras_conteudo(r.get(campo))
        if p and q and len(p & q) / float(len(p | q)) >= JACCARD_FIO:
            n += 1
    return n


def cmd_fios(a):
    c = carregar_caminho(a.pasta)
    dens = aplicar_densidade(a, c)
    if dens != "densa":
        sys.exit("fios so vale na densidade densa (esta e %s); rode com --densidade densa" % dens)
    if c.get("fios") and not a.refazer:
        print("fios ja sorteados (use --refazer para sortear de novo):")
        print("TESE: %s" % (tese_de(c) or "(sem tese: refaca com --refazer e a tese)"))
        for f in c["fios"]:
            print("  %s: %s%s" % (f["id"], f["fio"], ("  | apoia: " + f["apoia"]) if f.get("apoia") else ""))
        av = aviso_tres_fios(c)
        if av:
            print(av)
        return 0
    d = ler_json(a.propostos)
    if d is None:
        sys.exit("nao achei %s" % a.propostos)
    lista = d.get("fios") if isinstance(d, dict) else d
    tese = um_espaco(getattr(a, "tese", None) or (d.get("tese") if isinstance(d, dict) else ""))
    contra = um_espaco(getattr(a, "contra_o_que", None) or (d.get("contra_o_que") if isinstance(d, dict) else ""))
    et = erro_tese(tese)
    if et:
        print("ERRO: %s (nada gravado). A densa defende uma tese; cada fio e uma razao que leva a ela." % et)
        return 1
    if isinstance(d, dict) and str(d.get("grau", "")).lower() == "de_memoria":
        print("ERRO: tese apoiada em fonte de memoria (grau de_memoria, nao conferido): nao serve de tese (nada gravado).")
        return 1
    if not contra:
        print("AVISO: sem \"contra_o_que\" (a crenca comum que a tese nega)")
    prop = []
    for x in lista or []:
        if isinstance(x, str):
            sys.exit("fios.json: cada fio e um objeto {\"fio\": ..., \"serve\": \"sim\"|\"nao\", \"motivo\": ...}")
        txt = um_espaco(x.get("fio") or x.get("texto"))
        serve = str(x.get("serve", "")).lower()
        item = {"fio": txt, "serve": "sim" if serve in ("sim", "s", "true", "1") else "nao", "motivo": um_espaco(x.get("motivo")),
                "apoia": um_espaco(x.get("apoia")), "relacao": um_espaco(x.get("relacao")).lower(), "grau": um_espaco(x.get("grau")).lower()}
        if item["relacao"] and item["relacao"] not in RELACOES:
            print("AVISO: relacao %r fora da lista (%s)" % (item["relacao"], ", ".join(RELACOES)))
        if item["serve"] == "sim" and item["grau"] == "de_memoria":
            item["serve"] = "nao"
            item["motivo"] = "fonte de memoria, nao conferida"
            print("AVISO: fio %r e de_memoria: vira serve=nao" % cortar(txt, 70))
        if item["serve"] == "sim" and not item["apoia"]:
            item["serve"] = "nao"
            item["motivo"] = "nao diz como apoia a tese"
            print("AVISO: fio %r serve=sim sem \"apoia\": vira serve=nao (nao diz como apoia a tese)" % cortar(txt, 70))
        prop.append(item)
    if not 4 <= len(prop) <= 5:
        print("AVISO: %d fios propostos (o combinado e 4 ou 5)" % len(prop))
    servem = [p for p in prop if p["serve"] == "sim" and p["fio"]]
    if len(servem) < 2:
        print("ERRO: so %d fio(s) com serve=sim; a densa precisa de pelo menos 2" % len(servem))
        return 1
    sem = semente_de(a)
    rng = random.Random(sem)
    n = a.n or rng.choice((2, 3))
    n = min(n, len(servem))
    rec = ler_fios_registro()[-JANELA:]
    pesos = [1.0 / (1.0 + 2.0 * usos_fio(rec, p["fio"])) for p in servem]
    sel = sorteio_ponderado(rng, servem, pesos, n)
    c["fios_propostos"] = prop
    c["tese"] = tese
    if contra:
        c["contra_o_que"] = contra
    c["fios"] = [{"id": "F%d" % (i + 1), "fio": p["fio"], "motivo": p["motivo"], "apoia": p["apoia"], "relacao": p.get("relacao", "")} for i, p in enumerate(sel)]
    c["fio"] = " || ".join(f["fio"] for f in c["fios"])
    c.setdefault("sorteios", []).append({"o_que": "fios", "semente": sem, "data": HOJE, "pesos": [round(w, 4) for w in pesos]})
    salvar_caminho(a.pasta, c)
    novo = not os.path.isfile(USADOS_FIOS)
    with open(USADOS_FIOS, "a", encoding="utf-8", newline="") as f:
        if novo:
            f.write("data\troteiro\tfio\n")
        for x in c["fios"]:
            f.write("%s\t%s\t%s\n" % (HOJE, nome_roteiro(a.pasta, c), x["fio"].replace("\t", " ")))
    print("fios: %d servem de %d propostos; sorteados %d (semente %d, pesos %s):" % (len(servem), len(prop), len(sel), sem, [round(w, 3) for w in pesos]))
    print("TESE: %s" % tese)
    if contra:
        print("CONTRA O QUE: %s" % contra)
    for f in c["fios"]:
        print("  %s: %s  | apoia: %s%s" % (f["id"], f["fio"], f["apoia"], ("  | relacao: " + f["relacao"]) if f.get("relacao") else ""))
    av = aviso_tres_fios(c)
    if av:
        print(av)
    return 0


# ------------------------------------------------------------------ teses (modo tese, 18/12)
MOLDE_VETO = os.path.join(MAQ, "prompts", "epico_veto_teses.md")


def f_teses(pasta):
    return os.path.join(pasta, "teses.json")


def ler_t0(pasta):
    """T0: as linhas "Tese da partida:" e "Contra o que:" do roteiro_partida.txt (pasta-mae da pasta de trabalho)."""
    for base in (entrega_de(pasta), os.path.dirname(os.path.abspath(pasta))):
        arq = os.path.join(base, "roteiro_partida.txt")
        if os.path.isfile(arq):
            with open(arq, encoding="utf-8", errors="replace") as f:
                t = f.read()
            m = re.search(r"^\s*Tese da partida\s*:\s*(.+?)\s*$", t, re.M | re.I)
            n = re.search(r"^\s*Contra o qu[e\u00ea]\s*:\s*(.+?)\s*$", t, re.M | re.I)
            if m:
                return {"tese": um_espaco(m.group(1)), "contra": um_espaco(n.group(1)) if n else ""}
    return None


def chave_id(i):
    return tuple(int(x) for x in i.split("."))


def caminhos_fase1(c, pasta):
    """os caminhos da fase 1 que servem (serve=sim, nao batidos), por id "parte.caminho"; com o texto do caminhos_parte_N.json, se houver."""
    out = {}
    for n, mm in (c.get("caminhos") or {}).items():
        d = ler_json(os.path.join(pasta, "caminhos_parte_%s.json" % n))
        itens = (d.get("caminhos") if isinstance(d, dict) else d) or []
        textos = {str(x.get("k") if x.get("k") is not None else x.get("caminho")): x.get("texto") or "" for x in itens if isinstance(x, dict)}
        for k, v in mm.items():
            if v.get("serve") != "sim" or v.get("batido") or str(k) == "0":
                continue
            out["%s.%s" % (n, k)] = dict(v, parte=int(n), k=int(k), texto=cortar(textos.get(str(k), ""), 400))
    return out


def ler_teses_registro():
    if not os.path.isfile(USADOS_TESES):
        return []
    with open(USADOS_TESES, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def gravar_teses_registro(roteiro, tese):
    """o registro de teses usadas: troca as linhas deste roteiro (re-sortear nao conta duas vezes)."""
    rows = [r for r in ler_teses_registro() if r.get("roteiro") != roteiro]
    rows.append({"data": HOJE, "roteiro": roteiro, "tese": tese.replace("\t", " ")})
    with open(USADOS_TESES, "w", encoding="utf-8", newline="") as f:
        f.write("data\troteiro\ttese\n")
        for r in rows:
            f.write("%s\t%s\t%s\n" % (r.get("data", ""), r.get("roteiro", ""), (r.get("tese") or "").replace("\t", " ")))


def novidade_de(consulta, com_vetor):
    """a regua de novidade sobre tese + contra o que; so AVISA (ainda nao calibrada). Devolve uma linha."""
    try:
        BATIDO_REGUA.clear()
        _, batido, _ = fonte_acervo(consulta, 4, CORTE_PADRAO, com_vetor)
        rg = dict(BATIDO_REGUA)
        if batido is None:
            return "novidade: sem medida"
        minimo = rg.get("minimo", LIMIAR_BATIDO)
        base = "regua centrada" if rg else "cosseno cru"
        if batido >= minimo:
            return "AVISO novidade: %d perfis acima do corte (%s; minimo %s): pode estar batida (so aviso)" % (batido, base, minimo)
        return "novidade: %d perfis acima do corte (%s; minimo %s)" % (batido, base, minimo)
    except Exception as ex:
        return "novidade: indisponivel (%s)" % cortar(ex, 100)


def cmd_teses(a):
    if getattr(a, "sortear", False):
        return teses_sortear(a)
    c = carregar_caminho(a.pasta)
    cams = caminhos_fase1(c, a.pasta)
    avisos, bruto = [], []
    t0 = ler_t0(a.pasta)
    if t0:
        bruto.append({"id": "T0", "origem": "partida", "caminho": "", "tese": t0["tese"], "contra": t0["contra"], "grau": ""})
    else:
        avisos.append("sem \"Tese da partida:\" no roteiro_partida.txt: nao ha T0 (o freio de menos de 2 candidatas fica sem T0)")
    n = 0
    for cid in sorted(cams, key=chave_id):
        v = cams[cid]
        if um_espaco(v.get("tese_candidata")):
            n += 1
            bruto.append({"id": "T%d" % n, "origem": cid, "caminho": cid, "tese": um_espaco(v["tese_candidata"]),
                          "contra": um_espaco(v.get("contra_o_que")), "grau": v.get("grau", "")})
    # filtro do script
    boas, saem, vistos = [], [], set()
    for b in bruto:
        motivo = erro_tese(b["tese"])
        if not motivo and b["grau"] == "de_memoria":
            motivo = "tese apoiada em fonte de memoria, nao conferida (grau de_memoria)"
        if not motivo and sem_acento(b["tese"]).lower().strip(" .") in vistos:
            motivo = "repetida"
        if motivo:
            saem.append({"id": b["id"], "tese": b["tese"], "motivo": motivo})
            continue
        vistos.add(sem_acento(b["tese"]).lower().strip(" ."))
        if not b["contra"]:
            avisos.append("%s sem \"contra o que\"" % b["id"])
        boas.append(b)
    # regua (so avisa)
    com_vetor = not getattr(a, "sem_vetor", False)
    if com_vetor:
        com_vetor, livre = esperar_ram()
        if not com_vetor:
            avisos.append("RAM livre %.1f GB: regua de novidade pulada" % livre)
    if boas and (com_vetor or not getattr(a, "sem_vetor", False)):
        with VagaOpcional("teses novidade") if com_vetor else VagaNula():
            for b in boas:
                b["novidade"] = novidade_de(b["tese"] + " | " + b["contra"], com_vetor)
    for b in boas:
        b.setdefault("novidade", "novidade: nao medida (--sem-vetor)")
    molde = ""
    if os.path.isfile(MOLDE_VETO):
        with open(MOLDE_VETO, encoding="utf-8") as f:
            molde = f.read().strip()
    else:
        avisos.append("falta o molde %s" % MOLDE_VETO)
    nome = nome_roteiro(a.pasta, c)
    L = ["# Teses candidatas: %s (%s)" % (nome, HOJE), "",
         "Passaram no filtro do script (pergunta, mais de uma frase e grau de_memoria ja sairam): %d. Sairam: %d." % (len(boas), len(saem)), ""]
    for b in boas:
        L.append("- %s | origem %s | grau %s | %s" % (b["id"], b["origem"], b["grau"] or "-", b["tese"]))
        L.append("    contra o que: %s" % (b["contra"] or "(nao dito)"))
        L.append("    %s" % b["novidade"])
    if saem:
        L += ["", "## Sairam no filtro (com motivo; vao ao banco)"]
        L += ["- %s | %s | %s" % (x["id"], x["motivo"], cortar(x["tese"], 160)) for x in saem]
    L += ["", "## Caminhos da fase 1 (id parte.caminho; so os que servem)"]
    for cid in sorted(cams, key=chave_id):
        v = cams[cid]
        L.append("- %s | tipo %s | fonte %s | grau %s | %s: %s" % (cid, v.get("tipo") or "?", cortar(v.get("fonte"), 110), v.get("grau") or "?",
                                                                   cortar(v.get("conceito"), 70), cortar(v.get("angulo"), 70)))
    if avisos:
        L += ["", "## Avisos"] + ["- " + x for x in avisos]
    L += ["", "## PEDIDO DO VETO (ordem em maquina\\prompts\\epico_veto_teses.md; grave veto_teses.json nesta pasta)", "", molde or "(molde ausente)", ""]
    arq = os.path.join(a.pasta, "teses.md")
    bak(arq)
    with open(arq, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    gravar_json(f_teses(a.pasta), {"data": HOJE, "roteiro": nome, "candidatas": boas, "saem": saem, "avisos": avisos,
                                   "caminhos": cams}, com_bak=True)
    print("teses: %d candidatas passaram, %d sairam; %d caminhos da fase 1. Gravado %s" % (len(boas), len(saem), len(cams), arq))
    for x in saem:
        print("  saiu %s: %s" % (x["id"], x["motivo"]))
    for x in avisos:
        print("  AVISO: " + x)
    for b in boas:
        if b["novidade"].startswith("AVISO"):
            print("  %s: %s" % (b["id"], b["novidade"]))
    print("Proximo: o veto (ordem em %s) grava veto_teses.json; depois: teses --sortear --pasta %s" % (MOLDE_VETO, a.pasta))
    return 0


def _vetar(cand, caminhos):
    """confere um veredito "aguenta": ids existentes, razoes de fontes diferentes, objecao de fonte diferente das razoes.
    Devolve (ok, motivo_do_veto)."""
    rz = cand.get("razoes") or []
    ob = cand.get("objecao")
    if not isinstance(rz, list) or len(rz) < 2:
        return False, "aguenta sem 2 razoes por id"
    if not ob:
        return False, "aguenta sem objecao por id"
    for i in list(rz) + [ob]:
        if str(i) not in caminhos:
            return False, "id %s nao existe entre os caminhos da fase 1" % i
    for i in range(len(rz)):
        for j in range(i + 1, len(rz)):
            if str(rz[i]) == str(rz[j]) or mesma_fonte(caminhos[str(rz[i])].get("fonte"), caminhos[str(rz[j])].get("fonte")):
                return False, "razoes %s e %s sao da mesma fonte" % (rz[i], rz[j])
    for i in rz:
        if str(i) == str(ob) or mesma_fonte(caminhos[str(i)].get("fonte"), caminhos[str(ob)].get("fonte")):
            return False, "a objecao %s e da mesma fonte da razao %s" % (ob, i)
    for i in list(rz) + [ob]:
        if caminhos[str(i)].get("grau") == "de_memoria":
            return False, "o caminho %s e de_memoria (nao conferido)" % i
    return True, ""


def _bloco(caminhos, cid, extra=None):
    v = caminhos.get(str(cid)) or {}
    d = {"caminho": str(cid) if cid else "", "fonte": v.get("fonte", ""), "grau": v.get("grau", ""), "tipo": v.get("tipo", ""),
         "conceito": v.get("conceito", ""), "angulo": v.get("angulo", ""), "texto": v.get("texto", "")}
    if extra:
        d.update(extra)
    return d


def teses_sortear(a):
    c = carregar_caminho(a.pasta)
    nome = nome_roteiro(a.pasta, c)
    td = ler_json(f_teses(a.pasta))
    if td is None:
        print("ERRO: sem teses.json em %s (rode: teses --pasta P, depois o veto)" % a.pasta)
        return 1
    veto = ler_json(os.path.join(a.pasta, "veto_teses.json"))
    if veto is None:
        print("ERRO: sem veto_teses.json em %s (o veto grava este arquivo; ordem: maquina\\prompts\\epico_veto_teses.md)" % a.pasta)
        return 1
    ent = entrega_de(a.pasta)
    tdir = os.path.join(ent, "trabalho_tese")
    if os.path.isfile(os.path.join(tdir, "esqueleto.json")) and not a.refazer:
        print("ERRO: ja existe %s (use --refazer para sortear de novo; com .bak)" % os.path.join(tdir, "esqueleto.json"))
        return 1
    caminhos = {str(k): v for k, v in (td.get("caminhos") or {}).items()}
    por_id = {b["id"]: b for b in td.get("candidatas") or []}
    saidos = {x["id"]: x for x in td.get("saem") or []}
    avisos, vetadas, aguentam = [], [], []
    vistos = set()
    for v in veto.get("candidatas") or []:
        cid = str(v.get("id"))
        if cid not in por_id:
            avisos.append("veto cita %s, que nao e candidata que passou no filtro: ignorada%s" % (cid, " (ja saiu no filtro)" if cid in saidos else ""))
            continue
        vistos.add(cid)
        b = por_id[cid]
        ver = str(v.get("veredito", "")).lower()
        if ver == "aguenta":
            ok, mot = _vetar(v, caminhos)
            if ok:
                aguentam.append(dict(b, razoes=[str(x) for x in v["razoes"]], objecao=str(v["objecao"]), motivo=um_espaco(v.get("motivo"))))
            else:
                vetadas.append({"id": cid, "tese": b["tese"], "motivo": "aguenta invalido: " + mot})
        else:
            mot = um_espaco(v.get("motivo")).lower()
            if mot not in MOTIVOS_VETO:
                avisos.append("%s vetada com motivo fora da lista (%s)" % (cid, " | ".join(MOTIVOS_VETO)))
            vetadas.append({"id": cid, "tese": b["tese"], "motivo": mot or "sem motivo"})
    for cid in por_id:
        if cid not in vistos:
            vetadas.append({"id": cid, "tese": por_id[cid]["tese"], "motivo": "o veto nao julgou"})
            avisos.append("%s nao foi julgada pelo veto: tratada como vetada" % cid)
    rels = []
    ids_ag = {b["id"] for b in aguentam}
    for r in veto.get("relacoes") or []:
        ra, rb, rr = str(r.get("a")), str(r.get("b")), str(r.get("relacao", "")).lower()
        if ra in ids_ag and rb in ids_ag and rr in RELACOES and ra != rb:
            rels.append({"a": ra, "b": rb, "relacao": rr})
        else:
            avisos.append("relacao %s-%s (%s) ignorada (candidatas que nao aguentam ou relacao fora da lista)" % (ra, rb, rr))
    print("veto: %d aguentam, %d vetadas, %d relacoes validas" % (len(aguentam), len(vetadas), len(rels)))
    for x in vetadas:
        print("  vetada %s: %s" % (x["id"], x["motivo"]))
    if not aguentam:
        print("ERRO: nenhuma candidata aguenta o veto: nada a sortear. A entrega diz isso e a regente decide (refazer a fase 1 ou o veto). Nada gravado.")
        return 1
    sem = semente_de(a)
    rng = random.Random(sem)
    freio = None
    rec = [r for r in ler_teses_registro() if r.get("roteiro") != nome][-JANELA:]
    if len(aguentam) < 2:
        t0 = [b for b in aguentam if b["id"] == "T0"]
        esc = (t0 or aguentam)[0]
        freio = "T0" if t0 else "unica"
        pesos = [1.0]
        print("FREIO: so %d candidata(s) aguenta(m): vale %s, sem sorteio (marcado no esqueleto e na ficha)." % (
            len(aguentam), "a T0 da partida" if t0 else "a unica sobrevivente (%s; a T0 nao sobreviveu)" % esc["id"]))
    else:
        pesos = [1.0 / (1.0 + 2.0 * usos_fio(rec, b["tese"], "tese")) for b in aguentam]
        esc = sorteio_ponderado(rng, aguentam, pesos, 1)[0]
    # razoes: as do veto e as candidatas ligadas por relacao
    pool = []
    for rid in esc["razoes"]:
        pool.append({"caminho": rid, "relacao": "", "relacao_com": "", "de": "veto"})
    for r in rels:
        outro = r["b"] if r["a"] == esc["id"] else (r["a"] if r["b"] == esc["id"] else None)
        if outro and por_id[outro].get("caminho"):
            pool.append({"caminho": por_id[outro]["caminho"], "relacao": r["relacao"], "relacao_com": "tese", "de": "candidata " + outro})
    unicos = {}
    for x in sorted(pool, key=lambda x: chave_id(x["caminho"])):
        unicos.setdefault(x["caminho"], x)
    pool = list(unicos.values())
    rng.shuffle(pool)
    objecao = esc["objecao"]
    escolhidas = []
    for x in pool:
        if len(escolhidas) >= 2:
            break
        if mesma_fonte(caminhos[x["caminho"]].get("fonte"), caminhos[objecao].get("fonte")):
            continue
        if any(mesma_fonte(caminhos[x["caminho"]].get("fonte"), caminhos[y["caminho"]].get("fonte")) for y in escolhidas):
            continue
        escolhidas.append(x)
    # relacao entre as duas razoes, se o veto a declarou entre as candidatas de onde elas vieram
    if len(escolhidas) == 2:
        A, B = escolhidas
        orig = {por_id[i]["caminho"]: i for i in por_id if por_id[i].get("caminho")}
        ia, ib = orig.get(A["caminho"]), orig.get(B["caminho"])
        for r in rels:
            if (r["a"], r["b"]) == (ia, ib):
                B["relacao"], B["relacao_com"] = r["relacao"], "razao_a"
            elif (r["a"], r["b"]) == (ib, ia):
                B["relacao"], B["relacao_com"] = r["relacao"], "razao_a"
    mov_dist = rng.choice([MOV_PADRAO["1"], MOV_PADRAO["2"], MOV_PADRAO["3"]])
    esq = {"data": HOJE, "roteiro": nome, "semente": sem, "freio": freio, "tese_id": esc["id"], "tese": esc["tese"], "contra_o_que": esc["contra"],
           "razao_a": None, "razao_b": None, "objecao": _bloco(caminhos, objecao, {"relacao": "objecao_respondida"}),
           "distante_movimento": mov_dist,
           "veto": {"aguentam": [b["id"] for b in aguentam], "vetadas": vetadas, "relacoes": rels, "motivo_da_tese": esc.get("motivo", "")}}
    for i, rot in enumerate(("razao_a", "razao_b")):
        if i < len(escolhidas):
            x = escolhidas[i]
            ex = {"relacao": x["relacao"], "relacao_com": x["relacao_com"] or ("" if i == 0 else "a declarar na fase 2 (lista: %s)" % ", ".join(RELACOES[:4]))}
            if i == 0:
                ex = {"relacao": x["relacao"], "relacao_com": "tese" if x["relacao"] else ""}
            esq[rot] = _bloco(caminhos, x["caminho"], ex)
    if esq["razao_b"] is None:
        esq["razao_b"] = {"caminho": "", "fonte": "", "grau": "", "tipo": "", "conceito": "(vaga: a fase 2 acha uma razao que se some a Razao A)", "angulo": "",
                          "texto": "", "relacao": "", "relacao_com": "a declarar na fase 2"}
    if esq["razao_a"] is None:
        esq["razao_a"] = {"caminho": "", "fonte": "", "grau": "", "tipo": "", "conceito": "(vaga: a fase 2 acha a Razao A)", "angulo": "", "texto": "",
                          "relacao": "", "relacao_com": ""}
    usados = {esq[k]["caminho"] for k in ("razao_a", "razao_b", "objecao") if esq[k]["caminho"]}
    esq["sobraram"] = [{"id": b["id"], "tese": b["tese"], "relacao": [r for r in rels if esc["id"] in (r["a"], r["b"]) and b["id"] in (r["a"], r["b"])]}
                       for b in aguentam if b["id"] != esc["id"]]
    esq["fora_no_banco"] = [x["tese"] for x in vetadas] + [x["tese"] for x in td.get("saem") or []] + \
        ["caminho %s: %s" % (i, cortar(v.get("conceito") or v.get("angulo"), 80)) for i, v in sorted(caminhos.items(), key=lambda x: chave_id(x[0])) if i not in usados]
    esq["avisos"] = avisos
    # pasta trabalho_tese
    os.makedirs(tdir, exist_ok=True)
    movs = dict(MOV_PADRAO)
    partes_txt, k0s, fios, mov_fio = [], {}, [], {}
    for n, rot, ch in (("1", MOV_PADRAO["1"], "razao_a"), ("2", MOV_PADRAO["2"], "razao_b"), ("3", MOV_PADRAO["3"], "objecao")):
        m = esq[ch]
        resumo = " ".join(x for x in (m.get("conceito"), m.get("angulo"), m.get("texto")) if x)
        partes_txt.append({"n": int(n), "movimento": rot, "texto": "%s Contra o que: %s %s: %s" % (esq["tese"], esq["contra_o_que"] or "(nao dito)", rot, cortar(resumo, 500))})
        if ch != "objecao":
            fid = "F%d" % (len(fios) + 1)
            mov_fio[n] = fid
            fios.append({"id": fid, "fio": "%s: %s" % (rot, cortar(resumo, 300)), "motivo": cortar(m.get("angulo") or m.get("conceito"), 120),
                         "apoia": "razao da tese (%s)" % (m.get("relacao") or m.get("relacao_com") or "veto"), "relacao": m.get("relacao", "")})
        if m.get("caminho"):
            src = caminhos[m["caminho"]]
            k0s[n] = {"0": {"serve": "sim", "motivo": "caminho da fase 1 (%s) que o veto ligou a esta tese" % m["caminho"], "tipo": src.get("tipo", ""),
                            "fonte": src.get("fonte", ""), "conceito": src.get("conceito", ""), "angulo": src.get("angulo", ""), "batido": False,
                            "fios": [mov_fio[n]] if n in mov_fio else [], "distante": False, "prova": "razao da tese, vinda do veto (fase 1, caminho %s)" % m["caminho"],
                            "k0": True, "origem_fase1": m["caminho"], "grau": src.get("grau", "")}}
    for nome_arq, dados in (("partes.json", partes_txt), ("esqueleto.json", esq), ("fios_propostos.json", {
            "tese": esq["tese"], "contra_o_que": esq["contra_o_que"],
            "fios": [dict(f, serve="sim") for f in fios]}), ("caminho.json", {
            "fio": esq["tese"], "modo": "auto", "densidade": "densa", "modo_tese": True, "tese": esq["tese"], "contra_o_que": esq["contra_o_que"],
            "roteiro": nome, "movimentos": movs, "movimento_fio": mov_fio, "distante_movimento": mov_dist, "fios": fios, "escolhas": {},
            "caminhos": k0s, "esqueleto_semente": sem, "freio": freio, "costura_valida": False})):
        gravar_json(os.path.join(tdir, nome_arq), dados, com_bak=True)
    gravar_json(os.path.join(a.pasta, "esqueleto.json"), esq, com_bak=True)
    gravar_teses_registro(nome, esq["tese"])
    print("TESE (%s): %s" % (esq["tese_id"], esq["tese"]))
    print("CONTRA O QUE: %s" % (esq["contra_o_que"] or "(nao dito)"))
    for rot, ch in (("Razao A", "razao_a"), ("Razao B", "razao_b"), ("Objecao", "objecao")):
        m = esq[ch]
        print("  %s: caminho %s | %s | %s%s" % (rot, m["caminho"] or "-", cortar(m.get("conceito"), 60), cortar(m.get("fonte"), 50),
                                              (" | relacao " + m["relacao"]) if m.get("relacao") else ""))
    print("DISTANTE (um so no roteiro): %s | semente %d%s" % (mov_dist, sem, " | FREIO " + freio if freio else ""))
    print("gravado: %s (partes.json, caminho.json, esqueleto.json, fios_propostos.json); proximo: tipos/vizinhos/marcar/escolher por parte nessa pasta, depois costura" % tdir)
    return 0


# ------------------------------------------------------------------ roteiros dele: unidades e indice
def listar_roteiros():
    out = []
    for raiz, canal in RAIZES:
        for dp, dn, fn in os.walk(raiz):
            dn[:] = [d for d in dn if not d.startswith("_") and d.lower() not in ("reels", "__pycache__", "trabalho")]
            for n in fn:
                if not n.lower().endswith(".txt") or any(x in n.lower() for x in EXCLUI_NOME):
                    continue
                p = os.path.join(dp, n)
                if os.path.getsize(p) < 800:
                    continue
                out.append((p, canal, os.path.relpath(p, os.path.dirname(raiz)).replace("\\", "/")))
    return out


def unidades_roteiros(janela=120):
    """[{uid, arquivo, canal, txt}]: janelas de ~120 palavras dos .txt e uma unidade por linha do REGISTRO_USADOS."""
    un = []
    for p, canal, rel in listar_roteiros():
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                pal = f.read().split()
        except OSError:
            continue
        for i in range(0, len(pal), janela):
            trecho = pal[i:i + janela]
            if len(trecho) < 25 and i > 0:
                continue
            un.append({"uid": "%s#%d" % (rel, i // janela + 1), "arquivo": rel, "canal": canal, "txt": " ".join(trecho)})
    if os.path.isfile(REGISTRO_VICIO):
        with open(REGISTRO_VICIO, encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
                t = " | ".join(um_espaco(r.get(k)) for k in ("tema", "exemplo_central", "gancho", "fecho") if um_espaco(r.get(k)))
                if t:
                    un.append({"uid": "registro:%s" % r.get("id"), "arquivo": "REGISTRO_USADOS:%s" % r.get("id"),
                               "canal": "registro/%s/%s" % (r.get("canal"), r.get("tipo")), "txt": t + " (%s)" % r.get("data")})
    return un


def importar_va():
    if ACERVO_SCRIPTS not in sys.path:
        sys.path.insert(0, ACERVO_SCRIPTS)
    import vetores_acervo as va
    return va


def importar_vaga():
    try:
        if VAGAS not in sys.path:
            sys.path.insert(0, VAGAS)
        import vaga
        return vaga
    except Exception as ex:
        print("AVISO: sem vaga.py (%s); seguindo sem vaga" % ex)
        return None


def ram_livre_gb():
    try:
        import psutil
        return psutil.virtual_memory().available / 2 ** 30
    except Exception:
        return 99.0


def esperar_ram(tentativas=5):
    livre = ram_livre_gb()
    for i in range(tentativas):
        livre = ram_livre_gb()
        if livre >= RAM_MIN_GB:
            return True, livre
        print("AVISO: RAM livre %.1f GB < %.1f; esperando 60 s (%d/%d)" % (livre, RAM_MIN_GB, i + 1, tentativas), flush=True)
        time.sleep(60)
    return ram_livre_gb() >= RAM_MIN_GB, ram_livre_gb()


class VagaOpcional:
    def __init__(self, rotulo):
        self.rotulo, self.v = rotulo, None

    def __enter__(self):
        vg = importar_vaga()
        if vg:
            self.v = vg.Vaga(tipo="whisper", rotulo=self.rotulo)  # tipo de modelo local (2 GB)
            self.v.__enter__()
        return self

    def __exit__(self, *x):
        if self.v:
            self.v.__exit__(*x)


def arq_indice():
    return os.path.join(INDICE, "unidades.npy"), os.path.join(INDICE, "unidades.json")


def carregar_indice():
    import numpy as np
    npy, js = arq_indice()
    if not (os.path.isfile(npy) and os.path.isfile(js)):
        return None, None
    return np.load(npy).astype("float32"), ler_json(js)


def cmd_indexar(a):
    import numpy as np
    os.makedirs(INDICE, exist_ok=True)
    un = unidades_roteiros()
    print("unidades: %d (%d arquivos)" % (len(un), len({u["arquivo"] for u in un})))
    ok, livre = esperar_ram()
    if not ok:
        print("RAM livre %.1f GB; indexar nao cabe agora. Rode depois." % livre)
        return 1
    mat0, meta0 = carregar_indice()
    antigo = {}
    if meta0 and not a.forcar:
        for i, (u, h) in enumerate(zip(meta0["uids"], meta0["hashes"])):
            antigo[(u, h)] = mat0[i]
    hashes = [hash_de(u["txt"]) for u in un]
    novos = [i for i, (u, h) in enumerate(zip(un, hashes)) if (u["uid"], h) not in antigo]
    print("a codificar: %d (reaproveitados: %d)" % (len(novos), len(un) - len(novos)))
    t0 = time.time()
    mat = np.zeros((len(un), 384), dtype="float32")
    for i, (u, h) in enumerate(zip(un, hashes)):
        if (u["uid"], h) in antigo:
            mat[i] = antigo[(u["uid"], h)]
    if novos:
        with VagaOpcional("vetores caminhos"):
            va = importar_va()
            mat[novos] = va.codifica([un[i]["txt"] for i in novos], "passage: ", threads=3, avisa=True)
    npy, js = arq_indice()
    bak(npy)
    bak(js)
    np.save(npy, mat.astype("float16"))
    gravar_json(js, {"modelo": "intfloat/multilingual-e5-small", "data": HOJE, "uids": [u["uid"] for u in un], "hashes": hashes,
                     "arquivos": [u["arquivo"] for u in un], "canais": [u["canal"] for u in un], "txt": [u["txt"] for u in un]})
    print("indice gravado em %s (%.0f s)" % (INDICE, time.time() - t0))
    return 0


def buscar_roteiros(consulta, k, usar_vetor=True):
    """(linhas, avisos): melhor unidade por arquivo, por sentido (ou por palavras se sem indice/RAM)."""
    import numpy as np
    avisos = []
    mat, meta = carregar_indice() if usar_vetor else (None, None)
    if mat is None:
        if usar_vetor:
            avisos.append("indice de roteiros ausente (rode: caminhos.py indexar); busca por palavras")
        un = unidades_roteiros()
        meta = {"uids": [u["uid"] for u in un], "arquivos": [u["arquivo"] for u in un], "canais": [u["canal"] for u in un], "txt": [u["txt"] for u in un]}
        toks = set(w for w in re.findall(r"\w{5,}", consulta.lower()))
        sims = np.array([len(toks & set(re.findall(r"\w{5,}", t.lower()))) / (1 + len(toks)) ** 0.5 for t in meta["txt"]], dtype="float32")
        modo = "palavras"
    else:
        va = importar_va()
        q = va.codifica([consulta], "query: ", threads=3)[0]
        sims = mat @ q
        modo = "sentido"
    melhor = {}
    for i, s in enumerate(sims):
        arq = meta["arquivos"][i]
        partes_arq = arq.split("/")
        if len(partes_arq) > 2 and partes_arq[0] == "roteiros":  # variacoes do mesmo roteiro contam como um so
            arq = "/".join(partes_arq[:2])
        if arq not in melhor or s > sims[melhor[arq]]:
            melhor[arq] = i
    top = sorted(melhor.values(), key=lambda i: -sims[i])[:k]
    out = []
    for i in top:
        out.append("- [roteiro/%s] %s | %s %.3f | %s" % (meta["canais"][i], meta["uids"][i], modo, sims[i], cortar(meta["txt"][i], 420)))
    return out, avisos


# ------------------------------------------------------------------ vizinhos
def resumo_escolhidos(c, ate):
    r = []
    for k in sorted(c["escolhas"], key=int):
        if int(k) < ate:
            e = c["escolhas"][k]
            r.append("parte %s: %s" % (k, palavras(e.get("angulo") or e.get("porque") or "", 15)))
    return " ".join(r)


def consulta_de(c, texto, ate):
    return "%s | fio: %s | antes: %s" % (palavras(texto, 120), palavras(c.get("fio"), 40), palavras(resumo_escolhidos(c, ate), 60))


STOP = set("""para como mais mas porque pelo pela pelos pelas uma umas uns esse essa esses essas isso aquilo aquele aquela esta este estes
estas quando onde quem qual quais entre sobre sempre ainda tambem depois antes ate sem sua suas seu seus nosso nossa fazer faz feito
tudo todo toda todos todas cada outro outra outros outras muito muita muitos muitas pouco pouca nada algo alguem ninguem
tem tinha ter tinham vai vamos voce voces gente coisa coisas parte aqui ali agora entao assim ainda mesmo mesma
nao sim pode podem pois pro pra mas nem dele dela deles delas deste desta disso nisso nesse nessa fica ficar""".split())


def sem_acento(s):
    import unicodedata
    return "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")


def consulta_curta(c, texto, n=7):
    """palavras de conteudo (nomes proprios e termos repetidos primeiro) da parte e do fio, para os vaults."""
    pontos = []
    for frase in re.split(r"(?<=[.!?])\s+", um_espaco(texto)):
        pontos.append(frase)
    pontuacao, ordem = {}, {}
    for fi, frase in enumerate(pontos):
        for j, w in enumerate(re.findall(r"[^\W\d_]+", frase)):
            base = sem_acento(w.lower())
            if base in STOP or (len(base) < 5 and not (w[0].isupper() and j > 0)):
                continue
            pontuacao[base] = pontuacao.get(base, 0) + 1 + (2 if (w[0].isupper() and j > 0) else 0)
            ordem.setdefault(base, (len(ordem), w.lower()))
    fio = sem_acento((c.get("fio") or "").lower())
    for base in pontuacao:
        if base in fio:
            pontuacao[base] += 1
    melhores = sorted(pontuacao, key=lambda b: (-pontuacao[b], ordem[b][0]))[:n]
    melhores.sort(key=lambda b: ordem[b][0])
    return " ".join(ordem[b][1] for b in melhores)


def linha_reel(cod, perfil, info, corte, rl=None):
    """uma linha por Reel, juntando o que os modos teses, exemplos, obras e ganchos dizem dele."""
    t, e, o, g = info.get("teses") or {}, info.get("exemplos") or {}, info.get("obras") or {}, info.get("ganchos") or {}
    base = t or e or o or g
    z = base.get("views_z", base.get("razao"))
    sim = base.get("sim")
    cab = "- [acervo] %s @%s" % (cod, perfil)
    if sim is not None and rl is not None:   # regua: o "sentido" e o posto fundido (0 a 1); BATIDO? vem do corte relativo (cosseno centrado)
        fala, cruz = rl.bruto_de(cod)
        cab += " | sentido %.3f (posto) | cos centrado fala %s ficha %s%s" % (
            sim, "-" if fala is None else "%.2f" % fala, "-" if cruz is None else "%.2f" % cruz, " BATIDO?" if rl.acima_do_corte(cod) else "")
    elif sim is not None:
        cab += " | sentido %.3f%s" % (sim, " BATIDO?" if sim >= corte else "")
    if z is not None:
        cab += " | desempenho z %.2f" % z
    if base.get("visualizacoes") is not None:
        cab += " | %s views" % base["visualizacoes"]
    partes = []
    if t.get("tese"):
        partes.append("tese: %s" % t["tese"])
    if t.get("crenca_contestada"):
        partes.append("contesta: %s" % t["crenca_contestada"])
    if e.get("exemplo_central"):
        partes.append("exemplo: %s" % e["exemplo_central"])
    ob = ", ".join(map(str, o.get("obras") or []))
    au = ", ".join(map(str, o.get("autores") or []))
    if ob or au:
        partes.append("obras: %s (%s)" % (ob or "?", au or "?"))
    if g.get("fala_25"):
        partes.append("abre: %s" % g["fala_25"])
    return cortar(cab + " | " + " | ".join(partes), MAX_LINHA)


BATIDO_REGUA = {}   # preenchido por fonte_acervo quando a regua esta ligada


def fonte_acervo(consulta, k, corte, com_vetor):
    """(linhas, perfis_acima_do_corte, avisos); um unico processo, modelo carregado uma vez; 1 linha por Reel.
    Com a regua ligada (regua_lib), o ranking por sentido do achar passa a ser o da regua (espaco centrado, fusao de postos)
    e o batido e relativo: perfis distintos acima do percentil 99,9 dos pares ao acaso."""
    if ACERVO_SCRIPTS not in sys.path:
        sys.path.insert(0, ACERVO_SCRIPTS)
    import achar
    rl = regua() if com_vetor else None
    va, original, memo, ultimo = None, None, {}, [None]
    if rl is not None:
        va = importar_va()
        original = va.ranking_sentido

        def _rank(texto, fontes=("transcricao", "ficha"), threads=None):
            if texto not in memo:
                memo[texto] = rl.ranking(texto, va, threads)
            ultimo[0] = texto
            return memo[texto]
        va.ranking_sentido = _rank
    avisos, falhas, reels, ordem, batido = [], [], {}, [], None
    try:
        for modo in MODOS_ACERVO:
            try:
                r = achar.buscar(modo, consulta, {"sentido": com_vetor, "max_por_perfil": 1, "limite": 30, "teste": True}, registrar=False)
            except Exception as ex:
                falhas.append("FALHOU: acervo/%s: %s" % (modo, cortar(ex, 200)))
                continue
            avisos += ["%s: %s" % (modo, x) for x in r["avisos"]]
            if modo == "teses" and rl is None:
                batido = len({l.get("perfil") for l in r["linhas"] if l.get("sim") is not None and l["sim"] >= corte})
            for l in r["linhas"]:
                cod = l.get("codigo")
                if cod not in reels:
                    reels[cod] = {"perfil": l.get("perfil")}
                    ordem.append(cod)
                reels[cod][modo] = l
        if rl is not None and ultimo[0] is not None:
            rl.ranking_refazer_bruto(ultimo[0])
            b = rl.batido_relativo()
            BATIDO_REGUA.clear()
            if b:
                batido = b[0]
                BATIDO_REGUA.update({"perfis": b[0], "minimo": b[1], "corte": b[2], "maior": max(rl._cache["ultimo_bruto"]["fala"].values())})
    finally:
        if va is not None:
            va.ranking_sentido = original
    # ordem do ranking de teses (igual nos modos); os k de cima, 1 por perfil
    linhas = ["### Reels mais proximos (%d de %d; sentido e desempenho do Reel)" % (min(k, len(ordem)), len(ordem))]
    for cod in ordem[:k]:
        linhas.append(linha_reel(cod, reels[cod]["perfil"], reels[cod], corte, rl))
    return linhas + falhas, batido, avisos


def extrair_pacote(caminho, secoes, por_secao, total, rotulo):
    """linhas curtas de um pacote .md de pesquisa: bullets das secoes pedidas, cortados."""
    out, sec, sub, cont = [], "", "", {}
    with open(caminho, encoding="utf-8", errors="replace") as f:
        for linha in f:
            linha = linha.rstrip("\n")
            if linha.startswith("## "):
                sec, sub = linha, ""
            elif linha.startswith("### "):
                sub = linha
            elif linha.startswith("- ") and any(sec.startswith(s) for s in secoes):
                if re.match(r"- (termos|n.o reconhecidos|bases)\b", linha):  # metadados da busca, nao conteudo
                    continue
                k = (sec, sub)
                if cont.get(k, 0) < por_secao and len(out) < total:
                    cont[k] = cont.get(k, 0) + 1
                    out.append("- [%s] %s" % (rotulo, cortar(linha[2:], MAX_LINHA)))
    return out


def rodar_pesquisa(script, consulta, saida, timeout, extra=()):
    cmd = [PYTHON, "-X", "utf8", script, consulta] + list(extra) + ["--saida", saida]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return False, "tempo esgotado (%d s)" % timeout, time.time() - t0
    if r.returncode != 0 or not os.path.isfile(saida):
        return False, "codigo %s: %s" % (r.returncode, cortar((r.stderr or r.stdout)[-300:], 250)), time.time() - t0
    return True, "", time.time() - t0


def palavras_conteudo(s):
    """palavras de conteudo (5 letras ou mais, sem acento, fora as vazias) de um texto."""
    return {b for b in (sem_acento(w.lower()) for w in re.findall(r"[^\W\d_]{5,}", s or "")) if b not in STOP}


def candidatos_acervo_fio(texto_fio, n, com_vetor):
    """Reels do acervo mais proximos do fio sozinho: [(codigo, perfil, sim_fio, texto)] (1 por perfil)."""
    if ACERVO_SCRIPTS not in sys.path:
        sys.path.insert(0, ACERVO_SCRIPTS)
    import achar
    r = achar.buscar("teses", palavras(texto_fio, 80), {"sentido": com_vetor, "max_por_perfil": 1, "limite": 30, "teste": True}, registrar=False)
    out = []
    for l in r["linhas"][:n]:
        t = um_espaco(" ".join(str(l.get(k) or "") for k in ("tese", "crenca_contestada")))
        if t:
            out.append((l.get("codigo"), l.get("perfil"), l.get("sim"), t))
    return out


def sims_parte(texto, textos, com_vetor):
    """semelhanca de cada texto com a parte: cosseno dos vetores ou, sem vetores, n. de palavras de conteudo em comum."""
    if com_vetor:
        va = importar_va()
        q = va.codifica([palavras(texto, 120)], "query: ", threads=3)[0]
        m = va.codifica([cortar(t, 600) for t in textos], "passage: ", threads=3)
        rl = regua()
        if rl is not None:   # espaco da ficha, centrado: sem o fundo comum, "distante" quer dizer distante de verdade
            return [float(x) for x in rl.centrado_para(q, m)], "vetores centrados"
        return [float(x) for x in (m @ q)], "vetores"
    pp = palavras_conteudo(texto)
    return [float(len(pp & palavras_conteudo(t))) for t in textos], "palavras em comum"


def secao_distantes(c, texto, cands_teoria, com_vetor, tempos, rot_dist=3):
    """secao 'Distantes': por fio, itens do acervo e da teoria que servem ao fio e tem a MENOR semelhanca com a parte."""
    out = ["## Distantes (servem ao fio, mas com baixa semelhanca com a parte; o caminho DISTANTE de cada parte sai daqui)"]
    for f in c["fios"]:
        out.append("### Fio %s: %s" % (f["id"], cortar(f["fio"], 200)))
        t0 = time.time()
        cands = []
        try:
            for cod, perfil, sf, t in candidatos_acervo_fio(f["fio"], 12, com_vetor):
                cands.append(("acervo", "%s @%s" % (cod, perfil), sf, t))
        except Exception as ex:
            out.append("FALHOU: distantes acervo: %s" % cortar(ex, 200))
        for it in cands_teoria.get(f["id"], []):
            cands.append(("teoria", "", None, it))
        if not cands:
            out.append("(sem candidatos)")
            continue
        try:
            sims, modo = sims_parte(texto, [x[3] for x in cands], com_vetor)
        except Exception as ex:
            out.append("FALHOU: distantes semelhanca: %s" % cortar(ex, 200))
            continue
        ordem = sorted(range(len(cands)), key=lambda i: sims[i])
        for origem in ("acervo", "teoria"):
            for i in [j for j in ordem if cands[j][0] == origem][:rot_dist]:
                _, quem, sf, t = cands[i]
                sfs = "" if sf is None else " | sentido do fio %.3f" % sf
                sp = ("%.3f" % sims[i]) if modo.startswith("vetores") else ("%d palavras" % sims[i])
                out.append(cortar("- [distante/%s] %s%s | semelhanca com a parte %s (%s; menor = mais distante) | %s" % (
                    origem, quem, sfs, sp, modo, t), MAX_LINHA))
        tempos["distantes_" + f["id"]] = time.time() - t0
    return out + [""]


def cmd_vizinhos(a):
    c = carregar_caminho(a.pasta)
    dens = aplicar_densidade(a, c)
    partes = carregar_partes(a.pasta)
    texto = texto_parte(partes, a.parte)
    k = a.por_fonte
    tese_m = modo_tese(c)
    mov = (c.get("movimentos") or {}).get(str(a.parte), "") if tese_m else ""
    densa_antiga = dens == "densa" and not tese_m
    if densa_antiga and not c.get("fios"):
        sys.exit("densa: faltam os fios sorteados (rode: fios --pasta P --propostos fios.json)")
    fios = c["fios"] if densa_antiga else [None]   # modo tese: a consulta e tese + contra + razao do movimento (o texto da parte), sem secao por fio
    consulta = consulta_de(c, texto, a.parte)
    curta = consulta_curta(c, texto)
    t_ini = time.time()
    tempos = {}
    fonte_leve = None
    if dens == "leve":
        fl = c.setdefault("fonte_leve", {})
        if str(a.parte) in fl:
            fonte_leve = fl[str(a.parte)]["fonte"]
        else:
            sem = semente_de(a)
            rec = recentes()
            fonte_leve = sorteio_ponderado(random.Random(sem), list(FONTES_LEVE), [peso_de(rec, fonte=x) for x in FONTES_LEVE], 1)[0]
            fl[str(a.parte)] = {"fonte": fonte_leve, "semente": sem, "data": HOJE}
            c.setdefault("sorteios", []).append({"parte": a.parte, "o_que": "fonte_leve", "semente": sem, "data": HOJE})
            salvar_caminho(a.pasta, c)
    usa = {"acervo": True, "roteiros": dens != "leve" or fonte_leve == "roteiros",
           "teoria": (dens != "leve" or fonte_leve == "teoria") and not a.sem_teoria,
           "pd": (dens != "leve" or fonte_leve == "pd") and not a.sem_pd}
    saida = ["# Vizinhos da parte %d (%s) | densidade %s" % (a.parte, HOJE, dens), "",
             "Consulta por sentido: " + cortar(consulta, 600), "Consulta curta (vaults): " + cortar(curta, 200), ""]
    if fonte_leve:
        saida += ["Densidade leve: acervo + 1 fonte sorteada: %s (semente %s). As outras fontes ficam de fora de proposito." % (
            fonte_leve, c["fonte_leve"][str(a.parte)]["semente"]), ""]
    if tese_m:
        saida += ["TESE (toda parte prova esta frase): %s" % (tese_de(c) or "(SEM TESE)"),
                  "Contra o que: %s" % (c.get("contra_o_que") or "(nao dito)"),
                  "Movimento da parte %d: %s (a consulta e tese + razao; o caminho da fase 1 esta como k=0; o novo caminho tem de ser de FONTE DIFERENTE dela)%s" % (
                      a.parte, mov, "; ESTE e o movimento do unico DISTANTE do roteiro" if mov == c.get("distante_movimento") else ""), ""]
    elif dens == "densa":
        saida += ["TESE (toda parte prova esta frase): %s" % (tese_de(c) or "(SEM TESE: rode fios com a tese)"), ""]
        saida += ["Densidade densa: uma secao por fio (%s); depois a secao Distantes. Cada caminho liga pelo menos 2 fios; um por parte e DISTANTE." % ", ".join(f["id"] for f in fios), ""]
    saida += ["Regra: item marcado BATIDO? ou a fonte com BATIDO no topo nao vira caminho (muitos perfis ja disseram). Cada linha: fonte, codigo, trecho.", ""]
    ok_ram, livre = (True, ram_livre_gb())
    com_vetor = True
    if not a.sem_vetor:
        ok_ram, livre = esperar_ram()
        com_vetor = ok_ram
    if not com_vetor:
        saida.append("AVISO: RAM livre %.1f GB; vetores pulados, busca por palavras." % livre)

    # fase A: vaults (processos proprios, um por vez), por fio na densa
    vaults = {}      # (id_do_fio, nome) -> linhas
    teoria_dist = {}  # id_do_fio -> textos da teoria, consulta so com o fio (secao Distantes)
    for f in fios:
        fid = f["id"] if f else ""
        c_f = dict(c, fio=f["fio"]) if f else c
        curta_f = consulta_curta(c_f, texto)
        for nome, script, secoes, rot, extra, tmo in (
                ("teoria", PESQ_TEORIA, ("## 0", "## 1", "## 2"), "teoria", ("--rapido",), 300),
                ("pd", PESQ_PD, ("## 1", "## 2"), "pratica_deliberada", (), 120)):
            if not usa[nome]:
                vaults[(fid, nome)] = ["FALHOU: pulada por opcao" if (a.sem_teoria if nome == "teoria" else a.sem_pd) else
                                       "(pulada: densidade leve, a fonte sorteada desta parte e %s)" % fonte_leve, ""]
                continue
            arq = os.path.join(a.pasta, "vizinhos_parte_%d_%s%s.md" % (a.parte, nome, ("_" + fid) if fid else ""))
            ok, motivo, dt = rodar_pesquisa(script, curta_f, arq, tmo, extra)
            tempos[nome + (("_" + fid) if fid else "")] = dt
            if not ok:
                vaults[(fid, nome)] = ["FALHOU: %s" % motivo, ""]
                continue
            itens = extrair_pacote(arq, secoes, 2, k * 3, rot)
            vaults[(fid, nome)] = (itens or ["FALHOU: pacote sem itens reconheciveis"]) + ["(pacote inteiro: %s)" % arq, ""]
        if densa_antiga and not a.sem_teoria:
            arq = os.path.join(a.pasta, "vizinhos_parte_%d_teoria_dist_%s.md" % (a.parte, fid))
            ok, motivo, dt = rodar_pesquisa(PESQ_TEORIA, consulta_curta(c_f, f["fio"]), arq, 300, ("--rapido",))
            tempos["teoria_dist_" + fid] = dt
            if ok:
                teoria_dist[fid] = [re.sub(r"^- \[teoria\] ", "", x) for x in extrair_pacote(arq, ("## 0", "## 1", "## 2"), 2, 8, "teoria")]

    # fase B: acervo, roteiros dele e distantes (mesmo processo, modelo carregado uma vez, sob vaga)
    vet = {}  # id_do_fio -> (ac_linhas, batido, ac_av, ro_linhas, ro_av)
    regs = {}  # id_do_fio -> BATIDO_REGUA da consulta
    dist = []
    with VagaOpcional("vizinhos caminhos parte %d" % a.parte) if com_vetor else VagaNula():
        for f in fios:
            fid = f["id"] if f else ""
            consulta_f = consulta_de(dict(c, fio=f["fio"]), texto, a.parte) if f else consulta
            t0 = time.time()
            batido, ac_linhas, ac_av, ro_linhas, ro_av = None, [], [], [], []
            BATIDO_REGUA.clear()
            try:
                ac_linhas, batido, ac_av = fonte_acervo(consulta_f, k, a.corte, com_vetor)
            except Exception as ex:
                ac_linhas = ["FALHOU: acervo: %s" % cortar(ex, 250)]
            tempos["acervo" + (("_" + fid) if fid else "")] = time.time() - t0
            t0 = time.time()
            if usa["roteiros"]:
                try:
                    ro_linhas, ro_av = buscar_roteiros(consulta_f, k * 2, com_vetor)
                except Exception as ex:
                    ro_linhas, ro_av = ["FALHOU: roteiros dele: %s" % cortar(ex, 250)], []
                tempos["roteiros" + (("_" + fid) if fid else "")] = time.time() - t0
            else:
                ro_linhas = ["(pulada: densidade leve, a fonte sorteada desta parte e %s)" % fonte_leve]
            vet[fid] = (ac_linhas, batido, ac_av, ro_linhas, ro_av)
            regs[fid] = dict(BATIDO_REGUA)
        if densa_antiga:
            dist = secao_distantes(c, texto, teoria_dist, com_vetor, tempos)
        elif tese_m and mov == c.get("distante_movimento"):   # o unico distante do roteiro: acervo longe da parte, perto da tese
            dist = secao_distantes({"fios": [{"id": "T", "fio": tese_de(c)}]}, texto, {}, com_vetor, tempos)

    # banco de caminhos (5a fonte): fora do bloco da vaga (o banco abre a sua propria, se precisar de vetores)
    bancos = {}
    try:
        cq = qualidade()
        excl = cq.nome_roteiro(entrega_de(a.pasta))
        for f in fios:
            fid = f["id"] if f else ""
            consulta_f = consulta_de(dict(c, fio=f["fio"]), texto, a.parte) if f else consulta
            t0 = time.time()
            res, modo_b = cq.buscar_banco(consulta_f, k=3, com_vetor=com_vetor, excluir_roteiro=excl)
            bancos[fid] = ([cq.linha_banco(r) for r in res] if res else ["(banco sem caminho proximo ou ainda vazio)"], modo_b)
            tempos["banco" + (("_" + fid) if fid else "")] = time.time() - t0
    except Exception as ex:
        bancos = {(f["id"] if f else ""): (["FALHOU: banco de caminhos: %s" % cortar(ex, 200)], "") for f in fios}

    # montagem
    for f in fios:
        fid = f["id"] if f else ""
        h = "###" if f else "##"
        if f:
            saida += ["## Fio %s: %s" % (fid, cortar(f["fio"], 300)), ""]
        ac_linhas, batido, ac_av, ro_linhas, ro_av = vet[fid]
        saida.append("%s 1. Acervo (Reels de outros psicologos, por sentido, 1 por perfil)" % h)
        rg = regs.get(fid) or {}
        if batido is not None and rg:
            saida.append("Regua centrada: maior cosseno centrado (fala) %.3f; %d perfis distintos acima do corte relativo %.3f (percentil 99,9 de pares ao acaso); minimo para BATIDO: %d." % (
                rg["maior"], rg["perfis"], rg["corte"], rg["minimo"]))
            saida.append(("BATIDO: %d perfis acima do corte relativo (minimo %d, acima de 90%% de uma amostra ao acaso); a ideia central ja esta muito dita." % (batido, rg["minimo"]))
                         if batido >= rg["minimo"] else ("nao batido: %d perfis acima do corte relativo (minimo %d)." % (batido, rg["minimo"])))
        elif batido is not None:
            marca = "BATIDO: %d perfis acima do corte %.2f no modo teses (limiar %d); a ideia central ja esta muito dita." % (batido, a.corte, LIMIAR_BATIDO) \
                if batido >= LIMIAR_BATIDO else "nao batido: %d perfis acima do corte %.2f no modo teses (limiar %d)." % (batido, a.corte, LIMIAR_BATIDO)
            saida.append(marca)
        saida += [cortar("AVISO: " + x, MAX_LINHA) for x in ac_av] + ac_linhas + [""]
        saida.append("%s 2. Roteiros e Reels dele (Raposa e Allos) e registro de usados" % h)
        saida += [cortar("AVISO: " + x, MAX_LINHA) for x in ro_av] + ro_linhas + [""]
        saida.append("%s 3. Vault Teoria (Jung e teoria)" % h)
        saida += vaults[(fid, "teoria")]
        saida.append("%s 4. Vault Pratica deliberada" % h)
        saida += vaults[(fid, "pd")]
        saida.append("%s 5. Banco de caminhos (itens \"do banco\": caminhos antigos de qualquer lente, busca por %s; o banco nao ranqueia; se usar um, ponha o banco_id no json do caminho)" % (h, bancos[fid][1] or "-"))
        saida += bancos[fid][0] + [""]
    saida += dist
    saida.append("Tempos (s): " + ", ".join("%s %.1f" % (n, t) for n, t in tempos.items()) + ", total %.1f" % (time.time() - t_ini))
    # trava dura: nenhuma linha passa de 1.900 caracteres
    final = [x if len(x) < 1900 else x[:1890] + "..." for x in saida]
    p = os.path.join(a.pasta, "vizinhos_parte_%d.md" % a.parte)
    bak(p)
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(final) + "\n")
    print("gravado %s (%d linhas, maior %d car.); densidade %s; total %.1f s; %s" % (
        p, len(final), max(len(x) for x in final), dens, time.time() - t_ini,
        ", ".join("%s %.1f" % (n, t) for n, t in tempos.items())))
    return 0


class VagaNula:
    def __enter__(self):
        return self

    def __exit__(self, *x):
        pass


# ------------------------------------------------------------------ marcar, escolher, trocar
def cmd_marcar(a):
    c = carregar_caminho(a.pasta)
    dens = aplicar_densidade(a, c)
    tese_m = modo_tese(c)
    densa_antiga = dens == "densa" and not tese_m
    cat = {t["id"] for t in tipos_catalogo()}
    itens = []
    if a.json is not None:
        arq = a.json or os.path.join(a.pasta, "caminhos_parte_%d.json" % a.parte)
        d = ler_json(arq)
        if d is None:
            sys.exit("nao achei %s" % arq)
        itens = d["caminhos"] if isinstance(d, dict) else d
    else:
        if not (a.caminho is not None and a.serve):
            sys.exit("marcar: informe --json ou (--caminho e --serve)")
        itens = [{"k": a.caminho, "serve": a.serve, "motivo": a.motivo, "tipo": a.tipo, "fonte": a.fonte,
                  "conceito": a.conceito, "angulo": a.angulo, "batido": a.batido,
                  "fios": [x for x in re.split(r"[,; ]+", a.fios or "") if x], "distante": a.distante, "prova": a.prova,
                  "tese_candidata": a.tese_candidata, "contra_o_que": a.contra_o_que, "grau": a.grau}]
    ids_fio = {f["id"].lower(): f["id"] for f in c.get("fios") or []}
    erros = []

    def kdo(it):
        k = it.get("k")
        return str(k if k is not None else it.get("caminho"))

    if densa_antiga:  # validacao antes de gravar qualquer coisa
        if not ids_fio:
            erros.append("faltam os fios sorteados (rode: fios)")
        for it in itens:
            fs = it.get("fios") or []
            if isinstance(fs, str):
                fs = [x for x in re.split(r"[,; ]+", fs) if x]
            vistos = {ids_fio[str(x).lower()] for x in fs if str(x).lower() in ids_fio}
            desconhecidos = [x for x in fs if str(x).lower() not in ids_fio]
            if desconhecidos:
                erros.append("caminho %s: fio(s) %s nao existem (fios: %s)" % (kdo(it), desconhecidos, ", ".join(ids_fio.values())))
            elif len(vistos) < 2:
                erros.append("caminho %s: densa exige campo \"fios\" com pelo menos 2 fios (veio %s)" % (kdo(it), sorted(vistos)))
            it["fios"] = sorted(vistos)
            if str(it.get("serve", "")).lower() in ("sim", "s", "true", "1") and not um_espaco(it.get("prova")):
                erros.append("caminho %s: serve=sim na densa exige \"prova\" (uma frase: como prova a tese, como razao, exemplo ou objecao respondida)" % kdo(it))
        if a.json is not None:
            ja = c.get("caminhos", {}).get(str(a.parte), {})
            novos = {kdo(it): it for it in itens}
            ndist = sum(1 for kk, it in novos.items() if it.get("distante") in (True, "sim", "true", 1)) + \
                sum(1 for kk, v in ja.items() if kk not in novos and v.get("distante"))
            if ndist != 1:
                erros.append("densa exige exatamente 1 caminho com \"distante\": true por parte (achei %d)" % ndist)
    elif tese_m:   # modo tese: cada caminho serve a UMA razao; prova obrigatoria; fonte diferente do k=0; um so distante no roteiro
        mov = (c.get("movimentos") or {}).get(str(a.parte), "")
        if not mov:
            erros.append("a parte %d nao tem movimento no caminho.json (rode: teses --sortear)" % a.parte)
        ja = c.get("caminhos", {}).get(str(a.parte), {})
        k0 = ja.get("0") or {}
        padrao_fio = (c.get("movimento_fio") or {}).get(str(a.parte))
        for it in itens:
            kk = kdo(it)
            sim = str(it.get("serve", "")).lower() in ("sim", "s", "true", "1")
            if kk == "0":
                erros.append("caminho 0 e o da fase 1 (gravado por teses --sortear); marque os novos com k >= 1")
            fs = it.get("fios") or []
            if isinstance(fs, str):
                fs = [x for x in re.split(r"[,; ]+", fs) if x]
            vistos = {ids_fio[str(x).lower()] for x in fs if str(x).lower() in ids_fio}
            desconhecidos = [x for x in fs if str(x).lower() not in ids_fio]
            if desconhecidos:
                erros.append("caminho %s: fio(s) %s nao existem (razoes: %s)" % (kk, desconhecidos, ", ".join(ids_fio.values())))
            elif len(vistos) > 1:
                erros.append("caminho %s: no modo tese cada caminho serve a UMA razao (veio %s)" % (kk, sorted(vistos)))
            it["fios"] = sorted(vistos) or ([padrao_fio] if padrao_fio else [])
            if sim and not um_espaco(it.get("prova")):
                erros.append("caminho %s: serve=sim exige \"prova\" (uma frase: como prova a tese, como razao, exemplo ou objecao respondida)" % kk)
            if sim and k0.get("fonte") and um_espaco(it.get("fonte")) and mesma_fonte(k0.get("fonte"), it.get("fonte")):
                erros.append("caminho %s: a fonte tem de ser diferente da do k=0 (%s)" % (kk, cortar(k0.get("fonte"), 60)))
        alvo = 1 if mov == c.get("distante_movimento") else 0
        if a.json is not None:
            novos = {kdo(it): it for it in itens}
            ndist = sum(1 for kk, it in novos.items() if it.get("distante") in (True, "sim", "true", 1)) + \
                sum(1 for kk, v in ja.items() if kk not in novos and v.get("distante"))
            if ndist != alvo:
                erros.append("modo tese: o movimento %s deve ter %d caminho(s) distante (o unico distante do roteiro esta em %s; achei %d)" % (
                    mov, alvo, c.get("distante_movimento"), ndist))
        elif alvo == 0 and any(it.get("distante") for it in itens):
            erros.append("modo tese: so o movimento %s leva o caminho distante" % c.get("distante_movimento"))
    if erros:
        print("ERRO marcar (%s), nada gravado:\n  " % ("modo tese" if tese_m else "densa") + "\n  ".join(erros))
        return 1
    cm = c.setdefault("caminhos", {}).setdefault(str(a.parte), {})
    sem_campos = []
    for it in itens:
        k = kdo(it)
        serve = str(it.get("serve", "")).lower()
        serve = "sim" if serve in ("sim", "s", "true", "1") else "nao"
        if serve == "nao" and not um_espaco(it.get("motivo")):
            print("AVISO: caminho %s marcado nao sem motivo" % k)
        if it.get("tipo") and it["tipo"] not in cat:
            print("AVISO: tipo %r fora do catalogo (%s)" % (it["tipo"], ", ".join(sorted(cat))))
        cm[k] = {"serve": serve, "motivo": um_espaco(it.get("motivo")), "tipo": it.get("tipo") or "", "fonte": (it.get("fonte") or "").lower(),
                 "conceito": um_espaco(it.get("conceito")), "angulo": palavras(it.get("angulo"), 8), "batido": bool(it.get("batido"))}
        tc, co, gr = um_espaco(it.get("tese_candidata")), um_espaco(it.get("contra_o_que")), um_espaco(it.get("grau")).lower()
        if tc:
            cm[k]["tese_candidata"] = tc
        if co:
            cm[k]["contra_o_que"] = co
        if gr:
            cm[k]["grau"] = gr
            if gr not in GRAUS:
                print("AVISO: caminho %s: grau %r fora da lista (%s)" % (k, gr, " | ".join(GRAUS)))
        if serve == "sim" and not tese_m and not (tc and co and gr):
            sem_campos.append("%s(%s)" % (k, ",".join(n for n, v in (("tese_candidata", tc), ("contra_o_que", co), ("grau", gr)) if not v)))
        if dens == "densa":
            cm[k]["fios"] = it.get("fios") or []
            cm[k]["distante"] = it.get("distante") in (True, "sim", "true", 1)
            if um_espaco(it.get("prova")):
                cm[k]["prova"] = um_espaco(it.get("prova"))
            td = c.get("tipo_distante", {}).get(str(a.parte))
            if cm[k]["distante"] and td and cm[k]["tipo"] and cm[k]["tipo"] != td:
                print("AVISO: caminho %s e distante mas o tipo %s nao e o tipo DISTANTE sorteado (%s)" % (k, cm[k]["tipo"], td))
        if cm[k]["batido"] and serve == "sim":
            cm[k]["serve"] = "nao"
            cm[k]["motivo"] = ("BATIDO fora. " + cm[k]["motivo"]).strip()
            print("caminho %s: batido, nao entra como serve" % k)
    if sem_campos:
        print("AVISO: faltam campos da fase 1 do modo tese (so aviso) em: %s" % "; ".join(sem_campos))
    salvar_caminho(a.pasta, c)
    print("parte %d: %d caminho(s) marcados; servem: %s" % (a.parte, len(cm), [k for k, v in cm.items() if v["serve"] == "sim"]))
    if dens == "densa":
        nd = [k for k, v in cm.items() if v.get("distante")]
        if tese_m:
            print("distante: %s (movimento %s; o unico distante do roteiro esta em %s)" % (nd or "nenhum", (c.get("movimentos") or {}).get(str(a.parte)), c.get("distante_movimento")))
        else:
            print("distante: %s" % (nd or "NENHUM (marque um caminho com distante: true)"))
            if len(nd) != 1 and a.json is None:
                print("AVISO: densa exige exatamente 1 caminho distante por parte (hoje %d)" % len(nd))
    return 0


def _gravar_escolha(a, c, k, porque, auto, info, troca):
    cm = c.get("caminhos", {}).get(str(a.parte), {}).get(str(k), {})
    ant = c["escolhas"].get(str(a.parte))
    e = {"caminho": int(k), "porque": um_espaco(porque), "auto": auto, "data": HOJE, "tipo": cm.get("tipo", ""), "fonte": cm.get("fonte", ""),
         "conceito": cm.get("conceito", ""), "angulo": cm.get("angulo", "")}
    if cm.get("fios"):
        e["fios"] = cm["fios"]
    if cm.get("fios") or "distante" in cm:   # modo tese: a Objecao nao tem fio, mas pode ser o distante
        e["distante"] = bool(cm.get("distante"))
    if info:
        e["sorteio"] = info
    if troca:
        e["trocado_de"] = ant.get("caminho") if ant else None
    c["escolhas"][str(a.parte)] = e
    if troca:
        c["costura_valida"] = False
    else:
        c.setdefault("costura_valida", False)
    salvar_caminho(a.pasta, c)
    acrescentar_registro({"data": HOJE, "roteiro": nome_roteiro(a.pasta, c), "parte": a.parte, "tipo": e["tipo"], "fonte": e["fonte"],
                          "conceito": e["conceito"], "angulo": e["angulo"], "modo": "auto" if auto else "ele", "status": "troca" if troca else "ativo"})
    print("parte %d: caminho %s %s (tipo %s, fonte %s)%s" % (a.parte, k, "trocado" if troca else "escolhido", e["tipo"] or "?", e["fonte"] or "?",
                                                              "; costura INVALIDADA, refazer so a costura" if troca else ""))
    if roteiro_fechou(a.pasta, c):
        imprimir_pergunta_crivo()


def _escolha(a, troca):
    c = carregar_caminho(a.pasta)
    carregar_partes(a.pasta)
    auto = bool(a.auto)
    if auto and c.get("modo") == "ele":
        print("modo ele: o sorteio da escolha e ignorado; informe --caminho K.")
        auto = False
        if not a.caminho:
            return 2
    info, k = None, a.caminho
    if auto:
        cm = c.get("caminhos", {}).get(str(a.parte), {})
        cand = [(kk, v) for kk, v in sorted(cm.items(), key=lambda x: int(x[0])) if v["serve"] == "sim" and not v.get("batido")]
        if not cand:
            print("sem caminho marcado serve=sim na parte %d (rode: marcar)" % a.parte)
            return 1
        rec = recentes()
        pesos = [peso_de(rec, v.get("tipo"), v.get("fonte"), v.get("conceito")) for _, v in cand]
        sem = semente_de(a)
        k = sorteio_ponderado(random.Random(sem), [kk for kk, _ in cand], pesos, 1)[0]
        info = {"semente": sem, "candidatos": {kk: round(w, 4) for (kk, _), w in zip(cand, pesos)}}
        print("sorteio entre %s, pesos %s -> caminho %s (semente %d)" % ([kk for kk, _ in cand], [round(w, 3) for w in pesos], k, sem))
        if not a.porque:
            a.porque = "sorteio entre os que servem ao fio, pesos por uso recente de tipo, fonte e conceito"
    if k is None:
        print("informe --caminho K ou --auto")
        return 2
    tipos = c.get("tipos_sorteados", {}).get(str(a.parte))
    t = c.get("caminhos", {}).get(str(a.parte), {}).get(str(k), {}).get("tipo")
    if tipos and t and t not in tipos:
        print("AVISO: o tipo %s do caminho %s nao esta entre os sorteados da parte (%s)" % (t, k, ", ".join(tipos)))
    _gravar_escolha(a, c, k, a.porque or "", auto, info, troca)
    return 0


def cmd_escolher(a):
    return _escolha(a, False)


def cmd_trocar(a):
    return _escolha(a, True)


BLOCO_TESE = """UMA TESE S\u00d3 (densa, 18/12): o roteiro defende a TESE acima e nada mais. A abertura a promete (ou a p\u00f5e em d\u00favida), cada parte a prova (raz\u00e3o, exemplo ou obje\u00e7\u00e3o respondida) e o fecho a afirma com as palavras dela. Os fios entram como raz\u00f5es da tese que se somam, nunca como assuntos paralelos. Refer\u00eancia, exemplo ou cita\u00e7\u00e3o que n\u00e3o prova a tese sai da fala, por boa que seja (fica no banco). Teste antes de gravar: resuma cada parte numa frase que comece por "porque", "por exemplo" ou "mesmo que" e termine na tese; a parte que n\u00e3o couber se corta ou se refaz. No roteiro_final.md: a linha "Tese: <frase>" logo abaixo do t\u00edtulo do roteiro (antes da Parte 1) e, em cada parte, a 3\u00aa marca "Prova da tese: <a frase do teste>"."""

BLOCO_TESE_MODO = """UMA TESE S\u00d3 (modo tese, 18/12): o roteiro defende a TESE acima e nada mais. A abertura a promete (ou a p\u00f5e em d\u00favida), cada parte a prova (raz\u00e3o, exemplo ou obje\u00e7\u00e3o respondida) e o fecho mostra a tese em a\u00e7\u00e3o no caso da abertura, sem repeti-la como moral. No m\u00e1ximo Raz\u00e3o A, Raz\u00e3o B e uma obje\u00e7\u00e3o; bloco da partida que n\u00e3o serve a elas sai, com a marca Cortada. Os movimentos entram como raz\u00f5es da tese que se somam, nunca como assuntos paralelos. Refer\u00eancia, exemplo ou cita\u00e7\u00e3o que n\u00e3o prova a tese sai da fala, por boa que seja (fica no banco). Teste antes de gravar: resuma cada parte numa frase que comece por "porque", "por exemplo" ou "mesmo que" e termine na tese; a parte que n\u00e3o couber se corta ou se refaz. No roteiro_final.md: a linha "Tese: <frase>" (e "Contra o qu\u00ea: <frase>") logo abaixo do t\u00edtulo do roteiro (antes da Parte 1) e, em cada parte, as marcas "Movimento:" e "Prova da tese: <a frase do teste>"."""

PONTE_FRASE = "PONTE E RAZ\u00c3O: cada afirma\u00e7\u00e3o com ponte e raz\u00e3o, cada termo com contexto; corte afirma\u00e7\u00e3o, nunca a explica\u00e7\u00e3o."
BLOCO_TESE = BLOCO_TESE + "\n" + PONTE_FRASE
BLOCO_TESE_MODO = BLOCO_TESE_MODO + "\n" + PONTE_FRASE

PEDIDO_MARCAS_TESE = """MARCAS NO roteiro_final.md (so no .md; o .txt leva apenas a fala): logo abaixo do titulo de cada parte:
  Movimento: abertura | Raz\u00e3o A | Raz\u00e3o B | Obje\u00e7\u00e3o | fecho     (um destes; as partes se casam com o esqueleto por ele)
  Prova da tese: porque ...      (Raz\u00e3o e Obje\u00e7\u00e3o: a frase do teste, com a rela\u00e7\u00e3o: evid\u00eancia, caso, passo seguinte, outra causa ou obje\u00e7\u00e3o respondida)
  Cortada: motivo                (bloco da partida que ficou fora; a parte fica s\u00f3 com o t\u00edtulo e esta linha)
O conferir confere estas marcas por script."""

PEDIDO_MARCAS = """MARCAS NO roteiro_final.md (so no .md; o .txt leva apenas a fala): logo abaixo do titulo de cada parte, duas linhas (na densa, tres):
  Serve ao fio: F1, F2        (leve e media: "unico"; densa: os ids dos fios que a parte entrega)
  Liga com: parte 2           (a parte com que esta se liga, ou "abertura"/"fecho")
  Prova da tese: porque ...      (densa: a frase do teste, ligando a parte \u00e0 tese)
Nenhum fio pode ficar solto (todo fio sorteado aparece em alguma parte) e a abertura cita o que o fecho fecha. O conferir confere estas marcas por script."""


def imprimir_pergunta_crivo():
    try:
        if SCRIPTS not in sys.path:
            sys.path.insert(0, SCRIPTS)
        import crivo
        print("CRIVO (opcional; o ENTREGA.txt termina com esta pergunta): " + crivo.pergunta_crivo())
    except Exception as ex:
        print("AVISO: pergunta do crivo indisponivel (%s)" % cortar(ex, 120))


def roteiro_fechou(pasta, c):
    try:
        partes = carregar_partes(pasta)
    except SystemExit:
        return False
    return bool(partes) and all(str(p["n"]) in c.get("escolhas", {}) for p in partes)


def cmd_costura(a):
    c = carregar_caminho(a.pasta)
    dens = aplicar_densidade(a, c)
    print("PEDIDO DA COSTURA (densidade %s). Cole no pedido do agente da costura, junto da ordem de juntar os escolhidos num roteiro so:" % dens)
    if modo_tese(c):
        print("TESE: %s" % (tese_de(c) or "(SEM TESE)"))
        print("CONTRA O QUE: %s" % (c.get("contra_o_que") or "(nao dito)"))
        esq = ler_json(os.path.join(a.pasta, "esqueleto.json")) or {}
        for rot, ch in (("Raz\u00e3o A", "razao_a"), ("Raz\u00e3o B", "razao_b"), ("Obje\u00e7\u00e3o", "objecao")):
            m = esq.get(ch) or {}
            esc = c.get("escolhas", {}).get(next((n for n, mv in (c.get("movimentos") or {}).items() if mv == rot), ""), {})
            print("  %s: %s%s%s" % (rot, cortar(m.get("conceito") or m.get("angulo") or "(vaga da fase 2)", 90),
                                    ("  | relacao: " + m["relacao"]) if m.get("relacao") else "",
                                    ("  | escolhido: caminho %s (%s)" % (esc.get("caminho"), esc.get("tipo") or "?")) if esc else ""))
        print("  DISTANTE (um so no roteiro): %s" % c.get("distante_movimento"))
        print(BLOCO_TESE_MODO)
        ent = entrega_de(a.pasta)
        if os.path.basename(os.path.normpath(a.pasta)).lower() == "trabalho_tese":
            ent = os.path.dirname(os.path.abspath(a.pasta))
        sorteio = os.path.join(ent, "SORTEIO.txt")
        print("FORMA DO SORTEIO (gancho, progressao, virada, voz, fecho e tom: a costura segue estes; o esqueleto acima e o material):")
        if os.path.isfile(sorteio):
            with open(sorteio, encoding="utf-8", errors="replace") as f:
                for i, l in enumerate(f):
                    if i >= 14:
                        print("  (...; arquivo inteiro: %s)" % sorteio)
                        break
                    if l.strip():
                        print("  " + cortar(l, 200))
        else:
            print("  (sem SORTEIO.txt em %s)" % ent)
        print(PEDIDO_MARCAS_TESE)
        print(PONTE_FRASE)
        print("Modo tese: as razoes provam a tese e a Razao B diz como se soma a A; um so caminho DISTANTE no roteiro (na fonte, nao no assunto); pode cortar bloco da partida (marca Cortada).")
        return 0
    if dens == "densa":
        print("TESE: %s" % (tese_de(c) or "(SEM TESE: rode fios com a tese; o conferir vai barrar)"))
        print(BLOCO_TESE)
    print(PEDIDO_MARCAS)
    print(PONTE_FRASE)
    if dens == "densa":
        print("Densa: os fios sao razoes da tese; feche cada um na tese; cada caminho liga 2 fios; um caminho por parte e DISTANTE (na fonte, nao no assunto).")
    return 0


def cmd_costurada(a):
    c = carregar_caminho(a.pasta)
    c["costura_valida"] = True
    salvar_caminho(a.pasta, c)
    print("costura marcada como valida")
    imprimir_pergunta_crivo()
    ent = entrega_de(a.pasta)
    if getattr(a, "sem_banco", False):
        return 0
    try:   # todo caminho gerado, escolhido ou nao, vai para o banco (idempotente)
        qualidade().cmd_banco_ingerir(argparse.Namespace(pasta=[ent], lente=None))
    except Exception as ex:
        print("AVISO: banco ingerir falhou (%s); rode: caminhos_qualidade.py banco ingerir --pasta %s" % (cortar(ex, 200), ent))
    return 0


def cmd_estado(a):
    c = carregar_caminho(a.pasta)
    partes = carregar_partes(a.pasta)
    dens = aplicar_densidade(a, c)
    print("roteiro: %s | modo: %s | densidade: %s%s | fio: %s" % (nome_roteiro(a.pasta, c), c["modo"], dens, " (MODO TESE)" if modo_tese(c) else "", cortar(c["fio"], 300) or "(vazio)"))
    falta = []
    tese_m = modo_tese(c)
    if tese_m:
        print("tese: %s | contra o que: %s | distante em: %s" % (tese_de(c) or "(nenhuma)", c.get("contra_o_que") or "(nao dito)", c.get("distante_movimento")))
        if not tese_de(c):
            falta.append("tese (teses --sortear)")
    elif dens == "densa":
        if not c.get("fios"):
            falta.append("fios (fios --propostos fios.json)")
        else:
            print("fios: " + " | ".join("%s: %s" % (f["id"], cortar(f["fio"], 100)) for f in c["fios"]))
        print("tese: %s" % (tese_de(c) or "(nenhuma)"))
        if not tese_de(c):
            falta.append("tese (fios.json com \"tese\")")
            av = aviso_tres_fios(c)
            if av:
                print(av)
    elif not c["fio"]:
        falta.append("fio")
    for p in partes:
        n = str(p["n"])
        esc = c["escolhas"].get(n)
        tipos = c.get("tipos_sorteados", {}).get(n)
        viz = os.path.isfile(os.path.join(a.pasta, "vizinhos_parte_%s.md" % n))
        marc = c.get("caminhos", {}).get(n, {})
        print("  parte %s: %s | tipos %s | vizinhos %s | marcados %d | escolha %s" % (
            n, cortar(p["texto"], 50), ",".join(tipos) if tipos else "-", "sim" if viz else "nao", len(marc),
            ("%s (%s)%s" % (esc["caminho"], esc.get("tipo") or "?", " TROCADO" if esc.get("trocado_de") else "")) if esc else "-"))
        if tese_m and marc:
            if any(v.get("serve") == "sim" and not um_espaco(v.get("prova")) for v in marc.values()):
                falta.append("prova da tese parte %s" % n)
        elif dens == "densa" and marc:
            nd = [kk for kk, v in marc.items() if v.get("distante")]
            if len(nd) != 1:
                falta.append("distante unico parte %s" % n)
            if any(len(v.get("fios") or []) < 2 for v in marc.values()):
                falta.append("fios>=2 por caminho parte %s" % n)
            if any(v.get("serve") == "sim" and not um_espaco(v.get("prova")) for v in marc.values()):
                falta.append("prova da tese parte %s" % n)
        if not tipos:
            falta.append("tipos parte %s" % n)
        elif not viz:
            falta.append("vizinhos parte %s" % n)
        if esc is None:
            falta.append("escolha parte %s" % n)
    if tese_m:
        ndist = sum(1 for n, mm in c.get("caminhos", {}).items() for kk, v in mm.items() if v.get("distante"))
        if ndist != 1:
            falta.append("um unico distante no roteiro (marcados: %d, no movimento %s)" % (ndist, c.get("distante_movimento")))
    cv = c.get("costura_valida")
    if not cv:
        falta.append("costura")
    print("costura: %s" % ("valida" if cv else ("invalidada ou pendente" if c["escolhas"] else "pendente")))
    if not cv and c["escolhas"]:
        print("  (pedido da costura com as marcas de fio: caminhos.py costura --pasta P)")
    grupos = {}
    for x in falta:
        m = re.match(r"(.+) parte (\d+)$", x)
        if m:
            grupos.setdefault(m.group(1), []).append(m.group(2))
    resumo = [x for x in falta if not re.search(r" parte \d+$", x)]
    resumo += ["%s nas partes %s" % (k, ",".join(v)) for k, v in grupos.items()]
    print("falta: " + (", ".join(resumo) if resumo else "nada"))
    if not resumo:
        imprimir_pergunta_crivo()
    return 0


# ------------------------------------------------------------------ contar e simular
def distribuicao(rec):
    out = {}
    for campo in ("tipo", "fonte", "conceito"):
        d = {}
        for r in rec:
            v = (r.get(campo) or "").strip().lower()
            if v:
                d[v] = d.get(v, 0) + 1
        out[campo] = d
    return out


def cmd_contar(a):
    rec = recentes(n=a.ultimas)
    print("registro %s: %d linhas no total, %d na janela" % (USADOS, len(ler_registro()), len(rec)))
    if not rec:
        print("(vazio)")
        return 0
    avisos = []
    for campo, d in distribuicao(rec).items():
        print("%s:" % campo)
        for v, n in sorted(d.items(), key=lambda x: -x[1]):
            pct = 100.0 * n / len(rec)
            marca = ""
            if pct > TETO_PCT and len(rec) >= 8:
                marca = "  <-- ACIMA DE %.0f%%" % TETO_PCT
                avisos.append("%s %r: %.0f%%" % (campo, v, pct))
            print("  %-28s %2d  %5.1f%%%s" % (v, n, pct, marca))
    print("AVISO: " + "; ".join(avisos) if avisos else "sem tipo, fonte ou conceito acima de %.0f%% (janela com 8 ou mais linhas)." % TETO_PCT)
    return 0


def cmd_simular(a):
    sem = semente_de(a)
    rng = random.Random(sem)
    ids = [t["id"] for t in tipos_catalogo()]
    fontes = ["acervo", "roteiro", "jung", "pd", "obra", "discussao"]
    conceitos = ["c%d" % i for i in range(12)]
    reg, sorteados, escolhidos, expl_ok = [], [], [], []
    por_roteiro = 8
    for i in range(a.n):
        if i % por_roteiro == 0:
            ja = []
        sel = sortear_tipos(rng, ids, reg[-JANELA:], ja, 4)
        sel, _info = qualidade().garantir_exploracao(sel, ids, reg[-JANELA:], ja, rng)
        menos, _m = qualidade().tipos_menos_usados(ids, reg[-JANELA:])
        expl_ok.append(any(t in menos for t in sel))
        ja += sel
        sorteados += sel
        # o "agente" marca todos como servem, com fonte e conceito aleatorios; o sorteio escolhe
        cand = [(t, rng.choice(fontes), rng.choice(conceitos)) for t in sel]
        rec = reg[-JANELA:]
        pesos = [peso_de(rec, t, f, cn) for t, f, cn in cand]
        t, f, cn = sorteio_ponderado(rng, cand, pesos, 1)[0]
        reg.append({"tipo": t, "fonte": f, "conceito": cn})
        escolhidos.append(t)
    print("simulacao: %d partes, %d por roteiro, semente %d, %d tipos no catalogo" % (a.n, por_roteiro, sem, len(ids)))
    ok = True
    for rot, lista in (("sorteados", sorteados), ("escolhidos", escolhidos)):
        cont = {}
        for t in lista:
            cont[t] = cont.get(t, 0) + 1
        mx = max(cont.values())
        pct = 100.0 * mx / len(lista)
        topo = max(cont, key=cont.get)
        print("  %s: %d itens, %d tipos distintos, maior %s com %.1f%%" % (rot, len(lista), len(cont), topo, pct))
        if pct > TETO_PCT:
            ok = False
    # ultima janela: contar do mesmo jeito que o comando contar
    d = distribuicao(reg[-JANELA:])
    mx = max(max(x.values()) for x in d.values())
    print("  janela final de %d: maior contagem %d (%.0f%%)" % (len(reg[-JANELA:]), mx, 100.0 * mx / len(reg[-JANELA:])))
    # por roteiro: nenhum tipo repetido enquanto houver livre (8 partes x 4 tipos = 32 > 14: so repete apos esgotar)
    print("  exploracao (tipo nunca escolhido ou o menos escolhido nos ultimos %d) em %d de %d sorteios" % (JANELA, sum(expl_ok), len(expl_ok)))
    if not all(expl_ok):
        ok = False
    print("ACEITE simulacao: %s" % ("PASSOU" if ok else "FALHOU (tipo acima de %.0f%% ou sem exploracao)" % TETO_PCT))
    return 0 if ok else 1


# ------------------------------------------------------------------ main
def principal(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    def novo(nome, f, pasta=True, parte=False):
        s = sp.add_parser(nome)
        if pasta:
            s.add_argument("--pasta", required=True)
        if parte:
            s.add_argument("--parte", type=int, required=True)
        s.set_defaults(f=f)
        return s

    def dens(s):
        s.add_argument("--densidade", choices=DENSIDADES, help="leve|media|densa (padrao: a gravada em caminho.json; sem nada, media)")

    s = novo("partes", cmd_partes)
    s.add_argument("roteiro")
    s.add_argument("--forcar", action="store_true")
    dens(s)
    s = novo("fio", cmd_fio)
    s.add_argument("--texto", required=True)
    s = novo("fios", cmd_fios)
    s.add_argument("--propostos", required=True, help="fios.json: lista de {\"fio\": \"...\", \"serve\": \"sim\"|\"nao\", \"motivo\": \"...\"}")
    s.add_argument("--n", type=int, choices=(2, 3), help="quantos fios (padrao: sorteia 2 ou 3)")
    s.add_argument("--tese", help="a TESE do roteiro, uma frase afirmativa (vence a do fios.json)")
    s.add_argument("--contra-o-que", dest="contra_o_que", help="a crenca comum que a tese nega (vence a do fios.json)")
    s.add_argument("--refazer", action="store_true")
    s.add_argument("--semente", type=int)
    dens(s)
    s = novo("tipos", cmd_tipos, parte=True)
    s.add_argument("--n", type=int, default=None, choices=(2, 3, 4), help="leve: 2 ou 3 (padrao sorteia); media e densa: 3 ou 4 (padrao 4)")
    s.add_argument("--refazer", action="store_true")
    s.add_argument("--semente", type=int)
    dens(s)
    s = novo("vizinhos", cmd_vizinhos, parte=True)
    dens(s)
    s.add_argument("--semente", type=int, help="semente do sorteio da fonte (leve)")
    s.add_argument("--por-fonte", type=int, default=4)
    s.add_argument("--corte", type=float, default=CORTE_PADRAO)
    s.add_argument("--sem-teoria", action="store_true")
    s.add_argument("--sem-pd", action="store_true")
    s.add_argument("--sem-vetor", action="store_true", help="sem modelo: busca por palavras (teste)")
    s = novo("marcar", cmd_marcar, parte=True)
    s.add_argument("--json", nargs="?", const="", default=None, help="le caminhos_parte_N.json (ou o arquivo dado)")
    s.add_argument("--caminho", type=int)
    s.add_argument("--serve", choices=("sim", "nao"))
    for n in ("motivo", "tipo", "fonte", "conceito", "angulo"):
        s.add_argument("--" + n)
    s.add_argument("--batido", action="store_true")
    s.add_argument("--fios", help="densa: ids dos fios que o caminho liga, ex. F1,F2 (pelo menos 2)")
    s.add_argument("--distante", action="store_true", help="densa: este e o caminho distante da parte")
    s.add_argument("--prova", help="densa: uma frase, como o caminho prova a tese (obrigatoria se serve sim)")
    s.add_argument("--tese-candidata", dest="tese_candidata", help="fase 1: a tese que este caminho sugere (uma frase afirmativa)")
    s.add_argument("--contra-o-que", dest="contra_o_que", help="fase 1: a crenca comum que a tese nega")
    s.add_argument("--grau", help="fase 1: grau da fonte: verbatim | conferido | de_memoria")
    dens(s)
    for nome, f in (("escolher", cmd_escolher), ("trocar", cmd_trocar)):
        s = novo(nome, f, parte=True)
        s.add_argument("--caminho", type=int)
        s.add_argument("--auto", action="store_true")
        s.add_argument("--porque")
        s.add_argument("--semente", type=int)
    s = novo("costurada", cmd_costurada)
    s.add_argument("--sem-banco", action="store_true", help="so marca; nao ingere no banco de caminhos (teste)")
    s = novo("costura", cmd_costura)
    dens(s)
    s = novo("teses", cmd_teses)
    s.add_argument("--sortear", action="store_true", help="le veto_teses.json, confere, sorteia a tese e ate 2 razoes e grava esqueleto.json e trabalho_tese\\")
    s.add_argument("--semente", type=int)
    s.add_argument("--refazer", action="store_true", help="(sortear) refaz mesmo havendo esqueleto.json (com .bak)")
    s.add_argument("--sem-vetor", action="store_true", help="(juntar) pula a regua de novidade (teste)")
    s = novo("estado", cmd_estado)
    dens(s)
    s = novo("contar", cmd_contar, pasta=False)
    s.add_argument("--ultimas", type=int, default=JANELA)
    s = novo("indexar", cmd_indexar, pasta=False)
    s.add_argument("--forcar", action="store_true")
    s = novo("simular", cmd_simular, pasta=False)
    s.add_argument("--n", type=int, default=50)
    s.add_argument("--semente", type=int)
    a = ap.parse_args(argv)
    return a.f(a) or 0


if __name__ == "__main__":
    sys.exit(principal())

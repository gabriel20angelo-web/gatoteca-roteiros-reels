"""ficha_leve_comum.py (OS O2 ESQUEMA): o que o esquema, o prompt, os pacotes e o validador compartilham.

Le registro\\vocabulario_v2.json (fonte), maquina\\vocab\\temas.tsv e registro\\de_para.tsv (bases de temas e tema_macro).
Nao grava nada. Importar com sys.path apontando para esta pasta (python -I nao poe a pasta do script no caminho).
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import json
import os

BASE = _os.path.normpath(_BASE + "/referencias_reels")
ACERVO = os.path.join(BASE, "acervo")
VOCAB = os.path.join(ACERVO, "registro", "vocabulario_v2.json")
TEMAS_TSV = os.path.join(BASE, "maquina", "vocab", "temas.tsv")
DE_PARA = os.path.join(ACERVO, "registro", "de_para.tsv")
NSA = "nao_se_aplica"
# campos que abrem os blocos (cabe_se): ficam nos dois modos, mesmo que ja estejam na ficha livre
PORTAS_DOS_BLOCOS = ("natureza", "assunto_tipo", "publico")
PUBLICOS_PROFISSIONAIS = ("estudante", "psicologo_iniciante", "psicologo_estabelecido", "dono_de_clinica")
N_COPIA = 6
MAX_PALAVRAS_SUGESTAO = 30


def carregar_vocab(caminho=VOCAB):
    with open(caminho, encoding="utf-8-sig") as f:
        return json.load(f)


def _tsv(caminho):
    with open(caminho, encoding="utf-8-sig") as f:
        linhas = [ln.rstrip("\r\n").split("\t") for ln in f if ln.strip()]
    return linhas[0], linhas[1:]


def base_temas():
    """[(slug, rotulo)] de maquina\\vocab\\temas.tsv."""
    cab, rows = _tsv(TEMAS_TSV)
    return [(r[0], r[1] if len(r) > 1 else "") for r in rows]


def base_tema_macro():
    """[(codigo, extenso)] dos codigos de tema_v1 em de_para.tsv."""
    cab, rows = _tsv(DE_PARA)
    i = cab.index("faceta")
    return [(r[1], r[2]) for r in rows if r[i] == "tema_v1"]


def base_de(nome):
    if nome == "temas":
        return base_temas()
    if nome == "tema_macro":
        return base_tema_macro()
    return []


def slugs(nome, x):
    """Valores aceitos de uma faceta fechada ou lista (base externa mais acrescimos do vocabulario)."""
    return [b[0] for b in base_de(nome)] + [v["slug"] for v in x.get("valores", [])]


def campos(vocab, modo):
    """Lista ordenada de (nome, definicao, bloco ou None). modo: inteiro | complemento.
    Complemento tira o campo com ja_na_ficha_livre preenchido, menos as portas dos blocos."""
    saida = []
    for n, x in vocab["facetas"].items():
        if modo == "complemento" and x.get("ja_na_ficha_livre") and n not in PORTAS_DOS_BLOCOS:
            continue
        saida.append((n, x, None))
    for b, y in vocab["blocos"].items():
        for n, x in y["campos"].items():
            if modo == "complemento" and x.get("ja_na_ficha_livre"):
                continue
            saida.append((n, x, b))
    return saida


def cabe(bloco, ficha):
    """True se o bloco pode aparecer na ficha (so olha valores simples; ver cabe_se no vocabulario).
    profissional: publico profissional, ou misto (o pilar claro e juizo da passada, o validador so aceita).
    obra_assunto: assunto_tipo uma_obra ou natureza obra."""
    if bloco == "profissional":
        p = ficha.get("publico")
        return p in PUBLICOS_PROFISSIONAIS or p == "misto"
    if bloco == "obra_assunto":
        return ficha.get("assunto_tipo") == "uma_obra" or ficha.get("natureza") == "obra"
    return False


def estimar_tokens(texto):
    return len(texto) // 4

"""Utilidades comuns da ficha: normalização, dados, vocabulários."""
import json, glob, os, re, unicodedata

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MAQ = os.path.join(RAIZ, 'maquina')
DADOS = os.path.join(RAIZ, 'dados')
VOCAB_DIR = os.path.join(MAQ, 'vocab')
SCHEMA = os.path.join(MAQ, 'esquema', 'ficha.schema.json')
VOCAB_BLOCOS = os.path.join(RAIZ, 'moldes', 'vocabulario.json')


def tokens(txt):
    """Mesma normalização do posicionar.py: minúsculas, sem acento, [a-z0-9]+."""
    t = unicodedata.normalize('NFKD', (txt or '').lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", t)


def jl(caminho):
    with open(caminho, encoding='utf-8') as f:
        for l in f:
            if l.strip():
                yield json.loads(l)


def carregar_dados():
    """codigo -> registro de dados\\*.jsonl"""
    out = {}
    for f in sorted(glob.glob(os.path.join(DADOS, '*.jsonl'))):
        for r in jl(f):
            out[r['codigo']] = r
    return out


def carregar_blocos():
    return json.load(open(VOCAB_BLOCOS, encoding='utf-8'))


def ler_tsv_slugs(caminho):
    """Primeira coluna de cada linha (ignora vazias, # e cabeçalho 'slug'); None se o arquivo não existe."""
    if not os.path.exists(caminho):
        return None
    s = set()
    for l in open(caminho, encoding='utf-8'):
        l = l.rstrip('\n')
        if not l.strip() or l.startswith('#'):
            continue
        c = l.split('\t')[0].strip()
        if c and c.lower() != 'slug':
            s.add(c)
    return s

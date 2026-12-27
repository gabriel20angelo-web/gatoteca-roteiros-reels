"""Leitor completo dos itens do lastro de norma (gestão de clínica).

Lê todos os arquivos NN_*.md da pasta de norma, com todos os campos do item
(Regra, Ato, Data do ato, Situação, Endereço, Acesso, Trecho, Permite afirmar, Não permite afirmar),
e classifica cada item: norma | orientacao | a_conferir. Só lê. Quem usa: conferir_norma.py.
O conferir_trechos_norma.py só pega endereço e trecho; este pega tudo.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import os
import re
import datetime

PASTA_NORMA = _os.path.normpath(_BASE + "/referencias_reels/acervo/lastro/gestao-clinica/norma")

# orientação: situação que começa por orientação/posicionamento/nota técnica/manual/referência, ou diz "não é norma"
RE_ORIENTACAO_INICIO = re.compile(r'^\s*(orienta|posicionamento|nota t[eé]cnica|manual|refer[eê]ncia)', re.I)
RE_NAO_E_NORMA = re.compile(r'n[ãa]o [eé] norma', re.I)
RE_DATA = re.compile(r'(\d{1,2})/(\d{1,2})/(\d{4})')


def _campo(ln):
    """'- Campo: valor' -> (campo, valor) ou None."""
    m = re.match(r'^- ([^:]{1,40}):\s*(.*)$', ln)
    return (m.group(1).strip(), m.group(2).strip()) if m else None


def ler_indice(pasta=PASTA_NORMA):
    """Do INDICE.md: {item: (situacao_do_ato, conferencia)}. Vazio se não houver INDICE."""
    d = {}
    f = os.path.join(pasta, 'INDICE.md')
    if not os.path.exists(f):
        return d
    for ln in open(f, encoding='utf-8'):
        if not ln.startswith('|'):
            continue
        c = [x.strip() for x in ln.strip().strip('|').split('|')]
        if len(c) == 5 and re.match(r'\d+\.\d+$', c[0]):
            d[c[0]] = (c[3], c[4])
    return d


def classificar(situacao, situacao_indice, conferencia):
    """norma (em vigor) | orientacao | a_conferir. Orientação vence a_conferir; a_conferir vence norma."""
    for s in (situacao, situacao_indice):
        if not s:
            continue
        if RE_NAO_E_NORMA.search(s) or RE_ORIENTACAO_INICIO.match(s):
            return 'orientacao'
    if 'a conferir' in (situacao or '').lower() or 'a conferir' in (situacao_indice or '').lower():
        return 'a_conferir'
    if (conferencia or '').lower().startswith('busca'):
        return 'a_conferir'
    return 'norma'


def ler_itens(pasta=PASTA_NORMA):
    """Lista de itens (dicts), na ordem dos arquivos e dos números. Item = bloco '## N.M título'."""
    indice = ler_indice(pasta)
    itens = []
    for arq in sorted(os.listdir(pasta)):
        if not re.match(r'\d\d_.*\.md$', arq):
            continue
        atual = None
        for nlin, ln in enumerate(open(os.path.join(pasta, arq), encoding='utf-8'), 1):
            ln = ln.rstrip('\n')
            m = re.match(r'##\s+(\d+\.\d+)\s+(.*)$', ln)
            if m:
                atual = {'id': m.group(1), 'titulo': m.group(2).strip(), 'arquivo': arq, 'regra': '', 'ato': '',
                         'data_ato': '', 'situacao': '', 'endereco': '', 'acesso': '', 'trechos': [],
                         'permite': '', 'nao_permite': [], 'nao_permite_linhas': [], 'extras': [], 'linha': nlin}
                itens.append(atual)
                continue
            if ln.startswith('#'):
                atual = None  # outra seção (Falta colher etc.): não é item
                continue
            if atual is None:
                continue
            kv = _campo(ln)
            if not kv:
                continue
            k, v = kv
            kl = k.lower()
            if kl == 'regra': atual['regra'] = v
            elif kl == 'ato': atual['ato'] = v
            elif kl == 'data do ato':
                atual['data_ato'] = v
                ms = re.search(r'Situa[çc][ãa]o:\s*(.*)$', v)
                if ms and not atual['situacao']:
                    atual['situacao'] = ms.group(1).strip()
            elif kl in ('situação', 'situacao'):
                atual['situacao'] = v
            elif kl == 'endereço': atual['endereco'] = v
            elif kl in ('acesso', 'endereço e acesso'):
                if kl == 'acesso': atual['acesso'] = v
            elif kl == 'trecho':
                mt = re.match(r'^"(.*)"\s*$', v)
                atual['trechos'].append(mt.group(1) if mt else v)
            elif kl == 'permite afirmar': atual['permite'] = v
            elif kl == 'não permite afirmar':
                atual['nao_permite'].append(v); atual['nao_permite_linhas'].append(nlin)
            else: atual['extras'].append((k, v))
    hoje_none = None
    for it in itens:
        sit_i, conf = indice.get(it['id'], ('', ''))
        it['situacao_indice'] = sit_i
        it['conferencia'] = conf
        it['classe'] = classificar(it['situacao'], sit_i, conf)
        datas = [datetime.date(int(a), int(b), int(c)) for c, b, a in RE_DATA.findall(it['acesso'])
                 if 1 <= int(b) <= 12 and 1 <= int(c) <= 31]
        it['acesso_data'] = max(datas).isoformat() if datas else hoje_none
        # texto da regra: se o item não tem "Regra:", o título faz o papel
        it['regra_efetiva'] = it['regra'] or it['titulo']
    return itens


if __name__ == '__main__':
    import sys
    its = ler_itens(sys.argv[1] if len(sys.argv) > 1 else PASTA_NORMA)
    cont = {}
    for it in its:
        cont[it['classe']] = cont.get(it['classe'], 0) + 1
    print('itens:', len(its), '|', ', '.join('%s %d' % kv for kv in sorted(cont.items())))
    for it in its:
        print(it['id'], it['classe'], '|', it['situacao'][:50] or '(sem Situação no item)', '|', it['conferencia'][:25])

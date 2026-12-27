# -*- coding: utf-8 -*-
"""Aplica os vocabulários de maquina/vocab (o julgamento mora nos TSV; este módulo só aplica).

Módulo:
  tema(texto) -> slug | None            (casamento exato, sem acento/caixa: rótulo, slug ou sinônimo)
  macro_do_slug(slug) -> código macro   ; macro_de_rotulo("relacionamento amoroso") -> "REL"
  temas_em_texto(texto) -> [(slug, trecho)]     proposta (frase inteira, mais longa primeiro)
  autor(texto) -> slug | None ; obra(texto) -> slug | None   (exato)
  autores_em_texto(texto) -> [{slug, nome, achado, pos}]      proposta; corta falso positivo
  obras_em_texto(texto) -> [{slug, titulo, autor_slug, achado, pos}]
  abordagem(texto) -> slug | None       (A5: rótulo, slug ou sinônimo, exato)
  abordagens_em_texto(texto) -> [{slug, rotulo, forca, evidencia}]   proposta (só sugestão; a ficha confirma)
  validar() -> {"sinonimo_duplicado": {...}, "slug_inexistente": [...]}
CLI:
  python aplicar_vocab.py tema|autor|obra|abordagem "<texto>"      normaliza para o slug
  python aplicar_vocab.py achar "<texto>"                  autores, obras, temas e abordagens propostos
  python aplicar_vocab.py validar
"""
import csv, json, os, re, sys, unicodedata, functools

VOCAB = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'vocab'))
CATEG = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'categorias', 'CATEGORIAS.md'))

# Palavras únicas que também são palavra comum ou nome próprio comum: não valem no começo de frase
# (ex.: "Pessoa que sofre..." é o substantivo, não o poeta) nem em minúscula (o casamento já é com a caixa certa).
AMBIGUAS_INICIO = {'Pessoa', 'Han', 'Simone', 'Esther', 'Rubem', 'Hannah', 'Klein', 'Beck', 'Brené', 'Platão', 'Esopo',
                   'Heráclito', 'Marx', 'Weber', 'Kant', 'Byung', 'Zygmunt'}


def dobra(s):
    """Tira acentos, mantém a caixa e o comprimento (cada caractere vira sua letra-base)."""
    return ''.join(unicodedata.normalize('NFD', c)[0] for c in s)


def chave(s):
    """Chave de casamento exato: sem acento, minúscula, só letras e dígitos separados por espaço."""
    return ' '.join(re.findall(r'[a-z0-9]+', dobra(s).lower()))


def _ler(nome):
    p = os.path.join(VOCAB, nome)
    if not os.path.exists(p):
        return []
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def _sins(x):
    return [s.strip() for s in (x or '').split('|') if s.strip()]


@functools.lru_cache(None)
def _temas():
    rows = _ler('temas.tsv')
    mapa, info = {}, {}
    for r in rows:
        s = r['slug']
        info[s] = r
        for t in [r['rotulo'], s.replace('-', ' ')] + _sins(r['sinonimos']):
            mapa.setdefault(chave(t), set()).add(s)
    return mapa, info


@functools.lru_cache(None)
def _autores():
    rows = _ler('autores.tsv')
    mapa, info, frases = {}, {}, []
    for r in rows:
        s = r['slug']
        info[s] = r
        for t in [r['nome']] + _sins(r['sinonimos']):
            mapa.setdefault(chave(t), set()).add(s)
            frases.append((dobra(t), s, t))
    frases.sort(key=lambda x: -len(x[0]))
    return mapa, info, frases


@functools.lru_cache(None)
def _obras():
    rows = _ler('obras.tsv')
    mapa, info, frases = {}, {}, []
    for r in rows:
        s = r['slug']
        info[s] = r
        for t in [r['titulo']] + _sins(r['sinonimos']):
            mapa.setdefault(chave(t), set()).add(s)
            frases.append((chave(t), s, t))
    frases.sort(key=lambda x: -len(x[0]))
    return mapa, info, frases


@functools.lru_cache(None)
def _macros():
    t = open(CATEG, encoding='utf-8').read().split('\n## Temas')[1].split('\n### ')[0]
    return {chave(m.group(2)): m.group(1) for m in re.finditer(r'^\| ([A-Z]{3}) \| ([^|]+) \|', t, re.M)}


def macro_de_rotulo(r):
    return _macros().get(chave(r))


def macro_do_slug(s):
    return _temas()[1].get(s, {}).get('tema_macro')


def _um(mapa, texto):
    s = mapa.get(chave(texto))
    return next(iter(s)) if s and len(s) == 1 else None


def tema(texto):
    return _um(_temas()[0], texto)


def autor(texto):
    return _um(_autores()[0], texto)


def obra(texto):
    return _um(_obras()[0], texto)


def _inicio_de_frase(t, i):
    j = i - 1
    while j >= 0 and t[j] in ' \t"“«(\'':
        j -= 1
    return j < 0 or t[j] in '.!?:\n…'


def autores_em_texto(texto):
    mapa, info, frases = _autores()
    d = dobra(texto)
    achados, ocupado = [], []
    for fr, s, orig in frases:
        for m in re.finditer(r'(?<![\w])' + re.escape(fr) + r'(?![\w])', d):
            a, b = m.span()
            if any(a < y and x < b for x, y in ocupado):
                continue
            if orig in AMBIGUAS_INICIO and _inicio_de_frase(texto, a):
                continue
            ocupado.append((a, b))
            achados.append({'slug': s, 'nome': info[s]['nome'], 'achado': texto[a:b], 'pos': a})
    return sorted(achados, key=lambda x: x['pos'])


def obras_em_texto(texto):
    mapa, info, frases = _obras()
    d = chave(texto)
    achados, usados = [], set()
    for fr, s, orig in frases:
        if s in usados:
            continue
        i = (' ' + d + ' ').find(' ' + fr + ' ')
        if i >= 0:
            usados.add(s)
            achados.append({'slug': s, 'titulo': info[s]['titulo'], 'autor_slug': info[s]['autor_slug'], 'achado': orig, 'pos': i})
    return achados


def temas_em_texto(texto):
    mapa = _temas()[0]
    d = ' ' + chave(texto) + ' '
    out, vistos = [], set()
    for k in sorted(mapa, key=len, reverse=True):
        if len(mapa[k]) == 1 and (' ' + k + ' ') in d:
            s = next(iter(mapa[k]))
            if s not in vistos:
                vistos.add(s)
                out.append((s, k))
    return out


@functools.lru_cache(None)
def _abordagens():
    """mapa chave->{slug}, info por slug, frases (sinônimos fortes), pistas e autor->abordagens."""
    rows = _ler('abordagens.tsv')
    mapa, info, frases, pistas, por_autor = {}, {}, [], {}, {}
    for r in rows:
        s = r['slug']
        info[s] = r
        mapa.setdefault(chave(s.replace('-', ' ')), set()).add(s)   # o slug normaliza, mas sozinho não propõe ("esquema", "apego" são palavras comuns)
        for t in [r['rotulo']] + _sins(r['sinonimos']):
            mapa.setdefault(chave(t), set()).add(s)
            frases.append((chave(t), s, t))
        pistas[s] = [(chave(t), t) for t in _sins(r.get('pistas'))]
        for a in _sins(r.get('autores_chave')):
            por_autor.setdefault(a, []).append(s)
    frases.sort(key=lambda x: -len(x[0]))
    return mapa, info, frases, pistas, por_autor


def abordagem(texto):
    return _um(_abordagens()[0], texto)


def abordagens_em_texto(texto):
    """Proposta de abordagens (sugestão). Força: nome/sinônimo (3) > autor-chave (2) > pistas (1 cada, mínimo 2).
    Devolve ordenada por força; 'sem-abordagem-clara' nunca é proposta (é o que sobra quando a lista vem vazia)."""
    mapa, info, frases, pistas, por_autor = _abordagens()
    d = ' ' + chave(texto) + ' '
    pont, evid = {}, {}

    def soma(s, p, e):
        pont[s] = pont.get(s, 0) + p
        evid.setdefault(s, []).append(e)

    usado = d
    for fr, s, orig in frases:       # frases mais longas primeiro; o trecho achado é consumido
        if s == 'sem-abordagem-clara':
            continue
        k = ' ' + fr + ' '
        if k in usado:
            usado = usado.replace(k, ' ' * len(k))
            soma(s, 3, 'nome:' + orig)
    for sl in sorted({a['slug'] for a in autores_em_texto(texto)}):
        for s in por_autor.get(sl, []):
            soma(s, 2, 'autor:' + sl)
    for s, lst in pistas.items():
        achadas = sorted({orig for k, orig in lst if k and (' ' + k + ' ') in d})
        if len(achadas) >= 2:
            soma(s, len(achadas), 'pistas:' + ','.join(achadas))
    # "psicanálise" solta não vale como freudiana quando a lacaniana ou a junguiana já aparece pelo nome
    if 'psicanalise' in pont and all(e.startswith('nome:psicanal') for e in evid['psicanalise']) and ('lacan' in pont or 'junguiana' in pont):
        del pont['psicanalise']
    out = [{'slug': s, 'rotulo': info[s]['rotulo'], 'forca': p, 'evidencia': evid[s]} for s, p in pont.items()]
    return sorted(out, key=lambda x: -x['forca'])


def validar():
    res = {'sinonimo_duplicado': {}, 'slug_inexistente': []}
    for nome, mapa in (('temas', _temas()[0]), ('autores', _autores()[0]), ('obras', _obras()[0])):
        d = {k: sorted(v) for k, v in mapa.items() if len(v) > 1}
        if d:
            res['sinonimo_duplicado'][nome] = d
    ab = _abordagens()
    d = {k: sorted(v) for k, v in ab[0].items() if len(v) > 1}
    if d:
        res['sinonimo_duplicado']['abordagens'] = d
    for s, r in ab[1].items():
        for a in _sins(r.get('autores_chave')):
            if a not in _autores()[1]:
                res['slug_inexistente'].append('abordagem %s -> autor %s' % (s, a))
    aut = _autores()[1]
    for s, r in _obras()[1].items():
        if r['autor_slug'] and r['autor_slug'] not in aut:
            res['slug_inexistente'].append('obra %s -> autor %s' % (s, r['autor_slug']))
    return res


def main(a):
    if not a:
        print(__doc__)
        return
    if a[0] in ('tema', 'autor', 'obra', 'abordagem'):
        print(globals()[a[0]](' '.join(a[1:])))
    elif a[0] == 'achar':
        t = ' '.join(a[1:])
        print(json.dumps({'autores': autores_em_texto(t), 'obras': obras_em_texto(t), 'temas': temas_em_texto(t), 'abordagens': abordagens_em_texto(t)}, ensure_ascii=False, indent=1))
    elif a[0] == 'validar':
        print(json.dumps(validar(), ensure_ascii=False, indent=1))


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    main(sys.argv[1:])

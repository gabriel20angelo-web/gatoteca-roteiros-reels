"""Confere moldes gravados pelo extrair_molde.py.

Uso:
  validar_molde.py <saida> [<saida> ...] --entrada <entrada> [--entrada <entrada> ...]

  <saida>     arquivo com um molde por linha (ou um JSON só).
  --entrada   o .txt ou .jsonl de {"id","texto"} que foi extraído; o molde acha o texto dele pelo id.

Confere: o esquema; nenhuma sequência de 6 palavras seguidas da transcrição; passos numerados de 1 em diante;
posicao crescente; relacao aponta para passo anterior que existe; laço paga em passo que existe; nome com 3 a 6
palavras; estilo_da_fala com até 3 linhas; aspas retas.
Sai com 0 se tudo passa e com 1 se algo falha.
"""
import argparse, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
SCHEMA = os.path.join(AQUI, 'molde.schema.json')
N_COPIA = 6
TIPOS = {'object': dict, 'array': list, 'string': str, 'boolean': bool}


def ler(p):
    with open(p, encoding='utf-8-sig') as f:
        return f.read()


def conferir(v, e, onde, erros):
    """Validador pequeno do subconjunto de JSON Schema que o molde usa."""
    t = e.get('type')
    if t == 'integer':
        if not isinstance(v, int) or isinstance(v, bool):
            erros.append('%s: esperava inteiro' % onde)
            return
    elif t in TIPOS and not isinstance(v, TIPOS[t]):
        erros.append('%s: esperava %s' % (onde, t))
        return
    if 'enum' in e and v not in e['enum']:
        erros.append('%s: "%s" fora da lista %s' % (onde, v, e['enum']))
    if isinstance(v, str):
        if len(v) < e.get('minLength', 0):
            erros.append('%s: curto demais (%d < %d caracteres)' % (onde, len(v), e['minLength']))
        if len(v) > e.get('maxLength', 10 ** 9):
            erros.append('%s: longo demais (%d > %d caracteres)' % (onde, len(v), e['maxLength']))
    if t == 'integer':
        if 'minimum' in e and v < e['minimum']:
            erros.append('%s: %d abaixo de %d' % (onde, v, e['minimum']))
        if 'maximum' in e and v > e['maximum']:
            erros.append('%s: %d acima de %d' % (onde, v, e['maximum']))
    if isinstance(v, list):
        if len(v) < e.get('minItems', 0):
            erros.append('%s: %d itens, mínimo %d' % (onde, len(v), e['minItems']))
        if len(v) > e.get('maxItems', 10 ** 9):
            erros.append('%s: %d itens, máximo %d' % (onde, len(v), e['maxItems']))
        for k, item in enumerate(v):
            conferir(item, e.get('items', {}), '%s[%d]' % (onde, k), erros)
    if isinstance(v, dict):
        props = e.get('properties', {})
        for r in e.get('required', []):
            if r not in v:
                erros.append('%s: falta o campo "%s"' % (onde, r))
        for k, item in v.items():
            if k in props:
                conferir(item, props[k], '%s.%s' % (onde, k) if onde else k, erros)
            elif e.get('additionalProperties') is False:
                erros.append('%s: campo a mais "%s"' % (onde or 'molde', k))


def palavras(t):
    return re.findall(r'\w+', t.lower())


def textos_do(no, onde=''):
    if isinstance(no, str):
        yield onde, no
    elif isinstance(no, list):
        for k, v in enumerate(no):
            yield from textos_do(v, '%s[%d]' % (onde, k))
    elif isinstance(no, dict):
        for k, v in no.items():
            if k != 'id':
                yield from textos_do(v, '%s.%s' % (onde, k) if onde else k)


def copias(molde, texto):
    fonte = palavras(texto)
    gramas = {tuple(fonte[i:i + N_COPIA]) for i in range(len(fonte) - N_COPIA + 1)}
    achados = []
    for onde, s in textos_do(molde):
        p = palavras(s)
        for i in range(len(p) - N_COPIA + 1):
            if tuple(p[i:i + N_COPIA]) in gramas:
                achados.append('%s: copia %d palavras seguidas do texto ("%s")' % (onde, N_COPIA, ' '.join(p[i:i + N_COPIA])))
                break
    return achados


def regras(m, erros):
    passos = m.get('passos') if isinstance(m.get('passos'), list) else []
    passos = [p for p in passos if isinstance(p, dict)]
    ns = [p.get('n') for p in passos]
    if ns != list(range(1, len(passos) + 1)):
        erros.append('passos: numeração %s, esperava 1 a %d sem pular' % (ns, len(passos)))
    ant = None
    for p in passos:
        pos, n = p.get('posicao'), p.get('n')
        if isinstance(pos, int) and ant is not None and pos <= ant:
            erros.append('passo %s: posicao %s não cresce (o anterior está em %s)' % (n, pos, ant))
        if isinstance(pos, int):
            ant = pos
        rel = p.get('relacao') if isinstance(p.get('relacao'), dict) else {}
        alvo, tipo = rel.get('passo'), rel.get('tipo')
        if tipo:
            if not (isinstance(alvo, int) and isinstance(n, int) and 1 <= alvo < n and alvo in ns):
                erros.append('passo %s: relacao "%s" aponta para o passo %s, que não é um passo anterior' % (n, tipo, alvo))
            if not (rel.get('como') or '').strip():
                erros.append('passo %s: relacao "%s" sem o campo como' % (n, tipo))
        elif alvo not in (0, None):
            erros.append('passo %s: relacao sem tipo aponta para o passo %s (sem relação é passo 0)' % (n, alvo))
    laco = m.get('laco') if isinstance(m.get('laco'), dict) else {}
    paga = laco.get('paga_no_passo')
    if isinstance(paga, int) and paga != 0 and paga not in ns:
        erros.append('laco: paga_no_passo %s não existe' % paga)
    if isinstance(paga, int) and paga != 0 and not (laco.get('abre') or '').strip():
        erros.append('laco: paga no passo %s mas abre está vazio' % paga)
    np_ = len((m.get('nome_provisorio') or '').split())
    if not 3 <= np_ <= 6:
        erros.append('nome_provisorio: %d palavras, esperava 3 a 6' % np_)
    linhas = [l for l in (m.get('estilo_da_fala') or '').splitlines() if l.strip()]
    if len(linhas) > 3:
        erros.append('estilo_da_fala: %d linhas, máximo 3' % len(linhas))
    fecho = m.get('fecho') if isinstance(m.get('fecho'), dict) else {}
    if fecho.get('tipo') == 'outro' and not (fecho.get('nota') or '').strip():
        erros.append('fecho: tipo outro sem nota')
    for onde, s in textos_do(m):
        if re.search('[«»“”]', s):
            erros.append('%s: aspas que não são retas' % onde)


def ler_moldes(p):
    bruto = ler(p).strip()
    try:
        d = json.loads(bruto)
        return d if isinstance(d, list) else [d]
    except ValueError:
        return [json.loads(l) for l in bruto.splitlines() if l.strip()]


def ler_entradas(caminhos):
    textos = {}
    for p in caminhos:
        if p.lower().endswith('.jsonl'):
            for l in ler(p).splitlines():
                if l.strip():
                    d = json.loads(l)
                    textos[str(d['id'])] = d['texto']
        else:
            textos[os.path.splitext(os.path.basename(p))[0]] = ler(p)
    return textos


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('saidas', nargs='+')
    ap.add_argument('--entrada', action='append', required=True)
    a = ap.parse_args()
    esquema = json.loads(ler(SCHEMA))
    textos = ler_entradas(a.entrada)
    ruins = total = 0
    for p in a.saidas:
        try:
            moldes = ler_moldes(p)
        except (OSError, ValueError) as ex:
            print('FALHA %s: não li o arquivo (%s)' % (os.path.basename(p), ex))
            ruins += 1
            total += 1
            continue
        if not moldes:
            print('FALHA %s: arquivo sem molde' % os.path.basename(p))
            ruins += 1
            total += 1
        for m in moldes:
            total += 1
            erros = []
            conferir(m, esquema, '', erros)
            if isinstance(m, dict):
                regras(m, erros)
                mid = str(m.get('id'))
                if mid in textos:
                    erros += copias(m, textos[mid])
                else:
                    erros.append('id "%s" não está nas entradas dadas: a cópia de 6 palavras não foi conferida' % mid)
            rotulo = '%s [%s]' % (os.path.basename(p), m.get('id') if isinstance(m, dict) else '?')
            if erros:
                ruins += 1
                print('FALHA %s' % rotulo)
                for e in erros:
                    print('  - ' + e)
            else:
                print('OK    %s: %d passos, sem_molde=%s' % (rotulo, len(m['passos']), m['sem_molde']))
    print('%d moldes, %d com falha' % (total, ruins))
    sys.exit(1 if ruins else 0)


if __name__ == '__main__':
    main()

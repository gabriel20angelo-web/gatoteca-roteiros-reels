"""Valida fichas de roteiro.

Uso: validar_ficha.py <ficha.json|pasta> [--vocab <pasta de vocabulários>] [--saida arq.json]
Saída: JSON com, por ficha, as falhas (esquema, codigo_bloco, slug, verbatim, resumo) e avisos.
Código de saída: 0 se nenhuma falha; 1 se alguma ficha falhou.
"""
import argparse, glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha_lib as L
from jsonschema import Draft202012Validator

ESQ = Draft202012Validator(json.load(open(L.SCHEMA, encoding='utf-8')))


def segmentos(texto):
    """Quebra o texto nas marcas (?) e devolve listas de tokens (cada uma deve estar na transcrição, em ordem)."""
    return [t for t in (L.tokens(p) for p in texto.split('(?)')) if t]


def achar_seq(tt, seg, desde):
    n = len(seg)
    for i in range(desde, len(tt) - n + 1):
        if tt[i:i + n] == seg:
            return i + n
    return None


def sexgramas(tk, n=6):
    return {tuple(tk[i:i + n]) for i in range(len(tk) - n + 1)}


def validar(ficha, dados, vocab_dir):
    falhas, avisos = [], []

    def f(tipo, onde, msg):
        falhas.append({'tipo': tipo, 'onde': onde, 'msg': msg})

    for e in sorted(ESQ.iter_errors(ficha), key=lambda e: list(e.absolute_path)):
        f('esquema', '/'.join(map(str, e.absolute_path)) or '(raiz)', e.message[:200])

    blocos = ficha.get('blocos') or []
    vb = L.carregar_blocos()
    for b in blocos:
        if isinstance(b, dict) and b.get('b') not in vb:
            f('codigo_bloco', f"blocos[{b.get('ordem')}]", f"código inexistente: {b.get('b')}")
    for b in (ficha.get('legenda') or {}).get('blocos') or []:
        if b.get('b') not in ('ABRE', 'EXPANDE', 'FONTE', 'PERG', 'CTA', 'PUBLI', 'TAGS'):
            f('codigo_bloco', 'legenda.blocos', f"código de legenda inexistente: {b.get('b')}")

    # slugs de vocabulário (lidos na hora)
    for campo, arq, lista in (('temas', 'temas.tsv', ficha.get('temas') or []),
                              ('abordagens', 'abordagens.tsv', ficha.get('abordagens') or []),
                              ('autores', 'autores.tsv', [a.get('slug') for a in ficha.get('autores') or []]),
                              ('obras', 'obras.tsv', [o.get('slug') for o in ficha.get('obras') or []])):
        sl = L.ler_tsv_slugs(os.path.join(vocab_dir, arq))
        if sl is None:
            avisos.append(f'vocab\\{arq} não existe: checagem de {campo} pulada')
            continue
        for s in lista:
            if s not in sl:
                f('slug', campo, f'slug inexistente em {arq}: {s}')

    # verbatim (referência e próprio)
    origem = ficha.get('origem')
    if origem in ('referencia', 'proprio'):
        transc = ficha.get('transcricao')
        if not transc:
            d = dados.get(ficha.get('codigo'))
            transc = d.get('transcricao') if d else None
        if not transc:
            avisos.append('transcrição não encontrada: verbatim não conferido')
        else:
            tt = L.tokens(transc)
            for b in blocos:
                desde = 0
                ok = True
                for seg in segmentos(b.get('texto', '')):
                    pos = achar_seq(tt, seg, 0)  # cada trecho existe na transcrição (ordem entre trechos não exigida)
                    if pos is None:
                        ok = False
                        break
                if not ok:
                    f('verbatim', f"blocos[{b.get('ordem')}]", 'texto do bloco não achado na transcrição: ' + b.get('texto', '')[:60])
    # resumo transformado: sem 6 palavras seguidas do texto
    for b in blocos:
        r, t = L.tokens(b.get('resumo', '')), L.tokens(b.get('texto', ''))
        comum = sexgramas(r) & sexgramas(t)
        if comum:
            f('resumo', f"blocos[{b.get('ordem')}]", 'resumo copia 6+ palavras seguidas do texto: ' + ' '.join(next(iter(comum))))
    # blocos ordenados e ini<fim
    ult = -1
    for b in blocos:
        if b.get('ini', 0) > b.get('fim', 0):
            f('esquema', f"blocos[{b.get('ordem')}]", 'ini maior que fim')
    esq_vazio = not ficha.get('fichado_por')
    if esq_vazio:
        avisos.append('esqueleto (sem fichado_por): campos de IA ainda vazios')
    return {'id': ficha.get('id'), 'ok': not falhas, 'falhas': falhas, 'avisos': avisos}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('alvo')
    ap.add_argument('--vocab', default=L.VOCAB_DIR)
    ap.add_argument('--saida')
    a = ap.parse_args()
    arqs = sorted(glob.glob(os.path.join(a.alvo, '*.json'))) if os.path.isdir(a.alvo) else [a.alvo]
    dados = L.carregar_dados()
    res = []
    for p in arqs:
        try:
            fi = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            res.append({'arquivo': p, 'ok': False, 'falhas': [{'tipo': 'json', 'onde': '', 'msg': str(e)}], 'avisos': []})
            continue
        r = validar(fi, dados, a.vocab)
        r['arquivo'] = os.path.basename(p)
        res.append(r)
    saida = {'total': len(res), 'ok': sum(r['ok'] for r in res),
             'falharam': [r for r in res if not r['ok']],
             'avisos': sorted({w for r in res for w in r['avisos']})}
    txt = json.dumps(saida, ensure_ascii=False, indent=1)
    if a.saida:
        open(a.saida, 'w', encoding='utf-8').write(txt)
        print(json.dumps({k: saida[k] for k in ('total', 'ok')}, ensure_ascii=False), '-> ' + a.saida)
    else:
        print(txt)
    sys.exit(0 if saida['ok'] == saida['total'] else 1)


if __name__ == '__main__':
    main()

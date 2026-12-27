"""Converte uma anotação compacta (.txt) em JSONL com a posição de cada bloco.

Uso: python -I -X utf8 posicionar.py anotados_lote_01.txt
Saída: anotados_lote_01.jsonl (mesma pasta) + relatório de problemas na tela.

Formato de entrada (ver METODO.md):
    @ CODIGO
    PERG | primeiras 6 a 10 palavras do bloco, copiadas da transcrição
    TESE | ...
    # obs: comentário livre (opcional, vai para o campo "obs")

A posição (ini e fim, em % do vídeo) sai da fração de palavras: o bloco começa
onde o trecho aparece na transcrição e termina onde começa o seguinte.
"""
import json, glob, re, sys, unicodedata, difflib, os

AQUI = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(os.path.dirname(AQUI), 'dados')
VOCAB = json.load(open(os.path.join(AQUI, 'vocabulario.json'), encoding='utf-8'))


def tokens(txt):
    t = unicodedata.normalize('NFKD', txt.lower())
    t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", t)


def carregar_dados():
    reels = {}
    for f in glob.glob(os.path.join(DADOS, '*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l)
                reels[r['codigo']] = r
    return reels


def achar(tt, alvo, desde):
    """Posição (índice de palavra) do trecho na transcrição, a partir de 'desde'."""
    for k in range(min(len(alvo), 8), 2 if len(alvo) >= 3 else 0, -1):
        pre = alvo[:k]
        for i in range(desde, len(tt) - k + 1):
            if tt[i:i + k] == pre:
                return i, 'exato' if k == min(len(alvo), 8) else f'prefixo{k}'
    # aproximado: melhor janela de mesmo tamanho
    k = min(len(alvo), 8)
    melhor, pos = 0, None
    for i in range(desde, len(tt) - k + 1):
        r = difflib.SequenceMatcher(None, tt[i:i + k], alvo[:k]).ratio()
        if r > melhor:
            melhor, pos = r, i
    if pos is not None and melhor >= 0.6:
        return pos, f'aprox{melhor:.2f}'
    return None, 'nao_achado'


def ler_compacto(caminho):
    reels, atual = [], None
    for n, l in enumerate(open(caminho, encoding='utf-8'), 1):
        l = l.rstrip('\n').strip()
        if not l:
            continue
        if l.startswith('@'):
            atual = {'codigo': l[1:].strip(), 'blocos': [], 'obs': ''}
            reels.append(atual)
        elif l.startswith('#'):
            if atual is not None:
                atual['obs'] = (atual['obs'] + ' ' + l.lstrip('#').replace('obs:', '', 1).strip()).strip()
        else:
            if atual is None or '|' not in l:
                print(f'linha {n} ignorada (fora de um Reel ou sem "|"): {l[:60]}')
                continue
            b, trecho = l.split('|', 1)
            atual['blocos'].append({'b': b.strip().upper(), 'trecho': trecho.strip(), 'linha': n})
    return reels


def main(caminho):
    dados = carregar_dados()
    reels = ler_compacto(caminho)
    saida = os.path.splitext(caminho)[0] + '.jsonl'
    problemas = []
    with open(saida, 'w', encoding='utf-8') as o:
        for r in reels:
            d = dados.get(r['codigo'])
            if not d:
                problemas.append(f"{r['codigo']}: código não existe em dados/")
                continue
            tt = tokens(d['transcricao'])
            total = max(len(tt), 1)
            desde, posicoes = 0, []
            for bl in r['blocos']:
                if bl['b'] not in VOCAB:
                    problemas.append(f"{r['codigo']} linha {bl['linha']}: bloco desconhecido '{bl['b']}'")
                pos, modo = achar(tt, tokens(bl['trecho']), desde)
                if pos is None:
                    problemas.append(f"{r['codigo']} linha {bl['linha']}: trecho não achado: {bl['trecho'][:50]}")
                    pos = desde
                elif modo.startswith('aprox'):
                    problemas.append(f"{r['codigo']} linha {bl['linha']}: trecho só aproximado ({modo}): {bl['trecho'][:50]}")
                posicoes.append(pos)
                desde = pos + 1
            if posicoes and posicoes[0] > 0.05 * total:
                problemas.append(f"{r['codigo']}: o 1º bloco começa em {100*posicoes[0]/total:.0f}% (o começo ficou sem bloco)")
            blocos = []
            for i, bl in enumerate(r['blocos']):
                ini = 0.0 if i == 0 else 100 * posicoes[i] / total
                fim = 100.0 if i == len(r['blocos']) - 1 else 100 * posicoes[i + 1] / total
                blocos.append({'b': bl['b'], 'ini': round(ini, 1), 'fim': round(fim, 1), 'trecho': bl['trecho']})
            reg = {'codigo': r['codigo'], 'perfil': d['perfil'], 'visualizacoes': d.get('visualizacoes'),
                   'duracao_s': d.get('duracao_s'), 'palavras': len(tt), 'blocos': blocos}
            if r['obs']:
                reg['obs'] = r['obs']
            o.write(json.dumps(reg, ensure_ascii=False) + '\n')
    print(f'{len(reels)} Reels gravados em {saida}')
    if problemas:
        print(f'{len(problemas)} problema(s):')
        for p in problemas:
            print('  - ' + p)
    else:
        print('sem problemas')


if __name__ == '__main__':
    main(sys.argv[1])

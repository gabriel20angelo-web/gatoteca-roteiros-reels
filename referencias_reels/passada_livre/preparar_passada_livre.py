"""Prepara os lotes da passada livre (P1). So le dados\\; grava em passada_livre\\.
Uso: preparar_passada_livre.py [--por-lote 8] [--so-instrucoes]
  --so-instrucoes: recopia sistema.txt, schema.json e ORDEM.md para os lotes que ainda nao estao ok (apos ajuste do sistema).
"""
import argparse, glob, json, os, shutil, statistics, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
REF = os.path.dirname(AQUI)
sys.path.insert(0, os.path.join(REF, 'limpeza'))
NATUREZA = os.path.join(REF, 'limpeza', 'natureza.jsonl')
POOLS = [os.path.join(REF, p) for p in ('dados', 'dados_excluidos', '_backup_dados_1212_1447', '_backup_dados_1212_1455')]
LOTES = os.path.join(AQUI, 'lotes')
MAX_PAL = 2500

ORDEM = """# Ordem do lote

Esta pasta tem `sistema.txt` (as regras), `schema.json` (o formato da ficha) e `entrada.jsonl` (os Reels).

1. Leia `sistema.txt` e `schema.json`.
2. Leia `entrada.jsonl`: cada linha tem `id`, `perfil`, `duracao_s`, `texto_tela` (o que aparece escrito na tela), `legenda_paragrafos` (a legenda, um item por parágrafo, na ordem) e `transcricao` (a fala).
3. Para cada Reel, monte a ficha livre segundo o `sistema.txt`.
4. Grave `saida.jsonl` nesta pasta: uma linha JSON por Reel, na ordem da entrada; cada linha é a ficha inteira, com o campo `id` igual ao `id` do Reel. Aspas retas, nunca angulares.
5. Escreva você mesmo cada ficha, como texto; não escreva código para gerar o conteúdo. Não copie seis palavras seguidas do texto nos campos de descrição.
6. Trabalhe só nesta pasta. Não abra subagentes.
7. Quando `saida.jsonl` estiver gravada com todos os Reels, termine a resposta com a palavra FIM.
"""


def ler_jsonl(p):
    try:
        f = open(p, encoding='utf-8', errors='replace')
    except OSError:
        return
    with f:
        for l in f:
            l = l.strip()
            if not l:
                continue
            try:
                o = json.loads(l)
            except ValueError:
                continue
            if isinstance(o, dict):
                yield o


def entrada(o, razao):
    pal = o['transcricao'].split()
    tr = ' '.join(pal[:MAX_PAL]) + (' [texto cortado aqui]' if len(pal) > MAX_PAL else '')
    pars = [' '.join(p.split()[:80]) for p in (o.get('legenda_post') or '').splitlines() if p.strip()][:12]
    return {'id': o['codigo'], 'perfil': o.get('perfil', ''), 'duracao_s': o.get('duracao_s'),
            'texto_tela': (o.get('gancho_tela') or '').strip(), 'legenda_paragrafos': pars, 'transcricao': tr}


def copiar_instrucoes(d):
    shutil.copy2(os.path.join(AQUI, 'modelo', 'sistema.txt'), d)
    shutil.copy2(os.path.join(AQUI, 'modelo', 'schema.json'), d)
    with open(os.path.join(d, 'ORDEM.md'), 'w', encoding='utf-8') as f:
        f.write(ORDEM)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--por-lote', type=int, default=8)
    ap.add_argument('--so-instrucoes', action='store_true')
    a = ap.parse_args()
    if a.so_instrucoes:
        n = 0
        for nome in sorted(os.listdir(LOTES)):
            d = os.path.join(LOTES, nome)
            est = os.path.join(d, 'estado.json')
            if os.path.isdir(d) and not (os.path.exists(est) and json.load(open(est, encoding='utf-8')).get('estado') == 'ok'):
                copiar_instrucoes(d)
                n += 1
        print('instrucoes recopiadas em %d lotes' % n)
        return
    dentro = {o['codigo'] for o in ler_jsonl(NATUREZA) if o.get('fora_de_roteiro') is False}
    todos, views = {}, {}
    for pasta in POOLS:
        for p in sorted(glob.glob(os.path.join(pasta, '*.jsonl'))):
            for o in ler_jsonl(p):
                c = o.get('codigo')
                if not c:
                    continue
                v = o.get('visualizacoes')
                if isinstance(v, (int, float)) and v >= 0:
                    views.setdefault(o.get('perfil'), {}).setdefault(c, v)
                if (o.get('transcricao') or '').strip() and c not in todos:
                    todos[c] = o
    med = {p: statistics.median(d.values()) for p, d in views.items() if d}
    itens, sem_fala, sem_razao = [], 0, 0
    for c in dentro:
        o = todos.get(c)
        if not o:
            sem_fala += 1
            continue
        m = med.get(o.get('perfil'))
        v = o.get('visualizacoes')
        if not m or not isinstance(v, (int, float)):
            razao = -1.0
            sem_razao += 1
        else:
            razao = v / m
        itens.append((razao, c, o))
    itens.sort(key=lambda x: (-x[0], x[1]))
    os.makedirs(LOTES, exist_ok=True)
    criados = pulados = 0
    for k in range(0, len(itens), a.por_lote):
        nome = 'pl_%04d' % (k // a.por_lote + 1)
        d = os.path.join(LOTES, nome)
        if os.path.exists(d):
            pulados += 1
            continue
        os.makedirs(d)
        copiar_instrucoes(d)
        with open(os.path.join(d, 'entrada.jsonl'), 'w', encoding='utf-8') as f:
            for r, c, o in itens[k:k + a.por_lote]:
                f.write(json.dumps(entrada(o, r), ensure_ascii=False) + '\n')
        with open(os.path.join(d, 'estado.json'), 'w', encoding='utf-8') as f:
            json.dump({'estado': 'pendente', 'tentativas': 0}, f)
        criados += 1
    with open(os.path.join(AQUI, 'pendentes.txt'), 'w', encoding='utf-8') as f:
        f.write('# codigo\trazao (views / mediana do perfil)\tlote\n')
        for k, (r, c, o) in enumerate(itens):
            f.write('%s\t%.3f\tpl_%04d\n' % (c, r, k // a.por_lote + 1))
    print('natureza dentro de roteiro: %d | com fala achada: %d | sem fala achada: %d | sem razao: %d' % (len(dentro), len(itens), sem_fala, sem_razao))
    print('lotes criados: %d | ja existiam: %d' % (criados, pulados))
    if itens:
        print('razao do 1o: %.2f | do ultimo com razao: %.2f' % (itens[0][0], max(i[0] for i in itens[-1:])))


if __name__ == '__main__':
    main()

"""Extrator de moldes: lê a transcrição de um Reel (ou roteiro) e grava o molde dele.

Uso:
  extrair_molde.py <entrada> --modelo <m> --effort <e> --saida <arquivo.jsonl> [--por-chamada N]

  <entrada>       .txt (um texto; o id é o nome do arquivo sem extensão) ou .jsonl de {"id","texto"}.
  --saida         uma linha JSON por texto (o molde, com o id). Retomável: id já gravado é pulado.
  --por-chamada   quantos textos vão em cada chamada (padrão 1).
  --chamadas      onde gravar a conta de tokens (padrão: chamadas.tsv na pasta da saída).
  --aviso         texto a mais no fim da entrada (para a segunda rodada, com o que o validador apontou).
  --refazer       refaz os ids da entrada mesmo se já gravados (a saída antiga vai para .bak-AAAA-MM-DD-HHMMSS).
  --simular       não chama a IA: mostra o comando e o tamanho estimado.

A chamada é sem agente: claude -p, sem ferramentas, sem configurações, com o esquema na saída.
"""
import argparse, copy, datetime, json, os, shutil, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
SISTEMA = os.path.join(AQUI, 'sistema.txt')
SCHEMA = os.path.join(AQUI, 'molde.schema.json')
RESERVA = {'fable': 'claude-fable-5-2'}
TIRAR = ('$schema', '$id', 'title', 'oneOf', 'minLength', 'maxLength', 'minItems', 'maxItems', 'minimum', 'maximum')
CABECALHO = ['quando', 'modelo_pedido', 'modelo_usado', 'effort', 'ids', 'n_textos', 'palavras_entrada',
             'tokens_entrada', 'tokens_saida', 'tokens_cache_criacao', 'tokens_cache_leitura', 'custo_usd', 'segundos', 'gravados', 'turnos']


def ler(p):
    with open(p, encoding='utf-8-sig') as f:
        return f.read()


def limpar(no):
    """Tira do esquema o que a chamada recusa ou não usa; o validador confere os limites depois."""
    if isinstance(no, dict):
        return {k: limpar(v) for k, v in no.items() if k not in TIRAR}
    if isinstance(no, list):
        return [limpar(v) for v in no]
    return no


def esquema_enviado():
    molde = limpar(json.loads(ler(SCHEMA)))
    return {'type': 'object', 'additionalProperties': False, 'required': ['moldes'],
            'properties': {'moldes': {'type': 'array', 'items': molde}}}


def ler_entrada(p):
    if p.lower().endswith('.jsonl'):
        itens = []
        for l in ler(p).splitlines():
            if l.strip():
                d = json.loads(l)
                itens.append({'id': str(d['id']), 'texto': d['texto'].strip()})
        return itens
    return [{'id': os.path.splitext(os.path.basename(p))[0], 'texto': ler(p).strip()}]


def ids_gravados(saida):
    ids = set()
    if os.path.exists(saida):
        for l in ler(saida).splitlines():
            if l.strip():
                try:
                    ids.add(str(json.loads(l)['id']))
                except (ValueError, KeyError):
                    pass
    return ids


def montar(lote, aviso):
    partes = ['<texto id="%s">\n%s\n</texto>' % (i['id'], i['texto']) for i in lote]
    if aviso:
        partes.append('<aviso>\nUma extração anterior deste texto falhou na conferência. Corrija isto:\n%s\n</aviso>' % aviso)
    return '\n\n'.join(partes)


def comando(modelo, effort, esquema):
    return [shutil.which('claude') or 'claude', '-p', '--model', modelo, '--effort', effort,
            '--system-prompt-file', SISTEMA, '--setting-sources', '', '--tools', '', '--strict-mcp-config',
            '--no-session-persistence', '--output-format', 'json', '--json-schema', esquema]


def chamar(modelo, effort, esquema, entrada):
    r = subprocess.run(comando(modelo, effort, esquema), input=entrada, capture_output=True,
                       text=True, encoding='utf-8', timeout=900)
    if r.returncode:
        return None, (r.stderr[:600] or r.stdout[:600])
    try:
        j = json.loads(r.stdout)
    except ValueError:
        return None, 'saída que não é JSON: ' + r.stdout[:300]
    if j.get('is_error'):
        return None, str(j.get('result'))[:600]
    return j, r.stdout


def anotar(arq, linha):
    novo = not os.path.exists(arq)
    with open(arq, 'a', encoding='utf-8') as f:
        if novo:
            f.write('\t'.join(CABECALHO) + '\n')
        f.write('\t'.join(map(str, linha)) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('entrada')
    ap.add_argument('--modelo', required=True)
    ap.add_argument('--effort', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--por-chamada', type=int, default=1)
    ap.add_argument('--chamadas')
    ap.add_argument('--aviso')
    ap.add_argument('--refazer', action='store_true')
    ap.add_argument('--simular', action='store_true')
    a = ap.parse_args()
    saida = os.path.abspath(a.saida)
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    chamadas = os.path.abspath(a.chamadas) if a.chamadas else os.path.join(os.path.dirname(saida), 'chamadas.tsv')
    itens = ler_entrada(a.entrada)
    aviso = ler(a.aviso) if a.aviso and os.path.exists(a.aviso) else a.aviso
    if a.refazer and os.path.exists(saida) and not a.simular:
        carimbo = datetime.datetime.now().strftime('%Y-%m-%d-%H%M%S')
        shutil.copy2(saida, saida + '.bak-' + carimbo)
        refaz = {i['id'] for i in itens}
        ficam = [l for l in ler(saida).splitlines() if l.strip() and str(json.loads(l).get('id')) not in refaz]
        with open(saida, 'w', encoding='utf-8') as f:
            f.write(''.join(l + '\n' for l in ficam))
    feitos = ids_gravados(saida)
    falta = [i for i in itens if i['id'] not in feitos]
    print('textos: %d | já gravados: %d | a fazer: %d' % (len(itens), len(itens) - len(falta), len(falta)))
    esquema = json.dumps(esquema_enviado(), ensure_ascii=False)
    n = max(1, a.por_chamada)
    lotes = [falta[k:k + n] for k in range(0, len(falta), n)]
    if a.simular:
        est = lambda t: int(len(t.split()) * 1.3)
        print('SIMULAÇÃO (nenhuma chamada feita)')
        print('comando:', ' '.join(comando(a.modelo, a.effort, '<esquema>')))
        print('chamadas: %d | sistema ~%d tokens | esquema ~%d tokens | textos ~%d tokens' % (
            len(lotes), est(ler(SISTEMA)), est(esquema), sum(est(i['texto']) for i in falta)))
        return
    modelo = a.modelo
    falhas = 0
    for lote in lotes:
        entrada = montar(lote, aviso)
        t0 = time.time()
        j, erro = chamar(modelo, a.effort, esquema, entrada)
        if j is None and modelo in RESERVA:
            print('AVISO: "%s" falhou (%s); tentando "%s"' % (modelo, erro[:200], RESERVA[modelo]))
            modelo = RESERVA[modelo]
            j, erro = chamar(modelo, a.effort, esquema, entrada)
        ids = ','.join(i['id'] for i in lote)
        if j is None:
            falhas += 1
            print('FALHA [%s]: %s' % (ids, erro))
            continue
        pasta_bruto = os.path.join(os.path.dirname(saida), 'bruto')
        os.makedirs(pasta_bruto, exist_ok=True)
        nome_bruto = '%s_%s_%s.json' % (datetime.datetime.now().strftime('%Y%m%d-%H%M%S'), a.effort, lote[0]['id'])
        with open(os.path.join(pasta_bruto, nome_bruto), 'w', encoding='utf-8') as f:
            f.write(erro)
        u = j.get('usage', {})
        usado = ','.join((j.get('modelUsage') or {}).keys()) or modelo
        ia = j.get('structured_output')
        if ia is None:
            try:
                ia = json.loads(j.get('result') or '')
            except ValueError:
                ia = {}
        moldes = ia.get('moldes') or []
        if len(lote) == 1 and len(moldes) == 1:
            moldes[0]['id'] = lote[0]['id']
        pedidos = {i['id'] for i in lote}
        gravados = []
        with open(saida, 'a', encoding='utf-8') as f:
            for m in moldes:
                if str(m.get('id')) in pedidos and str(m.get('id')) not in gravados:
                    f.write(json.dumps(m, ensure_ascii=False) + '\n')
                    gravados.append(str(m.get('id')))
        anotar(chamadas, [datetime.datetime.now().isoformat(timespec='seconds'), a.modelo, usado, a.effort, ids, len(lote),
                          sum(len(i['texto'].split()) for i in lote),
                          u.get('input_tokens', 0), u.get('output_tokens', 0),
                          u.get('cache_creation_input_tokens', 0), u.get('cache_read_input_tokens', 0),
                          j.get('total_cost_usd', ''), int(time.time() - t0), len(gravados), j.get('num_turns', '')])
        sem = sorted(pedidos - set(gravados))
        if sem:
            falhas += 1
            print('FALHA: a chamada não devolveu molde para: %s' % ', '.join(sem))
        print('ok [%s] entrada %d + cache %d/%d | saída %d | %ds' % (
            ids, u.get('input_tokens', 0), u.get('cache_creation_input_tokens', 0),
            u.get('cache_read_input_tokens', 0), u.get('output_tokens', 0), int(time.time() - t0)))
    if falhas:
        sys.exit(1)


if __name__ == '__main__':
    main()

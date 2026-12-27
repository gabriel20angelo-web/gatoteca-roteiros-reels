"""C3: a escrita do roteiro (uma chamada `claude -p`, opus medium, sem agente).

Uso: escrever.py <pauta_dir> [--lente <nome> | --linha <nome>] [--modo sem_vicios|preferencias] [--semente N] [--corrigir] [--simular [--salvar-prompt arq]] [--modelo opus] [--effort medium]
  --modo sem_vicios (PADRÃO, OS_F_GERADOR 17/12): regras = só as duras (montar_regras.sem_vicios, gravadas em prompts\\regras_<lente>_sem_vicios.md); molde sorteado (molde_sem_vicios.py,
             pauta\\molde.json; --semente fixa o sorteio); dossiê sem as seções 0, 4 e 6 e sem a lista de formatos compatíveis; esquema sem legenda, forma_central e gancho_tela.
  --modo preferencias: o de antes (prompts\\regras_<lente>.md, dossiê inteiro, esquema inteiro).
  <pauta_dir> = maquina\\pautas\\<AAAAMMDD>_<n>\\ com sorteio.json e dossie.md.
  Normal:    regras da lente (prompts\\regras_<lente>.md; montar_regras.py --lente <nome>; --linha é sinônimo de --lente) como system prompt + dossie.md na entrada + esquema.
             Grava ficha_gerada.json (o que a IA devolveu) e ficha.json (completa, para o conferidor);
             sem ponte honesta, grava só ficha_gerada.json com sem_ponte (ficha.json é apagada).
  --corrigir lê ficha_gerada.json e conferencia.json da pauta e pede só a correção dos itens que falharam (sem reenviar o dossiê).
  --simular  não chama a IA: mostra o comando e o tamanho da entrada (tokens ~ palavras x 1,3).
Cada chamada real acrescenta uma linha em maquina\\chamadas.tsv (data, script, modelo, entrada, saída, cache_criado, cache_lido).
Antes de chamada real, conferir uso.py (a ordem manda parar se a janela de 5 h passar de 70% ou a semana de 85%)."""
import argparse, datetime, json, os, re, shutil, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lente_lib as LL
import molde_sem_vicios as MS
import montar_regras as MR
MAQ = os.path.abspath(os.path.join(AQUI, '..'))
PROMPTS = os.path.join(MAQ, 'prompts')
SCHEMA_GER = os.path.join(MAQ, 'esquema', 'ficha_gerada.schema.json')
CHAMADAS = os.path.join(MAQ, 'chamadas.tsv')
PAL_S = 2.86
FORMATOS_FICHA = ["EXP", "CON", "POL", "LIS", "ANA", "REF", "HIS", "ENC", "QUI", "REA", "RES", "AUL", "TUT", None]
FIXO_MAX = 2000


def tok(txt):
    return int(len(txt.split()) * 1.3)


def ler(p):
    return open(p, encoding='utf-8').read()


def info_pauta(pauta):
    nome = os.path.basename(os.path.normpath(pauta))
    m = re.match(r'^(\d{8})_(\d+)$', nome)
    sj = {}
    p = os.path.join(pauta, 'sorteio.json')
    if os.path.exists(p):
        sj = json.load(open(p, encoding='utf-8'))
        if isinstance(sj, list) and sj:
            sj = sj[0]
    return nome, m, sj


def sementes_do_sorteio(sj):
    ids = []
    for k in ('sementes', 'ids'):
        if isinstance(sj.get(k), list):
            ids += [x if isinstance(x, str) else x.get('id') for x in sj[k]]
    for it in sj.get('itens') or sj.get('escolhidos') or []:
        ids.append(it if isinstance(it, str) else it.get('id'))
    for k in ('id', 'id_a', 'id_b', 'a', 'b'):
        v = sj.get(k)
        if isinstance(v, str):
            ids.append(v)
    return [i for i in dict.fromkeys(ids) if i]


def completar(ia, pauta, linha, usage, modelo, modo='preferencias', molde=None):
    """Junta o que a IA devolveu com os campos que são do script (id, origem, sorteio, tokens, tempos dos blocos)."""
    nome, m, sj = info_pauta(pauta)
    f = dict(ia)
    f['id'] = 'ger-%s-%s' % (m.group(1), m.group(2)) if m else 'ger-00000000-0'
    f['origem'] = 'gerado'
    f['linha'] = linha
    f['status'] = 'rascunho'
    f['sorteio_id'] = str(sj.get('sorteio_id') or sj.get('id_sorteio') or nome)
    sem = sementes_do_sorteio(sj) or [x['id'] for x in (f.get('fontes') or []) if x.get('id')][:2]
    f['sementes'] = sem or [nome]
    blocos = f.get('blocos') or []
    palavras = [len((b.get('texto') or '').split()) for b in blocos]
    tot = sum(palavras) or 1
    acc = 0
    for b, n in zip(blocos, palavras):
        b['ini'] = round(100.0 * acc / tot, 1)
        acc += n
        b['fim'] = round(100.0 * acc / tot, 1)
    f['palavras'] = sum(palavras)
    f['duracao_s'] = round(sum(palavras) / PAL_S, 1)
    leg = f.get('legenda') or {}
    leg['texto'] = '\n\n'.join(b['texto'] for b in leg.get('blocos') or [])
    f['legenda'] = leg
    f.setdefault('checagens', {'copia': None, 'citacoes': None, 'duracao_s_estimada': f['duracao_s'],
                               'publico': f.get('publico'), 'vicios': [], 'avisos': []})
    f['modelo'] = modelo
    if modo == 'sem_vicios':
        f['modo'] = 'sem_vicios'
        f['molde'] = (molde or {}).get('cod') or f.get('formato')
        if f.get('formato') not in FORMATOS_FICHA:
            f['formato'] = None   # ficha.schema.json só conhece os formatos das fichas; o molde de tipo (T_*) fica em f['molde']
    f['tokens_entrada'] = int(usage.get('input_tokens', 0) + usage.get('cache_creation_input_tokens', 0)
                              + usage.get('cache_read_input_tokens', 0))
    f['tokens_saida'] = int(usage.get('output_tokens', 0))
    return f


def dossie_sem_vicios(txt, molde):
    """Dossiê do modo sem vícios: tira a seção 0 (regras da peça: vão nas regras duras), a 4 (histórico), a 6 (estrutura sorteada)
    e a lista de formatos compatíveis da 3 (o molde já é sorteado); põe o MOLDE SORTEADO no fim."""
    partes = re.split(r'(?m)^(?=## \d\. )', txt)
    out = []
    for pt in partes:
        m = re.match(r'## (\d)\. ', pt)
        n = m.group(1) if m else None
        if n in ('0', '4', '6'):
            continue
        if n == '3':
            pt = '\n'.join(l for l in pt.splitlines() if not re.match(r'^[A-Z]{3} \(', l)) + '\n'
        out.append(pt)
    out.append('## MOLDE SORTEADO (%s; a forma do roteiro, não o tema)\n%s' % (molde['cod'], molde['texto']))
    return ''.join(out)


def montar_entrada(pauta, corrigir, modo='preferencias', molde=None):
    if not corrigir:
        p = os.path.join(pauta, 'dossie.md')
        if not os.path.exists(p):
            return None
        return dossie_sem_vicios(ler(p), molde) if modo == 'sem_vicios' else ler(p)
    fg = os.path.join(pauta, 'ficha_gerada.json')
    cf = os.path.join(pauta, 'conferencia.json')
    if not (os.path.exists(fg) and os.path.exists(cf)):
        raise SystemExit('--corrigir pede ficha_gerada.json e conferencia.json na pauta (rode conferir_roteiro.py antes)')
    conf = json.load(open(cf, encoding='utf-8'))
    falhas = [x for x in conf.get('barras', conf.get('falhas', []))]
    return ('CORREÇÃO. Segue a ficha que você devolveu e os itens que a conferência por script barrou. '
            'Corrija SÓ esses itens (sem mudar o que passou) e devolva a ficha COMPLETA no mesmo esquema. '
            'Trecho copiado de referência: reescreva a ideia com palavras e estrutura próprias, não troque só sinônimos. '
            + ('' if modo == 'sem_vicios' else 'Legenda fora da régua: ajuste o tamanho. ') +
            'Citação sem fonte: tire as aspas e atribua em paráfrase.\n\n'
            '## Itens que falharam\n' + json.dumps(falhas, ensure_ascii=False, indent=1) +
            '\n\n## Ficha anterior\n' + ler(fg))


def vocab_fechado():
    """Vocabulário fechado lido na hora: blocos (moldes\\vocabulario.json), temas e abordagens (vocab\\*.tsv), formatos (vocab\\formatos.json, gera_maquina)."""
    import ficha_lib as L
    vd = L.VOCAB_DIR
    fm = json.load(open(os.path.join(vd, 'formatos.json'), encoding='utf-8'))
    return {'blocos': list(L.carregar_blocos()),
            'temas': sorted(L.ler_tsv_slugs(os.path.join(vd, 'temas.tsv'))),
            'abordagens': sorted(L.ler_tsv_slugs(os.path.join(vd, 'abordagens.tsv'))),
            'formatos': [k for k, v in fm.items() if v.get('gera_maquina')]}


def esquema_enviado(esquema_txt, modo='preferencias', molde=None):
    """Esquema que vai no --json-schema: sem $schema/$id/oneOf (a API recusa) e com os enums do vocabulário fechado."""
    e = json.loads(esquema_txt)
    for k in ('$schema', '$id', 'oneOf'):
        e.pop(k, None)
    v = vocab_fechado()
    pr = e['properties']
    pr['formato'] = {'enum': v['formatos']}
    pr['temas']['items'] = {'enum': v['temas']}
    pr['abordagens']['items'] = {'enum': v['abordagens']}
    pr['blocos']['items']['properties']['b'] = {'enum': v['blocos']}
    if modo == 'sem_vicios':
        for k in ('legenda', 'forma_central', 'gancho_tela'):
            pr.pop(k, None)
        pr['formato'] = {'enum': [molde['cod']]}
        pr['blocos']['items']['properties']['imagem'] = {'type': 'string', 'description': 'objeto ou ação marcados por frase'}
    return e


def comando(sistema, modelo, effort):
    return [shutil.which('claude') or 'claude', '-p', '--model', modelo, '--effort', effort,
            '--system-prompt-file', sistema, '--setting-sources', '', '--tools', '',
            '--no-session-persistence', '--output-format', 'json', '--json-schema', '<conteudo de %s>' % SCHEMA_GER]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pauta')
    ap.add_argument('--lente', '--linha', dest='lente', help='nome da lente (pasta em acervo\\lentes\\); --linha é sinônimo')
    ap.add_argument('--corrigir', action='store_true')
    ap.add_argument('--simular', action='store_true')
    ap.add_argument('--modo', choices=('sem_vicios', 'preferencias'), default='sem_vicios')
    ap.add_argument('--semente', type=int, help='sem_vicios: semente do sorteio do molde (sem ela: a do nome da pauta; molde.json existente vale)')
    ap.add_argument('--salvar-prompt', help='com --simular: grava regras + esquema + entrada neste arquivo (para conferir por grep)')
    ap.add_argument('--modelo', default='opus')
    ap.add_argument('--effort', default='medium')
    a = ap.parse_args()
    pauta = os.path.abspath(a.pauta)
    nome, m, sj = info_pauta(pauta)
    linha = LL.validar_nome(a.lente or sj.get('linha') or 'raposa')
    modo = a.modo
    molde = None
    if modo == 'sem_vicios':
        sistema = os.path.join(PROMPTS, 'regras_%s_sem_vicios.md' % linha)
        open(sistema, 'w', encoding='utf-8', newline='\n').write(MR.sem_vicios(LL.carregar(linha)))
        pm = os.path.join(pauta, 'molde.json')
        if os.path.exists(pm) and a.semente is None:
            molde = json.load(open(pm, encoding='utf-8'))
        else:
            molde = MS.sortear(a.semente if a.semente is not None else MS.semente_da_pauta(pauta), linha)
            json.dump(molde, open(pm, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    else:
        sistema = os.path.join(PROMPTS, 'regras_%s.md' % linha)
        if not os.path.exists(sistema):
            raise SystemExit('falta %s: rode montar_regras.py --modo preferencias --lente %s' % (sistema, linha))
    entrada = montar_entrada(pauta, a.corrigir, modo, molde)
    esquema = json.dumps(esquema_enviado(ler(SCHEMA_GER), modo, molde), ensure_ascii=False)
    fixo = tok(ler(sistema)) + tok(esquema)
    if entrada is None:
        if not a.simular:
            raise SystemExit('falta dossie.md na pauta (a C2 gera: dossie.py)')
        entrada = '(simulação: sem dossie.md; entrada de teste)'
        print('AVISO: sem dossie.md na pauta; usando entrada de teste')
    if a.simular:
        print('SIMULAÇÃO (nenhuma chamada feita)')
        if modo == 'sem_vicios':
            print('modo: sem_vicios | molde: %s (%s), semente %s' % (molde['cod'], molde['origem'], molde['semente']))
        if a.salvar_prompt:
            open(a.salvar_prompt, 'w', encoding='utf-8', newline='\n').write(
                '=== REGRAS ===\n' + ler(sistema) + '\n=== ESQUEMA ===\n' + esquema + '\n=== ENTRADA ===\n' + entrada)
        print('comando:', ' '.join(comando(sistema, a.modelo, a.effort)))
        print('stdin: %s (%s)' % ('ficha anterior + falhas' if a.corrigir else 'dossie.md', pauta))
        print('regras: %d tokens~ | esquema: %d tokens~ | entrada: %d tokens~ | total estimado: %d tokens~' %
              (tok(ler(sistema)), tok(esquema), tok(entrada), fixo + tok(entrada)))
        _v = vocab_fechado()
        print('esquema enviado com enums: blocos %d | temas %d | abordagens %d | formatos %d (%d tokens~ no esquema; sem enums eram %d)' % (
            len(_v['blocos']), len(_v['temas']), len(_v['abordagens']), len(_v['formatos']), tok(esquema), tok(ler(SCHEMA_GER))))
        print('saída esperada: ficha_gerada.json + ficha.json em', pauta)
        return
    cmd = comando(sistema, a.modelo, a.effort)[:-1] + [esquema]
    r = subprocess.run(cmd, input=entrada, capture_output=True, text=True, encoding='utf-8')
    if r.returncode:
        raise SystemExit('claude -p falhou: ' + (r.stderr[:500] or r.stdout[:500]))
    j = json.loads(r.stdout)
    u = j.get('usage', {})
    modelo = next(iter(j.get('modelUsage') or {}), a.modelo)
    with open(CHAMADAS, 'a', encoding='utf-8') as f:
        f.write('\t'.join(map(str, [datetime.datetime.now().isoformat(timespec='seconds'),
                                    'escrever.py' + ('-corrigir' if a.corrigir else ''), modelo,
                                    u.get('input_tokens', 0), u.get('output_tokens', 0),
                                    u.get('cache_creation_input_tokens', 0), u.get('cache_read_input_tokens', 0)])) + '\n')
    ia = j.get('structured_output')
    if ia is None:
        ia = json.loads(j['result'])
    total_in = u.get('input_tokens', 0) + u.get('cache_creation_input_tokens', 0) + u.get('cache_read_input_tokens', 0)
    custo_fixo = total_in - (fixo + tok(entrada))  # so mede a diferenca do ESTIMADOR (palavras x 1,3), nao do CLI: ver testes\\D1_CORRECOES.md
    if custo_fixo > FIXO_MAX:
        print('AVISO: custo fixo da chamada ~%d tokens (> %d)' % (custo_fixo, FIXO_MAX))
    json.dump(ia, open(os.path.join(pauta, 'ficha_gerada.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    pf = os.path.join(pauta, 'ficha.json')
    if 'sem_ponte' in ia:
        if os.path.exists(pf):
            os.remove(pf)
        print('SEM PONTE:', ia['sem_ponte'])
        return
    json.dump(completar(ia, pauta, linha, u, modelo, modo, molde), open(pf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('ok:', pf)


if __name__ == '__main__':
    main()

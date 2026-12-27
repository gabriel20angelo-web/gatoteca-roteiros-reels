"""C3: comando único do roteiro do dia (PLANO §5.1).

Uso: roteiro_do_dia.py [--lente <nome> | --linha <nome>] [--modo sem_vicios|preferencias] [--semente N] [--receita <receita do sortear.py>] [--tema "<texto>"] [--colecao ref]
                       [--simular] [--sem-explorer]
--modo sem_vicios (PADRÃO): no lugar da estrutura de _vicio_1712, o molde sorteado entre as fichas de formatos e os tipos m4 (molde_sem_vicios.py; --semente fixa);
escrever e conferir só com as regras duras. --modo preferencias: o fluxo de antes.
Fluxo: sortear (sementes, com a lente) -> estrutura (_vicio_1712\\sortear.py, moldes da lente; estrutura.json) -> dossiê (scripts\\dossie.py da C2; se não existir, PARA com aviso) -> escrever (opus medium) -> conferir
-> (1 correção, na mesma chamada) -> entrega: ficha.json, roteiro.txt, legenda.txt, linha em maquina\\historico_<linha>.jsonl
(status rascunho) e explorer.exe na pauta maquina\\pautas\\<AAAAMMDD>_<n>\\. A 1ª revisão é do Gabriel (GUIA ENT-3).
--simular: faz sorteio e dossiê e mostra a chamada de escrita sem executá-la.
Antes de qualquer chamada real: uso.py (parar se a janela de 5 h passar de 70% ou a semana de 85%)."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse, datetime, json, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lente_lib as LL
MAQ = os.path.abspath(os.path.join(AQUI, '..'))
PY = sys.executable
RECEITA = {'raposa': 'raposa', 'allos': 'allos'}
VICIO = _os.path.normpath(_BASE + "/producao/roteiros/_vicio_1712/sortear.py")


def receita_da_lente(lente):
    """Nome da receita: a da lente (receitas_de_sorteio.receita.nome) ou, se a lente nao a tem, a de RECEITA."""
    v = LL.campo(LL.ler_json(lente), 'receitas_de_sorteio', 'receita')
    if isinstance(v, dict) and v.get('nome'):
        return v['nome']
    return RECEITA.get(lente)


def args_estrutura(lente):
    """(canal, argumentos --restringir/--fora) de receitas_de_sorteio.estrutura. Chave X = so estes valores; X_fora = tira."""
    v = LL.campo(LL.ler_json(lente), 'receitas_de_sorteio', 'estrutura')
    if not isinstance(v, dict):
        return lente, []
    out = []
    for k, vals in (v.get('restringir') or {}).items():
        if not vals:
            continue
        if k.endswith('_fora'):
            out += ['--fora', '%s=%s' % (k[:-5], ','.join(vals))]
        else:
            out += ['--restringir', '%s=%s' % (k, ','.join(vals))]
    return v.get('canal') or lente, out


def rodar(args, **kw):
    return subprocess.run([PY, '-X', 'utf8'] + args, capture_output=True, text=True, encoding='utf-8', **kw)


def nova_pauta():
    hoje = datetime.date.today().strftime('%Y%m%d')
    base = os.path.join(MAQ, 'pautas')
    os.makedirs(base, exist_ok=True)
    n = 1
    while os.path.exists(os.path.join(base, f'{hoje}_{n}')):
        n += 1
    p = os.path.join(base, f'{hoje}_{n}')
    os.makedirs(p)
    return p


def fala_txt(f):
    if f.get('modo') == 'sem_vicios':
        cab = ['Molde: ' + (f.get('molde') or '—') + ' — ' + (f.get('formato_motivo') or ''), 'Ponte: ' + (f.get('ponte') or ''), '']
    else:
        cab = ['Forma central: ' + (f.get('forma_central') or '—'), 'Formato: ' + (f.get('formato') or '—') + ' — ' + (f.get('formato_motivo') or ''),
               'Ponte: ' + (f.get('ponte') or ''), '']
    corpo = []
    for b in f.get('blocos') or []:
        corpo.append(b.get('texto', '') + ('\n[imagem: %s]' % b['imagem'] if b.get('imagem') else ''))
    return '\n'.join(cab) + '\n\n'.join(corpo) + '\n'


def entrega(pauta, f, linha, status_conf):
    open(os.path.join(pauta, 'roteiro.txt'), 'w', encoding='utf-8').write(fala_txt(f))
    if (f.get('legenda') or {}).get('texto'):
        open(os.path.join(pauta, 'legenda.txt'), 'w', encoding='utf-8').write(f['legenda']['texto'] + '\n')
    import conferir_roteiro as CR
    reg = {'id': f['id'], 'data': datetime.date.today().isoformat(), 'status': 'rascunho', 'conferencia': status_conf, 'modo': f.get('modo', 'preferencias'), 'molde': f.get('molde'),
           'formato': f.get('formato'), 'forma_central': (f.get('forma_central') or '').split(' ')[0].rstrip(':—-'),
           'abertura_molde': CR.abertura(f), 'fecho_formula': CR.fecho(f), 'tese': f.get('tese'), 'pauta': pauta}
    with open(os.path.join(MAQ, f'historico_{linha}.jsonl'), 'a', encoding='utf-8') as h:
        h.write(json.dumps(reg, ensure_ascii=False) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lente', '--linha', dest='lente', default='raposa', help='nome da lente (pasta em acervo\\lentes\\); --linha é sinônimo; padrão raposa')
    ap.add_argument('--modo', choices=('sem_vicios', 'preferencias'), default='sem_vicios')
    ap.add_argument('--semente', type=int, help='sem_vicios: semente do sorteio do molde')
    ap.add_argument('--receita')
    ap.add_argument('--tema')
    ap.add_argument('--colecao', default='ref')
    ap.add_argument('--log', help='log de sorteio (teste: nao o oficial)')
    ap.add_argument('--simular', action='store_true')
    ap.add_argument('--sem-explorer', action='store_true')
    a = ap.parse_args()
    a.lente = LL.validar_nome(a.lente)
    dossie_py = os.path.join(AQUI, 'dossie.py')
    if not os.path.exists(dossie_py):
        print('PARADO: falta scripts\\dossie.py (ordem C2, o dossiê). Sem dossiê a escrita não roda; nenhuma pauta foi criada.')
        sys.exit(3)
    rec = a.receita or receita_da_lente(a.lente)
    if not rec and not a.tema:
        print('PARADO: a lente %s não tem receita de sorteio; passe --receita ou --tema (as receitas por lente são o degrau 3). Nenhuma pauta foi criada.' % a.lente)
        sys.exit(3)
    pauta = nova_pauta()
    sort = ['--saida', os.path.join(pauta, 'sorteio.json')]
    if a.tema:
        cmd = [os.path.join(AQUI, 'sortear.py'), 'tema', a.tema, a.colecao] + sort
    else:
        cmd = [os.path.join(AQUI, 'sortear.py'), 'lote', '1', rec] + sort
    if a.log:
        cmd += ['--log', a.log]
    cmd += ['--lente', a.lente]
    r = rodar(cmd)
    if r.returncode:
        print('sorteio falhou:', (r.stderr or r.stdout)[:400]); sys.exit(2)
    sj = json.load(open(os.path.join(pauta, 'sorteio.json'), encoding='utf-8'))
    if isinstance(sj, list):
        sj = sj[0] if sj else {}
    if isinstance(sj, dict):
        sj['linha'] = a.lente
        sj['lente'] = a.lente
        if not sj.get('sementes'):
            sj['sementes'] = [i['id'] if isinstance(i, dict) else str(i) for i in (sj.get('itens') or sj.get('escolhidos') or [])]
        json.dump(sj, open(os.path.join(pauta, 'sorteio.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if a.modo == 'sem_vicios':
        r = rodar([os.path.join(AQUI, 'molde_sem_vicios.py'), pauta, '--canal', a.lente] + (['--semente', str(a.semente)] if a.semente is not None else []))
        if r.returncode:
            print('sorteio do molde falhou:', (r.stderr or r.stdout)[:400]); sys.exit(2)
        print(r.stdout.strip())
    else:
        canal, restr = args_estrutura(a.lente)
        if a.log:
            canal = 'teste-o5-' + a.lente
        r = rodar([VICIO, 'sortear', '--canal', canal, '--sem-tema', '--saida', os.path.join(pauta, 'estrutura.json')] + restr)
        if r.returncode:
            print('sorteio da estrutura falhou:', (r.stderr or r.stdout)[:400]); sys.exit(2)
    r = rodar([dossie_py, pauta])
    if r.returncode or not os.path.exists(os.path.join(pauta, 'dossie.md')):
        print('dossiê falhou:', (r.stderr or r.stdout)[:400]); sys.exit(2)
    esc = [os.path.join(AQUI, 'escrever.py'), pauta, '--lente', a.lente, '--modo', a.modo]
    if a.simular:
        print(rodar(esc + ['--simular']).stdout); print('pauta:', pauta); return
    r = rodar(esc); print(r.stdout.strip())
    if r.returncode:
        print('escrita falhou:', (r.stderr or r.stdout)[:400]); sys.exit(2)
    if not os.path.exists(os.path.join(pauta, 'ficha.json')):
        print('SEM PONTE (saída alternativa): nada a conferir; veja', os.path.join(pauta, 'ficha_gerada.json'))
        sys.exit(0)
    conf = [os.path.join(AQUI, 'conferir_roteiro.py'), pauta, '--lente', a.lente, '--modo', a.modo]
    r = rodar(conf)
    status = 'conferido'
    if r.returncode == 1:
        print('conferência barrou; 1 correção'); r = rodar(esc + ['--corrigir'])
        if r.returncode:
            print('correção falhou:', (r.stderr or r.stdout)[:400]); sys.exit(2)
        r = rodar(conf)
        if r.returncode == 1:
            status = 'barrado_2a_vez_vai_marcado_ao_gabriel'
    f = json.load(open(os.path.join(pauta, 'ficha.json'), encoding='utf-8'))
    entrega(pauta, f, a.lente, status)
    print('entrega:', pauta, '|', status)
    if not a.sem_explorer:
        subprocess.Popen(['explorer.exe', pauta])


if __name__ == '__main__':
    main()

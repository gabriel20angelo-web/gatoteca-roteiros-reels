"""Nota Markdown a partir da ficha JSON (PLANO §2.1): frontmatter = campos de valor único; corpo = seções fixas.

Uso: gerar_nota.py <ficha.json> --saida <pasta>
Grava em <pasta>\\{Referências\\<perfil>|Próprios|Gerados}\\<título curto> (<id>).md, só se o conteúdo mudou.
Nesta onda NÃO se grava no vault: use maquina\\testes\\notas\\.
"""
import argparse, json, os, re, sys

UNICOS = ['id', 'origem', 'linha', 'perfil', 'codigo', 'url', 'data', 'duracao_s', 'palavras', 'visualizacoes', 'curtidas',
          'comentarios', 'seguidores_perfil', 'razao', 'alcance', 'status', 'tema_macro', 'formato', 'gancho_tipo',
          'registro_dominante', 'publico', 'sorteio_id', 'ponte', 'formato_motivo', 'modelo', 'tokens_entrada', 'tokens_saida']
LISTAS = ['temas', 'abordagens', 'conceitos', 'parecidas', 'mesma_forma', 'mesmo_autor', 'mesma_obra', 'conversa_com', 'gerou', 'veio_de', 'sementes']


def y(v):
    return json.dumps(v, ensure_ascii=False)


def titulo_curto(f):
    t = f.get('em_uma_frase') or f.get('tese') or f['id']
    t = re.sub(r'[\\/:*?"<>|#^\[\]\n]', ' ', t).strip()
    t = re.sub(r'\s+', ' ', t)
    return (t[:70].rsplit(' ', 1)[0] if len(t) > 70 else t).rstrip('.,;: ')


def nota(f):
    fm = ['---']
    for k in UNICOS:
        if f.get(k) is not None:
            fm.append(f'{k}: {y(f[k])}')
    for k in LISTAS:
        if f.get(k):
            fm.append(f'{k}: {y(f[k])}')
    if f.get('autores'):
        fm.append('autores: ' + y([a['slug'] for a in f['autores']]))
    if f.get('obras'):
        fm.append('obras: ' + y([o['slug'] for o in f['obras']]))
    for k, v in (f.get('notas') or {}).items():
        if v is not None:
            fm.append(f'nota_{k}: {v}')
    fm.append('---')
    o = fm + ['', f'# {titulo_curto(f)}', '']

    def sec(tit, linhas):
        linhas = [l for l in linhas if l]
        if linhas:
            o.extend([f'## {tit}', ''] + linhas + [''])
    sec('Ideia', [f"- **Em uma frase:** {f['em_uma_frase']}" if f.get('em_uma_frase') else '',
                  f"- **Tese:** {f['tese']}" if f.get('tese') else '',
                  f"- **Crença contestada:** {f['crenca_contestada']}" if f.get('crenca_contestada') else '',
                  f"- **Virada:** {f['virada']}" if f.get('virada') else '',
                  f"- **Exemplo central:** {f['exemplo_central']}" if f.get('exemplo_central') else '',
                  f"- **Forma central:** {f['forma_central']}" if f.get('forma_central') else '',
                  f"- **Ponte:** {f['ponte']}" if f.get('ponte') else ''])
    sec('Autores e obras', [f"- {a.get('nome') or a['slug']} ({a['papel']})" + (f", {a['obra']}" if a.get('obra') else '') +
                            (f': "{a["trecho"]}"' if a.get('trecho') else '') for a in f.get('autores') or []] +
        [f"- obra: {ob.get('titulo') or ob['slug']} ({ob['tipo']})" for ob in f.get('obras') or []])
    sec('Gancho', [f"- **Tela:** {f['gancho_tela']}" if f.get('gancho_tela') else '',
                   f"- **Fala:** {f['gancho_fala']}" if f.get('gancho_fala') else ''])
    bl = []
    for b in f.get('blocos') or []:
        bl.append(f"### {b['ordem']}. {b['b']} ({b['ini']}% a {b['fim']}%)")
        bl.append(f"*{b.get('funcao', '')} / {b.get('registro', '')}*")
        if b.get('resumo'):
            bl.append(f"- Resumo: {b['resumo']}")
        if b.get('texto'):
            bl.append(f"> {b['texto']}")
        bl.append('')
    sec('Blocos', bl)
    lg = f.get('legenda') or {}
    ll = []
    if lg.get('acrescenta'):
        ll.append(f"- **Acrescenta:** {lg['acrescenta']}")
    if lg.get('palavra_chave_125'):
        ll.append(f"- **Palavra-chave (125):** {lg['palavra_chave_125']}")
    if lg.get('pergunta_de_busca'):
        ll.append(f"- **Pergunta de busca:** {lg['pergunta_de_busca']}")
    if lg.get('cta'):
        ll.append(f"- **CTA:** {lg['cta']}")
    for b in lg.get('blocos') or []:
        ll.append(f"- **{b['b']}:** {b['texto']}")
    sec('Legenda', ll)
    sec('Fontes', [f"- {s['id']}{' (' + s['minuto'] + ')' if s.get('minuto') else ''}: \"{s['verbatim']}\"" for s in f.get('fontes') or []])
    return '\n'.join(o).rstrip() + '\n'


def caminho(f, pasta):
    sub = {'referencia': os.path.join('Referências', re.sub(r'[\\/:*?"<>|]', '_', f.get('perfil') or 'sem_perfil')),
           'proprio': 'Próprios', 'gerado': 'Gerados'}[f['origem']]
    return os.path.join(pasta, sub, f"{titulo_curto(f)} ({f['id']}).md")


def grava(f, saida):
    """Grava a nota de uma ficha só se mudou. Devolve 'gravada' ou 'sem mudança'."""
    p = caminho(f, saida)
    txt = nota(f)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p) and open(p, encoding='utf-8').read() == txt:
        return 'sem mudança', p
    with open(p, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(txt)
    return 'gravada', p


def lote(pasta, saida):
    """Todas as fichas fichadas de <pasta> (sem subpastas), em série, ordem de nome."""
    n = {'gravada': 0, 'sem mudança': 0}
    for nome in sorted(os.listdir(pasta)):
        if not nome.endswith('.json'):
            continue
        f = json.load(open(os.path.join(pasta, nome), encoding='utf-8'))
        if not f.get('fichado_por') and f.get('origem') == 'referencia':
            continue
        n[grava(f, saida)[0]] += 1
    print(f"lote {pasta}: {n['gravada']} gravadas, {n['sem mudança']} sem mudança")
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ficha', help='ficha.json, ou com --lote uma pasta de fichas')
    ap.add_argument('--saida', required=True)
    ap.add_argument('--lote', action='store_true')
    a = ap.parse_args()
    if a.lote:
        lote(a.ficha, a.saida)
        return
    f = json.load(open(a.ficha, encoding='utf-8'))
    p = caminho(f, a.saida)
    txt = nota(f)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p) and open(p, encoding='utf-8').read() == txt:
        print('sem mudança:', p)
    else:
        with open(p, 'w', encoding='utf-8', newline='\n') as fh:
            fh.write(txt)
        print('gravada:', p)


if __name__ == '__main__':
    main()

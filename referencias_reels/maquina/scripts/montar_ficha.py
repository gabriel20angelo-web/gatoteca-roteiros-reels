"""Esqueleto de ficha de referência (PLANO §2.3 passo 1): só script, campos de IA vazios.

Uso: montar_ficha.py --ids ref-perfil-codigo,... | --gabarito | --todos | --novos  [--saida pasta]
  --gabarito = os 58 Reels de moldes\\anotados_amostra.jsonl
Saída padrão: maquina\\fichas\\_esqueletos\\<id>.json
Fontes: dados\\ (números, legenda, OCR, transcrição), categorias\\ (tema, formato, gancho, notas),
moldes\\anotados_*.jsonl (blocos com posição; código repetido: vale o último arquivo, como no agregar.py),
seguidores.json. razao = views ÷ mediana de views do perfil em dados\\ (Reels com fala); alcance = views ÷ seguidores.
"""
import argparse, collections, glob, json, os, re, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha_lib as L

GANCHO = {'afirmação forte': 'afirmacao_forte', 'pergunta': 'pergunta', 'referência': 'referencia',
          'começa dentro da cena': 'dentro_da_cena', 'promessa': 'promessa',
          'ordem, alerta ou convite': 'ordem_alerta', 'identificação': 'identificacao'}
RX_TAGS = re.compile(r'^\s*(#\S+\s*){2,}$')
RX_CTA = re.compile(r'(comenta|comente|salva|salve|compartilha|compartilhe|manda para|segue|siga|link na bio|me segue|clique|acesse|dm\b|direct)', re.I)
RX_LINK = re.compile(r'https?://|www\.|\.com\.br|\.com/', re.I)


def tabela_codigos(arq, ini, fim):
    """Lê as linhas '| COD | rótulo |' do CATEGORIAS.md entre dois marcadores; devolve rótulo -> código."""
    txt = open(arq, encoding='utf-8').read().split('\n')
    out = {}
    for l in txt:
        m = re.match(r'^\| ([A-Z]{3}) \| ([^|]+) \|', l)
        if m:
            out.setdefault(m.group(2).strip(), m.group(1))
    return out


def legenda_blocos(txt):
    blocos = []
    for par in [p.strip() for p in (txt or '').split('\n\n') if p.strip()]:
        if RX_TAGS.match(par):
            blocos.append({'b': 'TAGS', 'texto': par})
        elif RX_LINK.search(par) or RX_CTA.search(par):
            blocos.append({'b': 'CTA', 'texto': par})
    return blocos


def texto_do_bloco(transc, ini, fim):
    """Fatia verbatim da transcrição pela fração de palavras (como o posicionar.py)."""
    ws = transc.split()
    cum, n = [], 0
    for w in ws:
        cum.append(n)
        n += len(L.tokens(w))
    if n == 0:
        return ''
    a, b = ini * n / 100.0, fim * n / 100.0
    sel = [w for w, c in zip(ws, cum) if a - 1e-9 <= c < b - 1e-9] if fim < 100 else [w for w, c in zip(ws, cum) if c >= a - 1e-9]
    return ' '.join(sel)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--ids')
    g.add_argument('--gabarito', action='store_true')
    g.add_argument('--todos', action='store_true')
    g.add_argument('--novos', action='store_true', help='esqueleto só dos Reels que ainda não têm ficha em maquina/fichas')
    ap.add_argument('--saida', default=os.path.join(L.MAQ, 'fichas', '_esqueletos'))
    a = ap.parse_args()

    dados = L.carregar_dados()
    cat = {r['codigo']: r for r in L.jl(os.path.join(L.RAIZ, 'categorias', 'reels_categorizados.jsonl'))}
    anot = {}
    for f in sorted(glob.glob(os.path.join(L.RAIZ, 'moldes', 'anotados_*.jsonl'))):
        for r in L.jl(f):
            anot[r['codigo']] = r
    seg = {k: (v or {}).get('seguidores') for k, v in json.load(open(os.path.join(L.RAIZ, 'seguidores.json'), encoding='utf-8')).items()}
    macro = tabela_codigos(os.path.join(L.RAIZ, 'categorias', 'CATEGORIAS.md'), None, None)
    vb = L.carregar_blocos()

    por_perfil = collections.defaultdict(list)
    for r in dados.values():
        if r.get('visualizacoes') is not None:
            por_perfil[r['perfil']].append(r['visualizacoes'])
    med = {p: statistics.median(v) for p, v in por_perfil.items()}

    if a.gabarito:
        cods = [r['codigo'] for r in L.jl(os.path.join(L.RAIZ, 'moldes', 'anotados_amostra.jsonl'))]
    elif a.todos:
        cods = [c for c in dados if c in cat or c in anot]
    elif a.novos:
        feitas = {os.path.basename(x)[:-5] for x in glob.glob(os.path.join(L.MAQ, 'fichas', 'ref-*.json'))}
        cods = [c for c in dados if (c in cat or c in anot) and f"ref-{dados[c]['perfil']}-{c}" not in feitas]
    else:
        cods = []
        for i in a.ids.split(','):
            i = i.strip()
            m = [c for c in dados if i == f"ref-{dados[c]['perfil']}-{c}"]
            if not m:
                print('id desconhecido:', i, file=sys.stderr); continue
            cods.append(m[0])

    os.makedirs(a.saida, exist_ok=True)
    n = 0
    for c in cods:
        d = dados.get(c)
        if not d:
            print('sem dados:', c, file=sys.stderr); continue
        ct = cat.get(c, {})
        tr = d.get('transcricao') or ''
        v = d.get('visualizacoes')
        blocos = []
        regs = []
        for i, b in enumerate((anot.get(c) or {}).get('blocos') or [], 1):
            info = vb.get(b['b'], {})
            regs.append(info.get('registro'))
            blocos.append({'ordem': i, 'b': b['b'], 'ini': b['ini'], 'fim': b['fim'],
                           'texto': texto_do_bloco(tr, b['ini'], b['fim']), 'resumo': '',
                           'funcao': info.get('funcao', ''), 'registro': info.get('registro', '')})
        reg = collections.Counter(r for r in regs if r).most_common(1)
        primeira = re.split(r'(?<=[.?!])\s+', tr.strip(), maxsplit=1)[0] if tr.strip() else ''
        ficha = {
            'id': f"ref-{d['perfil']}-{c}", 'origem': 'referencia', 'linha': '—',
            'perfil': d['perfil'], 'codigo': c, 'url': d.get('url'), 'data': d.get('data'),
            'duracao_s': d.get('duracao_s'), 'palavras': len(L.tokens(tr)),
            'visualizacoes': v, 'curtidas': d.get('curtidas'), 'comentarios': d.get('comentarios'),
            'seguidores_perfil': seg.get(d['perfil']),
            'razao': round(v / med[d['perfil']], 4) if v is not None and med.get(d['perfil']) else None,
            'alcance': round(v / seg[d['perfil']], 4) if v is not None and seg.get(d['perfil']) else None,
            'status': None, 'veredito': None,
            'tema_macro': macro.get(ct.get('tema')) if ct else None,
            'temas': [], 'abordagens': [], 'formato': macro.get(ct.get('formato')) if ct else None,
            'gancho_tipo': GANCHO.get(ct.get('tipo_gancho')) if ct else None,
            'registro_dominante': reg[0][0] if reg else None,
            'notas': ({k: ct.get(k) for k in ('qualidade_roteiro', 'psicologia', 'sociedade_ideias')} if ct else None),
            'publico': None,
            'autores': [], 'obras': [],
            'em_uma_frase': None, 'tese': None, 'crenca_contestada': None, 'virada': None,
            'exemplo_central': None, 'forma_central': None, 'conceitos': [],
            'blocos': blocos, 'gancho_tela': d.get('gancho_tela') or None, 'gancho_fala': primeira or None,
            'legenda': {'texto': d.get('legenda_post'), 'blocos': legenda_blocos(d.get('legenda_post')),
                        'acrescenta': None, 'palavra_chave_125': None, 'pergunta_de_busca': None, 'cta': None},
            'parecidas': [], 'mesma_forma': [], 'mesmo_autor': [], 'mesma_obra': [], 'conversa_com': [],
            'gerou': [], 'veio_de': [], 'fichado_por': None, 'vocab_versao': None, 'validado': None,
        }
        try:  # sugestão por script (A5); a ficha confirma em 'abordagens'
            import aplicar_vocab as AV
            ficha['abordagens_proposta'] = [x['slug'] for x in AV.abordagens_em_texto((tr or '') + '\n' + (d.get('legenda_post') or ''))]
        except Exception:
            pass
        with open(os.path.join(a.saida, ficha['id'] + '.json'), 'w', encoding='utf-8') as f:
            json.dump(ficha, f, ensure_ascii=False, indent=1)
        n += 1
    print(f'{n} esqueletos em {a.saida}')


if __name__ == '__main__':
    main()

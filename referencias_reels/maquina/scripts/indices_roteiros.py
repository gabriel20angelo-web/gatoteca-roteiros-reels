"""Índices dos roteiros de Reels para a IA (PLANO §3), no padrão do indices_ia.py do vault Prática deliberada.

Uso: indices_roteiros.py [--fichas <pasta>] [--vault <pasta do vault>]
Lê maquina\\fichas\\*.json (só as fichadas) e grava em "<vault>\\00 - Para a IA\\" cinco índices, um item por linha que diz
sozinho a fonte (campos separados por " · ", como o indice_pd.py espera; fonte: [[nota]]; id: <id>). Idempotente: só reescreve
o arquivo que mudou; ordem estável (desempate por nome/id). Razão e alcance sempre juntos. Referência de terceiro é material de
estudo privado, nunca texto público (conferir_copia.py barra).
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gerar_nota as G

AQUI = os.path.dirname(os.path.abspath(__file__))
FICHAS = os.path.join(os.path.dirname(AQUI), 'fichas')
VAULT = r'G:\Meu Drive\Obsidian\Prática deliberada'
HOJE = '2026-12-11'


def un(s, n=None):
    """Uma linha só, sem ' · ' interno (o separador dos campos)."""
    s = re.sub(r'\s+', ' ', str(s or '')).replace(' · ', ' - ').replace('|', '/').strip()
    if n and len(s) > n:
        s = s[:n].rsplit(' ', 1)[0].rstrip('.,;: ') + '…'
    return s


def num(v):
    return ('%.2f' % v).replace('.', ',') if isinstance(v, (int, float)) else '?'


def faixa(seg):
    if not isinstance(seg, (int, float)):
        return '?'
    return 'até 10 mil' if seg < 1e4 else 'até 100 mil' if seg < 1e5 else 'até 500 mil' if seg < 5e5 else 'mais de 500 mil'


def nome_nota(f):
    return os.path.splitext(os.path.basename(G.caminho(f, '')))[0]


def medidas(f):
    return (f"razão: {num(f.get('razao'))} (vs mediana do perfil) · alcance: {num(f.get('alcance'))} (views por seguidor) · "
            f"perfil: {f.get('perfil') or f.get('linha') or '?'} ({faixa(f.get('seguidores_perfil'))} seguidores)")


def abord(f):
    return ', '.join(a for a in f.get('abordagens') or [] if a != 'sem-abordagem-clara') or 'nenhuma'


def lin_roteiro(f):
    campos = [f"- **{un(G.titulo_curto(f))}** → {un(f.get('tese'), 260)}",
              f"formato: {f.get('formato')}", f"forma: {un(f.get('forma_central'), 120)}",
              f"tema: {', '.join(f.get('temas') or [])}", f"abordagem: {abord(f)}",
              'autores: ' + (', '.join(a['slug'] for a in f.get('autores') or []) or 'nenhum'),
              medidas(f), f"duração: {int(f.get('duracao_s') or 0)} s", f"origem: {f['origem']}",
              f"fonte: [[{nome_nota(f)}]]", f"id: {f['id']}"]
    return ' · '.join(campos)


def itens_blocos(f):
    bl = f.get('blocos') or []
    for b in bl:
        yield (f"- **{b['b']}** ({b['ini']:.0f}% a {b['fim']:.0f}%) → {un(b.get('resumo'), 240)} · função: {b.get('funcao')} · "
               f"registro: {b.get('registro')} · posição: {b['ordem']}/{len(bl)} · tema: {', '.join(f.get('temas') or [])} · "
               f"formato: {f.get('formato')} · {medidas(f)} · fonte: [[{nome_nota(f)}]] · id: {f['id']}.b{b['ordem']}")


def lin_gancho(f):
    if not (f.get('gancho_fala') or f.get('gancho_tela')):
        return None
    return (f"- **{un(f.get('gancho_tipo') or 'sem tipo')}** → fala: {un(f.get('gancho_fala'), 200)} · tela: {un(f.get('gancho_tela'), 120) or 'sem texto'} · "
            f"tema: {', '.join(f.get('temas') or [])} · {medidas(f)} · fonte: [[{nome_nota(f)}]] · id: {f['id']}.g")


def lin_legenda(f):
    lg = f.get('legenda') or {}
    if not lg.get('acrescenta') and not lg.get('blocos'):
        return None
    cod = ' '.join(b['b'] for b in lg.get('blocos') or [])
    return (f"- **{un(G.titulo_curto(f))}** → acrescenta: {un(lg.get('acrescenta'), 240) or 'nada indicado'} · blocos: {cod} · "
            f"cta: {un(lg.get('cta'), 80) or 'sem'} · palavra-chave nos 125: {un(lg.get('palavra_chave_125')) or 'não marcada'} · "
            f"{medidas(f)} · fonte: [[{nome_nota(f)}]] · id: {f['id']}.l")


def itens_autor_obra(f):
    for a in f.get('autores') or []:
        yield (f"- **{un(a.get('nome') or a['slug'])}** → {a['papel']} no roteiro" + (f", obra: {un(a['obra'])}" if a.get('obra') else '') +
               (f", trecho: {un(a.get('trecho'), 140)}" if a.get('trecho') else '') +
               f" · tema: {', '.join(f.get('temas') or [])} · {medidas(f)} · fonte: [[{nome_nota(f)}]] · id: {f['id']}.a.{a['slug']}")
    for o in f.get('obras') or []:
        yield (f"- **{un(o.get('titulo') or o['slug'])}** → obra ({o['tipo']}) citada · tema: {', '.join(f.get('temas') or [])} · "
               f"{medidas(f)} · fonte: [[{nome_nota(f)}]] · id: {f['id']}.o.{o['slug']}")


def cab(subtipo, titulo, desc, n, como):
    return (f"---\ntipo: indice-ia\nsubtipo: {subtipo}\nitens: {n}\ngerado_por: referencias_reels/maquina/scripts/indices_roteiros.py\n"
            f"gerado_em: {HOJE}\ntags: [indice-ia]\n---\n\n# {titulo}\n\n> [!info] Para que serve\n> {desc}\n>\n"
            f"> **Como usar (IA):** {como} Não leia o arquivo inteiro: busque por palavra (grep) e abra a nota só do item que interessar. "
            f"Material de estudo privado (Reels de terceiros): nunca vai a texto público.\n"
            f"> Gerado por script a partir das fichas. Não edite à mão: rode o script de novo.\n\n")


def escreve(pasta, nome, texto):
    f = os.path.join(pasta, nome)
    if os.path.exists(f) and open(f, encoding='utf-8').read() == texto:
        return False
    with open(f, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(texto)
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fichas', default=FICHAS)
    ap.add_argument('--vault', default=VAULT)
    a = ap.parse_args()
    fichas = []
    for n in sorted(os.listdir(a.fichas)):
        if n.endswith('.json'):
            f = json.load(open(os.path.join(a.fichas, n), encoding='utf-8'))
            if f.get('fichado_por') or f.get('origem') != 'referencia':
                fichas.append(f)
    fichas.sort(key=lambda f: (f.get('formato') or '', f['id']))
    ia = os.path.join(a.vault, '00 - Para a IA')
    os.makedirs(ia, exist_ok=True)
    saidas = [
        ('Índice - Roteiros de Reels.md', 'roteiros', 'Índice de roteiros de Reels',
         'Cada roteiro fichado (referência, próprio ou gerado): tese, formato, forma central, temas, abordagem, autores, razão e alcance de desempenho lado a lado e faixa de seguidores do perfil.',
         'Para escrever ou achar um roteiro de Reel: busque por tema, formato ou forma.', [lin_roteiro(f) for f in fichas]),
        ('Índice - Blocos de roteiro.md', 'blocos', 'Índice de blocos de roteiro',
         'Uma linha por bloco de cada roteiro: código do bloco, resumo (transformado, sem as palavras do autor), função, posição e a ficha de origem.',
         'Para achar como outros roteiros fazem um bloco (gancho, virada, prova, fecho).', [l for f in fichas for l in itens_blocos(f)]),
        ('Índice - Ganchos.md', 'ganchos', 'Índice de ganchos',
         'O gancho de cada Reel (fala e texto na tela), com o tipo e o desempenho (razão e alcance).',
         'Para estudar ganchos por tipo e tema.', [l for f in fichas for l in [lin_gancho(f)] if l]),
        ('Índice - Autores e obras dos roteiros.md', 'autores-obras', 'Índice de autores e obras citados nos roteiros',
         'Quem os Reels citam (autor, obra, papel no roteiro) e em qual ficha.',
         'Para achar como um autor ou obra já foi usado em Reel.', [l for f in fichas for l in itens_autor_obra(f)]),
        ('Índice - Legendas.md', 'legendas', 'Índice de legendas',
         'O que a legenda de cada Reel acrescenta ao vídeo, quais blocos tem, CTA e palavra-chave.',
         'Para escrever legenda: veja o que outras acrescentam.', [lin_legenda(f) for f in fichas]),
    ]
    mudou = 0
    for arq, sub, tit, desc, como, linhas in saidas:
        linhas = [l for l in linhas if l]
        corpo = cab(sub, tit, desc, len(linhas), como) + '\n'.join(linhas) + '\n'
        ch = escreve(ia, arq, corpo)
        mudou += ch
        print(f"{'gravado' if ch else 'sem mudança'}: {arq} ({len(linhas)} itens)")
    print(f'{len(fichas)} fichas, {mudou} arquivos mudaram')


if __name__ == '__main__':
    main()

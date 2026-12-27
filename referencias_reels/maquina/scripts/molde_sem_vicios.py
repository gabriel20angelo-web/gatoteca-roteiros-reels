"""Sorteio do molde do modo SEM VÍCIOS (OS_F_GERADOR, 17/12).

Uso: molde_sem_vicios.py <pauta_dir> [--semente N] [--canal raposa|allos|...] [--listar]
Pool: as 13 fichas de maquina\\formatos\\*.md (sem as seções "Adaptacao Raposa/Allos", que são preferência) mais os tipos de
moldes_biblioteca\\m4\\tipos.json com 6 perfis ou mais (n_perfis >= 6) e que não sejam estilo de um perfil só.
Mesma semente = mesmo molde. Sem --semente, a semente sai do nome da pauta (estável). Grava <pauta>\\molde.json
({cod, origem, semente, texto}). Filtro por canal (--canal raposa|allos, OS_F_CANAL_GUIA 17/12): só os moldes do canal (ficha com a seção Adaptacao do canal; tipo m4 cuja Linha no catálogo cita o canal). Outro canal ou sem --canal: o pool inteiro."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse, glob, hashlib, json, os, random, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
MAQ = os.path.abspath(os.path.join(AQUI, '..'))
FORMATOS = os.path.join(MAQ, 'formatos')
TIPOS = _os.path.normpath(_BASE + "/referencias_reels/moldes_biblioteca/m4/tipos.json")
MIN_PERFIS = 6
CANAL_FORA = {}   # item 6: {'allos': ['T_X', ...]} moldes que o canal NÃO sorteia (a decidir; vazio = nenhum filtro)


def ficha_formato(sigla):
    nome = 'CON_' if sigla == 'CON' else sigla  # CON.md e nome reservado no Windows
    t = open(os.path.join(FORMATOS, nome + '.md'), encoding='utf-8').read()
    t = re.split(r'\*\*Adaptacao Raposa:\*\*', t)[0]
    t = '\n'.join(l for l in t.splitlines() if not l.startswith('- Reels anotados') and 'Ids de exemplo' not in l)
    return t.strip() + '\n'


def texto_tipo(t):
    out = ['# Molde %s - %s' % (t['cod'], t['nome']), '', 'Em uma linha: ' + t['em_uma_linha'], '', 'Passos (posição em % do vídeo):']
    for p in t['passos']:
        out.append('- %s%%: %s' % (p['posicao'], p['faz']))
    if t.get('distingue'):
        out += ['', 'O que o distingue: ' + t['distingue']]
    return '\n'.join(out) + '\n'


def pool():
    itens = []
    for p in sorted(glob.glob(os.path.join(FORMATOS, '*.md'))):
        s = os.path.splitext(os.path.basename(p))[0].rstrip('_')
        itens.append({'cod': s, 'origem': 'formato', 'arq': p})
    d = json.load(open(TIPOS, encoding='utf-8'))
    for t in d['tipos']:
        if int(t.get('n_perfis') or 0) >= MIN_PERFIS and not t.get('estilo_de_um_perfil'):
            itens.append({'cod': 'T_' + t['cod'], 'origem': 'tipo', 'tipo': t, 'n_perfis': int(t['n_perfis'])})
    return itens


CATALOGO = _os.path.normpath(_BASE + "/producao/roteiros/_vicio_1712/CATALOGO_ESTRUTURA.json")
CANAIS_SEPARADOS = ('raposa', 'allos')   # OS_F_CANAL_GUIA (17/12): regra dura 6


def linha_do_catalogo():
    """{cod do molde do catálogo: texto da Linha em minúsculas}"""
    cat = json.load(open(CATALOGO, encoding='utf-8'))['dimensoes']['molde']
    out = {}
    for cod, info in cat.items():
        cf = info.get('como_funciona') or ''
        out[cod] = cf.split('Linha:', 1)[1].lower() if 'Linha:' in cf else ''
    return out


def do_canal(item, canal, linhas):
    """ficha de formato: precisa da seção "Adaptacao <Canal>"; tipo T_<cod>: a Linha do catálogo cita o canal."""
    if item['origem'] == 'formato':
        return True   # ajuste 17/12: ficha de formato e generica (Reels de terceiros), vale para todo canal
    return canal in linhas.get(item['cod'][2:], '')


def pool_do_canal(canal=None):
    itens = pool()
    if canal not in CANAIS_SEPARADOS:
        return itens
    linhas = linha_do_catalogo()
    return [i for i in itens if do_canal(i, canal, linhas)]


def sortear(semente, canal=None):
    itens = [i for i in pool_do_canal(canal) if i['cod'] not in CANAL_FORA.get(canal, [])]
    it = random.Random(semente).choice(itens)
    txt = ficha_formato(it['cod']) if it['origem'] == 'formato' else texto_tipo(it['tipo'])
    return {'cod': it['cod'], 'origem': it['origem'], 'semente': semente, 'texto': txt}


def semente_da_pauta(pauta):
    return int(hashlib.sha1(os.path.basename(os.path.normpath(pauta)).encode()).hexdigest()[:8], 16)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('pauta', nargs='?')
    ap.add_argument('--semente', type=int)
    ap.add_argument('--canal')
    ap.add_argument('--listar', action='store_true')
    a = ap.parse_args()
    if a.listar:
        its = pool_do_canal(a.canal)
        print('%d moldes: %s' % (len(its), ', '.join(i['cod'] for i in its)))
        return
    if not a.pauta:
        raise SystemExit('passe a pauta ou --listar')
    s = a.semente if a.semente is not None else semente_da_pauta(a.pauta)
    m = sortear(s, a.canal)
    json.dump(m, open(os.path.join(a.pauta, 'molde.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('molde: %s (%s), semente %d' % (m['cod'], m['origem'], s))


if __name__ == '__main__':
    main()

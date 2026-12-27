"""Leitor de lente (OS O5, degraus 1 e 2 da seção 2.11 do plano). Usado por escrever.py, roteiro_do_dia.py, montar_regras.py e conferir_roteiro.py.

Uma lente é a pasta acervo\\lentes\\<nome>\\ com lente.json (formato: acervo\\lentes\\LEIA_LENTE.md).
Nome válido = pasta existente em acervo\\lentes\\ OU uma das duas lentes antigas (raposa, allos), que valem mesmo sem pasta.
Valores: o que a lente.json responde (campo com estado pronto ou proposto e `valor`); o que ela não responde, ou responde em outra
forma, cai no valor que o código tinha antes (LEGADO), só para raposa e allos. Para uma lente nova, o que não está na lente.json
fica desligado (sem teto, sem barra de fecho, sem fala indireta) e a regra de escrita sai genérica.

Formas de valor que o leitor entende (qualquer outra é ignorada, e vale o legado):
  conferidores.teto_de_duracao.valor        número (segundos) | {"segundos": n, "modo": "barra"|"aviso"}
  conferidores.regra_de_fecho.valor         {"sem_cta": true}  (barra CTA e PUBLI nos blocos)
  conferidores.regra_de_voz.valor           {"fala_indireta": true}  (aviso de fala indireta)
  conferidores.regua_de_legenda.valor       {"legenda": true}  (barra a régua de legenda e o "Comenta PALAVRA"; legado: raposa e allos; OS_F_GERADOR 17/12)
  conferidores.conferidor_de_publico_pd     campo presente com valor -> roda conferir_pd --publico
  conferidores.cacoetes.valor               {"canais": ["gestao", ...]}  (somam a "ambos" e ao nome da lente)
  regras_de_escrita.regras.valor            {"molde": "raposa"|"allos"|"generica", "guia": "<caminho>", "ids": {"ROT-1": 900, ...}}
A variável de ambiente LENTES_DIR troca a pasta das lentes (só para teste)."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import json, os, re

LENTES = os.environ.get('LENTES_DIR') or _os.path.normpath(_BASE + "/referencias_reels/acervo/lentes")
RX_NOME = re.compile(r'^[a-z0-9][a-z0-9-]*$')
ANTIGAS = ('raposa', 'allos')

# O que o código tinha fixo antes da O5 (a prova de equivalência é a saída igual antes e depois).
LEGADO = {
    'raposa': {'teto_duracao_s': 179.5, 'teto_modo': 'barra', 'sem_cta': True, 'fala_indireta': True, 'publico_pd': True,
               'molde': 'raposa', 'regua_legenda': True},
    'allos': {'teto_duracao_s': 180, 'teto_modo': 'aviso', 'sem_cta': False, 'fala_indireta': False, 'publico_pd': True,
              'molde': 'allos', 'regua_legenda': True},
}
VAZIO = {'teto_duracao_s': None, 'teto_modo': 'aviso', 'sem_cta': False, 'fala_indireta': False, 'publico_pd': False,
         'molde': 'generica', 'regua_legenda': False}


def pasta(nome):
    return os.path.join(LENTES, nome)


def lentes_existentes():
    """Nomes aceitos: pastas de lentes (com lente.json) mais as duas antigas."""
    out = list(ANTIGAS)
    if os.path.isdir(LENTES):
        for n in sorted(os.listdir(LENTES)):
            if os.path.isfile(os.path.join(LENTES, n, 'lente.json')) and n not in out:
                out.append(n)
    return out


def validar_nome(nome):
    """Devolve o nome ou sai com mensagem. --linha raposa e --lente raposa passam igual."""
    if not nome or not RX_NOME.match(nome) or nome not in lentes_existentes():
        raise SystemExit('lente "%s" não existe (aceitas: %s)' % (nome, ', '.join(lentes_existentes())))
    return nome


def ler_json(nome):
    p = os.path.join(pasta(nome), 'lente.json')
    if not os.path.isfile(p):
        return None
    try:
        return json.load(open(p, encoding='utf-8'))
    except Exception as e:
        raise SystemExit('lente.json ilegível em %s: %s' % (p, e))


def campo(lj, ponto, nome):
    """valor de um campo pronto/proposto; None se não há, se é espera ou se não tem valor."""
    c = (((lj or {}).get('pontos') or {}).get(ponto) or {}).get(nome)
    if isinstance(c, dict) and c.get('estado') in ('pronto', 'proposto') and 'valor' in c:
        return c['valor']
    return None


def presente(lj, ponto, nome):
    return campo(lj, ponto, nome) is not None


def carregar(nome):
    """Configuração normalizada da lente (dict). Não valida o nome: chame validar_nome antes."""
    lj = ler_json(nome)
    base = dict(LEGADO.get(nome) or VAZIO)
    cfg = dict(base)
    cfg['nome'] = nome
    cfg['origem'] = 'lente.json' if lj else 'legado'
    teto = campo(lj, 'conferidores', 'teto_de_duracao')
    if isinstance(teto, bool):
        teto = None
    if isinstance(teto, (int, float)):
        cfg['teto_duracao_s'] = teto
    elif isinstance(teto, dict) and isinstance(teto.get('segundos'), (int, float)):
        cfg['teto_duracao_s'] = teto['segundos']
        if teto.get('modo') in ('barra', 'aviso'):
            cfg['teto_modo'] = teto['modo']
    fecho = campo(lj, 'conferidores', 'regra_de_fecho')
    if isinstance(fecho, dict) and isinstance(fecho.get('sem_cta'), bool):
        cfg['sem_cta'] = fecho['sem_cta']
    voz = campo(lj, 'conferidores', 'regra_de_voz')
    if isinstance(voz, dict) and isinstance(voz.get('fala_indireta'), bool):
        cfg['fala_indireta'] = voz['fala_indireta']
    leg = campo(lj, 'conferidores', 'regua_de_legenda')
    if isinstance(leg, dict) and isinstance(leg.get('legenda'), bool):
        cfg['regua_legenda'] = leg['legenda']
    if presente(lj, 'conferidores', 'conferidor_de_publico_pd'):
        cfg['publico_pd'] = True
    cac = campo(lj, 'conferidores', 'cacoetes')
    canais = ['ambos', nome]
    if isinstance(cac, dict) and isinstance(cac.get('canais'), list):
        canais += [c for c in cac['canais'] if isinstance(c, str) and c not in canais]
    cfg['canais_cacoete'] = canais
    reg = campo(lj, 'regras_de_escrita', 'regras')
    cfg['regras_guia'] = None
    cfg['regras_ids'] = None
    if isinstance(reg, dict):
        if reg.get('molde') in ('raposa', 'allos', 'generica'):
            cfg['molde'] = reg['molde']
        if isinstance(reg.get('guia'), str) and os.path.isfile(reg['guia']):
            cfg['regras_guia'] = reg['guia']
        ids = reg.get('ids')
        if isinstance(ids, dict) and ids and all(isinstance(v, int) for v in ids.values()):
            cfg['regras_ids'] = list(ids.items())
    cfg['lente_json'] = lj
    return cfg

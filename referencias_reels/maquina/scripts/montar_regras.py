"""Monta maquina\\prompts\\regras_<lente>.md a partir do GUIA, do Cartão da Allos e da lente.json (sem reescrever à mão).
Uso: montar_regras.py [--lente <nome>]... [--saida <pasta>] [--modo sem_vicios|preferencias]
  --modo sem_vicios (PADRÃO) = só as regras duras (regras_<lente>_sem_vicios.md); --modo preferencias = o de antes (regras_<lente>.md).
  sem --lente: raposa e allos (como antes). --lente <nome> aceita qualquer pasta de acervo\\lentes\\ (e raposa, allos).
  --saida grava em outra pasta (teste), em vez de maquina\\prompts.
  Molde por lente (lente.json, regras_de_escrita.regras.valor.molde): raposa e allos têm o seu; as demais saem genéricas
  (cacoetes, D5, o que devolver, riscos barrados da lente) e dizem que o guia do canal ainda não existe.
Imprime tamanho em palavras e tokens ~ palavras x 1,3."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse, os, re, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import lente_lib as LL
PROMPTS = os.path.join(AQUI, '..', 'prompts')
GUIA = r'C:\Users\gabri\ferramentas_producao\preferencias\manual\GUIA_DE_ESTILO.md'
CARTAO = _os.path.normpath(_BASE + "/producao/allos_identidade/CARTAO_ALLOS_MOTION.md")

# regra -> teto de caracteres (o texto é cortado em fim de frase; o número da regra vai junto)
RAPOSA = [('ROT-1', 900), ('ROT-2', 300), ('ROT-3', 300), ('ROT-4', 500), ('ROT-6', 600), ('ROT-8', 900),
          ('ROT-9', 2600), ('REL-1', 900), ('REL-2', 500), ('REL-4', 800), ('CTX-3', 2600), ('TXT-2', 400)]

def linhas(caminho):
    return open(caminho, encoding='utf-8').read().splitlines()

def achar(ls, rid):
    for i, l in enumerate(ls):
        m = re.match(r'^\s*[-*]\s+\*\*' + re.escape(rid) + r'\b', l)
        if m:
            txt = l
            j = i + 1   # sub-itens (REL-1)
            while j < len(ls) and re.match(r'^\s{2,}[-*]\s', ls[j]):
                txt += ' ' + ls[j].strip(); j += 1
            return txt
    return None

def limpar(t):
    t = re.sub(r'^\s*[-*]\s+', '', t)
    for _ in range(3):  # parênteses de procedência (data, Gabriel, fala dele, ids de decisão)
        t = re.sub(r'\s*\((?:[^()]*?(?:Gabriel|\d\d/\d\d|D\d\d|olho|prova|decis)[^()]*?)\)', '', t)
    t = re.sub(r'\[R\d\]', '', t)
    t = re.sub(r'`[^`]*\\[^`]*`', '', t)           # caminhos de arquivo
    t = re.sub(r'\*\*', '', t)
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+([:.,;])', r'\1', t)
    return t

def cortar(t, teto):
    if len(t) <= teto:
        return t
    c = t[:teto]
    k = max(c.rfind('. '), c.rfind('; '), c.rfind(': '))
    return (c[:k + 1] if k > teto * 0.5 else c.rstrip(' ,;')) 

def cacoetes():
    r = []
    for l in open(r'C:\\Users\\gabri\\ferramentas_producao\\anti_vicio\\cacoetes.txt', encoding='utf-8'):
        if l.strip() and not l.startswith('#'):
            r.append('"' + l.split('\t')[1] + '"')
    return r

FALA_INDIRETA = """
## Como falar com quem assiste (preferência do Gabriel, 11/12)
- Fale de modo INDIRETO, como o Kurzgesagt: a teoria passa por um personagem em 3ª pessoa e por um mecanismo que a pessoa reconhece em si ("seu cérebro...", "a sua memória guarda..."), não por fala direta que acusa ou aconselha ("você tem medo de...").
- Esqueleto: teoria encenada em 3ª pessoa; virada para "a gente" ou para o mecanismo em "seu/sua" entre 80% e 90%; frase de fecho lenta; laço com a abertura, sem conselho nem instrução.
- Bom: "Seu cérebro guarda a cena como se ainda estivesse acontecendo."
- Ruim: "Você precisa parar de pedir e começar a se ouvir."
"""

def raposa(cfg=None):
    ls = linhas((cfg or {}).get('regras_guia') or GUIA)
    out = ['# Regras da linha Raposa Analítica (geradas por script do GUIA_DE_ESTILO; o número é o da regra)', '']
    for rid, teto in ((cfg or {}).get('regras_ids') or RAPOSA):
        t = achar(ls, rid)
        if t is None:
            out.append(f'- [{rid}: NÃO ACHADA NO GUIA]'); continue
        out.append('- ' + cortar(limpar(t), teto))
    out += ['', '## Cacoetes vigiados (CTX-3: aviso, nunca proibição; use só se o contexto pedir)',
            '- ' + ', '.join(cacoetes()) + '. O molde "X pode Y, justamente quando Z" na 1ª frase e o fecho "é justamente por isso que" também. Cada abertura e cada fecho nascem da ideia, não de molde.']
    out += FALA_INDIRETA.rstrip('\n').split('\n')
    out += ['', '## Fora dos acervos (D5)',
            '- Citação literal de autor que não está nos acervos (ex.: poeta, sociólogo): só curta e com fonte conferida (id em `fontes`); sem fonte conferida, paráfrase atribuída, sem aspas.',
            '- Citação de Jung ou do acervo da Prática deliberada só com o id e o trecho EXATO dados no dossiê (`fontes[].verbatim`); nunca de memória.',
            '', '## O que devolver (esquema JSON fornecido)',
            '- Primeiro a `ponte`: a ligação entre as duas sementes numa frase de leigo (é a forma central, ROT-9). Se não houver ponte honesta, devolva só `{"sem_ponte": "<motivo>"}` (ROT-6: ideia que precisa deformar para caber está errada).',
            '- Depois a tese nova (que nenhuma das duas sementes diz), o `formato` entre os compatíveis do dossiê com `formato_motivo` tirado do material, e os blocos (`b` = código do vocabulário de blocos) com o texto falado.',
            '- Cada afirmação factual ou citação tem entrada em `fontes` (id do dossiê + `verbatim` copiado do dossiê).',
            '- Não copie gancho, exemplo central nem frases das referências listadas em "Não usar"; transforme, não parafraseie.',
            '- Legenda por blocos (ABRE, EXPANDE, FONTE, PERG, CTA, TAGS não: sem hashtag): REL-4; CTA no formato "Comenta <palavra> que eu te mando o vídeo".',
            '- Fala: 2,86 palavras por segundo; Reel até 179,5 s (~510 palavras). Sem CTA dentro da fala (ROT-4). Texto de tela com inicial maiúscula só na primeira palavra (TXT-2).']
    return '\n'.join(out) + '\n'

def allos(cfg=None):
    cl = linhas((cfg or {}).get('regras_guia') or CARTAO)
    # seção 1b: pega só as linhas de nível 1 que importam
    ini = next(i for i, l in enumerate(cl) if l.startswith('## 1b'))
    fim = next(i for i in range(ini + 1, len(cl)) if cl[i].startswith('## '))
    sec = [l for l in cl[ini + 1:fim] if l.startswith('- **')]
    quer = ('Estrutura', 'Duração', 'Passagem', 'Apresentadora', 'Sem vício', 'Estrutura antes', 'Teto medido')
    out = ['# Regras da linha Allos Motion (geradas por script do Cartão da Allos §1b e §8, do GUIA e da memória do Gabriel)', '']
    for l in sec:
        if any(l.startswith('- **' + q) for q in quer):
            t = limpar(l)
            t = re.sub(r'\b(?:FINAL|FALA|v2)\b[^.;]*?\b(?:item|§)\s*\S+', '', t)
            out.append('- ' + cortar(t, 1500 if l.startswith('- **Sem vício') or l.startswith('- **Estrutura antes') else 700))
    for l in cl:
        if l.startswith('- Tom sério'):
            out.append('- ' + cortar(limpar(l), 500))
        if l.startswith('- **MAIÚSCULA'):
            out.append('- ' + cortar(limpar(l), 400))
    out += ['', '## Cacoetes vigiados (CTX-3: aviso, nunca proibição; use só se o contexto pedir)',
            '- ' + ', '.join(cacoetes()) + '. O molde "X pode Y, justamente quando Z" na 1ª frase e o fecho "é justamente por isso que" também. Cada abertura e cada fecho nascem da ideia, não de molde.']
    out += ['',
            '## Roteiro curto, só frase com função (Allos Motion)',
            '- Cada frase tem função: gancho, tensão, virada, pagamento ou envio. Sem frase de contexto, ponte ou aviso sem função; o aviso de "caso inventado" sai. Sem piso de duração: pode ficar bem curto. O que o Gabriel ainda não decidiu (ex.: avisos da Raposa) não se estende para cá.',
            '- Reuso do GUIA que vale para a Allos: ROT-1 (fato concreto no 1º segundo, termo explicado antes do nome), ROT-6 (rigor: grau de certeza explícito, não atribuir a Jung o raciocínio do roteiro), ROT-9 (forma central escrita no cabeçalho: "Forma central: <ID ou UNI> — <relação numa frase de leigo>").',
            '- Legenda do post: REL-4 (2.000 a 2.200 caracteres, palavra-chave nos primeiros 125, "Comenta <palavra> que eu te mando o vídeo", sem hashtag).',
            '- Identidade própria: nada de raposa nem de elementos da Raposa Analítica.',
            '', '## Fora dos acervos (D5)',
            '- Citação literal de autor que não está nos acervos: só curta e com fonte conferida (id em `fontes`); sem fonte conferida, paráfrase atribuída, sem aspas.',
            '- Citação de Jung ou da Prática deliberada só com o id e o trecho EXATO dados no dossiê; nunca de memória. Nome de professor não é citado em roteiro de curso; caso clínico nunca entra.',
            '', '## O que devolver (esquema JSON fornecido)',
            '- Primeiro a `ponte` numa frase de leigo (forma central) ou `{"sem_ponte": "<motivo>"}` se não houver ponte honesta.',
            '- Depois a tese nova, o `formato` entre os compatíveis do dossiê com `formato_motivo`, os blocos com o texto falado (`b` do vocabulário de blocos) e `fontes` (id + `verbatim` do dossiê) para toda afirmação e citação.',
            '- Não copie gancho, exemplo central nem frases das referências em "Não usar".',
            '- Fala: 2,86 palavras por segundo. Texto de tela com inicial maiúscula só na primeira palavra.']
    return '\n'.join(out) + '\n'

def generica(cfg):
    nome = cfg['nome']
    lj = cfg.get('lente_json') or {}
    out = [f'# Regras da lente {nome} (geradas por script da lente.json; o guia do canal ainda não existe)', '',
           '- Guia do canal: ainda não escolhido (lente.json, regras_de_escrita). Até lá valem só estas regras gerais e a primeira revisão do Gabriel; não herde o GUIA da Raposa nem o Cartão Allos.']
    if cfg.get('teto_duracao_s'):
        out.append(f'- Fala: 2,86 palavras por segundo; até {cfg["teto_duracao_s"]} s.')
    rb = ((lj.get('pontos') or {}).get('pesos_e_riscos') or {}).get('riscos_barrados')   # grupo de campos (sem estado próprio)
    if isinstance(rb, dict) and rb:
        out += ['', '## Riscos barrados da lente (a barra é conferida na revisão do Gabriel e nos conferidores da lente)']
        for k, c in rb.items():
            v = c.get('valor') if isinstance(c, dict) and c.get('estado') in ('pronto', 'proposto') else None
            r = v.get('regra') if isinstance(v, dict) else None
            if r:
                out.append(f'- {k.replace("_", " ")}: {r}.')
    out += ['', '## Cacoetes vigiados (CTX-3: aviso, nunca proibição; use só se o contexto pedir)',
            '- ' + ', '.join(cacoetes()) + '. O molde "X pode Y, justamente quando Z" na 1ª frase e o fecho "é justamente por isso que" também. Cada abertura e cada fecho nascem da ideia, não de molde.',
            '', '## Fora dos acervos (D5)',
            '- Citação literal de autor que não está nos acervos: só curta e com fonte conferida (id em `fontes`); sem fonte conferida, paráfrase atribuída, sem aspas.',
            '', '## O que devolver (esquema JSON fornecido)',
            '- Primeiro a `ponte` numa frase de leigo (forma central) ou `{"sem_ponte": "<motivo>"}` se não houver ponte honesta.',
            '- Depois a tese nova, o `formato` entre os compatíveis do dossiê com `formato_motivo`, os blocos com o texto falado (`b` do vocabulário de blocos) e `fontes` (id + `verbatim` do dossiê) para toda afirmação e citação.',
            '- Não copie gancho, exemplo central nem frases das referências em "Não usar".',
            '- Fala: 2,86 palavras por segundo. Texto de tela com inicial maiúscula só na primeira palavra.']
    return '\n'.join(out) + '\n'

# Travas de lente.json sem texto de `regra` (só `na_nota`): texto mínimo, provisório (OS_F_GERADOR 17/12; o Gabriel confere na 1ª revisão).
TRAVA_PADRAO = {'partidario': 'nada de tomar partido de candidato, partido ou governo',
                'acusacao_a_pessoa_real': 'nenhuma acusação a pessoa real nem a profissional identificável',
                'spoiler_sem_aviso': 'spoiler grande de obra só depois de um aviso falado'}


PONTE_RAZAO = "PONTE E RAZ\xc3O (vale em todo modo, inclusive sem v\xedcios; palavra dele, 18/12: \"fica sem ponte, voc\xea n\xe3o d\xe1 raz\xe3o pras palavras... voc\xea s\xf3 solta uma afirma\xe7\xe3o ou palavra sem contexto\"): toda afirma\xe7\xe3o chega com ponte (por que vem agora, ligada \xe0 frase anterior) e com raz\xe3o (por que \xe9 verdade, ou o que quer dizer na vida de quem assiste); todo termo, nome ou palavra escolhida (conceito, autor, palavra estrangeira, imagem) vem com o contexto que o explica antes de seguir. Menos afirma\xe7\xf5es, cada uma explicada: para caber no tempo, corte afirma\xe7\xe3o, nunca a explica\xe7\xe3o. Teste por frase: quem nunca ouviu falar do assunto pergunta \"por qu\xea?\" ou \"o que \xe9 isso?\"; se a resposta n\xe3o est\xe1 na fala, falta ponte ou raz\xe3o."


def sem_vicios(cfg):
    """MODO SEM VÍCIOS (padrão desde 17/12): só as regras duras. Nada do GUIA, do Cartão, das preferências nem dos cacoetes."""
    nome = cfg['nome']
    lj = cfg.get('lente_json') or {}
    out = [f'# Regras duras da lente {nome} (modo sem vícios: só fatos, grau das fontes, aspas, duração e travas da lente)', '',
           '- Fatos e grau: o que se atribui a uma obra, a um estudo, a uma aula, a um autor ou a uma norma tem de estar no material do dossiê, no grau certo de certeza (hipótese não vira fato). Paráfrase simples vale; inventar não.',
           '- Aspas retas " " em todo texto; nunca « » nem aspas curvas.',
           '- Nada de relato pessoal inventado: quem fala não conta como fato uma experiência que ninguém viveu. Se o molde pede primeira pessoa, use opinião, leitura ou hipótese assumida.',
           '- Citação literal só curta e com fonte conferida (id em `fontes`, com o `verbatim` copiado do dossiê); sem fonte conferida, paráfrase atribuída, sem aspas. Citação de Jung ou da Prática deliberada só com o id e o trecho EXATO dados no dossiê; nunca de memória.']
    if cfg.get('publico_pd'):
        out.append('- Prática deliberada, público: citar o estudo ou "uma aula sobre prática deliberada", nunca o nome de quem a deu; caso clínico do material interno nunca entra.')
    if LL.campo(lj, 'conferidores', 'conferidor_de_norma'):
        out.append('- Norma: afirmação de prazo, obrigação, proibição, valor, número de ato ou "o conselho diz" só com item conferido do lastro de norma (id do item na fonte); sem item, não afirme.')
    if cfg.get('teto_duracao_s'):
        pal = int(cfg['teto_duracao_s'] * 2.86)
        out.append(f'- Duração: 2,86 palavras por segundo; fala de até {cfg["teto_duracao_s"]} s (~{pal} palavras). Mais curto pode, se o molde pedir.')
    else:
        out.append('- Duração: 2,86 palavras por segundo; sem teto próprio da lente.')
    rb = ((lj.get('pontos') or {}).get('pesos_e_riscos') or {}).get('riscos_barrados')
    if isinstance(rb, dict) and rb:
        out += ['', '## Travas da lente (a conferência por script e a revisão do Gabriel barram)']
        for k, c in rb.items():
            v = c.get('valor') if isinstance(c, dict) and c.get('estado') in ('pronto', 'proposto') else None
            r = v.get('regra') if isinstance(v, dict) else None
            if not r and k in TRAVA_PADRAO and isinstance(c, dict):
                r = TRAVA_PADRAO[k]
            if r:
                r = re.sub(r'\s*\(?\b(?:ROT|REL|CTX|TXT|ENT)-\d+\b[^)]*\)?', '', r).strip()   # a trava vale; o número da preferência de origem não vai
                out.append(f'- {k.replace("_", " ")}: {r}.')
    out += ['', '## Ponte e raz\u00e3o (vale em todo modo)', '- ' + PONTE_RAZAO]
    out += ['', '## Molde',
            '- A forma do roteiro é o MOLDE SORTEADO que vem no dossiê (seção "MOLDE SORTEADO"): siga os passos e as posições dele. Use a forma dos Reels de referência, nunca as frases nem o exemplo central; o que a seção "Não usar" lista fica de fora.',
            '', '## O que devolver (esquema JSON fornecido)',
            '- `ponte`: a ligação entre as sementes numa frase de leigo; se não houver ponte honesta, devolva só `{"sem_ponte": "<motivo>"}`.',
            '- Depois a tese nova, o `formato` (o código do molde sorteado), os blocos com o texto falado e, em cada bloco, o campo `b` do vocabulário, e `fontes` (id + `verbatim` do dossiê) para toda afirmação e citação.']
    return '\n'.join(out) + '\n'

MOLDES = {'raposa': raposa, 'allos': allos, 'generica': generica}

def montar(nome, modo='preferencias'):
    cfg = LL.carregar(nome)
    if modo == 'sem_vicios':
        return sem_vicios(cfg)
    fn = MOLDES[cfg['molde']]
    r = generica(cfg) if fn is generica else fn(cfg)
    return r.rstrip('\n') + '\n\n## Ponte e raz\u00e3o (vale em todo modo)\n- ' + PONTE_RAZAO + '\n'

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lente', '--linha', dest='lentes', action='append', help='nome da lente (repetível); sem ela: raposa e allos')
    ap.add_argument('--saida', help='pasta de saída (teste); padrão maquina\\prompts')
    ap.add_argument('--modo', choices=('sem_vicios', 'preferencias'), default='sem_vicios',
                    help='sem_vicios (PADRÃO): só as regras duras, grava regras_<lente>_sem_vicios.md; preferencias: o de hoje, grava regras_<lente>.md')
    a = ap.parse_args()
    nomes = [LL.validar_nome(n) for n in (a.lentes or ['raposa', 'allos'])]
    dest = a.saida or PROMPTS
    os.makedirs(dest, exist_ok=True)
    for n in nomes:
        t = montar(n, a.modo)
        nome = f'regras_{n}_sem_vicios.md' if a.modo == 'sem_vicios' else f'regras_{n}.md'
        open(os.path.join(dest, nome), 'w', encoding='utf-8', newline='\n').write(t)
        w = len(t.split())
        print(f'{nome}: {len(t)} caracteres, {w} palavras, ~{int(w * 1.3)} tokens')

if __name__ == '__main__':
    main()

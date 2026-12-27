"""Gera vocab/formatos.json (da tabela de CATEGORIAS.md) e vocab/legenda.json. Rodar de novo regrava."""
import json, re, os
B = os.path.dirname(os.path.abspath(__file__))
R = os.path.abspath(os.path.join(B, '..', '..'))
V = os.path.join(B, '..', 'vocab')
GERA = {'EXP', 'CON', 'POL', 'LIS', 'ANA', 'REF', 'ENC', 'QUI'}
fm = {}
_t = open(os.path.join(R, 'categorias', 'CATEGORIAS.md'), encoding='utf8').read().split('\n## Formatos')[1].split('\n### ')[0]
for l in _t.splitlines():
    m = re.match(r'\| ([A-Z]{3}) \| ([^|]+) \| ([^|]+) \| (\d+) \|', l)
    if m and m.group(1) not in fm:
        c = m.group(1)
        fm[c] = {'nome': m.group(2).strip(), 'definicao': m.group(3).strip(), 'gera_maquina': c in GERA}
assert len(fm) == 13, len(fm)
json.dump(fm, open(os.path.join(V, 'formatos.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
leg = {
 'ABRE': {'definicao': 'Frase de entrada da legenda, com a palavra-chave nos primeiros 125 caracteres.', 'regex': None, 'marcado_por': 'IA (1o paragrafo)'},
 'EXPANDE': {'definicao': 'O que o video nao disse: desenvolvimento, exemplo ou contexto que a legenda soma.', 'regex': None, 'marcado_por': 'IA'},
 'FONTE': {'definicao': 'Autor, obra, estudo ou referencia citada (ex.: "Referencias:", "Seminario 6").', 'regex': r'(?im)^\s*(refer[eê]ncias?|fontes?|bibliografia)\s*:', 'marcado_por': 'script sugere por regex; IA confirma'},
 'PERG': {'definicao': 'Pergunta ao leitor para abrir comentario.', 'regex': r'\?\s*$', 'marcado_por': 'script sugere (paragrafo terminando em ?); IA confirma'},
 'CTA': {'definicao': 'Chamada para agir: comentar, salvar, compartilhar, seguir, link na bio, "comenta PALAVRA".',
         'regex': r'(?i)\b(comenta(?:r|e)?|salv(?:a|e|ar)|compartilh(?:a|e|ar)|link na bio|chama(?:m)? (?:na )?dm|me segue|segue (?:o )?perfil|siga|manda(?:r)? (?:pra|para)|marca (?:um|uma|alguem|alguém))\b',
         'regex_link': r'https?://\S+|www\.\S+', 'marcado_por': 'script'},
 'PUBLI': {'definicao': 'Publicidade, parceria, cupom ou divulgacao de curso/produto.', 'regex': r'(?i)#publi\b|\bpubli\b|parceria|cupom|c[oó]digo de desconto|inscri[cç][oõ]es|vagas|matr[ií]cula', 'marcado_por': 'script sugere; IA confirma'},
 'TAGS': {'definicao': 'Linha de hashtags e/ou marcacoes de perfil (@) no fim.', 'regex': r'^(?:\s*(?:#\w+|@[\w.]+)\s*)+$', 'regex_linha_com_hashtag': r'#\w+', 'marcado_por': 'script'},
}
json.dump({'blocos': leg, 'ordem_tipica': ['ABRE', 'EXPANDE', 'FONTE', 'PERG', 'CTA', 'PUBLI', 'TAGS'],
           'corte': 'por paragrafo (linha em branco)', 'nota': 'regex sao Python re; "marcado_por" diz quem decide.'},
          open(os.path.join(V, 'legenda.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1)
print('ok')

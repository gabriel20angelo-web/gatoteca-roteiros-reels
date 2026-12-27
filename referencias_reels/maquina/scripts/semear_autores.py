"""Semeia vocab/autores.tsv: fichas tipo autor do vault PD (08) + os 55 nomes do protótipo + extras vistos nos Reels.
Roda UMA vez para criar a semente; depois o juízo (sinônimos, fusões) fica editado no TSV. Não sobrescreve sem --forcar."""
import os, re, sys, glob, unicodedata, collections
B = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(B, '..', 'vocab', 'autores.tsv')
if os.path.exists(OUT) and '--forcar' not in sys.argv:
    sys.exit('autores.tsv ja existe (editado a mao); use --forcar para regerar a semente')
PD = r'G:\Meu Drive\Obsidian\Prática deliberada\08 - Abordagens e Autores'


def slug(n):
    n = unicodedata.normalize('NFD', n.lower())
    n = ''.join(c for c in n if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', n).strip('-')


aut = collections.OrderedDict()  # nome -> acervo
for f in sorted(glob.glob(PD + r'\*.md')):
    t = open(f, encoding='utf8', errors='replace').read(600)
    if re.search(r'^tipo:\s*"?autor', t, re.M):
        nome = re.sub(r'\s*\(\??\)\s*$', '', os.path.basename(f)[:-3]).strip()
        aut[nome] = 'pd'
# autores do protótipo (55) e extras vistos nos dados que não têm ficha no PD
EXTRA = ['Melanie Klein', 'John Bowlby', 'Carl Rogers', 'Aaron Beck', 'Clarice Lispector', 'Pierre Bourdieu', 'Hannah Arendt',
         'Zygmunt Bauman', 'Byung-Chul Han', 'Paulo Freire', 'Erich Fromm', 'Daniel Kahneman', 'David Ogilvy', 'René Girard',
         'Simone de Beauvoir', 'Esther Perel', 'Brené Brown', 'John Gottman', 'Abraham Maslow', 'Erik Erikson', 'Karl Marx',
         'Max Weber', 'Erving Goffman', 'Albert Camus', 'Fernando Pessoa', 'Carlos Drummond de Andrade', 'Rubem Alves',
         'William Shakespeare', 'Fiódor Dostoiévski', 'Franz Kafka', 'Wilfred Bion', 'Sándor Ferenczi', 'Fritz Perls',
         'Elisabeth Roudinesco', 'Sófocles', 'Homero', 'Claude Lévi-Strauss', 'Friedrich Nietzsche', 'Jean-Paul Sartre',
         'Michel Foucault', 'Platão', 'Aristóteles', 'Søren Kierkegaard', 'Donald Winnicott', 'Alfred Adler', 'Jean Piaget',
         'Lev Vygotsky', 'Émile Durkheim', 'Viktor Frankl', 'B. F. Skinner', 'Jacques-Alain Miller', 'Scott D. Miller',
         'Edgar Allan Poe', 'Safatle Vladimir', 'Slavoj Žižek', 'Christian Dunker', 'Contardo Calligaris', 'Michelle Perrot',
         'Elisama Santos', 'Immanuel Kant', 'Sigmund Freud', 'Jacques Lacan', 'Carl Jung']
for n in EXTRA:
    aut.setdefault(n, 'fora')
SOBRENOME_AMBIGUO = {'beck', 'miller', 'hayes', 'james', 'pessoa', 'han', 'simone', 'freud', 'marx'}
rows = []
conta = collections.Counter()
nomes = list(aut)
sob = lambda n: n.split()[-1]
for n in nomes:
    conta[slug(sob(n))] += 1
for n in nomes:
    ac = aut[n]
    if n == 'Carl Jung':
        ac, s = 'teoria', 'jung'
    else:
        s = slug(n)
    sin = []
    nm = n.replace('-', ' ')
    if nm != n:
        sin.append(nm)
    parts = n.split()
    if len(parts) > 1 and conta[slug(sob(n))] == 1 and len(sob(n)) >= 4 and slug(sob(n)) not in SOBRENOME_AMBIGUO:
        sin.append(sob(n))
    rows.append([s, n, sin, ac])
d = {r[0]: r for r in rows}
# juízo: fusões e apelidos (edite aqui só na regeração; o TSV é a fonte)
def add(s, *x):
    d[s][2].extend(x)
add('jung', 'Jung', 'C. G. Jung', 'Carl Gustav Jung')
add('sigmund-freud', 'Freud')
add('jacques-lacan', 'Lacan')
add('karl-marx', 'Marx')
add('clarice-lispector', 'Clarice', 'Lispector')
add('hannah-arendt', 'Hannah')
add('simone-de-beauvoir', 'Simone', 'Beauvoir')
add('byung-chul-han', 'Han', 'Byung', 'Chul Han')
add('brene-brown', 'Brené', 'Brene Brown')
add('fernando-pessoa', 'Pessoa')
add('carlos-drummond-de-andrade', 'Drummond')
add('rubem-alves', 'Rubem')
add('zygmunt-bauman', 'Zygmunt')
add('jacques-alain-miller', 'Alain Miller', 'J.-A. Miller')
add('scott-d-miller', 'Scott Miller')
add('melanie-klein', 'Klein')
add('aaron-beck', 'Beck', 'Aaron T. Beck')
add('esther-perel', 'Esther')
add('elisabeth-roudinesco', 'Élisabeth Roudinesco', 'Roudinesco')
for k in ('lev-vigotski',):
    pass
if 'lev-vigotski' in d:
    add('lev-vygotsky', 'Vigotski', 'Vygotsky'); del d['lev-vigotski']
if 'nassim-taleb' in d and 'nassim-nicholas-taleb' in d:
    add('nassim-nicholas-taleb', 'Nassim Taleb', 'Taleb'); del d['nassim-taleb']
with open(OUT, 'w', encoding='utf8') as f:
    f.write('slug\tnome\tsinonimos\tacervo\n')
    for s, r in sorted(d.items()):
        sin = []
        for x in r[2]:
            if x not in sin and x != r[1]:
                sin.append(x)
        f.write('%s\t%s\t%s\t%s\n' % (s, r[1], '|'.join(sin), r[3]))
print('ok', len(d))

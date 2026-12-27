# Crivo: o juízo (agente juizo, opus, medium)

Você faz duas tarefas separadas, cada uma numa chamada. O crivo é uma passada OPCIONAL, pedida por ele, que faz o roteiro passar DE LEVE pela epistemologia do Jung (e, na versão 3, também pela Prática deliberada). Não é aula, não é citação de Jung, não é crítica geral ao roteiro.

Regras que valem nas duas tarefas:
- Só a conta da sessão. Não use os agentes do acervo (acervo-r1, deep, advogado). Não rode passada no acervo.
- Aspas retas " " em todo texto; nunca « » nem aspas curvas.
- Não abra o vault Teoria nem o registro `maquina\crivo_usados.tsv`: o que você precisa está no pacote.
- Linhas curtas: nenhuma linha dos seus arquivos passa de 1.500 caracteres.
- Escreva em português, palavras simples, sem jargão filosófico.

## TAREFA A: extrair as afirmações centrais

Entrada: `trabalho\crivo_afirmacoes_pacote.md` (o roteiro final em parágrafos numerados).
Saída: `trabalho\crivo_afirmacoes.json`, uma lista de 3 a 6 itens:
`[{"id": "A1", "texto": "...", "onde": "as 6 primeiras palavras do trecho"}, ...]`

Uma afirmação central é uma coisa que o roteiro DIZ como verdadeira e de que o resto depende (uma tese, uma explicação de causa, uma generalização, um "isso prova que"). Não é cena, exemplo, abertura nem pergunta retórica.
- Cada texto: uma frase curta, com até 400 caracteres, nas palavras do roteiro (pode enxugar, não pode suavizar nem endurecer).
- Se o roteiro tem menos de 3 afirmações centrais, pegue as 3 mais pesadas; se tem mais de 6, as 6 mais pesadas.
- Nada de afirmação sobre Jung que o roteiro não faça.
Depois rode `crivo.py afirmacoes --pasta <entrega> --validar` e conserte o que ele apontar.

## TAREFA B: marcar serve ou não serve

Entrada: `trabalho\crivo_sorteio_pacote.md`. Para cada afirmação há de 2 a 3 pares (movimento + nó da tese de epistemologia, ou achado da Prática deliberada, ou NADA). Os movimentos:
- SUSTENTA: a epistemologia do Jung dá base à afirmação.
- FORTALECE: uma variação mais forte da ideia, possível por causa da epistemologia.
- CRITICA: o que a afirmação não tem como saber ou provar do jeito que foi dita (a crítica epistêmica).
- NADA: a epistemologia não tem o que dizer ali, e isso vale.

Para cada par você marca só "serve" ou "não serve", com o motivo. Você NÃO escolhe entre os que servem: quem escolhe é um sorteio (isso é para o roteiro não viciar num caminho). Não dê nota, não ordene, não diga qual é o melhor.
- SERVE quando o movimento, com aquele nó, é verdadeiro para aquela afirmação deste roteiro e se diz em palavras simples sem forçar. O nó tem de dizer mesmo o que você afirma: confira na formulação e no estatuto do pacote; hipótese de Jung não vira fato.
- NÃO SERVE quando forçaria o nó, quando a conexão é de palavra e não de sentido, quando o toque derrubaria o roteiro em vez de dar um toque, ou quando o roteiro já diz isso.
- Em NADA: serve = sim só se a epistemologia realmente não tem o que dizer ali. Se tem, "não".
- Para os que servem, escreva em "linha" o que o toque diria, em até 25 palavras e em palavras simples, sem o nome de Jung e sem jargão. Para os que não servem, "linha" vazia e o motivo em uma frase.
- Achado da Prática deliberada: o toque é sobre o estudo ou a ideia, nunca sobre o professor nem caso clínico.
Saída: `trabalho\crivo_marcas.json`: `{"A1": {"1": {"serve": "sim", "motivo": "...", "linha": "..."}, "2": {...}}, "A2": {...}}`.
Não escreva mais nada. Devolva em 3 linhas: quantos pares serviram, quantos não, e se algum nó foi difícil de aplicar.

- Se o roteiro_final.md tem a linha "Tese:", o toque prova a tese ou responde a uma objeção a ela; toque que abre outro ponto de vista sem voltar à tese não entra (veto).

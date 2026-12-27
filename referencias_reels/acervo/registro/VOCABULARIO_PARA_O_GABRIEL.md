# Vocabulário v2 do acervo, para você aprovar (proposto, 16/12/2026)

Este texto explica, em linguagem simples, as listas de etiquetas que a passada da IA vai usar para descrever cada Reel do acervo. O arquivo de máquina é `vocabulario_v2.json`, nesta mesma pasta; ele está no estado "proposto" e nada espera pela sua aprovação. Você lê, risca o que não gostar, e a próxima versão incorpora.

Como ler: cada seção é uma "faceta", ou seja, uma pergunta que a IA responde sobre o Reel (por exemplo, "quem fala?"). Algumas aceitam uma resposta só (fechada), outras aceitam até 2 respostas (lista), e algumas são só um número de frase ou uma linha de texto. Os exemplos de Reel são todos inventados.

Leitura estimada: uns 40 minutos. As 5 escolhas do topo e as perguntas da seção de temas são o que mais pede o seu olho.

## As 5 escolhas que mais mudam o resultado

**1. Uma faceta nova, "molde da tese", no lugar do antigo "tipo de reflexão".** Quando a IA descreveu livremente a forma de 10 mil Reels, as descrições caíram em 13 moldes de raciocínio que se repetem entre perfis diferentes. Exemplo: "o ciúme parece amor, mas é medo de perder" é o molde "inversão da aparência"; "quanto mais você tenta dormir, menos dorme" é "efeito contrário". Isso deixa você buscar "me mostre Reels de efeito contrário sobre relacionamento", que é uma busca de roteiro, não só de assunto. O que se perde: os 8 valores antigos do tipo de reflexão não foram reaproveitados um a um; a tradução do velho para o novo fica para o gabarito.

**2. Outra faceta nova, "tipo de curiosidade".** A "pergunta plantada" (o que a abertura faz você querer saber) continua sendo uma linha de texto livre. Ao lado dela entra uma etiqueta com 10 tipos, porque os grupos mostraram que a curiosidade sempre cai em poucas famílias, cada uma com 13 perfis ou mais. Exemplo: "o que é, de verdade, carência?" é "definição"; "por que a gente volta para quem faz mal?" é "causa do paradoxo".

**3. "Tela contra fala" ficou mais fina: de 4 para 7 valores.** Antes era repete, completa, contradiz e nada. Agora "completa" se divide em três (a tela dá um título; a tela traz a pergunta de um seguidor; a tela traz outra informação) e "nada" se divide em dois (não tem tela nenhuma; a tela só mostra o arroba). Motivo: os 15 grupos mostraram que "completa" escondia coisas muito diferentes. A legenda automática que só transcreve a fala não conta como tela.

**4. O gancho de tela ganha o valor "rótulo".** Cerca de 2.500 Reels, em 48 perfis, abrem com uma tela que é só título ou credencial ("Psicóloga Ana, CRP tal" ou "Série: apego"). A regra automática de hoje conta isso como "afirmação", o que infla a afirmação. Com "rótulo", esses Reels saem da conta.

**5. Público com os 9 valores da lente profissional.** A descrição livre só separa "leigo" (10.413 Reels) de "psicólogo" (485). A passada nova refina dentro de cada lado: do leigo para leigo, paciente, leitor ou cinéfilo, adolescente; do psicólogo para estudante, iniciante, estabelecido, dono de clínica ou misto. É isso que liga a lente profissional ao acervo.

## Perguntas para você (possíveis repetições nos temas)

Conferi os acréscimos de tema contra a base que já existe: os 14 códigos de `de_para.tsv` (REL, AUT, EMO, FAM, MEN, PSI, VID, LIM, CLI, TER, TRA, TEC, SOC, OUT) e os 73 temas de `maquina/vocab/temas.tsv`. Não mudei nada no JSON; cada ponto abaixo é uma decisão sua.

Tema macro (a gaveta grande, uma só por Reel):

1. **"ofício do psicólogo" repete CLI?** CLI já é "profissão e clínica do psicólogo: formação, carreira, ética e divulgação". A definição nova é quase a mesma. Sugestão: ficar só com CLI.
2. **"redes e tecnologia" repete TEC?** TEC já é "tecnologia, redes sociais e vida digital". Sugestão: ficar só com TEC.
3. **"gênero e feminismo" sai de dentro de SOC?** Hoje gênero mora em SOC ("sociedade, política, gênero e cultura"). Separar faz sentido se você quer achar Reels de gênero sem o resto da sociedade; mas aí SOC precisa perder "gênero" na definição, senão as duas gavetas disputam o mesmo Reel.
4. **"política e polarização" e "filosofia política" também saem de SOC?** Mesmo caso: SOC já fala em política. Se você aceitar as duas, SOC fica com cultura, consumo e classe.
5. **"estudo e método" repete CLI ou OUT?** Quando o estudo é formação de psicólogo, CLI já cobre; quando é estudo em geral, hoje cai em OUT. Vale gaveta própria?
6. **"preço e plataformas de terapia" fica entre TER e CLI.** E o bloco profissional já tem os pilares "dinheiro" e "canal de trabalho". Gaveta própria, ou só tema fino?
7. **"língua e linguagem" hoje é OUT.** Tirar de OUT parece bom; só confirme.
8. **Formato dos nomes.** A base usa códigos de 3 letras maiúsculas (REL); os acréscimos usam nomes por extenso com sublinhado (genero_e_feminismo). Você prefere dar um código de 3 letras a cada novo (por exemplo GEN, POL, TRB) para ficar tudo igual?

Temas finos (até 2 por Reel):

9. **"limites" já existe** em temas.tsv, com a mesma grafia. Entrou na lista de acréscimos por engano; não muda nada, mas confirme que é o mesmo.
10. **"inteligencia_artificial" já existe** como "inteligencia-artificial" (com hífen). É o mesmo tema com outra grafia.
11. **"genero" já existe** como "genero-e-feminismo".
12. **"redes_sociais" encosta em três que já existem**: tecnologia-e-vida-digital, vicio-em-telas e criacao-de-conteudo. Vale um quarto?
13. **Hífen ou sublinhado?** temas.tsv usa hífen (termino-e-separacao); o vocabulário v2 exige sublinhado. Sugestão: converter temas.tsv inteiro para sublinhado numa passada por script, para não ter duas grafias do mesmo tema.
14. **Mesmo assunto, nomes diferentes em gaveta grande e tema fino**: "trabalho_e_burnout" (macro) e "burnout_e_trabalho" (fino); "lingua_e_linguagem" e "lingua"; "redes_e_tecnologia" e "redes_sociais"; "genero_e_feminismo" e "genero". E "politica_e_polarizacao", "filosofia_politica", "saude_mental_publica" e "preco_e_plataformas_de_terapia" aparecem com o mesmo nome nas duas. Você quer o mesmo assunto nos dois níveis, ou cada assunto num nível só?

## Regras que valem para todas as facetas

- Só conta o que está no Reel: fala, texto de tela e legenda. A IA nunca deduz pelo perfil ("essa pessoa sempre fala de casal") nem pelo histórico.
- Vazio quer dizer "o Reel não dá base para decidir"; "não se aplica" quer dizer "essa pergunta não existe para este Reel". Nunca chutar para não deixar vazio.
- Reel sem fala própria (só música e texto): as facetas que dependem da fala ficam "não se aplica".
- Nas listas, no máximo o limite da faceta, o mais forte primeiro; o segundo só entra se ocupa uma parte visível do Reel.
- Só vale etiqueta da lista. Se faltar uma, a IA escreve uma sugestão à parte, com o porquê; nunca inventa etiqueta.
- Modo complemento: se a descrição livre do Reel já tem o texto, a passada não reescreve; só escolhe a etiqueta a partir dele.
- Quando a resposta é "qual frase", a IA devolve o número da frase, nunca o texto do autor.
- O que a regra automática já gravou é só proposta; se a passada troca, a troca fica marcada, e é isso que mede a qualidade da regra.
- Entre dois vizinhos, decide o "não confundir com"; na dúvida, vale o mais específico que o Reel sustenta inteiro.
- Os dois blocos (profissional e obra) só aparecem quando cabem; fora disso, somem inteiros.

## As facetas, uma a uma

### Natureza (uma só)
reflexão, obra, atualidade, humor, publi, vlog, tutorial, sem fala própria.
Igual à versão anterior; só ganhou definição. Exemplo: um Reel que lê um poema sobre fundo de chuva, sem comentar, é "sem fala própria".

### Origem (uma só)
fala direta, corte de aula ou podcast, reação a clipe, resposta a pergunta, texto lido, encenação, narração sobre imagens.
Sem mudança no plano. Exemplo: a psicóloga mostra a caixinha "como sei se estou em relação tóxica?" e responde: "resposta a pergunta".

### Estrutura (uma só)
ideia única, lista, comparação, narrativa, pergunta e resposta, circular.
A regra automática não marca "ideia única"; a passada marca. Exemplo: Reel que abre com "a solidão não é ficar sozinho" e fecha com a mesma frase, agora com outro sentido: "circular".

### Tipo de assunto (uma só)
uma ideia, uma obra, uma pessoa, um fato.
É ela que decide se abre o bloco de obra.

### Tema macro (uma só) e temas (até 2)
A base continua a de hoje (14 gavetas e 73 temas). Acréscimos propostos, macro: gênero e feminismo, ofício do psicólogo, redes e tecnologia, estudo e método, política e polarização, filosofia política, trabalho e burnout, saúde mental pública, preço e plataformas de terapia, língua e linguagem. Temas finos: política e polarização, burnout e trabalho, saúde mental pública, preço e plataformas de terapia, filosofia política, língua, redes sociais, inteligência artificial, limites, gênero.
Veja as perguntas acima antes de aprovar esta seção.

### Gancho falado (uma só)
pergunta, afirmação, ordem, cena, citação, lista prometida, confissão, nenhum.
Sem mudança. Exemplo: "eu passei dez anos com medo de dirigir" é "confissão".

### Gancho de tela (uma só)
os mesmos 8 do gancho falado, mais **rótulo** (novo).
Exemplo: tela escrita "Episódio 3: culpa" sobre a fala: "rótulo", não "afirmação".

### Mecanismo de atenção (até 2)
polêmica, curiosidade, identificação, promessa, medo ou alerta, humor, beleza da frase, indignação, fofura, carona em assunto do momento.
Sem mudança: as descrições livres não falam de mecanismo, então não havia base para fundir ou cortar.

### Tom (até 2)
acolhedor, provocador, didático, confessional, irônico, indignado, lírico, bronca.
Sem mudança.

### Intenção (uma só)
explicar, convencer, consolar, indicar, vender, divertir, convocar.
Sem mudança.

### Quem fala (uma só)
dono, convidado, clipe alheio, personagem de obra, misto.
Sem mudança. Quanto do Reel é fala própria vira número, por script, fora daqui.

### Porta (uma só)
você, eu, terceiro, paciente, geral.
Sem mudança, mas com um esclarecimento: "paciente" aqui é só o ponto de vista (fala sobre atendimento). Quem barra caso clínico é a faceta risco.

### Onde mora o conteúdo (uma só)
fala, texto na tela, legenda, vídeo alheio, música.
Sem mudança. Os grupos confirmam que a legenda guarda conteúdo com frequência (4.491 Reels em 54 perfis expandem na legenda).

### Validade no tempo (uma só)
perene, de época, perecível, calendário.
Exemplo: Reel sobre a ansiedade de fim de ano volta todo dezembro: "calendário".

### Alvo (até 2)
crença, grupo, pessoa real nomeada, colega de profissão, instituição.
Os grupos confirmam "colega de profissão" como alvo frequente (32 e 37 perfis).

### Risco (até 2)
partidário, acusação a pessoa real, caso clínico, tema sensível, **promessa de renda** (novo).
Entrou promessa de renda porque a lente profissional barra isso e nenhuma faceta guardava. "Caso clínico" agora diz com clareza: caso típico inventado, e declarado como tal, não conta. Exemplo: "atendi uma paciente ontem que..." é caso clínico; "imagine alguém que chega ao consultório e..." não é.

### Frase citável (número da frase)
A IA aponta a frase que se sustenta sozinha fora do Reel; o texto sai por script.

### De quem é a frase citável (uma só)
própria, de autor, cunhada por terceiro.
Fica "não se aplica" se não há frase citável.

### Recurso (até 2)
metáfora-mãe, **analogia** (novo), anáfora, narradora que se entrega, revelação tardia do autor, paródia de formato, clássico em gíria.
Entrou analogia (comparação de passagem, "isso é como aquilo"), que os grupos separam bem da metáfora-mãe (uma imagem que organiza o Reel inteiro). **Saiu** "estrutura circular", que já mora em estrutura.

### Comercial (uma só)
nenhuma, produto próprio embutido, publi de terceiro, chamada de curso, convite para evento.
A legenda conta. Dos 1.759 Reels que a descrição livre marca com publi na legenda, a regra de hoje diz "nenhuma" em 750; a passada corrige.

### Público (uma só)
leigo, paciente, estudante, psicólogo iniciante, psicólogo estabelecido, dono de clínica, leitor ou cinéfilo, adolescente, misto.
Os 9 da lente, com a mesma grafia (escolha 5 acima). Exemplo: "você que tem a agenda cheia e não aguenta mais" é psicólogo estabelecido; "seu primeiro paciente vai faltar" é iniciante.

### Tela contra fala (uma só)
repete, completa com título, completa com pergunta, completa com outro, contradiz, só identificação, sem tela.
Veja a escolha 3. Exemplo de "contradiz": a tela mostra "terapia é coisa de fraco" e a fala desmonta a frase.

### Pergunta plantada (uma linha, até 20 palavras)
O que a abertura faz você querer saber, nas palavras da IA, terminando em interrogação. Vazia quando a abertura não deixa nada em aberto.

### Tipo de curiosidade (uma só, nova)
definição, redefinição, mito em xeque, causa do paradoxo, causa de fenômeno, como fazer, leitura de caso, história de alguém, bastidor do ofício, indicação.
Exemplos: "dormir oito horas é mesmo necessário?" é mito em xeque; "por que o psicólogo não dá conselho?" é bastidor do ofício.

### Bloco que paga (número da frase)
A frase onde a pergunta plantada recebe resposta; o script converte em porcentagem do vídeo. Conta como pagar: entregar a resposta, a revelação ou o item prometido. Retomar a pergunta ou dar contexto não paga. Fica vazio se não há pergunta, se ela nunca é respondida ou se a resposta vem espalhada. Em lista prometida, vale o último item.

### Molde da tese (uma só, nova)
inversão da aparência, efeito contrário, distinção, desmascarar, raiz antiga, raiz comum, dentro não fora, caminho que transforma, cena reveladora, chamado ou posicionamento, leitura de obra, lista comentada, passo a passo.
Veja a escolha 1. Mais exemplos: "você troca de emprego e o chefe chato aparece de novo" é dentro não fora; "a sua irritação com barulho vem da casa em que cresceu" é raiz antiga. Fica "não se aplica" quando o Reel não tem tese.

### Tipo de exemplo (até 2)
cena do cotidiano, relato próprio, caso de consultório, notícia ou viral, obra ou personagem, mito ou fábula, imagem ou objeto, comparação, etimologia, dado ou pesquisa, pergunta de seguidor, lista de indicações.
Os 30 grupos do exemplo central cabem nestes 12. Uma imagem usada uma vez é "imagem ou objeto" aqui; se ela organiza o Reel inteiro, também é metáfora-mãe em recurso.

### Profundidade (uma só)
senso comum, fundamentado, teórico, poético ou literário.
Sem mudança.

### Abordagens (até 2)
psicanálise, psicanálise lacaniana, outras escolas de psicanálise, psicologia analítica, comportamental e cognitiva, neurociência e psiquiatria, feminista, filosofia, esquizoanálise, outras psicologias.
**Fundiu**: os 20 grupos viraram 10. Escolas com menos de 4 perfis (psicologia do esporte, psiquiatria isolada) foram para o vizinho. Deixou de ser obrigatória: fica vazia na maioria dos Reels.

### Rótulos da legenda (até 4, nova)
abre, expande, tags, fonte, chamada para ação, pergunta, publi.
Copia os 7 rótulos que a descrição livre já grava, para servir à busca e para corrigir comercial pela legenda.

## Bloco profissional (só quando o Reel fala a psicólogo ou estudante)

Abre quando o público é estudante, psicólogo iniciante, estabelecido ou dono de clínica, ou misto com um pilar claro. Nunca pelo perfil.

- **Pilar (até 2):** dinheiro, pagamento, agenda, enquadre, registro, fiscal, captação, canal de trabalho, carreira, desgaste, ética e regra, política da profissão, equipe. Os 13 da lente, sem troca.
- **Estágio (até 2):** estudante, recém-formado, em convênio ou plataforma, particular enchendo agenda, agenda cheia e sobrecarregado, dono de clínica com equipe, não é psicólogo. Os 7 da lente.
- **Função (uma só):** alcance, autoridade, relacionamento, venda.
- **Prova (até 2):** relato próprio, número, notícia ou norma, estudo citado, demonstração de tela, caso típico, autoridade de terceiro.
- **Oferta (até 2):** nenhuma, curso, mentoria ou supervisão, pós-graduação, ebook ou manual, evento gratuito, sistema de gestão, contabilidade, planilha, comunidade ou clube, cupom de terceiro.
- **Chamada (até 2):** comente a palavra, link na bio, lista de espera.
- **É publi (sim ou não)** e **de quem** (nome do anunciante, até 6 palavras).
- **Disputa (uma só):** valor social, plataforma e convênio, agenda lotada como meta, psicólogo influenciador, neutralidade, regulamentar a psicoterapia, gravar sessão, **formação aligeirada** (novo: "formação rápida basta para clinicar?", que dois grupos grandes mostram, com 32 e 37 perfis).
- **Posição na disputa:** a favor, contra, pondera.

Exemplo inventado: "cobrei 80 reais por três anos e quebrei; comente PREÇO que eu te mando a planilha". Pilar dinheiro; estágio particular enchendo agenda; prova relato próprio; oferta planilha; chamada comente a palavra; função venda.

## Bloco obra (só quando a obra é o assunto)

Abre quando o tipo de assunto é "uma obra" ou a natureza é "obra". Obra citada só como exemplo não abre o bloco.

- **Obra, autor, personagem:** texto curto, com nome padronizado pelas listas de obras e autores que já existem.
- **Tipo de obra:** livro, poesia, filme, série, animação ou quadrinho, música, jogo, arte visual, mito ou texto antigo.
- **Forma de falar:** indicação, resenha, leitura de trecho, análise de personagem, lista de obras, reação.
- **Tema humano, situação do leitor, pergunta de debate:** linhas curtas nas palavras da IA.
- **Trecho citado, cena citada:** sim ou não (o texto nunca entra).
- **Spoiler:** nenhum, leve, pesado.
- **Veredito:** recomenda, recomenda com ressalva, não recomenda, sem veredito.
- **Estado da leitura:** lendo, terminou, releitura.
- **Porta de entrada:** sim ou não ("por onde começar" é pergunta frequente nos grupos).

Exemplo inventado: "terminei ontem e chorei: se você está de luto, comece por este livro, sem medo do final". Forma indicação; estado terminou; veredito recomenda; porta de entrada sim; situação do leitor "quem está de luto".

## O que mudou do plano, num lugar só

**Entrou:** molde da tese (13); tipo de curiosidade (10); rótulos da legenda (7); "rótulo" no gancho de tela; analogia em recurso; promessa de renda em risco; formação aligeirada na disputa; tela contra fala de 4 para 7; dez acréscimos de tema macro e dez de tema fino (com as perguntas acima).

**Saiu:** tipo de reflexão (trocado pelo molde da tese); estrutura circular em recurso (já existe em estrutura).

**Fundiu:** abordagens de 20 grupos para 10; o exemplo central de 30 grupos para 12 tipos; "completa" e "nada" da tela foram abertos, não fundidos.

**Ficou igual, só ganhou definição:** natureza, origem, estrutura, tipo de assunto, os dois ganchos (fora o rótulo), mecanismo, tom, intenção, quem fala, porta, onde mora o conteúdo, validade, alvo, frase citável, profundidade, e os blocos da lente.

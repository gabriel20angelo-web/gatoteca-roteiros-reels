# Método: quebrar o roteiro de um Reel em blocos

Ordem de serviço para os agentes que anotam os lotes. Objetivo: para cada Reel, a sequência dos movimentos do roteiro (blocos), para depois medir quais formatos existem e quais funcionam. Aqui não se tira conclusão: só se anota.

## Tarefa de cada agente (1 lote)

1. Ler este arquivo inteiro e os 5 exemplos do fim; se houver dúvida, olhar mais casos em `anotados_amostra.txt` (58 Reels já anotados, o gabarito).
2. Ler o `lote_NN.txt` por partes (Read com `offset`/`limit`). Cada Reel vem com cabeçalho `== CODIGO | @perfil | views | duração | palavras | formato | gancho`, às vezes uma linha `TELA:` (texto na tela) e a transcrição inteira, sem tempos.
3. Escrever `anotados_lote_NN.txt` (mesma pasta), no formato compacto abaixo, com TODOS os Reels do lote, na ordem do lote.
4. Rodar: `C:\Users\gabri\AppData\Local\Python\bin\python.exe -I -X utf8 E:\PerfilGabriel\referencias_reels\moldes\posicionar.py E:\PerfilGabriel\referencias_reels\moldes\anotados_lote_NN.txt`. Ele gera `anotados_lote_NN.jsonl` com a posição (ini e fim em % do vídeo, pela fração de palavras) e lista problemas: código de bloco inexistente, trecho não achado, começo sem bloco. Corrigir no `.txt` e rodar de novo até sair "sem problemas" (o "aproximado" só se aceita se o trecho estiver certo e a transcrição for estranha).
5. Não abrir outros lotes nem rodar `agregar.py`. Resposta final: nº de Reels anotados e problemas que sobraram.

## Formato compacto (o que o agente escreve)

```
@ DgxdvvyhShM
TESE | Você não é uma pessoa que não sonha.
CENA | Mas você dorme, acorda e não tem nada.
# obs: comentário opcional (ex.: trecho de aula cortado; só avisos, sem roteiro)
```

- Linha `@ CODIGO` abre o Reel. Cada linha seguinte: `BLOCO | trecho`.
- O trecho é a cópia EXATA das primeiras 6 a 10 palavras do bloco, tal como estão na transcrição (pode começar no meio de uma frase). Não resumir nem corrigir: o script acha o bloco por essas palavras. Se as mesmas palavras se repetem no texto, pegar mais palavras até ficarem únicas a partir do bloco anterior.
- O primeiro bloco começa na primeira palavra da transcrição.
- Não escrever ini, fim, views nem perfil: o script preenche.

Saída final (`.jsonl`, gerado pelo script): `{codigo, perfil, visualizacoes, duracao_s, palavras, blocos:[{b, ini, fim, trecho}], obs?}`.

## Vocabulário (30 blocos)

Função: prender, situar, explicar, provar, virar, acolher, aplicar, fechar, vender. Registro: narrativo, argumentativo, didático, emocional, humorístico, comercial. Os dois vêm fixos de `vocabulario.json`; o agente só escreve o código.

### Abrir e situar

| código | definição | como reconhecer | exemplo real |
|---|---|---|---|
| PERG | Pergunta que abre lacuna sobre o tema ou sobre o espectador (inclui pergunta de seguidor lida em voz alta). Função: prender. | "Você sabe...?", "Por que...?", "Será que...?", "Muita gente me pergunta se...". | "Será que você é burro ou você só não tem os requisitos?" |
| TESE | A afirmação central, dita de forma direta (também a resposta seca à pergunta e o alerta imperativo). Função: prender. | Frase afirmativa forte que o resto do vídeo sustenta; "Cuidado com...", "Não, não é verdade", "Não é X, é Y" numa frase só. | "Pessoas que evitam os próprios sentimentos provavelmente evitarão os seus também." |
| CREN | Enuncia a crença comum, o "que se diz", para depois contestar. Função: situar. | "A gente escuta muito que", "Ainda existe uma falsa ideia", "Você pode achar que", "A gente cresceu com a ideia". | "Ainda existe uma falsa ideia que a quantidade de conflitos dentro de uma relação é sempre inversamente proporcional à qualidade dela." |
| PROM | Promessa ou anúncio do que vem; fala sobre o próprio vídeo, a série ou a aula. Função: situar. | "Quatro perguntas para...", "vem comigo que eu vou te falar", "hoje eu vou te ensinar", "Terapia do dia", "essa é a terceira aula". | "Coisas que a internet te fez acreditar que era normal na psicologia clínica." |
| MOSTRA | Aponta material na tela (post, notícia, vídeo, imagem, objeto, desenho) como ponto de partida. Função: situar. | "Esse post aqui", "essa aqui é você", "esse vídeo", "como saímos disso pra isso". | "Esse post aqui viralizou lá na rede vizinha e eu tenho uma opinião meio polêmica." |
| CENA | Situação típica, no presente, em que o espectador se reconhece (inclui a voz interna dele). Função: prender. | "Você percebe que...", "você dorme, acorda e...", "aquele tipo de pessoa que...", fala interna entre aspas. | "Você percebe que você tá conseguindo, você tá evoluindo e aí entra aquele pensamento." |

### Narrar

| código | definição | como reconhecer | exemplo real |
|---|---|---|---|
| RELATO | História do próprio autor, em 1ª pessoa, com tempo e lugar. Função: situar. | "Uma vez...", "Tava lembrando de quando...", "eu achava que...". | "Uma vez, durante uma discussão, o Bruno, meu namorado, virou pra mim e falou..." |
| CASO | Caso concreto de terceiros: notícia, empresa, pessoa real, caso clínico clássico, enredo de filme ou livro. Função: provar. | Nomes próprios reais, datas, "a Granado fez", "essa é a história do filme". | "A Granado fez uma semana de live com descontos e se envolveu numa polêmica." |
| PERS | Personagem-tipo inventado, com nome, que encarna o fenômeno e volta ao longo do vídeo. Função: situar. | "Veja o Ricardo.", "Essa é a Bruna." | "Essa é a Bruna. E esse é o convite de casamento da prima dela." |
| ENCEN | Encenação: falas de personagens, diálogo, monólogo na voz de alguém, quiz "quem sou eu". Função: prender. | Mudança de voz; quem fala não é o autor explicando. | "Próximo. Ei, tudo bem? Eu vim da entrada nesse pedido. Eu quero confiar no meu namorado. Pedido negado." |

### Explicar

| código | definição | como reconhecer | exemplo real |
|---|---|---|---|
| CONC | Dá nome técnico ao fenômeno e o define. Função: explicar. | "Isso se chama", "o nome disso é", "é aí que entra a...", termo + definição. | "Geralmente isso chama apego evitativo." |
| MEC | Explica como ou por que algo acontece: cadeia de causa e efeito, funcionamento, consequência. Função: explicar. | "Porque...", "isso acontece quando", "e isso acaba gerando", "o resultado disso". | "Isso funciona porque o seu cérebro não reconhece se isso é propaganda ou não enquanto você está dormindo." |
| DIST | Separa duas coisas parecidas (saudável × tóxico, X × Y) ou dá o critério para distinguir. Função: explicar. | "é diferente de", "uma coisa é... outra é", "menos X e muito mais Y", "ele não posta nada ou não posta você?". | "A dependência emocional é muito menos física, presença, e muito mais em onde sua mente está." |
| EXEM | Exemplo pontual que ilustra uma ideia já dita. Função: explicar. | "Por exemplo", "vamos supor", "um exemplo bom é", "se um biólogo sonha com cobra...". | "Um exemplo bom é o jeans." |
| ANAL | Analogia, metáfora ou parábola de outro domínio que carrega a ideia (série, limão, massinha, peixe que fala). Função: explicar. | "Imagine que...", "é como...", história curta que não é sobre o tema. | "Se nós dois precisamos de um limão, mas a gente só tem esse, qual que é a solução mais prática?" |
| ITEM | Um elemento de uma enumeração anunciada ou numerada; um bloco por item. Função: explicar. | "Primeira...", "Dois...", "O segundo padrão é...", "Tem também...". | "Segunda, você quer ter filhos?" |
| RESS | Ressalva: delimita o que NÃO está sendo dito, evita a leitura extrema. Função: explicar. | "É claro que isso não significa", "não estou falando de", "não necessariamente", "lembrando que não quer dizer". | "É claro que isso não significa que todo relacionamento precisa ser difícil." |
| OBJ | Objeção ou dúvida do leigo, antecipada pelo autor para depois responder. Função: virar. | "à primeira vista isso parece estranho", "ah, então quer dizer que...", "mas e quem...?". | "E à primeira vista isso parece bem estranho, porque você pode sonhar com situações assustadoras." |

### Provar e argumentar

| código | definição | como reconhecer | exemplo real |
|---|---|---|---|
| DADO | Número, estudo, pesquisa ou achado empírico. Função: provar. | Porcentagens, "um estudo", "pesquisadores", "analisou 120 profissionais", achado de neurociência. | "41% dos profissionais de marketing acham que a criatividade é um negócio arriscado." |
| CIT | Frase ou ideia atribuída a autor, obra ou post (inclui ler o texto inteiro em voz alta e ditado). Função: provar. | Nome de autor/obra + o que ele diz; "Freud afirma", "Clarice disse", leitura de post. | "José Saramago disse: é preciso sair da ilha para ver a ilha." |
| ARG | Argumento ou posição do autor: razões a favor da tese, juízo de valor, crítica, denúncia. Função: provar. | "Eu acho", "me incomoda", "se X fosse verdade, então...", raciocínio que defende e não só descreve. | "Se fosse a frequência que você encontra o seu namorado que gerasse a dependência, todas as pessoas que são casadas seriam dependentes emocionais." |

### Virar, acolher, aplicar

| código | definição | como reconhecer | exemplo real |
|---|---|---|---|
| VIRA | Virada ou revelação: inverte a crença, a expectativa ou a leitura óbvia, ou revela o que estava escondido (inclui a resposta final de um quiz). Função: virar. | "Mas", "Só que", "Mas existe um outro lado", "o problema não é X, é Y" depois de desenvolvido o X. | "Só que a sua metade, você usou pra fazer a polpa do suco e jogou a casca fora." |
| PONTE | Liga a história, a analogia ou o caso à ideia: tira a lição dele. Função: virar. | "Ou seja", "puxando pra psicologia", "isso é um baita exemplo de", "a lição aqui é", "o problema no relacionamento é que". | "O problema no relacionamento é que a gente supõe antes de perguntar e entender as necessidades do outro." |
| VALID | Validação ou acolhimento: alivia culpa, normaliza o que o espectador sente. Função: acolher. | "é normal", "não é culpa sua", "a gente faz o que pode", "lembretinhos gentis". | "A gente faz o que a gente pode com as ferramentas que a gente tem naquele momento." |
| APLIC | O que fazer: exercício, passo, tutorial, recomendação (inclui "busque ajuda profissional"). Função: aplicar. | Imperativo, "é importante você", "quer testar? faz isso", passo a passo. | "Quer testar? Deixa papel e caneta do lado da cama." |

### Fechar e vender

| código | definição | como reconhecer | exemplo real |
|---|---|---|---|
| SINT | Frase-síntese: arremata a ideia numa formulação curta, muitas vezes de efeito. Função: fechar. | "A verdade é que", "então", "no fim", frase que poderia virar legenda. | "Não lembrar de um sonho não quer dizer que ele não existiu. Às vezes quer dizer que ele tocou aonde você não quer mexer." |
| REFL | Pergunta para o espectador pensar (sem pedir comentário). Função: fechar. | Pergunta final retórica ou dirigida a si: "Será que eu realmente exagerei?". | "E aí eu te pergunto: é melhor falar ou morrer, ou não falar e continuar morrendo aos pouquinhos?" |
| CTA | Pede ação: comentar, seguir, salvar, link, "parte 2", "fica pra outro vídeo". Função: fechar. | "me conta", "comenta", "me segue", "link na bio". | "Se você quer aprender a se comunicar no relacionamento de forma mais saudável, me segue aqui." |
| PUBLI | Apresenta produto, patrocínio, curso ou grupo (próprio ou de parceiro). Função: vender. | Nome de produto/curso, "estão abertas as inscrições", "um dos livros do box". | "Lembrando que estão abertas as inscrições do meu grupo de escrita terapêutica." |
| PIADA | Piada ou ironia que ocupa ao menos uma frase inteira e quebra o tom. Função: prender. | Muda para o humor; não acrescenta ideia. | "Mas fica tranquilo que eu não vou deixar. Por apenas R$19,90, você pode sonhar sem anúncios." |

## Regras de corte

1. Um bloco muda quando muda a FUNÇÃO do trecho (o que ele faz no roteiro), não quando muda a frase. Unidade mínima: uma frase inteira (exceção: a abertura pode ter um bloco de meia frase, como "Terapia do dia.").
2. Um Reel de 30 a 90 s costuma ter 3 a 9 blocos; de 2 a 3 min, 6 a 15. Muito mais do que isso é corte fino demais; um bloco só em vídeo com mais de 40 s só se o texto for de fato uma coisa só (ex.: leitura de um texto inteiro).
3. Dois blocos seguidos com o mesmo código só quando é uma unidade nova (outro conceito, outro exemplo, outro autor, outro item). Senão é o mesmo bloco.
4. Frases de passagem ("Mas por quê?", "Por que eu estou falando disso?", "Bom, vamos lá") entram no bloco que elas abrem.
5. Pergunta retórica no meio de uma explicação faz parte da explicação. PERG só quando a pergunta abre um movimento novo.
6. Pergunta que já é a analogia, a cena ou o quiz recebe o código do conteúdo (ANAL, CENA, ENCEN), não PERG.
7. Piada ou citação de uma frase só, dentro de outro bloco, não vira bloco. Fala encenada de uma frase só ("Vai ser: vem aí ver a moto que eu comprei") também não.
8. Enumeração anunciada ou numerada: um ITEM por elemento. Dentro de um item, só se marca outro bloco se ele tiver pelo menos 2 frases e outra função clara (CASO, DADO, ENCEN); o item seguinte volta a ser ITEM. Lista solta sem anúncio nem número recebe o código do conteúdo (ex.: série de conselhos contraditórios = CREN; série de renúncias na voz da personagem = ENCEN).
9. Estágios de um mesmo exemplo (o jeans passando por elite, massa e saturação) não são ITEM: é um EXEM só.
10. TESE é a 1ª vez que a ideia central é dita. Se ela volta no fim, em forma curta, é SINT; se volta no meio, fica no bloco vizinho.
11. "Me conta"/"comenta" + pergunta = CTA, mesmo que a pergunta seja de reflexão. Pergunta final sem pedido de comentário = REFL.
12. Ruído da transcrição (Obrigado. Obrigado.; "E aí E aí"; "Tchau!" repetido) não vira bloco: fica no último bloco.

## Casos difíceis (decisões já tomadas)

- CENA × EXEM: se a situação vem ANTES da ideia, para o espectador se reconhecer, é CENA; se vem DEPOIS, para ilustrar ("por exemplo", "vamos supor"), é EXEM.
- MEC × ARG: responde "como e por que isso acontece?" = MEC; responde "por que eu tenho razão, por que você deveria pensar assim, o que eu critico?" = ARG.
- VIRA × PONTE: VIRA inverte ou revela ("mas", "só que"); PONTE traduz a história em lição ("ou seja", "puxando pra"). Uma virada que já diz a lição: VIRA.
- CIT × DADO: ideia ou frase de autor = CIT; resultado de estudo ou número (mesmo vindo de um livro) = DADO.
- CASO × PERS × RELATO: real de terceiros (ou enredo de obra) = CASO; inventado com nome, como fio condutor = PERS; do próprio autor = RELATO.
- CREN + negação numa frase só ("Diferente do que te fizeram acreditar, você não está atrasada") = TESE. Se a crença é desenvolvida (uma frase ou mais) e só depois negada = CREN e depois VIRA.
- Fórmula "Fulano poderia ter dito X, mas disse Y" seguida da leitura do texto = um CIT só.
- Resposta seca à pergunta de abertura ("Não, não é verdade"; "a resposta é: tecnicamente sim") = TESE.
- Vídeo que começa no meio (trecho de aula ou podcast): o 1º bloco recebe o código do conteúdo (ex.: MEC) e o `# obs:` diz "começa no meio".
- Vídeo só de avisos, sem roteiro de conteúdo: anotar assim mesmo (PROM, PUBLI, CTA) e pôr `# obs: só avisos`.
- Falta de pontuação na transcrição: cortar pelo sentido; o trecho continua sendo cópia exata das palavras.

## 5 exemplos anotados (gabarito)

**1. DgxdvvyhShM, @_edfran, 1.479 views (explicação curta com exercício)**
```
@ DgxdvvyhShM
TESE | Você não é uma pessoa que não sonha.
CENA | Mas você dorme, acorda e não tem nada.
MEC | O sonho costuma acontecer na fase do sono
CIT | E para Freud, em interpretação dos sonhos, esquecer
APLIC | Quer testar? Deixa papel e caneta do lado
SINT | Não lembrar de um sonho não quer dizer
CTA | Me conta aí, qual foi a última vez
```
Posição calculada: TESE 0-9%, CENA 9-26%, MEC 26-40%, CIT 40-56%, APLIC 56-77%, SINT 77-91%, CTA 91-100%. ("Então será que o seu cérebro não sonha? Sonha..." fica na CENA: é a volta da tese no meio, regra 10.)

**2. Dd4ywG-qoob, @nataliadadaltopsi, 853.827 views (analogia com virada)**
```
@ Dd4ywG-qoob
ANAL | Se nós dois precisamos de um limão, mas
VIRA | Só que a sua metade, você usou pra
PONTE | O problema no relacionamento é que a gente
CTA | Se você quer aprender a se comunicar no
```
A pergunta de abertura já é a analogia (regra 6).

**3. DcuBLg9vVUq, @rafaelcenson, 744.456 views (lista longa com provas dentro dos itens)**
```
@ DcuBLg9vVUq
MOSTRA | Como saímos disso pra isso? E disso
TESE | Não é coisa da sua cabeça.
PROM | E não tem nada a ver com a falta
ITEM | A primeira coisa é que as marcas começaram
ENCEN | Tive uma ideia. Vamos botar um gorila
CASO | Por exemplo, o CMO da Adidas admitiu publicamente
ITEM | E eles só fizeram isso por causa do
DADO | 41% dos profissionais de marketing acham que
ITEM | E quando a régua é curta, a marca
ITEM | E este é o último motivo de você
DADO | Inclusive, o segundo maior multiplicador que uma
SINT | Então, quando você tem essa soma de pressão
CTA | Há várias coisas que podemos fazer e há
```
Regra 8: dentro do item, CASO, DADO e ENCEN com 2 frases ou mais viram bloco; o item seguinte volta a ser ITEM.

**4. Dejs4elRO6Z, @rafaelcenson, 1.037.269 views (personagem-tipo, depois tese e três padrões)**
```
@ Dejs4elRO6Z
PERG | Por que a mulher transforma toda compra em
PERS | Essa é a Bruna. E esse é o
TESE | Nada disso foi perda de tempo.
MEC | Porque ela não está apenas escolhendo um vestido.
EXEM | E não é só o vestido.
DADO | Por que elas fazem isso? Daniel Kruger tem
PROM | E essa colheita tem três padrões.
ITEM | O primeiro é contexto.
ITEM | O segundo padrão é a conversa.
ITEM | O último padrão é a composição.
SINT | É isso que une os três padrões.
RESS | Isso não significa que as mulheres sejam emocionais
SINT | O padrão de feminino é uma compra de
REFL | E você, compra sim?
```
A tese só aparece depois da história (TESE não precisa ser o 1º bloco). As piadas de uma frase ("Você deve ser homem ou maluco...") ficam dentro da PERS (regra 7).

**5. DfDWWfeh1ed, @nathsalgadopsi, 116.418 views (reação a post, acolhimento)**
```
@ DfDWWfeh1ed
CIT | Quase ninguém fala sobre como é difícil o
CENA | Realmente é muito doido, né? Essa culpa retroativa
DIST | Chega a ser curioso, porque às vezes é
VIRA | Mas isso também pode ser começo da mudança.
CIT | José Saramago disse, é preciso sair da ilha
APLIC | Então às vezes é importante esse processo da
VALID | E realmente tem aquele tipo de situação que
# obs: abre lendo um post do X mostrado na tela
```
A leitura do post é CIT (não MOSTRA): o que a fala faz é citar o texto, não apontar para ele.

## Arquivos da pasta

- `vocabulario.json`: os 30 códigos com nome, função e registro (fonte para os scripts).
- `amostra_codigos.json`, `anotados_amostra.txt` / `.jsonl`: os 58 Reels do gabarito (anotados à mão, Opus).
- `lote_NN.txt`: os Reels a anotar. `fazer_lotes.py` cria lotes só com Reels novos (os de amostra, lotes e anotados já existentes ficam de fora); rodar de novo depois de nova coleta.
- `posicionar.py`: converte o `.txt` compacto em `.jsonl` com posições e valida.
- `agregar.py`: junta todos os `anotados_*.jsonl` e gera `MOLDES.md` (frequências, durações, aberturas, esqueletos, mediana de views e razão pelo perfil, com aviso de amostra pequena). Roda quem rege, depois de todos os lotes.

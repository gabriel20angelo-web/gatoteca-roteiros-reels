# Instrucao da ficha leve v2 (uma instrucao para o gabarito e para a passada)

Voce recebe um lote de Reels (JSON). Cada Reel traz: codigo, modo, duracao_s, frases numeradas da fala (n, texto), texto_tela e os 300 primeiros caracteres da legenda. Devolva uma ficha por Reel.

## Regras gerais

1. Só conta o que está no Reel: fala, texto de tela e legenda são conteúdo do Reel. Nunca inferir pelo perfil, pelo histórico do autor ou pelo que o perfil costuma postar.
2. Vazio quer dizer que o Reel não dá base para decidir; nao_se_aplica quer dizer que a faceta não existe para este Reel. Nunca chutar para não deixar vazio.
3. Reel sem fala própria: as facetas de descrição saem da tela e da legenda; a que depende da fala (tela_x_fala) fica nao_se_aplica.
4. Nas listas, no máximo o max da faceta, o valor mais forte primeiro; o segundo só entra se ocupa uma parte visível do Reel, não uma menção de passagem.
5. Só slug da lista. Valor que falta vai para o campo sugestao da ficha, com uma linha de porquê; nunca se inventa slug dentro da faceta.
6. Modo complemento: se o campo indicado em ja_na_ficha_livre já traz o texto, a passada não reescreve; só escolhe o slug a partir dele e do pacote.
7. Índice de frase aponta para a frase numerada do pacote. A passada nunca devolve texto do autor em faceta fechada, lista ou índice.
8. O valor gravado pela regra (OS 04) é proposta: a passada pode trocar, e a troca fica marcada como correção da regra, que é o que a prova mede.
9. Entre dois vizinhos, decide o nao_confundir_com; se a dúvida continua, vale o valor mais específico que o Reel sustenta inteiro.
10. Esta passada pede só as 7 facetas listadas abaixo. Não devolva nenhuma outra faceta nem bloco.
11. Nunca copie 6 palavras seguidas da fala, do texto de tela ou da legenda: nos textos curtos, use palavras suas.
12. Valor vazio e null (lista vazia nas listas). nao_se_aplica e a palavra exata, so onde o campo permite.
13. Modo inteiro: todos os campos abaixo. Modo complemento: sem os campos marcados como omitidos no modo complemento.

## Formato de saida

Uma linha JSON por Reel, sem texto antes nem depois, sem cercas de codigo. Chaves: codigo (o do pacote), um campo por faceta com o nome exato e, se faltar valor no vocabulario, sugestao (uma linha, ate 30 palavras, com o porque; senao null).
Fechada: o slug. Lista: lista de slugs. Indice: o numero n da frase (inteiro, de 1 ao total de frases). Texto curto: texto nas suas palavras.

## Facetas

### estrutura (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- ideia_unica: Uma ideia desenvolvida do começo ao fim, sem partes contadas. Ex.: Um minuto inteiro sobre por que o tédio ajuda a criar. Nao confundir com: circular.
- lista: Itens contados ou separados (três sinais, cinco livros), anunciados ou não. Ex.: Quatro frases que parecem carinho e são controle. Nao confundir com: comparacao de só dois itens.
- comparacao: Dois lados postos frente a frente: antes e depois, isto e aquilo. Ex.: O que muda entre pedir desculpa e se justificar. Nao confundir com: lista.
- narrativa: Uma história contada em sequência, com começo, meio e fim. Ex.: Ela conta o dia em que perdeu o emprego e o que veio depois. Nao confundir com: exemplo curto dentro de uma ideia única.
- pergunta_e_resposta: Abre com uma pergunta e o corpo inteiro a responde. Ex.: Por que sonhamos com a escola anos depois? E segue a resposta. Nao confundir com: gancho em pergunta seguido de outra coisa.
- circular: O fim volta à frase ou imagem do começo, agora com outro sentido. Ex.: Abre com uma porta fechada e termina com a mesma porta aberta. Nao confundir com: ideia_unica.

### temas (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
Base: slugs de maquina/vocab/temas.tsv; abaixo, só os acréscimos. Valores da base:
relacionamento-amoroso (relacionamento amoroso); ciume (ciúme); termino-e-separacao (término e separação); traicao-e-infidelidade (traição e infidelidade); desejo-no-casal (desejo e sexualidade no casal); amor-e-paixao (amor e paixão); implorar-amor (implorar ou lutar por amor); relacao-toxica (relação tóxica e abusiva); apego-e-dependencia-afetiva (apego e dependência afetiva); homens-e-mulheres-no-amor (homens e mulheres no amor); conversa-dificil-no-casal (comunicação e conflito no casal); autoestima (autoestima, autocrítica e amor-próprio); autocobranca (autocobrança e perfeccionismo); lealdade-a-si (lealdade a si mesmo); sindrome-do-impostor (síndrome do impostor); agradar-os-outros (agradar os outros); sofrimento-emocional (sofrimento emocional); ansiedade (ansiedade); ressentimento-e-perdao (ressentimento e perdão); luto-e-perda (luto e perda); tristeza-e-depressao (tristeza e depressão); raiva-e-agressividade (raiva e agressividade); culpa-e-vergonha (culpa e vergonha);
solidao (solidão); familia (família, pais e filhos); maternidade-e-paternidade (maternidade e paternidade); trauma-de-infancia (infância e feridas da criança); funcionamento-da-mente (funcionamento da mente e comportamento); autossabotagem (autossabotagem); vieses-cognitivos (vieses e pensamento automático); habitos-e-repeticao (hábitos e compulsão à repetição); defesas-psiquicas (defesas psíquicas); inconsciente (inconsciente); emocoes-e-corpo (emoções e corpo); sonhos (sonhos); psicanalise (psicanálise); lacan-e-conceitos-lacanianos (Lacan e conceitos lacanianos); complexo-de-edipo (Édipo e complexos); psicologia-analitica-junguiana (psicologia analítica (Jung)); psicologia-comportamental-e-cognitiva (TCC e análise do comportamento); fenomenologia-e-existencialismo (fenomenologia e existencialismo); sentido-da-vida (sentido da vida); desejo-e-escolhas (desejo e escolhas); tempo-e-envelhecimento (tempo e envelhecimento); comparacao-e-felicidade (comparação e felicidade);
mudanca-de-vida (mudança e recomeço); limites (limites e conflito); amizade (amizade); narcisismo (narcisismo); manipulacao-e-poder (manipulação e poder); profissao-do-psicologo (profissão e clínica do psicólogo); etica-do-psicologo (ética profissional); divulgacao-do-psicologo (divulgação e marketing do psicólogo); supervisao-e-pratica-deliberada (supervisão e prática deliberada); estudo-de-caso-clinico (caso e formulação clínica); tecnica-clinica (técnica e intervenção clínica); relacao-terapeutica (relação terapêutica); terapia-para-o-paciente (terapia para o paciente); terapia-e-resistencia (resistência e abandono da terapia); transtornos-e-diagnosticos (transtornos e diagnósticos); tecnologia-e-vida-digital (tecnologia, redes sociais e vida digital); inteligencia-artificial (inteligência artificial); criacao-de-conteudo (criação de conteúdo); vicio-em-telas (vício em telas e atenção); sociedade-e-cultura (sociedade, política, gênero e cultura);
genero-e-feminismo (gênero e feminismo); consumo-e-propaganda (consumo e propaganda); classe-e-desigualdade (classe e desigualdade); arte-literatura-e-cinema (arte, literatura e cinema); mitologia-e-tragedia (mitologia e tragédia); religiao-e-espiritualidade (religião e espiritualidade); outros-assuntos (outro); escrita-e-oficio-do-conteudo (ofício de escrita e marketing)
Acrescimos:
- politica_e_polarizacao: Política e polarização, quando é o tema e não pano de fundo. Ex.: A amizade que acabou por causa de um voto. Nao confundir com: filosofia_politica.
- burnout_e_trabalho: Esgotamento e relação com o trabalho. Ex.: O cansaço que não passa nas férias. Nao confundir com: ansiedade em geral.
- saude_mental_publica: Acesso, serviço público, estigma social da doença mental. Ex.: A falta de leitos de saúde mental numa cidade média. Nao confundir com: preco_e_plataformas_de_terapia.
- preco_e_plataformas_de_terapia: Preço da sessão, plataformas, convênio e valor social. Ex.: Cobrar menos para caber no bolso do paciente vale a pena? Nao confundir com: saude_mental_publica.
- filosofia_politica: Ideias de poder, justiça, Estado, liberdade. Ex.: Por que obedecemos a regras que ninguém votou. Nao confundir com: politica_e_polarizacao.
- lingua: Palavra, etimologia, jeito de falar como tema. Ex.: O sentido antigo da palavra paciência. Nao confundir com: recurso etimológico dentro de outro tema.
- redes_sociais: Uso, efeito e cultura das redes. Ex.: Comparar a vida com o recorte dos outros. Nao confundir com: inteligencia_artificial.
- inteligencia_artificial: IA na vida emocional, no trabalho, na terapia. Ex.: Desabafar com um robô substitui um amigo? Nao confundir com: redes_sociais.
- limites: Pôr, sustentar ou respeitar limites nas relações. Ex.: Dizer não ao irmão que sempre pede dinheiro. Nao confundir com: controle.
- genero: Papéis de gênero, machismo, masculinidade, feminilidade. Ex.: O homem que não sabe chorar na frente do filho. Nao confundir com: relacionamento sem recorte de gênero.

### intencao (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- explicar: Fazer entender um conceito, um mecanismo ou um porquê. Ex.: Como funciona a memória de uma briga. Nao confundir com: convencer.
- convencer: Mudar a opinião de quem assiste sobre algo. Ex.: Ciúme não é prova de amor. Nao confundir com: explicar.
- consolar: Aliviar quem sofre. Ex.: Seu luto não tem prazo. Nao confundir com: explicar.
- indicar: Recomendar obra, lugar, ferramenta. Ex.: Leia este conto antes de dormir. Nao confundir com: vender.
- vender: Levar à compra ou inscrição. Ex.: As vagas da turma abrem amanhã. Nao confundir com: indicar.
- divertir: Fazer rir ou entreter. Ex.: Os tipos de paciente no primeiro dia. Nao confundir com: convencer com ironia.
- convocar: Chamar para uma ação coletiva ou causa. Ex.: Vamos assinar a petição pelo piso. Nao confundir com: vender.

### porta (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- voce: O Reel se dirige a quem assiste, em segunda pessoa. Ex.: Você não precisa responder na hora. Nao confundir com: geral.
- eu: O falante fala de si. Ex.: Eu aprendi a pedir ajuda tarde. Nao confundir com: voce.
- terceiro: Fala de outra pessoa ou grupo: ele, ela, eles. Ex.: Tem gente que some quando você mais precisa. Nao confundir com: paciente.
- paciente: Fala de paciente, atendimento ou consultório. Ex.: Um paciente me perguntou se terapia tem fim. Nao confundir com: terceiro.
- geral: Fala impessoal, sobre a gente, as pessoas, o mundo. Ex.: A saudade é uma memória que dói. Nao confundir com: voce.

### tela_x_fala (um valor)
Vazio (null): permitido. nao_se_aplica: permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- repete: O escrito copia o começo falado (frase ou pergunta), inteiro, em parte ou em destaque. Ex.: Ela diz: ninguém te avisa disso. A tela mostra as mesmas palavras. Nao confundir com: completa_titulo quando a tela resume em outras palavras.
- completa_titulo: A tela dá título, tema ou a tese resumida em palavras próprias; pode trazer também quem fala. Ex.: Tela: Inveja | psicanalista Beltrana. A fala começa contando um caso. Nao confundir com: so_identificacao.
- completa_pergunta: Na tela vem a dúvida enviada por seguidor, ou a questão que motiva a fala, e a fala não a lê. Ex.: Tela: meu marido não quer terapia, o que faço? A fala responde. Nao confundir com: repete uma pergunta que o falante também diz.
- completa_outro: A tela traz informação que a fala não diz: dado, print, nome de obra ou pessoa, aviso. Ex.: Na tela, a manchete do jornal; na fala, o comentário sem ler a manchete. Nao confundir com: contradiz.
- contradiz: A tela diz o contrário da fala, de propósito: o post que a fala vai desmontar, ironia. Ex.: Tela: homem que é homem não chora. A fala desmonta a frase. Nao confundir com: completa_outro.
- so_identificacao: A tela só traz arroba, marca ou nome do canal, alheio ao assunto falado. Ex.: Só o nome do canal no canto durante todo o vídeo. Nao confundir com: completa_titulo.
- sem_tela: Não há texto de tela no começo, além da legenda automática da fala. Ex.: Rosto e fala, nada escrito. Nao confundir com: repete, quando a legenda automática é a única tela.

### profundidade (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- senso_comum: Opinião ou conselho sem base declarada. Ex.: Quem ama cuida, e pronto. Nao confundir com: fundamentado.
- fundamentado: Apoia-se em estudo, experiência clínica dita ou argumento encadeado. Ex.: Estudos com gêmeos mostram que... Nao confundir com: teorico.
- teorico: Usa conceitos de uma teoria ou autor, nomeados. Ex.: Para a teoria do apego, isso se chama... Nao confundir com: fundamentado.
- poetico_ou_literario: O valor está na linguagem e na imagem, não no argumento. Ex.: Um texto sobre ausência lido sobre piano. Nao confundir com: senso_comum.

### legenda_rotulos (lista, no maximo 4, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- abre: A legenda abre com frase que chama para o vídeo. Ex.: Assiste até o fim antes de julgar. Nao confundir com: perg.
- expande: A legenda acrescenta conteúdo que o vídeo não diz. Ex.: Três parágrafos que aprofundam a ideia do vídeo. Nao confundir com: abre.
- tags: Hashtags ou marcações. Ex.: Seis hashtags no fim. Nao confundir com: fonte.
- fonte: Crédito, referência, livro, autor ou trecho de origem. Ex.: Trecho da aula completa no canal. Nao confundir com: cta.
- cta: Pede ação: comentar, salvar, seguir, clicar. Ex.: Salva para ver depois. Nao confundir com: publi.
- perg: Faz pergunta ao público. Ex.: E você, já passou por isso? Nao confundir com: cta.
- publi: Marca parceria, patrocínio ou venda. Ex.: Parceria paga com a marca tal. Nao confundir com: cta.


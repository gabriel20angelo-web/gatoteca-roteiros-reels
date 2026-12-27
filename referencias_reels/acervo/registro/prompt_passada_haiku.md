# Instrucao da ficha leve v2 (uma instrucao para o gabarito e para a passada)

Voce recebe um lote de Reels (JSON). Cada Reel traz: codigo, modo, duracao_s, frases numeradas da fala (n, texto), texto_tela e os 300 primeiros caracteres da legenda. Devolva uma ficha por Reel.

## Regras gerais

1. Só conta o que está no Reel: fala, texto de tela e legenda são conteúdo do Reel. Nunca inferir pelo perfil, pelo histórico do autor ou pelo que o perfil costuma postar.
2. Vazio quer dizer que o Reel não dá base para decidir; nao_se_aplica quer dizer que a faceta não existe para este Reel. Nunca chutar para não deixar vazio.
3. Reel sem fala própria: as facetas de descrição saem da tela e da legenda; as que dependem da fala (gancho_fala_forma, tela_x_fala, bloco_que_paga, curiosidade_tipo) ficam nao_se_aplica.
4. Nas listas, no máximo o max da faceta, o valor mais forte primeiro; o segundo só entra se ocupa uma parte visível do Reel, não uma menção de passagem.
5. Só slug da lista. Valor que falta vai para o campo sugestao da ficha, com uma linha de porquê; nunca se inventa slug dentro da faceta.
6. Modo complemento: se o campo indicado em ja_na_ficha_livre já traz o texto, a passada não reescreve; só escolhe o slug a partir dele e do pacote.
7. Índice de frase aponta para a frase numerada do pacote. A passada nunca devolve texto do autor em faceta fechada, lista ou índice.
8. O valor gravado pela regra (OS 04) é proposta: a passada pode trocar, e a troca fica marcada como correção da regra, que é o que a prova mede.
9. Entre dois vizinhos, decide o nao_confundir_com; se a dúvida continua, vale o valor mais específico que o Reel sustenta inteiro.
10. Os blocos só se preenchem quando cabem (cabe_se). Fora disso o bloco inteiro fica ausente, não vazio campo a campo.
11. Nunca copie 6 palavras seguidas da fala, do texto de tela ou da legenda: nos textos curtos, use palavras suas.
12. Valor vazio e null (lista vazia nas listas). nao_se_aplica e a palavra exata, so onde o campo permite.
13. Modo inteiro: todos os campos abaixo. Modo complemento: sem os campos marcados como omitidos no modo complemento; natureza, assunto_tipo e publico ficam nos dois modos.

## Formato de saida

Uma linha JSON por Reel, sem texto antes nem depois, sem cercas de codigo. Chaves: codigo (o do pacote), um campo por faceta com o nome exato, as chaves profissional e obra_assunto (objeto com os campos do bloco quando o bloco cabe; null quando nao cabe) e, se faltar valor no vocabulario, sugestao (uma linha, ate 30 palavras, com o porque; senao null).
Fechada: o slug. Lista: lista de slugs. Indice: o numero n da frase (inteiro, de 1 ao total de frases). Texto curto: texto nas suas palavras.

## Facetas

### natureza (um valor)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
- reflexao: O Reel desenvolve uma ideia, uma tese ou uma leitura de comportamento, com fala própria. Ex.: Alguém explica por que adiar uma conversa difícil aumenta o medo dela. Nao confundir com: obra, quando a ideia nasce de um livro ou filme que é o assunto.
- obra: Indicação, resenha ou leitura de uma obra (livro, filme, série, música) que é o assunto do Reel. Ex.: Três romances curtos para quem largou a leitura no meio do ano. Nao confundir com: reflexao que só usa uma obra como exemplo.
- atualidade: Comentário de notícia, caso viral ou fato do momento, que é o motivo do Reel existir. Ex.: A reação a uma nova lei de aplicativos de entrega, comentada no dia. Nao confundir com: reflexao que cita um fato antigo de passagem.
- humor: O objetivo principal é fazer rir: esquete, paródia, piada encenada. Ex.: Uma esquete do terapeuta que responde tudo com outra pergunta. Nao confundir com: reflexao com tom irônico.
- publi: Anúncio pago de terceiro ou peça cuja razão de ser é vender algo. Ex.: Um aplicativo de meditação apresentado com cupom na legenda. Nao confundir com: reflexao com chamada de curso no fim (vai para comercial).
- vlog: Registro do dia, rotina ou bastidor pessoal, sem tese a defender. Ex.: Um dia de atendimentos mostrado do café até a última sessão. Nao confundir com: tutorial de rotina, que ensina a fazer.
- tutorial: Ensina a fazer algo prático, passo a passo. Ex.: Como montar uma planilha de estudos para a prova de residência. Nao confundir com: reflexao do tipo como lidar, que não tem passos.
- sem_fala_propria: Não há fala do dono: só música, texto na tela, clipe alheio sem comentário. Ex.: Uma frase sobre saudade escrita sobre imagens de chuva, com música. Nao confundir com: texto lido, quando o dono lê em voz alta.

### origem (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- fala_direta: O dono fala para a câmera, gravado para este Reel. Ex.: Ela olha para a lente e diz o que pensa sobre ciúme. Nao confundir com: corte_de_aula_ou_podcast.
- corte_de_aula_ou_podcast: Trecho recortado de aula, palestra, live, entrevista ou podcast mais longo. Ex.: Dois minutos de uma palestra com o logotipo do evento no canto. Nao confundir com: fala_direta com cenário de estúdio.
- reacao_a_clipe: O dono comenta um vídeo ou post alheio que aparece no Reel. Ex.: Um print de conselho amoroso na tela e a psicóloga comentando ao lado. Nao confundir com: resposta_a_pergunta.
- resposta_a_pergunta: O vídeo atende a dúvida enviada por seguidor (caixinha, comentário), mostrada ou lida. Ex.: A caixinha pergunta se dá para voltar com ex, e o vídeo responde. Nao confundir com: pergunta retórica do próprio autor no gancho.
- texto_lido: O dono lê em voz alta um texto escrito, dele ou de outro. Ex.: Ele lê uma carta que escreveu para o pai, sem improviso. Nao confundir com: narracao_sobre_imagens.
- encenacao: Cena representada, com personagem ou diálogo encenado. Ex.: Ela faz as duas vozes de um casal discutindo pela louça. Nao confundir com: humor, que é natureza, não origem.
- narracao_sobre_imagens: Voz em off sobre imagens que não mostram quem fala. Ex.: Uma voz conta a história de um pintor sobre fotos de quadros. Nao confundir com: texto_lido com o rosto do dono.

### assunto_tipo (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- uma_ideia: O assunto é uma ideia, sentimento ou comportamento. Ex.: Por que a gente se apega a quem some. Nao confundir com: uma_obra usada como exemplo.
- uma_obra: O assunto é uma obra: o Reel existe para falar dela. Ex.: Uma leitura do final de um filme de terror recente. Nao confundir com: uma_ideia ilustrada por uma cena.
- uma_pessoa: O assunto é uma pessoa real: autor, figura pública, pensador. Ex.: Quem foi a primeira mulher a clinicar no país. Nao confundir com: um_fato envolvendo uma pessoa.
- um_fato: O assunto é um acontecimento, notícia, caso viral ou dado. Ex.: O vídeo viral do casamento cancelado no altar. Nao confundir com: uma_pessoa.

### gancho_fala_forma (um valor)
Vazio (null): permitido. nao_se_aplica: permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- pergunta: A primeira frase falada é uma pergunta. Ex.: Você já sentiu falta de alguém que nunca foi seu? Nao confundir com: afirmacao com tom de dúvida.
- afirmacao: A primeira frase é uma afirmação, tese ou constatação. Ex.: Ninguém esquece quem nunca explicou por que foi embora. Nao confundir com: confissao.
- ordem: Abre com imperativo dirigido a quem assiste. Ex.: Para de pedir desculpa por sentir. Nao confundir com: lista_prometida.
- cena: Abre descrevendo uma situação concreta, como quem começa uma história. Ex.: Sexta à noite, celular na mão, a mensagem visualizada e sem resposta. Nao confundir com: confissao.
- citacao: Abre com frase de outra pessoa, dita como citação. Ex.: Um poeta escreveu que amar é mudar a alma de casa. Nao confundir com: afirmacao própria.
- lista_prometida: Anuncia uma quantidade de itens que virão. Ex.: Três coisas que eu não faria no primeiro encontro. Nao confundir com: ordem.
- confissao: Abre revelando algo pessoal do próprio falante. Ex.: Eu passei dois anos fingindo que gostava do meu trabalho. Nao confundir com: cena contada em terceira pessoa.
- nenhum: Não há frase de abertura identificável: começa no meio ou é só música. Ex.: O corte pega a palestra já andando, sem início de frase. Nao confundir com: afirmacao fraca, que ainda é afirmação.

### mecanismo_de_atencao (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- polemica: Toma posição contra opinião comum ou contra alguém, para dividir quem assiste. Ex.: Terapia de casal salva menos casamentos do que dizem. Nao confundir com: indignacao.
- curiosidade: Abre uma lacuna de informação que só o resto do vídeo fecha. Ex.: Existe um motivo para você lembrar só das brigas. Nao confundir com: promessa.
- identificacao: Descreve algo que quem assiste reconhece em si. Ex.: Você que responde rápido para não parecer chateada. Nao confundir com: confissao do autor.
- promessa: Promete um ganho a quem ficar: aprender, resolver, saber. Ex.: Em um minuto você para de travar em entrevista. Nao confundir com: curiosidade.
- medo_ou_alerta: Avisa de um risco ou erro que quem assiste pode estar cometendo. Ex.: Esse hábito noturno está estragando seu sono. Nao confundir com: promessa.
- humor: Prende pelo riso. Ex.: A mãe que manda áudio de oito minutos para dizer ok. Nao confundir com: tom irônico em Reel sério.
- beleza_da_frase: Prende pela frase bem feita, poética ou memorável. Ex.: Tem gente que é casa, tem gente que é rodoviária. Nao confundir com: identificacao.
- indignacao: Prende pela revolta diante de injustiça ou absurdo. Ex.: Ela foi demitida por estar grávida, e ninguém achou estranho. Nao confundir com: polemica.
- fofura: Prende por bicho, criança ou cena terna. Ex.: O cachorro que espera a dona na porta da clínica. Nao confundir com: humor.
- carona_em_assunto_do_momento: Prende porque o assunto está em alta agora. Ex.: O que a final do reality diz sobre ciúme. Nao confundir com: atualidade como natureza.

### tom (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- acolhedor: Fala baixa e cuidadosa, que valida quem assiste. Ex.: Tudo bem não ter dado conta este mês. Nao confundir com: confessional.
- provocador: Cutuca, desafia, quer tirar do lugar. Ex.: Talvez o problema não seja o outro. Nao confundir com: bronca.
- didatico: Explica com calma e ordem, como aula. Ex.: Primeiro, o que é apego; depois, os tipos. Nao confundir com: acolhedor.
- confessional: Fala de si, da própria vida, em primeira pessoa. Ex.: Eu demorei a perceber que estava triste. Nao confundir com: acolhedor.
- ironico: Diz o contrário do que quer dizer, para criticar. Ex.: Claro, porque mulher feliz é a que nunca reclama. Nao confundir com: humor como natureza.
- indignado: Revolta declarada. Ex.: Isso é inaceitável e a gente precisa falar. Nao confundir com: bronca.
- lirico: Linguagem poética, imagens, ritmo. Ex.: Saudade é a casa vazia que ainda tem cheiro. Nao confundir com: confessional.
- bronca: Repreende quem assiste, de cima para baixo. Ex.: Para de reclamar e vai fazer. Nao confundir com: provocador.

### onde_mora_o_conteudo (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- fala: A ideia principal está no que é dito. Ex.: Tirando o som, não sobra nada do Reel. Nao confundir com: texto_na_tela com legenda da fala.
- texto_na_tela: A ideia está escrita na tela, além da fala ou sem ela. Ex.: Os cinco sinais aparecem escritos e a fala só comenta. Nao confundir com: legenda automática da fala.
- legenda: O texto do post traz o conteúdo que o vídeo só anuncia. Ex.: O vídeo é uma cena muda e a legenda explica tudo. Nao confundir com: legenda que só repete.
- video_alheio: O conteúdo está no clipe de outra pessoa. Ex.: Dois minutos de cena de filme e uma frase do dono. Nao confundir com: reacao com comentário longo.
- musica: A música carrega o sentido. Ex.: A letra cantada é a mensagem sobre imagens de viagem. Nao confundir com: trilha de fundo.

### validade_no_tempo (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- perene: Vale igual daqui a cinco anos. Ex.: Por que a culpa paralisa. Nao confundir com: de_epoca.
- de_epoca: Fala de um costume ou fase que dura anos, mas passa. Ex.: Namoro na era dos aplicativos. Nao confundir com: perecivel.
- perecivel: Depende de notícia ou viral que esfria em semanas. Ex.: A briga de ontem entre dois influenciadores. Nao confundir com: de_epoca.
- calendario: Volta todo ano numa data. Ex.: A tristeza que aparece no fim de ano. Nao confundir com: perene.

### alvo (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- crenca: O Reel ataca uma ideia ou crença, sem nomear quem a tem. Ex.: Desmonta a crença popular de que paixão dispensa esforço. Nao confundir com: grupo.
- grupo: Ataca ou critica um grupo de pessoas. Ex.: Os homens que se dizem desconstruídos e somem. Nao confundir com: crenca.
- pessoa_real_nomeada: Critica pessoa real identificada por nome ou imagem. Ex.: O cantor que disse aquilo no podcast. Nao confundir com: grupo.
- colega_de_profissao: Critica colegas da mesma área: outra abordagem, formação ou conduta. Ex.: Quem vende formação de analista em fim de semana. Nao confundir com: instituicao.
- instituicao: Critica conselho, governo, empresa, plataforma, escola. Ex.: O aplicativo que paga pouco por sessão. Nao confundir com: colega_de_profissao.

### risco (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- partidario: Toma partido em disputa eleitoral ou de partido. Ex.: Pede voto ou ataca um candidato. Nao confundir com: tema político sem lado.
- acusacao_a_pessoa_real: Acusa pessoa real identificável de crime, abuso ou má conduta. Ex.: Diz que um famoso é abusador. Nao confundir com: crítica de opinião.
- caso_clinico: Narra caso de paciente real, mesmo disfarçado. Caso típico inventado e declarado como tal não conta. Ex.: Atendi uma moça que descobriu a traição pelo relógio do marido. Nao confundir com: porta paciente genérica, sem história de alguém.
- tema_sensivel: Suicídio, automutilação, abuso, violência grave, transtorno alimentar. Ex.: Relato de tentativa de suicídio de um parente. Nao confundir com: tristeza ou ansiedade comuns.
- promessa_de_renda: Promete renda, agenda lotada ou faturamento a quem seguir o método. Ex.: Com isso você enche a agenda em trinta dias. Nao confundir com: relato de uso sem promessa.

### frase_citavel_atribuicao (um valor)
Vazio (null): permitido. nao_se_aplica: permitido.
- propria: A frase é do falante. Ex.: Dita como pensamento próprio, sem citar ninguém. Nao confundir com: cunhada_por_terceiro.
- de_autor: O falante atribui a frase a um autor nomeado. Ex.: Como dizia tal filósofa, e segue a frase. Nao confundir com: cunhada_por_terceiro.
- cunhada_por_terceiro: Frase de domínio comum ou de outro não nomeado, dita como se fosse própria ou como ditado. Ex.: Um ditado de avó repetido sem dizer de onde veio. Nao confundir com: propria.

### recurso (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- metafora_mae: Uma imagem ou objeto organiza o Reel inteiro. Ex.: O relacionamento como um vaso trincado, do começo ao fim. Nao confundir com: analogia.
- analogia: Comparação explícita de passagem: isto é como aquilo. Ex.: Ansiedade é como alarme de carro que dispara com vento. Nao confundir com: metafora_mae.
- anafora: Repete o mesmo começo de frase em série. Ex.: Tem dias que... tem dias que... tem dias que... Nao confundir com: lista.
- narradora_que_se_entrega: O narrador revela no fim que a história era dele. Ex.: Essa moça da história era eu, aos vinte anos. Nao confundir com: revelacao_tardia_do_autor.
- revelacao_tardia_do_autor: Só no fim se revela quem escreveu a frase ou obra citada. Ex.: E quem escreveu isso foi um adolescente de quinze anos. Nao confundir com: narradora_que_se_entrega.
- parodia_de_formato: Imita um formato conhecido (tutorial, telejornal, trend) para outro fim. Ex.: Um tutorial de maquiagem que vira aula sobre autoestima. Nao confundir com: encenacao.
- classico_em_giria: Conta obra ou ideia clássica em gíria de internet. Ex.: Édipo explicado como se fosse fofoca de grupo. Nao confundir com: parodia_de_formato.

### publico (um valor)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- leigo: Fala a qualquer pessoa, sem supor que é paciente, estudante ou colega. Ex.: Por que a gente lembra mais das críticas que dos elogios. Nao confundir com: paciente.
- paciente: Fala a quem faz ou vai fazer terapia, sobre o processo. Ex.: O que fazer quando dá vontade de largar a terapia. Nao confundir com: leigo.
- estudante: Fala a estudante de psicologia ou de formação clínica. Ex.: O que eu queria saber no primeiro estágio. Nao confundir com: psicologo_iniciante.
- psicologo_iniciante: Fala a quem começou a atender há pouco: primeiros pacientes, primeiro preço. Ex.: Quanto cobrar quando a agenda ainda está vazia. Nao confundir com: estudante.
- psicologo_estabelecido: Fala a quem já tem clínica andando: reajuste, sobrecarga, supervisão. Ex.: Como reajustar o valor de quem atende há anos. Nao confundir com: dono_de_clinica.
- dono_de_clinica: Fala a quem tem equipe, sala, contratos, outros profissionais. Ex.: Contrato com psicólogo que aluga horário na sua sala. Nao confundir com: psicologo_estabelecido.
- leitor_ou_cinefilo: Fala a quem gosta de livro, filme ou série, pela obra. Ex.: Para quem terminou a série e ficou com raiva do final. Nao confundir com: leigo.
- adolescente: Fala a adolescentes, com linguagem e situações deles. Ex.: Quando seus pais leem suas mensagens. Nao confundir com: leigo.
- misto: Fala ao mesmo tempo a colegas e a pacientes ou leigos, sem que um domine. Ex.: Ética do sigilo explicada para paciente e terapeuta juntos. Nao confundir com: leigo.

### pergunta_plantada (texto curto, ate 20 palavras)
Uma linha, em palavras da passada: o que a abertura faz a pessoa querer saber. Termina em ponto de interrogação.
Vazio (null): permitido. nao_se_aplica: permitido.
Modo complemento: campo omitido (ja esta na ficha livre).

### abordagens (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- psicanalise: Psicanálise sem escola nomeada, ou de Freud. Ex.: O sintoma como mensagem do inconsciente. Nao confundir com: psicanalise_lacaniana.
- psicanalise_lacaniana: Psicanálise com conceitos ou nome de Lacan. Ex.: O desejo é o desejo do Outro. Nao confundir com: psicanalise.
- psicanalise_outras_escolas: Winnicott, Klein, Ferenczi, Bion e outras escolas nomeadas. Ex.: A mãe suficientemente boa. Nao confundir com: psicanalise.
- psicologia_analitica: Jung e psicologia analítica. Ex.: A sombra e o arquétipo do herói. Nao confundir com: psicanalise.
- comportamental_e_cognitiva: Análise do comportamento, TCC, terapias contextuais. Ex.: Reforço e esquiva explicados no namoro. Nao confundir com: neurociencia_e_psiquiatria.
- neurociencia_e_psiquiatria: Cérebro, medicação, diagnóstico psiquiátrico como base. Ex.: O que a dopamina faz com o celular. Nao confundir com: comportamental_e_cognitiva.
- feminista: Psicologia, terapia ou teoria feminista como lente declarada. Ex.: A culpa materna como produto social. Nao confundir com: tema gênero sem lente declarada.
- filosofia: Filosofia como base: existencialismo, estoicismo, fenomenologia, política. Ex.: Camus e o absurdo da segunda-feira. Nao confundir com: humanista.
- esquizoanalise: Deleuze, Guattari e clínica esquizoanalítica. Ex.: O desejo como produção, não falta. Nao confundir com: psicanalise.
- outras_psicologias: Psicologia social, evolutiva, do esporte, humanista, teoria do apego e outras. Ex.: O apego ansioso explicado pela infância. Nao confundir com: comportamental_e_cognitiva.

## Bloco profissional

Cabe quando: publico em estudante, psicologo_iniciante, psicologo_estabelecido ou dono_de_clinica; ou publico misto com um pilar claro. Nunca por perfil.

### pilar (lista, no maximo 2, o mais forte primeiro)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- dinheiro: Preço, valor da sessão, renda, reajuste. Ex.: Quanto cobrar na primeira consulta. Nao confundir com: pagamento.
- pagamento: Como e quando se recebe: atraso, falta paga, calote, recibo ao paciente. Ex.: O paciente que paga sempre com uma semana de atraso. Nao confundir com: dinheiro.
- agenda: Horários, encaixe, faltas, desmarcação, lista de espera. Ex.: Quantos pacientes por dia sem se esgotar. Nao confundir com: desgaste.
- enquadre: Contrato terapêutico, frequência, duração, regras combinadas. Ex.: Combinar o que acontece com a sessão faltada. Nao confundir com: pagamento.
- registro: Prontuário, documentos, laudos, guarda de registros. Ex.: Por quanto tempo guardar o prontuário. Nao confundir com: etica_e_regra.
- fiscal: Imposto, nota fiscal, CNPJ, carnê-leão, contador. Ex.: Pessoa física ou jurídica para quem atende sozinha. Nao confundir com: dinheiro.
- captacao: Conseguir pacientes: divulgação, indicação, redes. Ex.: De onde vêm os primeiros pacientes. Nao confundir com: canal_de_trabalho.
- canal_de_trabalho: Onde se atende: plataforma, convênio, online, consultório, clínica social. Ex.: Vale a pena entrar num convênio no começo? Nao confundir com: captacao.
- carreira: Rumo profissional: especialização, formação, mudança de área. Ex.: Fazer pós antes ou depois de atender. Nao confundir com: estudante como estágio.
- desgaste: Cansaço, sobrecarga, solidão de quem atende. Ex.: O terapeuta que chega exausto na última sessão. Nao confundir com: agenda.
- etica_e_regra: Código de ética, sigilo, conselho, o que pode e não pode. Ex.: Pode atender amigo de paciente? Nao confundir com: registro.
- politica_da_profissao: Piso, regulamentação, disputa entre categorias, rumo da profissão. Ex.: Regulamentar a psicoterapia muda o quê. Nao confundir com: etica_e_regra.
- equipe: Contratar, dividir sala, sócios, supervisionados. Ex.: Como repassar valor a quem atende na sua clínica. Nao confundir com: dinheiro.

### prova (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- relato_proprio: O falante conta o que viveu na própria clínica. Ex.: Quando eu parei de aceitar pagamento atrasado. Nao confundir com: caso_tipico.
- numero: Conta, valor, porcentagem. Ex.: Com 20 sessões a 150, sobra quanto depois do imposto. Nao confundir com: estudo_citado.
- noticia_ou_norma: Resolução, lei, notícia. Ex.: A resolução sobre atendimento online diz que... Nao confundir com: autoridade_de_terceiro.
- estudo_citado: Pesquisa nomeada. Ex.: Um levantamento com psicólogos sobre renda. Nao confundir com: numero.
- demonstracao_de_tela: Mostra sistema, planilha ou documento na tela. Ex.: A tela do sistema de agenda sendo preenchida. Nao confundir com: numero.
- caso_tipico: Situação típica inventada, sem paciente real. Ex.: Imagine uma paciente que desmarca toda segunda. Nao confundir com: relato_proprio.
- autoridade_de_terceiro: Apoia-se em nome conhecido da área. Ex.: Como um grande supervisor dizia sobre honorário. Nao confundir com: noticia_ou_norma.

### oferta (lista, no maximo 2, o mais forte primeiro)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- nenhuma: Nada é oferecido. Ex.: Reflexão sobre honorário sem link. Nao confundir com: evento_gratuito.
- curso: Curso pago. Ex.: Curso de precificação para psicólogos. Nao confundir com: pos_graduacao.
- mentoria_ou_supervisao: Mentoria, supervisão ou consultoria. Ex.: Supervisão em grupo, vagas abertas. Nao confundir com: curso.
- pos_graduacao: Pós, especialização, formação longa. Ex.: Especialização em clínica de casal. Nao confundir com: curso.
- ebook_ou_manual: Material escrito, gratuito ou pago. Ex.: Guia de contrato terapêutico em PDF. Nao confundir com: planilha.
- evento_gratuito: Live, aula aberta, congresso gratuito. Ex.: Aula aberta na quinta. Nao confundir com: curso.
- sistema_de_gestao: Software de agenda, prontuário ou cobrança. Ex.: O sistema que manda lembrete ao paciente. Nao confundir com: planilha.
- contabilidade: Serviço contábil para psicólogos. Ex.: Contador que cuida do carnê-leão. Nao confundir com: sistema_de_gestao.
- planilha: Planilha pronta. Ex.: Planilha de fluxo de caixa da clínica. Nao confundir com: ebook_ou_manual.
- comunidade_ou_clube: Grupo pago, assinatura, clube. Ex.: Clube mensal de psicólogos empreendedores. Nao confundir com: mentoria_ou_supervisao.
- cupom_de_terceiro: Desconto de marca parceira. Ex.: Cupom no sistema de prontuário. Nao confundir com: sistema_de_gestao.

### chamada (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- comente_a_palavra: Pede para comentar uma palavra e receber algo. Ex.: Comenta AGENDA que eu te mando. Nao confundir com: link_na_bio.
- link_na_bio: Manda para o link do perfil. Ex.: Inscrição no link da bio. Nao confundir com: lista_de_espera.
- lista_de_espera: Pede para entrar em lista antes de abrir vagas. Ex.: Entra na lista para saber primeiro. Nao confundir com: link_na_bio.

### e_publi (um valor)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- sim: Há anúncio pago de terceiro. Ex.: Parceria paga marcada na legenda. Nao confundir com: oferta própria.
- nao: Não há anúncio pago de terceiro. Ex.: Só o curso do próprio autor. Nao confundir com: sim.

### publi_de_quem (texto curto, ate 6 palavras)
Vazio (null): permitido. nao_se_aplica: permitido.

### disputa (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- valor_social: Cobrar menos para dar acesso, sim ou não. Ex.: Valor social desvaloriza a categoria? Nao confundir com: plataforma_e_convenio.
- plataforma_e_convenio: Atender por plataforma ou convênio vale a pena? Ex.: O aplicativo explora ou abre portas? Nao confundir com: valor_social.
- agenda_lotada_como_meta: Encher a agenda é o objetivo certo? Ex.: Agenda cheia não é sinônimo de sucesso. Nao confundir com: psicologo_influenciador.
- psicologo_influenciador: Psicólogo deve ou não produzir conteúdo e se expor. Ex.: Terapeuta dançando em vídeo perde autoridade? Nao confundir com: agenda_lotada_como_meta.
- neutralidade: O psicólogo deve se posicionar em público? Ex.: Ficar calado na eleição também é posição. Nao confundir com: regulamentar_a_psicoterapia.
- regulamentar_a_psicoterapia: Quem pode fazer psicoterapia; regulamentação. Ex.: Coach pode chamar o que faz de terapia? Nao confundir com: formacao_aligeirada.
- gravar_sessao: Gravar ou usar sessões e pacientes em conteúdo. Ex.: Mostrar trecho de atendimento com autorização vale? Nao confundir com: neutralidade.
- formacao_aligeirada: Formação rápida ou online basta para clinicar? Ex.: Analista formado num curso de seis meses. Nao confundir com: regulamentar_a_psicoterapia.

## Bloco obra_assunto

Cabe quando: assunto_tipo uma_obra, ou natureza obra. Obra só citada como exemplo não abre o bloco.

### obra (texto curto, ate 12 palavras)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).

### autor (texto curto, ate 8 palavras)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).

### obra_tipo (um valor)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
- livro: Romance, conto, ensaio, não ficção. Ex.: Um romance de formação. Nao confundir com: poesia.
- poesia: Poema ou livro de poemas. Ex.: Um soneto lido inteiro. Nao confundir com: livro.
- filme: Longa ou curta. Ex.: Um drama de tribunal. Nao confundir com: serie.
- serie: Série ou minissérie, inclusive reality. Ex.: Uma série médica. Nao confundir com: filme.
- animacao_ou_quadrinho: Anime, desenho, mangá, HQ. Ex.: Um anime de ninjas. Nao confundir com: serie.
- musica: Canção ou álbum. Ex.: Uma música dos anos 80. Nao confundir com: poesia.
- jogo: Videogame ou jogo de mesa. Ex.: Um jogo de mundo aberto. Nao confundir com: filme.
- arte_visual: Pintura, foto, escultura. Ex.: Um quadro renascentista. Nao confundir com: mito_ou_texto_antigo.
- mito_ou_texto_antigo: Mito, epopeia, texto sagrado ou clássico antigo. Ex.: Uma tragédia grega. Nao confundir com: livro.

### forma_de_falar (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- indicacao: Recomenda, com pouco detalhe. Ex.: Leia este, você vai gostar. Nao confundir com: resenha.
- resenha: Avalia a obra, com opinião e motivos. Ex.: O meio é lento, mas o final compensa. Nao confundir com: indicacao.
- leitura_de_trecho: Lê ou mostra trecho e comenta. Ex.: Ela lê o primeiro parágrafo e para. Nao confundir com: resenha.
- analise_de_personagem: Lê um personagem ou cena por dentro. Ex.: Por que a vilã age assim. Nao confundir com: resenha.
- lista_de_obras: Várias obras numa peça. Ex.: Cinco livros para o verão. Nao confundir com: indicacao.
- reacao: Reação emocional à obra, mais que avaliação. Ex.: Terminei e chorei no ônibus. Nao confundir com: resenha.

### personagem (texto curto, ate 6 palavras)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).

### tema_humano (texto curto, ate 8 palavras)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).

### situacao_do_leitor (texto curto, ate 12 palavras)
Vazio (null): permitido. nao_se_aplica: nao permitido.

### pergunta_de_debate (texto curto, ate 15 palavras)
Vazio (null): permitido. nao_se_aplica: nao permitido.

### trecho_citado (um valor)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
- sim: Lê ou mostra trecho da obra. Ex.: A página aparece na tela. Nao confundir com: cena_citada.
- nao: Nenhum trecho. Ex.: Só comenta. Nao confundir com: sim.

### cena_citada (um valor)
Vazio (null): nao permitido. nao_se_aplica: nao permitido.
- sim: Mostra ou descreve uma cena específica. Ex.: A cena do jantar em família. Nao confundir com: trecho_citado.
- nao: Fala da obra em geral. Ex.: Comenta o enredo sem cena. Nao confundir com: sim.


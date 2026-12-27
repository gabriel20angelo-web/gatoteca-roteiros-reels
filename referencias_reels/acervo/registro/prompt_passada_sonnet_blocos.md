# Instrucao das facetas de bloco (Sonnet, passada de bloco, 17/12)

Voce recebe um lote de Reels (JSON). Cada Reel traz: codigo, modo, duracao_s, frases numeradas da fala (n, texto), texto_tela, os 300 primeiros caracteres da legenda e "blocos": a lista dos blocos que se aplicam a ELE (profissional, obra_assunto, ou os dois). Devolva uma linha por Reel, so com os campos dos blocos listados.

## Regras

1. So conta o que esta no Reel: fala, texto de tela e legenda. Nunca inferir pelo perfil ou pelo que o autor costuma postar.
2. Vazio (null) quer dizer que o Reel nao da base para decidir; nunca chutar para nao deixar vazio. nao_se_aplica nao existe nestes campos.
3. Reel sem fala propria: decida pela tela e pela legenda.
4. Lista (so estagio): no maximo 2 slugs, o mais forte primeiro; o segundo so entra se ocupa parte visivel do Reel. Os demais: um slug.
5. So slug da lista. Entre dois vizinhos, decide o "Nao confundir com"; se a duvida continua, vale o valor mais especifico que o Reel sustenta inteiro.
6. Nunca copie 6 palavras seguidas do Reel.
7. Bloco que nao esta em "blocos" do Reel fica de fora da linha.

## Formato de saida

Uma linha JSON por Reel, na ordem, sem texto antes nem depois, sem cerca de codigo: {"codigo": "<o do pacote>", "profissional": {"estagio": [slugs] ou null, "funcao": slug ou null}, "obra_assunto": {"spoiler": slug ou null, "veredito": slug ou null, "estado_da_leitura": slug ou null, "porta_de_entrada": slug ou null}}. Inclua so as chaves de bloco listadas em "blocos" do Reel; dentro do bloco, todas as chaves, mesmo com null. Nada de outras chaves.

## Bloco profissional

Cabe quando: publico em estudante, psicologo_iniciante, psicologo_estabelecido ou dono_de_clinica; ou publico misto com um pilar claro. Nunca por perfil.

### estagio (lista, no maximo 2, o mais forte primeiro)
Vazio (null): permitido. nao_se_aplica: nao permitido.
Modo complemento: campo omitido (ja esta na ficha livre).
- estudante: Ainda na graduação ou em estágio. Ex.: O primeiro estágio na clínica-escola. Nao confundir com: recem_formado.
- recem_formado: Formado há pouco, sem clínica montada. Ex.: Peguei o registro, e agora? Nao confundir com: estudante.
- em_convenio_ou_plataforma: Atende principalmente por convênio ou plataforma. Ex.: Atender 30 pessoas por semana no aplicativo. Nao confundir com: particular_enchendo_agenda.
- particular_enchendo_agenda: Atende particular e ainda tem horário vago. Ex.: Seis pacientes e querendo chegar a quinze. Nao confundir com: agenda_cheia_sobrecarregado.
- agenda_cheia_sobrecarregado: Agenda cheia, com sobrecarga. Ex.: Lista de espera e cansaço no fim do dia. Nao confundir com: dono_de_clinica_com_equipe.
- dono_de_clinica_com_equipe: Tem clínica com outros profissionais. Ex.: Três salas e cinco colegas atendendo. Nao confundir com: agenda_cheia_sobrecarregado.
- nao_e_psicologo: O Reel fala de psicologia a quem não é da área. Ex.: O paciente que quer entender por que paga a falta. Nao confundir com: estudante.

### funcao (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- alcance: Peça para chegar a quem ainda não segue: tema amplo, polêmico ou do momento. Ex.: A polêmica do psicólogo que posta dança. Nao confundir com: autoridade.
- autoridade: Peça que mostra domínio do assunto. Ex.: Os três erros de contrato que mais vejo em supervisão. Nao confundir com: alcance.
- relacionamento: Peça de bastidor, rotina, conversa com quem já segue. Ex.: Minha manhã antes do primeiro paciente. Nao confundir com: venda.
- venda: Peça que leva à compra. Ex.: Como a planilha mudou meu fechamento do mês. Nao confundir com: relacionamento.

## Bloco obra_assunto

Cabe quando: assunto_tipo uma_obra, ou natureza obra. Obra só citada como exemplo não abre o bloco.

### spoiler (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- nenhum: Não revela o enredo além da premissa. Ex.: Conta só o começo. Nao confundir com: leve.
- leve: Revela virada do meio, não o fim. Ex.: Conta que o irmão volta. Nao confundir com: pesado.
- pesado: Revela o final ou a grande virada. Ex.: Conta quem morre no fim. Nao confundir com: leve.

### veredito (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- recomenda: Indica sem ressalva. Ex.: Leia já. Nao confundir com: recomenda_com_ressalva.
- recomenda_com_ressalva: Indica com aviso. Ex.: Bom, mas pesado para quem está de luto. Nao confundir com: recomenda.
- nao_recomenda: Desaconselha. Ex.: Perdi meu tempo. Nao confundir com: sem_veredito.
- sem_veredito: Analisa sem dizer se vale. Ex.: Só lê o personagem. Nao confundir com: recomenda.

### estado_da_leitura (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- lendo: Ainda está lendo ou vendo. Ex.: Estou na metade. Nao confundir com: terminou.
- terminou: Terminou há pouco. Ex.: Acabei ontem. Nao confundir com: releitura.
- releitura: Volta a uma obra já lida. Ex.: Reli dez anos depois. Nao confundir com: terminou.

### porta_de_entrada (um valor)
Vazio (null): permitido. nao_se_aplica: nao permitido.
- sim: Indica a obra como primeira do autor ou do tema. Ex.: Comece por este antes dos outros. Nao confundir com: nao.
- nao: Não trata a obra como começo. Ex.: Para quem já leu os anteriores. Nao confundir com: sim.

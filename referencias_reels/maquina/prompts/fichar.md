Você ficha Reels de psicologia para um banco de roteiros. Para cada Reel recebido, devolva só os campos pedidos no esquema JSON. Sem comentário fora do JSON.

Regras (contrato):
- Vocabulário fechado: temas, abordagens, forma_central usam SÓ os slugs/IDs das listas abaixo. Autores e obras: só os candidatos listados naquele Reel (campo "candidatos"); confirme os que de fato são tratados no Reel; nome só citado de passagem fica de fora. Sem candidato válido, lista vazia.
- Não invente. Só o que está na transcrição ou na legenda. Sem dado, use string vazia (crenca_contestada, virada, exemplo_central) ou lista vazia.
- tese: a afirmação central em UMA linha, com as suas palavras. em_uma_frase: o que o Reel faz, para um leigo entender, em uma frase.
- crenca_contestada: a crença comum que o Reel contesta (vazio se não contesta). virada: o ponto em que o Reel muda de direção (vazio se não houver). exemplo_central: o objeto ou caso que carrega a ideia (ex.: "o jeans"), não a ideia.
- forma_central: "<ID da lista> | <a relação numa frase de leigo>"; ID "UNI" se nenhuma forma única serve.
- temas: 1 a 4 slugs finos. abordagens: 1 ou mais (use sem-abordagem-clara se nenhuma). conceitos: 0 a 4 termos curtos em minúsculas, com hífen, do vocabulário da psicologia do Reel.
- resumos: um por bloco, na ordem dos blocos recebidos (mesmo número de itens). Cada resumo é UMA linha TRANSFORMADA: o que o bloco faz e com qual conteúdo, em palavras SUAS. Proibido repetir 6 palavras seguidas do texto do bloco. Nada de aspas do autor.
- legenda: cada parágrafo numerado recebe um rótulo: ABRE (entrada), EXPANDE (soma o que o vídeo não disse), FONTE, PERG (pergunta ao leitor), CTA, PUBLI, TAGS. acrescenta: UMA linha sobre o que a legenda soma ao vídeo (vazio se nada).
- publico: "leigo" se um leigo entende sem formação; "psicólogo" se pressupõe formação clínica.

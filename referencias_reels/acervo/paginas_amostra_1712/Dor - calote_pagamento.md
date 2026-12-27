---
tipo: dor
gerada_por: gerar_paginas.py
id: calote_pagamento
tipo_da_linha: dor
estado: r2
reels: 2
perfis: 1
---
# Calote e pagamento

## Quem sente
psicologo_solo

## Cobertura
- Estado: r2 (data 2026-12-14); Reels: 2; perfis: 1; fontes: acervo.
- Regra de busca: `calote\w*|inadimpl\w+|paciente (nao )?(pagou|paga|deve)\b|enviou o pagamento|pagamento antecipad\w+|nao (me )?pagou`
- Contexto: contexto clinico >= 3 palavras ou marcador de colega; so a fala; 1 frase por Reel; repostagem fora

## Frases em Reels (uma por Reel)
- `DMvIS1ixu5L` (leticiabelop; termo: paciente deve; origem: regra): Ele não tem como garantir que...
- `DQmafQKDVEZ` (leticiabelop; termo: enviou o pagamento; origem: r2): só marcar com o paciente depois...

## Estagio e funcao de quem fala (Reels das frases)
- Estagio: sem registro
- Funcao: relacionamento (1)

## Reels com mais views_z
- `DMvIS1ixu5L` (leticiabelop, 166.533 views, views_z 5,51): O vídeo analisa uma cena da série Eu Nunca para apontar erros éticos da terapeuta fictícia e mostrar como a condução clínica deveria ocorrer.
- `DQmafQKDVEZ` (leticiabelop, 10.151 views, views_z -0,12): Uma psicóloga clínica lista cinco regras inegociáveis que adota na rotina de trabalho online em casa para evitar sobrecarga e atender melhor.

Lastro: acervo\lastro\gestao-clinica\dores.jsonl. Ligacao com polo, discussao e 'o que ninguem disse' nao existe nos dados.

Ressalva: views dependem de impulsionamento e de data; leitura de tendencia, nao de causa. Pagina gerada por script, refeita a cada rodada; nao editar a mao.

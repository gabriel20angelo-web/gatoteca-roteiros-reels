---
tipo: dor
gerada_por: gerar_paginas.py
id: paciente_que_some
tipo_da_linha: dor
estado: r2_sem_palavras
reels: 0
perfis: 0
---
# Paciente que some

## Quem sente
psicologo_solo, dono_de_clinica_com_equipe

## Cobertura
- Estado: r2_sem_palavras (data 2026-12-14); Reels: 0; perfis: 0; fontes: sem dado.
- Regra de busca: `paciente (que )?(some\b|sumiu|desaparec\w+|abandon\w+)|sumiu (da terapia|sem avisar|sem dar)|parou de (vir|responder)`
- Contexto: contexto clinico >= 3 palavras ou marcador de colega; so a fala; 1 frase por Reel; repostagem fora

## Frases em Reels (uma por Reel)
Sem frases no acervo para esta dor (provisorio: a regra ainda nao achou fala).

Lastro: acervo\lastro\gestao-clinica\dores.jsonl. Ligacao com polo, discussao e 'o que ninguem disse' nao existe nos dados.

Ressalva: views dependem de impulsionamento e de data; leitura de tendencia, nao de causa. Pagina gerada por script, refeita a cada rodada; nao editar a mao.

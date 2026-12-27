# Moldes de roteiro dos Reels de referência

Gerado por `agregar.py` a partir de 419 Reels anotados (anotados_01.jsonl, anotados_02.jsonl, anotados_03.jsonl, anotados_04.jsonl, anotados_amostra.jsonl, anotados_lote_05.jsonl, anotados_lote_06.jsonl).
Nota: razão = desempenho dentro do próprio perfil (views ÷ mediana do perfil); alcance = o quanto passou da própria base (views ÷ seguidores).
Perfil pequeno com alcance alto vale mais; perfil gigante também vale, mas passar da base é mais fácil.
Só tabelas, sem conclusões. Views brutas misturam perfis de tamanhos muito diferentes; a "razão" (views ÷ mediana do perfil) compara cada Reel com o próprio perfil.
Toda linha com menos de 5 Reels leva "(amostra pequena)": não serve para conclusão sozinha.


## Perfis

| perfil | seguidores | Reels anotados | mediana de views | blocos por Reel (mediana) |
|---|---|---|---|---|
| @rafaelcenson | 192000 | 91 | 15.512 | 6 |
| @felipetelespsi | 24000 | 98 | 8.932 | 5 |
| @psimyrelaferracini | 55000 | 84 | 23.329 | 4 |
| @nataliadadaltopsi | 457000 | 58 | 42.485 | 5 |
| @psicologa.estefanieribeiro | 55000 | 39 | 22.714 | 6 |
| @nathsalgadopsi | 28000 | 23 | 11.989 | 5 |
| @byrebeccalopez_ | 271 | 15 | 1.926 | 4 |
| @_edfran | 2406 | 11 | 2.763 | 6 |

## Frequência, duração e posição de cada bloco

Duração estimada pela fração de palavras × duração do vídeo. Posição = início do bloco em % do vídeo.

| bloco | nome | função | registro | ocorrências | Reels com o bloco | % dos Reels | duração (s, mediana) | duração (% do vídeo, mediana) | posição de início (mediana) | mediana de views dos Reels com o bloco | razão (mediana) | alcance (mediana) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MEC | mecanismo (como e por quê) | explicar | didático | 268 | 219 | 52% | 21.6 | 23% | 30% | 14.460 | 0.96 |
| SINT | frase-síntese | fechar | argumentativo | 189 | 183 | 44% | 9.9 | 12% | 86% | 14.682 | 1.00 |
| ITEM | item de enumeração | explicar | didático | 156 | 41 | 10% | 16.6 | 15% | 41% | 30.764 | 1.15 |
| ARG | argumento ou posição | provar | argumentativo | 153 | 119 | 28% | 22.7 | 22% | 45% | 14.564 | 1.02 |
| TESE | tese ou afirmação forte | prender | argumentativo | 143 | 142 | 34% | 7.2 | 11% | 0% | 20.095 | 1.00 |
| PERG | pergunta-gancho | prender | didático | 113 | 112 | 27% | 5.5 | 7% | 0% | 18.398 | 1.12 |
| APLIC | aplicação prática | aplicar | didático | 96 | 90 | 21% | 14.9 | 18% | 67% | 22.623 | 1.09 |
| CTA | chamada para ação | fechar | comercial | 95 | 91 | 22% | 6.1 | 8% | 91% | 32.368 | 1.00 |
| EXEM | exemplo ilustrativo | explicar | didático | 94 | 76 | 18% | 21.7 | 21% | 34% | 9.814 | 0.92 |
| VIRA | virada ou revelação | virar | argumentativo | 92 | 87 | 21% | 12.7 | 15% | 47% | 32.776 | 1.27 |
| PROM | promessa ou anúncio | situar | didático | 90 | 86 | 21% | 7.3 | 6% | 0% | 12.266 | 1.00 |
| PONTE | ponte para a lição | virar | didático | 83 | 77 | 18% | 15.8 | 13% | 63% | 18.802 | 1.38 |
| CASO | caso real ou enredo | provar | narrativo | 78 | 52 | 12% | 30.2 | 21% | 21% | 13.922 | 1.08 |
| CIT | citação ou ideia de autor | provar | argumentativo | 71 | 60 | 14% | 15.0 | 14% | 16% | 14.004 | 1.10 |
| RELATO | história pessoal | situar | narrativo | 66 | 37 | 9% | 41.4 | 18% | 21% | 9.877 | 0.77 |
| RESS | ressalva | explicar | argumentativo | 64 | 62 | 15% | 12.6 | 14% | 58% | 24.910 | 1.18 |
| CONC | conceito nomeado | explicar | didático | 63 | 57 | 14% | 13.3 | 11% | 27% | 20.119 | 1.27 |
| CENA | cena de identificação | prender | emocional | 60 | 58 | 14% | 15.8 | 21% | 9% | 12.544 | 0.99 |
| ANAL | analogia ou parábola | explicar | narrativo | 39 | 37 | 9% | 20.5 | 24% | 12% | 11.390 | 0.93 |
| DIST | distinção entre parecidos | explicar | didático | 37 | 34 | 8% | 17.7 | 17% | 42% | 23.620 | 1.16 |
| DADO | dado ou pesquisa | provar | argumentativo | 32 | 27 | 6% | 13.5 | 12% | 35% | 59.110 | 2.53 |
| REFL | pergunta de reflexão | fechar | emocional | 32 | 32 | 8% | 6.5 | 8% | 91% | 20.213 | 1.18 |
| PUBLI | anúncio de produto | vender | comercial | 31 | 27 | 6% | 20.9 | 19% | 72% | 9.649 | 0.94 |
| CREN | crença comum enunciada | situar | argumentativo | 30 | 30 | 7% | 12.2 | 17% | 6% | 31.456 | 1.07 |
| VALID | validação ou acolhimento | acolher | emocional | 25 | 25 | 6% | 13.1 | 23% | 58% | 17.848 | 1.04 |
| MOSTRA | material na tela | situar | narrativo | 23 | 21 | 5% | 12.8 | 11% | 0% | 25.244 | 1.19 |
| ENCEN | encenação ou voz de personagem | prender | narrativo | 15 | 14 | 3% | 25.3 | 23% | 11% | 34.136 | 2.13 |
| PERS | personagem-tipo inventado | situar | narrativo | 13 | 12 | 3% | 33.5 | 19% | 2% | 333.561 | 21.50 |
| OBJ | objeção do leigo | virar | argumentativo | 11 | 11 | 3% | 15.2 | 11% | 46% | 26.332 | 2.95 |
| PIADA | piada ou ironia | prender | humorístico | 4 | 4 (amostra pequena) | 1% | 4.8 | 3% | 97% | 29.010 | 1.87 |

## Pares mais comuns (bloco > bloco seguinte)

| par | vezes |
|---|---|
| TESE > MEC | 60 |
| MEC > SINT | 37 |
| ARG > SINT | 28 |
| MEC > EXEM | 27 |
| MEC > APLIC | 25 |
| PROM > ITEM | 25 |
| RESS > SINT | 25 |
| MEC > ARG | 24 |
| MEC > VIRA | 23 |
| PERG > MEC | 22 |
| SINT > CTA | 20 |
| EXEM > MEC | 19 |
| ANAL > PONTE | 18 |
| ITEM > CTA | 17 |
| CENA > MEC | 17 |
| VIRA > SINT | 16 |
| CREN > VIRA | 16 |
| CONC > MEC | 16 |
| CASO > MEC | 15 |
| MEC > RESS | 15 |
| APLIC > SINT | 14 |
| ARG > RESS | 14 |
| PERG > CASO | 13 |
| ARG > APLIC | 13 |
| EXEM > SINT | 13 |
| TESE > CENA | 13 |
| CIT > MEC | 13 |
| PONTE > SINT | 12 |
| MEC > DIST | 12 |
| PUBLI > CTA | 12 |

## Primeiro bloco

| padrão | n | mediana de views | mediana da razão (views ÷ mediana do perfil) | mediana do alcance (views ÷ seguidores) | perfis |
|---|---|---|---|---|---|
| TESE | 119 | 20.095 | 1.00 | 0.34 | 8 |
| PERG | 97 | 18.398 | 1.11 | 0.25 | 8 |
| PROM | 56 | 11.353 | 0.87 | 0.25 | 6 |
| CENA | 24 | 16.521 | 1.17 | 0.47 | 7 |
| CIT | 24 | 16.088 | 1.03 | 0.43 | 7 |
| MOSTRA | 15 | 37.946 | 1.23 | 0.19 | 4 |
| RELATO | 15 | 13.201 | 0.87 | 0.19 | 6 |
| MEC | 13 | 8.341 | 0.86 | 0.33 | 4 |
| CREN | 11 | 17.837 | 0.92 | 0.31 | 6 |
| ANAL | 10 | 33.472 | 0.79 | 0.12 | 4 |
| ARG | 7 | 21.743 | 0.96 | 0.22 | 4 |
| CASO | 7 | 13.184 | 1.35 | 0.50 | 2 |
| CONC | 5 | 20.119 | 1.00 | 0.43 | 4 |
| ENCEN | 5 | 81.796 | 5.27 | 0.43 | 2 |
| EXEM | 5 | 9.404 | 1.05 | 0.39 | 1 |
| APLIC | 2 (amostra pequena) | 39.818 | 1.71 | 0.72 | 2 |
| DIST | 2 (amostra pequena) | 44.066 | 1.04 | 0.10 | 1 |
| DADO | 1 (amostra pequena) | 2.395 | 0.87 | 1.00 | 1 |
| OBJ | 1 (amostra pequena) | 26.332 | 2.95 | 1.10 | 1 |

Padrões com menos de 1 Reels (fora da tabela): 0.

## Abertura de 2 blocos

| padrão | n | mediana de views | mediana da razão (views ÷ mediana do perfil) | mediana do alcance (views ÷ seguidores) | perfis |
|---|---|---|---|---|---|
| TESE > MEC | 49 | 15.512 | 1.00 | 0.25 | 8 |
| PROM > ITEM | 17 | 30.964 | 1.01 | 0.18 | 6 |
| PERG > MEC | 16 | 8.724 | 0.70 | 0.27 | 4 |
| PERG > CASO | 13 | 6.319 | 0.71 | 0.26 | 4 |
| TESE > ARG | 12 | 12.144 | 0.53 | 0.05 | 5 |
| TESE > CENA | 12 | 6.040 | 0.81 | 0.40 | 6 |
| PERG > ARG | 9 | 11.965 | 1.02 | 0.38 | 5 |
| PERG > PERS | 9 | 100.257 | 6.46 | 0.52 | 1 |
| PERG > PROM | 9 | 18.398 | 1.07 | 0.12 | 5 |
| CENA > MEC | 8 | 11.278 | 0.64 | 0.14 | 5 |
| PERG > TESE | 8 | 26.617 | 1.15 | 0.09 | 4 |
| PROM > PUBLI | 7 | 4.212 | 0.47 | 0.18 | 1 |
| TESE > CREN | 7 | 125.124 | 2.95 | 0.36 | 3 |
| ANAL > PONTE | 5 | 9.315 | 0.60 | 0.09 | 3 |
| CIT | 5 | 42.956 | 1.84 | 0.78 | 2 |
| CREN > VIRA | 5 | 14.246 | 0.88 | 0.08 | 4 |
| PERG > CENA | 5 | 12.386 | 1.22 | 3.00 | 4 |
| PROM > MEC | 5 | 3.650 | 0.16 | 0.07 | 3 |
| TESE > RELATO | 5 | 42.287 | 1.00 | 0.27 | 4 |
| ANAL > VIRA | 4 (amostra pequena) | 52.038 | 1.22 | 0.11 | 1 |
| CASO > MEC | 4 (amostra pequena) | 11.824 | 0.95 | 0.36 | 2 |
| CENA > CONC | 4 (amostra pequena) | 9.850 | 1.10 | 1.76 | 4 |
| CIT > MEC | 4 (amostra pequena) | 6.382 | 0.50 | 0.19 | 3 |
| CIT > PONTE | 4 (amostra pequena) | 24.006 | 1.71 | 0.73 | 3 |
| PERG > CREN | 4 (amostra pequena) | 19.294 | 0.83 | 0.31 | 2 |
| PERG > DADO | 4 (amostra pequena) | 29.048 | 1.25 | 0.34 | 2 |
| PERG > ITEM | 4 (amostra pequena) | 48.504 | 1.15 | 0.12 | 2 |
| PROM > ANAL | 4 (amostra pequena) | 12.190 | 1.23 | 0.46 | 2 |
| PROM > CIT | 4 (amostra pequena) | 7.758 | 0.87 | 0.25 | 3 |
| PROM > RELATO | 4 (amostra pequena) | 6.658 | 0.50 | 0.19 | 3 |
| RELATO > RELATO | 4 (amostra pequena) | 16.024 | 1.03 | 0.09 | 2 |
| TESE > EXEM | 4 (amostra pequena) | 15.538 | 0.95 | 0.42 | 3 |
| CENA > VIRA | 3 (amostra pequena) | 12.579 | 0.63 | 0.05 | 3 |
| CIT > CENA | 3 (amostra pequena) | 3.056 | 1.59 | 4.16 | 3 |
| CREN > PERG | 3 (amostra pequena) | 84.569 | 5.45 | 1.86 | 3 |
| MOSTRA > MEC | 3 (amostra pequena) | 2.829 | 0.32 | 0.12 | 2 |
| PROM > CASO | 3 (amostra pequena) | 6.053 | 0.68 | 0.25 | 1 |
| PROM > MOSTRA | 3 (amostra pequena) | 10.229 | 1.15 | 0.43 | 1 |
| TESE > CASO | 3 (amostra pequena) | 40.064 | 2.37 | 0.34 | 3 |
| TESE > CIT | 3 (amostra pequena) | 11.989 | 1.00 | 0.43 | 2 |
| TESE > PERS | 3 (amostra pequena) | 1.347.749 | 86.88 | 7.02 | 1 |
| TESE > PROM | 3 (amostra pequena) | 10.705 | 0.47 | 0.19 | 3 |
| TESE > RESS | 3 (amostra pequena) | 26.105 | 1.12 | 0.47 | 2 |
| ARG > ARG | 2 (amostra pequena) | 16.929 | 0.75 | 0.31 | 1 |
| ARG > EXEM | 2 (amostra pequena) | 23.376 | 1.61 | 0.20 | 2 |
| CENA > ARG | 2 (amostra pequena) | 14.204 | 1.08 | 3.79 | 2 |
| CENA > TESE | 2 (amostra pequena) | 38.110 | 3.34 | 1.27 | 2 |
| CIT > ARG | 2 (amostra pequena) | 34.242 | 1.74 | 0.74 | 2 |
| CONC > EXEM | 2 (amostra pequena) | 20.140 | 1.57 | 0.60 | 2 |
| ENCEN > VIRA | 2 (amostra pequena) | 244.614 | 5.76 | 0.54 | 1 |
| EXEM > MEC | 2 (amostra pequena) | 14.312 | 1.60 | 0.60 | 1 |
| MEC > CONC | 2 (amostra pequena) | 57.606 | 6.45 | 2.40 | 1 |
| MEC > EXEM | 2 (amostra pequena) | 11.040 | 1.24 | 0.46 | 1 |
| MEC > MEC | 2 (amostra pequena) | 4.648 | 0.52 | 0.19 | 1 |
| MEC > VIRA | 2 (amostra pequena) | 5.256 | 0.47 | 0.40 | 2 |
| MOSTRA > ARG | 2 (amostra pequena) | 30.927 | 0.93 | 0.08 | 2 |
| MOSTRA > RELATO | 2 (amostra pequena) | 21.278 | 1.09 | 0.44 | 2 |
| MOSTRA > TESE | 2 (amostra pequena) | 374.984 | 24.17 | 1.95 | 1 |
| PERG > ANAL | 2 (amostra pequena) | 10.869 | 0.70 | 0.06 | 1 |
| PERG > CIT | 2 (amostra pequena) | 10.478 | 1.31 | 0.96 | 2 |
| PERG > CONC | 2 (amostra pequena) | 1.136.786 | 73.41 | 6.02 | 2 |
| PERG > DIST | 2 (amostra pequena) | 36.384 | 1.68 | 0.45 | 2 |
| PERG > ENCEN | 2 (amostra pequena) | 17.695 | 1.14 | 0.09 | 1 |
| PERG > RESS | 2 (amostra pequena) | 5.842 | 0.95 | 2.85 | 2 |
| PROM > CONC | 2 (amostra pequena) | 6.362 | 0.70 | 0.26 | 2 |
| PROM > EXEM | 2 (amostra pequena) | 40.284 | 4.35 | 1.55 | 2 |
| PROM > TESE | 2 (amostra pequena) | 10.136 | 0.99 | 0.37 | 2 |
| RELATO > MEC | 2 (amostra pequena) | 4.986 | 0.56 | 0.21 | 1 |
| RELATO > PONTE | 2 (amostra pequena) | 11.171 | 0.69 | 0.27 | 2 |
| RELATO > VIRA | 2 (amostra pequena) | 38.734 | 1.32 | 0.41 | 2 |
| TESE > CONC | 2 (amostra pequena) | 18.142 | 1.26 | 0.49 | 2 |
| TESE > DADO | 2 (amostra pequena) | 48.434 | 1.71 | 0.58 | 2 |
| TESE > PERG | 2 (amostra pequena) | 7.843 | 0.22 | 0.02 | 2 |
| TESE > VALID | 2 (amostra pequena) | 12.721 | 0.55 | 0.23 | 1 |
| TESE > VIRA | 2 (amostra pequena) | 2.718 | 1.41 | 10.03 | 1 |

Padrões com menos de 2 Reels (fora da tabela): 64.

## Abertura de 3 blocos

| padrão | n | mediana de views | mediana da razão (views ÷ mediana do perfil) | mediana do alcance (views ÷ seguidores) | perfis |
|---|---|---|---|---|---|
| PROM > ITEM > ITEM | 17 | 30.964 | 1.01 | 0.18 | 6 |
| TESE > MEC > APLIC | 8 | 11.270 | 0.61 | 0.12 | 4 |
| TESE > CENA > MEC | 7 | 11.478 | 0.74 | 0.11 | 4 |
| TESE > MEC > ARG | 7 | 35.576 | 1.00 | 0.15 | 4 |
| TESE > MEC > RESS | 6 | 17.472 | 0.52 | 0.11 | 2 |
| TESE > MEC > SINT | 6 | 26.866 | 1.10 | 0.26 | 3 |
| CIT | 5 | 42.956 | 1.84 | 0.78 | 2 |
| PERG > CASO > CASO | 5 | 5.692 | 0.64 | 0.24 | 1 |
| TESE > CREN > VIRA | 5 | 125.124 | 2.95 | 0.42 | 2 |
| TESE > MEC > VIRA | 5 | 50.432 | 2.16 | 1.15 | 2 |
| PERG > ITEM > ITEM | 4 (amostra pequena) | 48.504 | 1.15 | 0.12 | 2 |
| PERG > MEC > VIRA | 4 (amostra pequena) | 7.168 | 0.53 | 0.19 | 3 |
| CREN > VIRA > MEC | 3 (amostra pequena) | 14.246 | 0.88 | 0.07 | 2 |
| PERG > PERS > CASO | 3 (amostra pequena) | 100.257 | 6.46 | 0.52 | 1 |
| PERG > TESE > MEC | 3 (amostra pequena) | 17.858 | 1.15 | 0.09 | 2 |
| TESE > CENA > VIRA | 3 (amostra pequena) | 2.993 | 0.98 | 5.17 | 2 |
| TESE > MEC > DIST | 3 (amostra pequena) | 8.932 | 1.00 | 0.37 | 3 |
| TESE > MEC > EXEM | 3 (amostra pequena) | 10.111 | 0.43 | 0.18 | 3 |
| TESE > MEC > VALID | 3 (amostra pequena) | 37.721 | 1.62 | 0.69 | 1 |
| ANAL > VIRA > CTA | 2 (amostra pequena) | 48.518 | 1.14 | 0.11 | 1 |
| ANAL > VIRA > PONTE | 2 (amostra pequena) | 445.410 | 10.48 | 0.97 | 1 |
| CENA > CONC > ARG | 2 (amostra pequena) | 7.030 | 1.10 | 3.13 | 2 |
| CENA > MEC > EXEM | 2 (amostra pequena) | 24.936 | 2.75 | 1.01 | 2 |
| CENA > MEC > PERG | 2 (amostra pequena) | 9.308 | 0.79 | 0.30 | 2 |
| CENA > TESE > MEC | 2 (amostra pequena) | 38.110 | 3.34 | 1.27 | 2 |
| CIT > MEC > ARG | 2 (amostra pequena) | 6.094 | 0.26 | 0.11 | 1 |
| CONC > EXEM > MEC | 2 (amostra pequena) | 20.140 | 1.57 | 0.60 | 2 |
| MEC > CONC > MEC | 2 (amostra pequena) | 57.606 | 6.45 | 2.40 | 1 |
| MEC > EXEM > CONC | 2 (amostra pequena) | 11.040 | 1.24 | 0.46 | 1 |
| PERG > ARG > APLIC | 2 (amostra pequena) | 41.377 | 2.41 | 5.68 | 2 |
| PERG > ARG > SINT | 2 (amostra pequena) | 44.729 | 3.10 | 0.40 | 2 |
| PERG > CASO > MEC | 2 (amostra pequena) | 9.961 | 1.12 | 0.42 | 1 |
| PERG > CENA > CONC | 2 (amostra pequena) | 10.892 | 5.66 | 40.19 | 1 |
| PERG > CIT > MEC | 2 (amostra pequena) | 10.478 | 1.31 | 0.96 | 2 |
| PERG > CREN > VIRA | 2 (amostra pequena) | 13.064 | 0.60 | 0.21 | 2 |
| PERG > MEC > ARG | 2 (amostra pequena) | 18.254 | 0.84 | 0.30 | 2 |
| PERG > MEC > RELATO | 2 (amostra pequena) | 7.244 | 0.81 | 0.30 | 1 |
| PERG > PERS > TESE | 2 (amostra pequena) | 1.930.211 | 124.43 | 10.05 | 1 |
| PERG > PROM > APLIC | 2 (amostra pequena) | 38.828 | 1.25 | 0.34 | 2 |
| PERG > PROM > ITEM | 2 (amostra pequena) | 52.544 | 3.39 | 0.27 | 1 |
| PERG > TESE > CASO | 2 (amostra pequena) | 14.564 | 0.94 | 0.08 | 2 |
| PROM > ANAL > PONTE | 2 (amostra pequena) | 12.190 | 1.36 | 0.51 | 1 |
| PROM > PUBLI > ARG | 2 (amostra pequena) | 9.909 | 1.11 | 0.41 | 1 |
| PROM > PUBLI > CTA | 2 (amostra pequena) | 3.981 | 0.45 | 0.17 | 1 |
| PROM > RELATO > EXEM | 2 (amostra pequena) | 6.658 | 0.50 | 0.19 | 2 |
| TESE > ARG > APLIC | 2 (amostra pequena) | 28.592 | 1.62 | 0.68 | 2 |
| TESE > ARG > ARG | 2 (amostra pequena) | 15.548 | 0.41 | 0.04 | 2 |
| TESE > ARG > VALID | 2 (amostra pequena) | 10.619 | 0.48 | 0.18 | 2 |
| TESE > MEC > CIT | 2 (amostra pequena) | 13.122 | 0.60 | 0.23 | 2 |
| TESE > MEC > REFL | 2 (amostra pequena) | 173.052 | 7.42 | 3.15 | 1 |
| TESE > RELATO > MEC | 2 (amostra pequena) | 186.064 | 7.99 | 3.38 | 2 |

Padrões com menos de 2 Reels (fora da tabela): 255.

## Último bloco de conteúdo (sem CTA e PUBLI)

| padrão | n | mediana de views | mediana da razão (views ÷ mediana do perfil) | mediana do alcance (views ÷ seguidores) | perfis |
|---|---|---|---|---|---|
| SINT | 162 | 14.085 | 1.00 | 0.32 | 8 |
| APLIC | 49 | 22.951 | 1.02 | 0.41 | 8 |
| REFL | 28 | 19.022 | 1.18 | 0.46 | 7 |
| ARG | 24 | 11.828 | 1.18 | 0.28 | 5 |
| PONTE | 19 | 16.068 | 1.21 | 0.35 | 4 |
| MEC | 17 | 11.141 | 0.89 | 0.09 | 6 |
| ITEM | 16 | 29.058 | 0.94 | 0.13 | 6 |
| VIRA | 15 | 34.136 | 1.00 | 0.21 | 5 |
| CIT | 14 | 25.314 | 1.55 | 0.65 | 4 |
| PROM | 10 | 4.636 | 0.57 | 0.21 | 3 |
| RESS | 10 | 31.707 | 1.19 | 0.10 | 5 |
| VALID | 10 | 18.069 | 1.02 | 0.49 | 6 |
| EXEM | 8 | 2.304 | 0.15 | 0.03 | 4 |
| RELATO | 7 | 13.201 | 0.87 | 0.08 | 4 |
| CASO | 5 | 3.594 | 0.40 | 0.08 | 3 |
| DIST | 5 | 44.990 | 1.06 | 0.10 | 3 |
| CENA | 4 (amostra pequena) | 7.562 | 0.78 | 0.31 | 4 |
| ENCEN | 4 (amostra pequena) | 44.674 | 3.49 | 0.93 | 3 |
| ANAL | 3 (amostra pequena) | 22.936 | 1.03 | 0.44 | 2 |
| PIADA | 3 (amostra pequena) | 20.095 | 1.30 | 0.10 | 1 |
| CONC | 2 (amostra pequena) | 16.946 | 1.70 | 0.55 | 2 |
| MOSTRA | 2 (amostra pequena) | 6.372 | 0.71 | 0.27 | 1 |
| OBJ | 1 (amostra pequena) | 3.981 | 0.45 | 0.17 | 1 |
| PERG | 1 (amostra pequena) | 2.079 | 0.13 | 0.01 | 1 |

Padrões com menos de 1 Reels (fora da tabela): 0.

## Esqueleto por função (sem CTA e PUBLI; repetições juntadas)

| padrão | n | mediana de views | mediana da razão (views ÷ mediana do perfil) | mediana do alcance (views ÷ seguidores) | perfis |
|---|---|---|---|---|---|
| prender > explicar > fechar | 25 | 26.105 | 1.14 | 0.24 | 6 |
| situar > explicar | 15 | 28.762 | 0.98 | 0.11 | 6 |
| explicar > virar | 9 | 26.724 | 1.54 | 0.51 | 2 |
| prender > explicar | 9 | 25.434 | 0.75 | 0.07 | 4 |
| situar | 9 | 6.546 | 0.69 | 0.15 | 3 |
| prender > explicar > aplicar | 7 | 12.023 | 0.52 | 0.18 | 3 |
| prender > provar > fechar | 7 | 9.140 | 1.00 | 0.19 | 4 |
| provar | 7 | 21.743 | 0.96 | 0.40 | 3 |
| prender > explicar > aplicar > fechar | 6 | 2.654 | 1.03 | 5.89 | 3 |
| prender > explicar > provar > explicar > fechar | 6 | 8.760 | 0.66 | 0.20 | 3 |
| prender > explicar > provar > fechar | 6 | 24.595 | 1.15 | 0.50 | 5 |
| prender > explicar > virar > fechar | 6 | 8.086 | 0.81 | 0.32 | 5 |
| prender > provar > explicar > fechar | 6 | 17.447 | 0.79 | 0.17 | 5 |
| situar > explicar > fechar | 5 | 7.090 | 0.44 | 0.16 | 3 |
| explicar > fechar | 4 (amostra pequena) | 6.225 | 0.70 | 0.26 | 2 |
| prender > explicar > provar | 4 (amostra pequena) | 42.263 | 1.21 | 0.11 | 3 |
| prender > situar > explicar > fechar | 4 (amostra pequena) | 150.172 | 9.68 | 0.78 | 2 |
| explicar > prender > explicar > fechar | 3 (amostra pequena) | 7.648 | 0.89 | 0.37 | 3 |
| prender > explicar > virar | 3 (amostra pequena) | 119.277 | 5.11 | 2.17 | 2 |
| prender > explicar > virar > aplicar | 3 (amostra pequena) | 50.432 | 2.16 | 0.92 | 2 |
| prender > situar > explicar | 3 (amostra pequena) | 10.705 | 0.55 | 0.08 | 3 |
| situar > provar | 3 (amostra pequena) | 3.594 | 0.40 | 0.15 | 1 |
| situar > provar > explicar | 3 (amostra pequena) | 11.197 | 1.23 | 0.11 | 3 |
| situar > provar > fechar | 3 (amostra pequena) | 17.837 | 1.15 | 0.11 | 2 |
| explicar | 2 (amostra pequena) | 44.066 | 1.04 | 0.10 | 1 |
| explicar > provar | 2 (amostra pequena) | 5.054 | 0.53 | 0.18 | 2 |
| explicar > virar > explicar > fechar | 2 (amostra pequena) | 23.226 | 0.70 | 0.12 | 2 |
| prender | 2 (amostra pequena) | 323.417 | 7.66 | 0.71 | 2 |
| prender > aplicar > fechar | 2 (amostra pequena) | 11.795 | 0.31 | 0.03 | 2 |
| prender > explicar > aplicar > explicar | 2 (amostra pequena) | 583.488 | 25.04 | 10.59 | 2 |
| prender > explicar > prender > explicar > provar | 2 (amostra pequena) | 12.869 | 1.23 | 0.49 | 2 |
| prender > explicar > provar > aplicar | 2 (amostra pequena) | 3.447 | 0.17 | 0.05 | 2 |
| prender > explicar > provar > virar > fechar | 2 (amostra pequena) | 134.773 | 9.13 | 1.04 | 2 |
| prender > explicar > situar > fechar | 2 (amostra pequena) | 7.244 | 0.81 | 0.30 | 1 |
| prender > explicar > virar > explicar > fechar | 2 (amostra pequena) | 75.304 | 4.85 | 0.39 | 1 |
| prender > fechar | 2 (amostra pequena) | 18.188 | 0.78 | 0.33 | 1 |
| prender > provar > acolher > fechar | 2 (amostra pequena) | 10.619 | 0.48 | 0.18 | 2 |
| prender > provar > aplicar | 2 (amostra pequena) | 59.386 | 2.57 | 1.08 | 2 |
| prender > provar > explicar | 2 (amostra pequena) | 1.875 | 0.12 | 0.01 | 2 |
| prender > provar > explicar > provar > fechar | 2 (amostra pequena) | 7.093 | 0.65 | 0.25 | 2 |
| prender > provar > explicar > virar > provar > virar > fechar | 2 (amostra pequena) | 72.434 | 4.67 | 0.38 | 1 |
| prender > provar > virar | 2 (amostra pequena) | 4.316 | 0.41 | 0.13 | 2 |
| prender > provar > virar > fechar | 2 (amostra pequena) | 44.619 | 1.91 | 0.81 | 2 |
| prender > provar > virar > provar | 2 (amostra pequena) | 6.059 | 0.68 | 0.25 | 1 |
| prender > situar > virar > fechar | 2 (amostra pequena) | 129.127 | 3.25 | 0.46 | 2 |
| prender > situar > virar > provar > explicar | 2 (amostra pequena) | 74.030 | 1.96 | 0.35 | 2 |
| prender > situar > virar > provar > fechar | 2 (amostra pequena) | 5.735 | 0.44 | 0.15 | 2 |
| prender > virar | 2 (amostra pequena) | 244.614 | 5.76 | 0.54 | 1 |
| prender > virar > explicar > fechar | 2 (amostra pequena) | 2.970 | 0.83 | 5.46 | 2 |
| prender > virar > fechar | 2 (amostra pequena) | 143.027 | 6.58 | 6.07 | 2 |
| prender > virar > provar > fechar | 2 (amostra pequena) | 14.550 | 0.90 | 0.28 | 2 |
| provar > explicar > fechar | 2 (amostra pequena) | 29.731 | 1.43 | 0.59 | 2 |
| provar > explicar > virar | 2 (amostra pequena) | 9.076 | 0.62 | 0.24 | 2 |
| provar > explicar > virar > fechar | 2 (amostra pequena) | 16.144 | 1.11 | 0.44 | 2 |
| provar > virar > aplicar | 2 (amostra pequena) | 41.146 | 1.77 | 0.75 | 2 |
| situar > explicar > acolher | 2 (amostra pequena) | 36.398 | 1.17 | 0.32 | 2 |
| situar > explicar > aplicar | 2 (amostra pequena) | 32.705 | 1.08 | 0.33 | 2 |
| situar > explicar > provar | 2 (amostra pequena) | 5.260 | 0.49 | 0.14 | 2 |
| situar > explicar > virar > explicar | 2 (amostra pequena) | 7.830 | 0.88 | 0.33 | 1 |
| situar > virar | 2 (amostra pequena) | 6.332 | 0.58 | 0.24 | 2 |
| situar > virar > explicar | 2 (amostra pequena) | 8.426 | 0.54 | 0.04 | 1 |
| situar > virar > fechar | 2 (amostra pequena) | 26.716 | 0.79 | 0.19 | 2 |

Padrões com menos de 2 Reels (fora da tabela): 187.

## Esqueleto por bloco (repetições juntadas; itens seguidos = ITEM+)

| padrão | n | mediana de views | mediana da razão (views ÷ mediana do perfil) | mediana do alcance (views ÷ seguidores) | perfis |
|---|---|---|---|---|---|
| PROM > ITEM+ > CTA | 9 | 30.599 | 0.77 | 0.07 | 5 |
| TESE > MEC > SINT | 6 | 26.866 | 1.10 | 0.26 | 3 |
| CIT | 5 | 42.956 | 1.84 | 0.78 | 2 |
| PROM > ITEM+ > CTA > ITEM+ > CTA | 3 (amostra pequena) | 43.207 | 1.02 | 0.12 | 2 |
| PROM > PUBLI > CTA | 3 (amostra pequena) | 15.014 | 1.68 | 0.63 | 1 |
| TESE > MEC > APLIC | 3 (amostra pequena) | 12.023 | 0.52 | 0.19 | 2 |
| ANAL > VIRA > CTA | 2 (amostra pequena) | 48.518 | 1.14 | 0.11 | 1 |
| ANAL > VIRA > PONTE > CTA | 2 (amostra pequena) | 445.410 | 10.48 | 0.97 | 1 |
| ARG | 2 (amostra pequena) | 16.929 | 0.75 | 0.31 | 1 |
| CREN > VIRA > MEC | 2 (amostra pequena) | 8.426 | 0.54 | 0.04 | 1 |
| DIST > CTA | 2 (amostra pequena) | 44.066 | 1.04 | 0.10 | 1 |
| PERG > ARG > SINT | 2 (amostra pequena) | 44.729 | 3.10 | 0.40 | 2 |
| PERG > ITEM+ > SINT > CTA | 2 (amostra pequena) | 36.604 | 1.13 | 0.29 | 2 |
| PROM > ITEM+ | 2 (amostra pequena) | 24.536 | 1.05 | 0.45 | 1 |
| TESE > ARG > VALID > SINT | 2 (amostra pequena) | 10.619 | 0.48 | 0.18 | 2 |
| TESE > CENA > VIRA > SINT | 2 (amostra pequena) | 143.027 | 6.58 | 6.07 | 2 |
| TESE > MEC > APLIC > REFL | 2 (amostra pequena) | 2.654 | 0.71 | 4.65 | 2 |
| TESE > MEC > ARG | 2 (amostra pequena) | 51.540 | 1.21 | 0.11 | 1 |
| TESE > MEC > DIST | 2 (amostra pequena) | 422.764 | 18.14 | 7.67 | 2 |
| TESE > MEC > RESS > SINT | 2 (amostra pequena) | 6.172 | 0.26 | 0.11 | 1 |

Padrões com menos de 2 Reels (fora da tabela): 362.

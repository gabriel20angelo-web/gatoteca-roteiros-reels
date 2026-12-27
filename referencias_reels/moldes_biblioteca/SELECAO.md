# Seleção dos Reels do topo (OS M2)

Gerado por `selecionar_topo.py` (teto por perfil: 8). Fonte: `dados\<perfil>.jsonl` e `seguidores.json`.

- Total na lista: 415 Reels de 56 perfis (56 perfis lidos).
- Mediana de palavras da lista: 272.0.
- Perfis com o teto cheio (8): 47; com menos: 9; de fora: 0.
- Razão pela janela de 60 dias: 219 Reels; pela mediana do perfil inteiro: 196.
- Com alcance (perfil com seguidores no `seguidores.json`): 213 Reels; sem: 202.
- Repostagens puladas (quase iguais a um já escolhido do mesmo perfil): 13.
- Reels com fala e maduros deixados de fora por passarem de 3 min: 729.
- Fora por `fora_de_roteiro` (natureza; entre os com fala, maduros e até 3 min, antes da razão): 2364 (humor 529, publi 1036, sem_fala_propria 357, vlog 442).

## Regras aplicadas

- Exclui os Reels com `fora_de_roteiro` verdadeiro em `limpeza\natureza.jsonl` (a mediana do perfil continua pelos maduros todos).
- Fala: 40 palavras ou mais na transcrição. Maduro: 15 dias ou mais entre a publicação e a coleta.
- Data da coleta: o dado não traz; vale a data de modificação do arquivo do perfil (coluna "coleta" abaixo).
- Transcrição cortada: não há marca no dado; sai todo Reel com mais de 180 s.
- Repostagem: 60% ou mais dos trechos de 4 palavras do texto menor aparecem no outro.
- Mediana: views dos Reels maduros do perfil (com ou sem fala). `razao` = views ÷ mediana do perfil inteiro; `razao_janela` = views ÷ mediana dos Reels a até 60 dias de distância, só quando a janela tem 20 ou mais (senão vazia).
- A ordem e o corte "acima de 1" usam a razão da janela quando ela existe, senão a do perfil (`base_da_razao` diz qual).

## Por perfil

| perfil | coleta | Reels | com fala | maduros | até 3 min | razão acima de 1 | repostagens puladas | na lista | mediana de views | seguidores |
|---|---|---|---|---|---|---|---|---|---|---|
| _anaeulalia | 2026-12-12 | 14 | 14 | 10 | 10 | 2 | 0 | 2 | 332506 | - |
| _edfran | 2026-12-11 | 11 | 11 | 9 | 9 | 4 | 0 | 4 | 3109 | 2406 |
| _laurampires | 2026-12-12 | 229 | 229 | 224 | 214 | 119 | 0 | 8 | 21505 | 92000 |
| _mareana | 2026-12-14 | 68 | 68 | 66 | 65 | 33 | 0 | 8 | 115575 | - |
| ahumanista | 2026-12-14 | 95 | 95 | 94 | 93 | 47 | 0 | 8 | 11321 | - |
| ajulianacamara.psi | 2026-12-12 | 11 | 11 | 11 | 5 | 3 | 0 | 3 | 2740 | 20000 |
| ajuvichagas | 2026-12-12 | 910 | 910 | 903 | 876 | 251 | 0 | 8 | 285105 | 2000000 |
| ana_suy | 2026-12-14 | 326 | 326 | 319 | 296 | 138 | 0 | 8 | 91756 | - |
| analiticahoje | 2026-12-14 | 73 | 73 | 72 | 69 | 29 | 0 | 8 | 3092 | - |
| bibiterrahq | 2026-12-12 | 142 | 142 | 130 | 128 | 56 | 0 | 8 | 15867 | - |
| bleicker | 2026-12-13 | 35 | 35 | 23 | 23 | 8 | 1 | 7 | 11477 | - |
| brunamartiolli | 2026-12-13 | 437 | 437 | 421 | 419 | 168 | 0 | 8 | 112822 | - |
| byrebeccalopez_ | 2026-12-11 | 15 | 15 | 12 | 12 | 6 | 0 | 6 | 2090 | 271 |
| caroltilkian_amorespossiveis | 2026-12-14 | 832 | 832 | 822 | 569 | 262 | 0 | 8 | 23438 | - |
| casadosaber | 2026-12-14 | 1349 | 1349 | 1325 | 1302 | 624 | 1 | 8 | 31527 | - |
| chrisdunker | 2026-12-14 | 769 | 769 | 756 | 727 | 325 | 0 | 8 | 49776 | - |
| daixps | 2026-12-14 | 433 | 433 | 416 | 413 | 193 | 0 | 8 | 31582 | - |
| espaco_amarelo | 2026-12-11 | 141 | 141 | 133 | 130 | 49 | 8 | 8 | 11645 | 92000 |
| esquizodevir.crianca | 2026-12-14 | 142 | 142 | 129 | 129 | 45 | 0 | 8 | 4603 | - |
| felipetelespsi | 2026-12-12 | 138 | 138 | 135 | 119 | 68 | 0 | 8 | 10646 | 24000 |
| hermano.castro_ | 2026-12-12 | 707 | 707 | 699 | 638 | 286 | 0 | 8 | 24293 | - |
| iago_psievolucionista | 2026-12-14 | 25 | 25 | 25 | 25 | 12 | 0 | 8 | 5366 | - |
| isatabordapsi | 2026-12-12 | 37 | 37 | 37 | 30 | 13 | 0 | 8 | 2516 | 12000 |
| juliaabagge | 2026-12-12 | 37 | 37 | 35 | 29 | 11 | 0 | 8 | 7666 | 9505 |
| larissalodisalum | 2026-12-12 | 408 | 408 | 393 | 393 | 97 | 0 | 8 | 55501 | 417000 |
| leticiabelop | 2026-12-12 | 267 | 267 | 263 | 239 | 88 | 0 | 8 | 9464 | 56000 |
| livresenhas | 2026-12-13 | 548 | 548 | 544 | 540 | 141 | 0 | 8 | 176606 | - |
| lu.psiquepoetica | 2026-12-14 | 20 | 20 | 20 | 19 | 4 | 0 | 4 | 1109 | - |
| ludimyla.psi | 2026-12-11 | 7 | 7 | 7 | 6 | 2 | 0 | 2 | 5179 | 27000 |
| luisacompsi | 2026-12-12 | 339 | 339 | 332 | 332 | 164 | 0 | 8 | 13003 | 115000 |
| maria__petrucci | 2026-12-14 | 21 | 21 | 19 | 19 | 9 | 0 | 8 | 102490 | - |
| mariabaderna_ | 2026-12-11 | 447 | 447 | 441 | 366 | 151 | 0 | 8 | 24255 | 104000 |
| mariluzpsicologa | 2026-12-11 | 235 | 235 | 225 | 202 | 81 | 2 | 8 | 8929 | 67000 |
| mayrazevedopsi | 2026-12-12 | 30 | 30 | 30 | 24 | 6 | 0 | 6 | 8189 | 18000 |
| narrativafeminina | 2026-12-12 | 467 | 467 | 460 | 454 | 203 | 0 | 8 | 45465 | - |
| nataliadadaltopsi | 2026-12-11 | 58 | 58 | 58 | 58 | 28 | 0 | 8 | 42485 | 457000 |
| nathsalgadopsi | 2026-12-11 | 23 | 23 | 22 | 21 | 11 | 0 | 8 | 11648 | 28000 |
| ninabaiocchi | 2026-12-11 | 248 | 248 | 248 | 248 | 63 | 1 | 8 | 1061644 | 2000000 |
| om.cassia | 2026-12-14 | 286 | 286 | 273 | 265 | 117 | 0 | 8 | 3946 | - |
| prof.hel | 2026-12-14 | 251 | 251 | 230 | 223 | 93 | 0 | 8 | 48678 | - |
| psi.beatrizvendramin | 2026-12-11 | 70 | 70 | 70 | 68 | 33 | 0 | 8 | 1352 | 9637 |
| psi.jeanlucas | 2026-12-12 | 169 | 169 | 159 | 159 | 73 | 0 | 8 | 11573 | 38000 |
| psi.joaoribeiro | 2026-12-13 | 13 | 13 | 13 | 13 | 5 | 0 | 5 | 5906 | - |
| psi.leonardorodrigues | 2026-12-12 | 283 | 283 | 281 | 236 | 94 | 0 | 8 | 62883 | 221000 |
| psi.micheledomenicali | 2026-12-11 | 38 | 38 | 38 | 37 | 16 | 0 | 8 | 834 | 4192 |
| psi.yasminsabino | 2026-12-11 | 24 | 24 | 23 | 23 | 11 | 0 | 8 | 1713 | 5681 |
| psicoletando | 2026-12-11 | 23 | 23 | 22 | 22 | 11 | 0 | 8 | 8675 | 57000 |
| psicologa.estefanieribeiro | 2026-12-11 | 39 | 39 | 39 | 27 | 12 | 0 | 8 | 22714 | 55000 |
| psimyrelaferracini | 2026-12-11 | 84 | 84 | 81 | 79 | 39 | 0 | 8 | 23525 | 55000 |
| psirafaelaguatimosim | 2026-12-14 | 101 | 101 | 44 | 44 | 22 | 0 | 8 | 2526 | - |
| rafaelcenson | 2026-12-11 | 91 | 91 | 91 | 90 | 29 | 0 | 8 | 15512 | 192000 |
| soturno | 2026-12-12 | 354 | 354 | 347 | 347 | 125 | 0 | 8 | 8131 | 45000 |
| terapiafeminista | 2026-12-13 | 493 | 493 | 478 | 470 | 156 | 0 | 8 | 48550 | - |
| tintimpedro | 2026-12-14 | 235 | 235 | 232 | 231 | 100 | 0 | 8 | 583802 | - |
| tiocris.psi | 2026-12-14 | 250 | 250 | 236 | 212 | 102 | 0 | 8 | 43881 | - |
| transpsicologa | 2026-12-12 | 230 | 230 | 228 | 227 | 106 | 0 | 8 | 38059 | - |

## Perfis que ficaram de fora

Nenhum.

## Refeita em 14/12 (OS M3b)

- Lista antiga em `selecao.*.bak-2026-12-14` (412 Reels, 54 perfis). Nova: 415 Reels, 56 perfis. Os 20 próprios ficam como estavam (mesma saída do script).
- Saíram por natureza (`fora_de_roteiro`): 70 da lista antiga (publi 34, sem_fala_propria 14, humor 11, vlog 10; mais 1 reflexao que saiu só pelo reordenamento da razão). Entraram 73 no lugar. Entre os com fala, maduros e até 3 min, 2.364 Reels dos 56 perfis eram fora_de_roteiro.
- Perfis novos desde a M2: 2 (tintimpedro, tiocris.psi). Nenhum perfil perdido. Nenhum Reel da lista nova é fora_de_roteiro (conferido por script).

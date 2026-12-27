# Formato LIS - lista, ranking ou pares

Gera na maquina: sim.

## Parte calculada (script `formatos_calc.py`; regenerada a cada lote)

- Reels anotados: 23 em 5 perfis. Amostra: ok.
- Desempenho, as DUAS medidas juntas: razao mediana (views / mediana do perfil) = 1.08; alcance mediano (views / seguidores) = 0.2386. Referencia global: razao 1.0, alcance 0.2961.
- Duracao mediana: 54.0 s; blocos por Reel (mediana): 6.
- VIRA: em 0% dos Reels, comeca em None% do video (mediana). CTA: em 70%, comeca em 89.0%.
- Primeiro bloco mais comum: PROM (15), PERG (3), DIST (2). Tipo de gancho (categorias): promessa (14), afirmação forte (4), pergunta (3).
- Faixa de seguidores dos perfis de origem: >100 mil: 15, 10 a 100 mil: 8.
- Ids de exemplo (para ele ler; nunca para a IA copiar): DcuBLg9vVUq, Dc_SdNkRtpL, DdJU3LaxZHj, DW9FyUajq0V, Dcwn43BKGZ9.

### Esqueletos mais comuns (repetidos em 2 ou mais Reels)

| esqueleto | n | razao mediana | alcance mediano | marca | faixa de seguidores | exemplos |
|---|---|---|---|---|---|---|
| PROM > ITEM+ > CTA | 7 | 0.78 | 0.0723 | nenhuma | >100 mil: 5, 10 a 100 mil: 2 | Dcwn43BKGZ9, DXZcipliNZk, DbJlOhfBCoJ |
| PROM > ITEM+ > CTA > ITEM+ > CTA | 3 (amostra pequena) | 1.02 | 0.1151 | so razao | 10 a 100 mil: 1, >100 mil: 2 | DbO1Nt_qS9s, DadPs7TxfFz, DYkEiF6RKaG |
| DIST > CTA | 2 (amostra pequena) | 1.04 | 0.0964 | so razao | >100 mil: 2 | DZThn0UqEMS, DZODKUmqwFU |
| PROM > ITEM+ | 2 (amostra pequena) | 1.05 | 0.4461 | bom nas duas | 10 a 100 mil: 2 | Cpu4vZygwFw, CWa6sl1ggaX |

Esqueletos que aparecem uma vez so: 9.

### Esqueletos por funcao (sem CTA e PUBLI; repeticoes juntadas)

| esqueleto | n | razao mediana | alcance mediano | marca | faixa de seguidores | exemplos |
|---|---|---|---|---|---|---|
| situar > explicar | 12 | 0.98 | 0.1798 | nenhuma | >100 mil: 7, 10 a 100 mil: 5 | Dcwn43BKGZ9, DXZcipliNZk, DbO1Nt_qS9s |
| explicar | 2 (amostra pequena) | 1.04 | 0.0964 | so razao | >100 mil: 2 | DZThn0UqEMS, DZODKUmqwFU |
| prender > explicar > fechar | 2 (amostra pequena) | 2.03 | 0.1711 | so razao | >100 mil: 2 | DdJU3LaxZHj, DbI9MHTxwsF |
| situar > explicar > acolher | 2 (amostra pequena) | 1.17 | 0.3204 | bom nas duas | >100 mil: 1, 10 a 100 mil: 1 | DW3gPnLiPO0, DbmV_axq8AE |

Esqueletos que aparecem uma vez so: 5.

Marca: "bom nas duas" = razao >= 1 e alcance >= mediana global; "so razao" / "so alcance" = vai bem so nessa medida.

<!-- ESCRITA -->
## Parte escrita (Opus medium, 1 chamada) - AGUARDA APROVACAO DO GABRIEL

**Para que serve:** Organiza um tema em itens paralelos e fáceis de reter, oferecendo um mapa rápido que pode ser salvo e consultado.

**Exige (sem isso o formato nao se faz):**
- 3 ou mais itens paralelos tirados do acervo
- um critério único que une os itens
- uma frase curta por item que o diferencie dos outros

**Armadilhas:**
- Sem gancho e sem fecho: situar > explicar é o esqueleto mais comum (n=12) e não teve marca (razão 0,98, alcance 0,1798).
- Com prender e fechar, prender > explicar > fechar (n=2) só se destacou em razão (2,03, alcance 0,1711). A amostra é mínima.
- O CTA aparece em 70% dos Reels, por volta de 89% da duração. É vício do formato, não evidência de resultado.
- Nenhum Reel tem virada (0%), e a lista vira enumeração plana.
- A amostra é de 23, com mediana de razão 1,08 e alcance 0,2386.

**Adaptacao Raposa:**
- Abrir com um item concreto no 1º segundo, em vez de anunciar a promessa, e nomear a categoria depois (ROT-1).
- Escrever no cabeçalho a forma central que liga os itens e uma imagem para a lista (ROT-9).
- Sem CTA no fim, mesmo sendo comum nas referências; fechar em laço com o primeiro item (ROT-4).

**Adaptacao Allos:**
- O gancho deve prender, não só situar; cada item entra como frase com função.
- Pôr o item mais surpreendente no fim, como virada e pagamento.
- Fechar com uma frase de envio no lugar do CTA.

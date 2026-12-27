# A nota da lente gatoteca (regra para script, suposição)

Feita em 17/12/2026 pela OS O5. Tudo aqui é suposição (plano, seção 5) até o Gabriel ajustar o `lente.json`. A regra comum está em `plano\acervo_geral_1312\execucao\NOTA_LENTE_SPEC.md`.

## O que o script lê

| Parcela | Faceta do banco | Onde está o valor na lente |
|---|---|---|
| portão de natureza | `natureza`, e a tabela `obra_assunto` | `naturezas_aceitas`: obra; reflexão só se o Reel tem linha em `obra_assunto` |
| portão de risco | `risco` | partidario, acusacao_a_pessoa_real (spoiler espera a faceta) |
| molde | `comercial` | `comerciais_molde` |
| assunto | `obra_assunto_forma_de_falar` x `obra_assunto_obra_tipo` | `pesos_de_forma` e `pesos_de_tipo_de_obra` |
| público | `publico` | leitor_ou_cinefilo +1; leigo, estudante, misto +0,5 |
| posição | `obra_assunto_pergunta_de_debate`, `obra_assunto_trecho_citado` | +0,5 se há pergunta de debate ou trecho citado |
| desempenho | `views_z`, `maduro` | `extras.parametros_da_nota` |

## Passo 1: o que derruba

1. Natureza fora de obra, e reflexão sem linha em `obra_assunto`: "caiu porque a obra não é o assunto".
2. Risco partidário ou acusação a pessoa real.
3. (Quando a faceta existir) spoiler grande sem aviso: sai da lista de indicação.

## Passo 2: a conta

```
peso_do_assunto = peso da forma de falar (1,00 se vazia) x fator do tipo de obra (1,00 se vazio)
nota = 2 x peso_do_assunto + ponto_de_publico + 0,5 x views_z (entre -2 e +2) + ponto_de_posicao
limitada entre 0 e 5, uma casa; comercial diferente de nenhuma: teto 2,0 e serve = molde; corte 2,5
```

## Exemplo inventado

Reel A: uma leitora lê o primeiro parágrafo de um romance curto e pergunta se a narradora merece perdão. natureza obra; forma leitura_de_trecho (1,3); tipo livro (1,0); público leitor_ou_cinefilo; pergunta de debate preenchida; views_z +0,2.

- 2 x (1,3 x 1,0) = 2,60; público +1; views_z +0,10; posição +0,5. Soma 4,20. Nota 4,2.
- Motivo: "entrou porque obra aceita; forma leitura_de_trecho x livro (peso 1,30, x2 = 2,60); leitor_ou_cinefilo (+1); views_z 0,2 (+0,1); traz pergunta de debate (+0,5). Nota 4,2."

Reel B: reação a um trailer de série. forma reacao (0,7); tipo serie (0,6); público leigo; sem pergunta; views_z +2,5.

- 2 x (0,7 x 0,6) = 0,84; público +0,5; views_z limitado a 2, x0,5 = +1,00; sem posição. Soma 2,34. Nota 2,3, abaixo do corte: "ficou abaixo do corte".

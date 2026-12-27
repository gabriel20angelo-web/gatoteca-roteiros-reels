# A nota da lente raposa (regra para script)

Feita em 17/12/2026 pela OS O5. É a conta que o script da nota aplica a cada Reel, lendo só facetas do banco e números do `lente.json`. A regra geral, comum às quatro lentes, está em `plano\acervo_geral_1312\execucao\NOTA_LENTE_SPEC.md`; aqui fica o que é próprio da Raposa.

As 407 notas da Raposa já escritas por IA (tabela `aproveitamento`, versão `v1`, procedência `categorias/raposa.jsonl`) ficam como estão. A nota por script entra ao lado, com `versao = script_v1`.

## O que o script lê

| Parcela | Faceta do banco | Onde está o valor na lente |
|---|---|---|
| portão de natureza | `natureza` | `pontos.publico_e_naturezas.naturezas_aceitas` (reflexao, obra) |
| portão de risco | `risco` | `pontos.pesos_e_riscos.riscos_barrados` (partidario, acusacao_a_pessoa_real, caso_clinico) |
| molde | `comercial` | `extras.parametros_da_nota.comerciais_molde` |
| assunto | `temas` | `pontos.pesos_e_riscos.pesos_de_tema` (todos 1,00 hoje) |
| público | `publico` | `pontos.publico_e_naturezas.publico_aceito_na_faceta` |
| desempenho | `views_z` (e `maduro`) | `extras.parametros_da_nota` |
| posição | nenhuma | ponto de posição 0 |

## Passo 1: o que derruba

1. Natureza fora de reflexão e obra: "caiu porque a natureza é <valor>, fora das aceitas".
2. Risco partidário, acusação a pessoa real ou caso clínico: "caiu porque <risco>".

Não há portão de assunto: todo tema vale 1,00, e Reel sem tema também entra com 1,00.

## Passo 2: a conta

```
nota = 2 x peso_do_tema (o maior entre os temas do Reel; 1,00 sem tema)
     + ponto_de_publico (leigo +1; paciente, leitor ou misto +0,5; outros 0)
     + 0,5 x views_z, limitado entre -2 e +2 (0 se vazio ou se maduro = 0)
limitada entre 0 e 5, uma casa
```

Comercial diferente de nenhuma: teto 2,0 e `serve = molde`. Corte da busca: 2,5.

## Exemplo inventado, com a conta à vista

Reel A: uma psicóloga lê um trecho de um romance e mostra como a personagem repete o abandono que sofreu. natureza obra; risco nenhum; comercial nenhuma; público leitor_ou_cinefilo; views_z +1,4.

- Portões: obra aceita; sem risco. Passa.
- Tema: 1,00, x2 = 2,00. Público leitor: +0,5. views_z 1,4 x 0,5 = +0,70.
- Soma 3,20. Nota 3,2.

Motivo gravado: "entrou porque obra aceita; tema abandono (peso 1,00, x2 = 2,00); leitor_ou_cinefilo (+0,5); views_z 1,4 (+0,7). Nota 3,2."

Reel B: um perfil comenta a eleição e diz em quem votar. risco partidario. Motivo: "caiu porque partidario." Sem nota.

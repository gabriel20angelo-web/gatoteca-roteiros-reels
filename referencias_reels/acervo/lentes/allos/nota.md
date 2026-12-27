# A nota da lente allos (regra para script)

Feita em 17/12/2026 pela OS O5. Lê só facetas do banco e números do `lente.json`. A regra comum está em `plano\acervo_geral_1312\execucao\NOTA_LENTE_SPEC.md`; aqui fica o que é próprio da Allos. Hoje a tabela `aproveitamento` não tem nenhuma linha da Allos.

## O que o script lê

| Parcela | Faceta do banco | Onde está o valor na lente |
|---|---|---|
| portão de natureza | `natureza` | `naturezas_aceitas` (reflexao, tutorial) |
| portão de risco | `risco` | `riscos_barrados` (caso_clinico, partidario, acusacao_a_pessoa_real) |
| molde | `comercial` | `extras.parametros_da_nota.comerciais_molde` (inclui chamada_de_curso) |
| assunto | `temas` | `pesos_de_tema` (todos 1,00 hoje) |
| público | `publico` | `publico_aceito_na_faceta` (estudante e psicólogo +1; misto e paciente +0,5) |
| desempenho | `views_z`, `maduro` | `extras.parametros_da_nota` |

## Passo 1: o que derruba

1. Natureza fora de reflexão e tutorial.
2. Risco caso clínico, partidário ou acusação a pessoa real. Caso clínico é o mais importante: a Allos nunca usa caso, nem como referência.

## Passo 2: a conta

```
nota = 2 x peso_do_tema + ponto_de_publico + 0,5 x views_z (entre -2 e +2)
limitada entre 0 e 5, uma casa; comercial diferente de nenhuma: teto 2,0 e serve = molde; corte 2,5
```

## Exemplo inventado

Reel A: um supervisor explica, em tutorial, como devolver ao paciente uma pergunta pessoal sem fechar a conversa. natureza tutorial; risco nenhum; comercial nenhuma; público psicologo_iniciante; views_z -0,4.

- Tema 1,00 x2 = 2,00; público +1; views_z -0,4 x 0,5 = -0,20. Soma 2,80. Nota 2,8.
- Motivo: "entrou porque tutorial aceita; tema relacao_terapeutica (peso 1,00, x2 = 2,00); psicologo_iniciante (+1); views_z -0,4 (-0,2). Nota 2,8."

Reel B: o mesmo assunto, mas fechando com "inscrições abertas para a formação, link na bio". comercial chamada_de_curso. Soma 2,8, teto de molde 2,0. Motivo: "entrou como molde porque chamada_de_curso; ...; teto de molde. Nota 2,0."

Reel C: uma psicóloga conta o que um paciente disse na sessão de ontem. risco caso_clinico. Motivo: "caiu porque caso_clinico." Sem nota.

# Lentes: o formato do `lente.json`

Fixado em 15/12/2026 pela OS G6. As lentes `raposa`, `allos` e `gatoteca` da onda 5 seguem este formato. O gerador (`maquina\`) ainda não lê lente: ligar é da onda 5 (plano, seção 2.11, "ordem da mudança").

## A pasta

`acervo\lentes\<lente>\`, com:
- `lente.json`: a lente (este formato);
- `nota.md`: a regra da nota por script (o que entra, o que derruba, a conta, um exemplo);
- `PARA_O_GABRIEL.md`: as escolhas que são dele, em linguagem leiga.

Conferir: `python -X utf8 E:\PerfilGabriel\referencias_reels\acervo\scripts\conferir_lente.py <pasta da lente>` (só lê; código 1 se falhar; `--json` dá a saída em json).

## O topo do arquivo

| Chave | Tipo | O que é |
|---|---|---|
| `lente` | texto | o nome da pasta, minúsculo, com hífen |
| `versao` | número | sobe a cada mudança de estrutura |
| `data` | texto AAAA-MM-DD | última mudança |
| `feita_por` | texto | ordem ou pessoa |
| `formato` | caminho | este arquivo |
| `pontos` | objeto | os 10 pontos, abaixo; nenhum a mais |
| `extras` | objeto | o que a lente precisa e não é um dos 10 (posição editorial, parâmetros da nota) |

## Os 10 pontos (plano, seção 2.11; R3, seção 3)

| Chave | O que responde | O que substitui no código de hoje |
|---|---|---|
| `publico_e_naturezas` | a quem fala, que naturezas aceita, o funil | `publico` binário do esquema |
| `pesos_e_riscos` | pesos de pilar ou tema; riscos barrados | o campo `notas.raposa` |
| `regras_de_escrita` | canal, guia, regras, teto de caracteres | `raposa()` e `allos()` do `montar_regras.py` |
| `conferidores` | teto de duração, fecho, voz, conferidor de acervo, cacoetes | os `if linha == ...` do `conferir_roteiro.py` |
| `lastro` | as coleções, por caminho | vaults fixos no `sortear.py` e no `dossie.py` |
| `receitas_de_sorteio` | o que se sorteia e com que peso | `RECEITAS` e `RECEITA` |
| `ponte_entre_sementes` | a estratégia, ou nenhuma | o método de Jung no `dossie.py` |
| `adaptacao_dos_formatos` | como cada formato serve à lente | `adaptacao_raposa` e `adaptacao_allos` |
| `destino` | notas, páginas, histórico | pasta do vault fixa |
| `vocabulario_extra` | blocos de faceta que só esta lente usa | o vocabulário único de psicologia |

Cada ponto é um objeto com um ou mais **campos**. Um ponto pode agrupar campos sem ser campo ele mesmo (ex.: `pesos_de_pilar` agrupa 13 campos e tem uma `conta` em texto).

## O campo

Todo objeto com a chave `estado` é um campo. Três estados:

| `estado` | Quer dizer | Chave obrigatória |
|---|---|---|
| `pronto` | tem fonte no lastro, no plano ou num levantamento | `fonte`: lista de `{"caminho": "<caminho absoluto>", "onde": "<seção ou linha>"}` |
| `proposto` | escolha de quem escreveu a lente, a confirmar | `porque`: texto |
| `espera` | depende de algo que não existe | `espera_de`: texto dizendo do quê (faceta de tal onda, decisão do Gabriel, dado de fora, ordem tal) |

Chaves opcionais em qualquer campo: `valor` (qualquer tipo), `proposta` (uma frase, em `espera`), `opcoes` (lista, quando a decisão é de alguém), `ressalva`, `hipotese` (true quando o pronto é hipótese com base pequena, dita em `valor.base`).

## Caminhos

- Absolutos, com barra normal (`E:/PerfilGabriel/...`): abrem no Windows e não precisam de escape no json.
- Todo caminho citado tem de existir. Caminho que ainda vai nascer vai em chave terminada em `_a_criar` (`caminho_a_criar`, `relatorio_a_criar`): o conferidor não exige que exista.
- Nenhuma lente cita caminho de vault que não é lastro dela. O conferidor barra o vault que a lente proíbe.

## Para as próximas lentes

- `raposa` e `allos` reproduzem o comportamento de hoje: os valores saem do código atual (R3, seção 3) com `estado` pronto e `fonte` no script. A prova é o mesmo dossiê antes e depois com a mesma semente (plano 2.11, "Volta").
- Cada lente aponta o guia do seu canal; nenhuma herda o de outra.
- `vocabulario_extra` fica `espera` até a faceta existir; quando existir, vira `pronto` com `fonte` em `registro/facetas.tsv`.

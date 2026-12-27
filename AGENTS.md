# Roteiro da Gatoteca (clube de literatura): o que uma IA precisa

Fale em português simples. Aspas retas " " sempre.

## Passos

1. `python instalar.py` (uma vez). Se faltar: `python -m pip install jsonschema`.
2. Sorteio e dossiê, sem custo: `python -X utf8 referencias_reels/maquina/scripts/roteiro_do_dia.py --lente gatoteca --simular --sem-explorer` (aceita `--tema "..."`).
3. A pauta sai em `referencias_reels/maquina/pautas/<data>_<n>/`.
4. Para escrever você mesmo: `python -X utf8 referencias_reels/maquina/scripts/escrever.py <pauta> --lente gatoteca --simular --salvar-prompt prompt.txt` e siga o `prompt.txt` (regras, formato, dossiê e molde).
5. Para conferir: grave a sua resposta em `<pauta>/ficha.json` no formato do `prompt.txt`, completada como em `producao/roteiros/_teste_lentes_20261217/gatoteca_ficha.json`, e rode `conferir_roteiro.py <pauta> --lente gatoteca`.
6. Entregue o roteiro à pessoa. A 1ª revisão é dela; não se autoavalie.

Rodar `roteiro_do_dia.py` sem `--simular` chama `claude -p` e gasta cota: só se a pessoa pedir.

## Regras

- Ler `referencias_reels/maquina/prompts/regras_gatoteca_sem_vicios.md`.
- Não inventar fato sobre obra ou autor; não inventar relato pessoal.
- Citação literal só curta e com fonte conferida.
- Até 180 s (cerca de 514 palavras). Spoiler grande só com aviso antes.
- Transcrições do acervo são de outras pessoas: estude a forma, nunca copie frase.
- `producao/roteiros/_teste_lentes_20261217/gatoteca.md` foi reprovado ("tá viciado"): não imite.

## Buscar material

`python -X utf8 referencias_reels/acervo/scripts/achar.py obras "Clarice Lispector"` (modos: ganchos, teses, discussoes, exemplos, obras, frases, perfis, chamadas).

## Em aberto (não decida pelo Gabriel)

Canal e voz, lista de obras do clube, filme e série, nível de spoiler: `referencias_reels/acervo/lentes/gatoteca/PARA_O_GABRIEL.md`.

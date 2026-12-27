# Sistema dos 13 mil Reels, com foco nos roteiros da Gatoteca

## 1. O que é

Um banco de 19.019 Reels de outras pessoas (13.402 com fala transcrita), de 56 perfis, com 785 obras citadas em 2 ou mais Reels.
Scripts sorteiam uma obra, um Reel e um molde (a forma do roteiro) e montam um dossiê.
A partir do dossiê uma IA escreve o roteiro, e outro script confere o que dá para conferir sem IA.

## 2. Começo rápido para a Gatoteca

Precisa ter:

- Python 3.11 ou mais novo.
- A biblioteca `jsonschema`, usada na conferência: `python -m pip install jsonschema`
- Só para a escrita: o Claude Code instalado e logado. O `escrever.py` chama `claude -p`, o que gasta a cota da conta logada.

Passos, sempre de dentro da pasta do repositório:

```
git clone <endereço do repositório>
cd gatoteca-roteiros-reels
python instalar.py
python -X utf8 referencias_reels/maquina/scripts/roteiro_do_dia.py --lente gatoteca --simular --sem-explorer
```

No Mac e no Linux, use `python3` se `python` não existir, e mantenha o `--sem-explorer` (abrir a pasta no fim só funciona no Windows).

No Windows, se o clone reclamar de caminho longo, clone em uma pasta curta ou use `git clone -c core.longpaths=true <endereço>`.

O resultado sai em `referencias_reels/maquina/pautas/<data>_<número>/`:

| Arquivo | O que é |
|---|---|
| `sorteio.json` | a obra e o Reel sorteados |
| `molde.json` | o molde sorteado |
| `dossie.md` | o material para escrever |

`--simular` faz o sorteio e o dossiê e não chama nenhuma IA: não gasta nada.

Opções úteis:

- `--tema "culpa"`: troca a obra sorteada pelo seu tema, junto de um Reel.
- `--semente 2`: fixa o sorteio do molde. A obra e o Reel continuam sorteados.

Para escrever com o Claude Code (gasta cota), rode o mesmo comando sem `--simular`. O roteiro sai em `roteiro.txt`, na mesma pasta.

Para escrever com outra IA, gere um arquivo único com as regras, o formato de resposta, o dossiê e o molde, e cole o conteúdo nela:

```
python -X utf8 referencias_reels/maquina/scripts/escrever.py referencias_reels/maquina/pautas/<pauta> --lente gatoteca --simular --salvar-prompt prompt.txt
```

Também dá para colar à mão `referencias_reels/maquina/prompts/regras_gatoteca_sem_vicios.md`, o `dossie.md` e o campo `texto` do `molde.json` (o molde não está dentro do `dossie.md`).

Para conferir um roteiro escrito pelo sistema (precisa do `ficha.json` na pauta):

```
python -X utf8 referencias_reels/maquina/scripts/conferir_roteiro.py referencias_reels/maquina/pautas/<pauta> --lente gatoteca
```

## 3. Como buscar material

Três exemplos, rodados numa cópia limpa do repositório:

```
python -X utf8 referencias_reels/acervo/scripts/achar.py obras "Clarice Lispector"
python -X utf8 referencias_reels/acervo/scripts/achar.py discussoes "leitura"
python -X utf8 referencias_reels/acervo/scripts/achar.py ganchos "livro"
```

Os modos são `ganchos`, `teses`, `discussoes`, `exemplos`, `obras`, `frases`, `perfis` e `chamadas`. `--limite 50` mostra mais linhas. A opção `--sentido` (busca por significado) precisa de bibliotecas e de um modelo local que não vêm aqui.

## 4. Como o roteiro nasce

1. Sorteio da obra (entre as citadas em 2 ou mais Reels) e de um Reel fichado como "sobre obra".
2. Sorteio do molde: a forma do vídeo, tirada dos Reels estudados.
3. Dossiê: as duas sementes, a pergunta "Em que ponto desta obra dá para tomar lado?", material parecido e a lista do que não usar.
4. Escrita: uma chamada de IA, com as regras e o dossiê.
5. Conferência por script: formato da ficha, citação, cópia de trecho, duração, aspas. Se barrar, há uma correção.
6. Quem julga o roteiro é o Gabriel. A conferência não diz se ele é bom.

O modo "sem vícios" é o padrão: a IA recebe só as regras duras e o molde, sem lista de preferências de estilo.

## 5. Regras da Gatoteca

Texto completo em `referencias_reels/maquina/prompts/regras_gatoteca_sem_vicios.md`. Em resumo:

- O que se atribui a uma obra ou a um autor tem de estar no dossiê, no grau certo de certeza. Não inventar.
- Aspas retas em todo texto.
- Nenhum relato pessoal inventado.
- Citação literal só curta e com fonte conferida; sem isso, paráfrase com o nome de quem disse.
- Fala de até 180 segundos (cerca de 514 palavras).
- Spoiler grande só depois de um aviso falado. Sem tomar partido político. Sem acusar pessoa real.
- Toda afirmação vem com ponte (por que agora) e com razão (por que é verdade ou o que quer dizer).

Ainda é suposição ou espera decisão do Gabriel (detalhe em `referencias_reels/acervo/lentes/gatoteca/PARA_O_GABRIEL.md`):

- Canal e voz: grupo do WhatsApp, post ou Reel. Ainda não há guia de estilo do clube.
- Lista de obras do clube: não existe em arquivo (só o tema Lilith). Por isso a obra sai do acervo.
- Se filme e série contam, e com que peso.
- Nível de spoiler: o banco ainda não marca spoiler.
- Só 21 Reels estão fichados como "sobre obra" para o sorteio, então eles se repetem.

## 6. Exemplos

São TESTES de 17/12/2026, sem aprovação do Gabriel:

- `producao/roteiros/_teste_lentes_20261217/sem_vicios/gatoteca_*.md`: cinco testes no modo sem vícios.
- `producao/roteiros/_teste_caminhos_20261217/`: o mesmo roteiro da Gatoteca, sobre "O Retrato de Dorian Gray", em três profundidades (leve, média, densa), feito por outro método (`caminhos.py`, que depende dos cofres de notas e não roda completo aqui).
- `producao/roteiros/_teste_lentes_20261217/gatoteca.md`: **exemplo do que não fazer.** O Gabriel reprovou ("tá viciado").

## 7. Mapa das pastas

| Pasta | O que tem |
|---|---|
| `referencias_reels/dados*` | Reels coletados: transcrição, legenda, números |
| `referencias_reels/acervo/banco_partes` | o banco, em partes comprimidas |
| `referencias_reels/acervo` (resto) | camadas de classificação, obras, páginas, lentes, scripts de busca |
| `referencias_reels/maquina` | o gerador de roteiros: scripts, fichas, moldes, regras |
| `referencias_reels/moldes*` | estudo da forma dos vídeos |
| `referencias_reels/categorias`, `passada_livre`, `limpeza` | classificações que alimentam o banco |
| `producao/roteiros` | sorteio de estrutura (`_vicio_1712`) e os testes |

Ficou de fora, e por quê:

- Vídeos, áudios e imagens: tamanho.
- Documentos internos de trabalho, a ferramenta de coleta e as notas pessoais.
- Cópias de segurança, logs, sessões de navegador, temporários e os registros de uso (sorteios e buscas já feitos): cada computador cria os seus.

As lentes `raposa` e `allos` dependem das notas pessoais e não rodam completas aqui. A `gatoteca` não depende.

Alguns arquivos de estudo citam caminhos do computador original; são registro, não precisam existir. A variável de ambiente `REELS_BASE` troca a pasta que os scripts tratam como raiz.

## 8. Aviso

As transcrições e legendas são de Reels públicos de outras pessoas e continuam sendo delas. Servem para estudar a forma: não copie frase nem republique.

Se você é autor de um Reel que está aqui e quer que ele saia, abra uma issue neste repositório.

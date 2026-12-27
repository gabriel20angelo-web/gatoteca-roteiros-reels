# Contrato do acervo (OS 01, 14/12/2026)

Vale para todo script que lê ou grava em `E:\PerfilGabriel\referencias_reels\acervo\`. O banco `acervo.sqlite` é derivado: apagou, `construir_banco.py` reconstrói. A verdade mora nos arquivos de texto abaixo. **A chave é só o código do Reel** (`codigo`, o trecho da URL depois de `/reel/`); perfil é atributo.

## 1. Árvore

```
acervo\
  CONTRATO.md            este arquivo
  QUADRO.md              gerado por scripts\quadro.py
  acervo.sqlite          derivado (não editar à mão; não é fonte)
  camadas\<faceta>.jsonl FONTE: valores de faceta novos
  fotos\AAAA-MM-DD.jsonl FONTE: foto de desempenho do dia
  registro\              FONTE: perfis.tsv, facetas.tsv, de_para.tsv, etapas.tsv, consultas.jsonl
  esquema\*.sql          tabelas extras de quem chega depois (seção 5)
  scripts\               acervo_io.py, construir_banco.py, esteira.py, quadro.py, semear_registro.py, conferir_banco.py
  scripts\extensoes\*.py importadores de quem chega depois (seção 5)
  lentes\<lente>\  lastro\<lente>\  vetores\  paginas\   (ordens seguintes)
  _construcao\           manifesto e medidas da última reconstrução (derivado)
```

Fora de `acervo\` nada é gravado. Os Reels continuam em `dados\`, `dados_sem_fala\`, `dados_excluidos\`; as camadas antigas continuam em `categorias\`, `moldes\`, `maquina\fichas\`.

## 2. Arquivos que são fonte

Todos em UTF-8 (TSV pode ter BOM; leia com `utf-8-sig`). JSONL: um objeto por linha; linha que não fecha é pulada e contada, nunca derruba o script.

**Camada de faceta**, `camadas\<faceta>.jsonl`. O nome do arquivo é o nome da faceta. Uma linha por Reel:

```
{"codigo": "DgbHgJqBp73", "valor": "pergunta", "meio": "regra", "versao": "r1", "confianca": 0.93, "data": "2026-12-14"}
```

- `valor`: texto, número, `null` (examinado e vazio) ou lista (faceta de vários valores; no banco vira uma linha por item, com `ordem`). Objeto é guardado como JSON.
- `meio`: `regra`, `classificador`, `ia`, `humano` ou `script`. `versao`: texto livre curto. `confianca`: 0 a 1 ou `null`. `data`: AAAA-MM-DD.
- Opcional: `obs` (texto curto: motivo, trecho, nota).
- Código repetido no arquivo: a última linha vale (`corrente` = 1); as anteriores entram com `corrente` = 0.
- Grave com `acervo_io.gravar_camada(faceta, linhas)`: ele troca as linhas dos códigos dados, mantém as outras, ordena por código e grava por arquivo temporário (rodar duas vezes dá o mesmo arquivo).

**Foto de desempenho**, `fotos\AAAA-MM-DD.jsonl`. Uma linha por Reel visto naquele dia:

```
{"codigo": "DgbHgJqBp73", "visualizacoes": 6297, "curtidas": 357, "comentarios": 12}
```

Campo ausente ou `null` = não medido. A data é a do nome do arquivo. Opcional: `fonte`.

**`registro\perfis.tsv`** (da OS 02): `perfil` na frente, depois `tipo`, `publico`, `o_que_vende`, `anuncia_para_quem`, `favorito`, `lentes`, `por_que_entrou`, `regra_de_coleta`, `filtro_de_coleta`, `situacao`, `ressalva`, `seguidores`, `seguidores_em`. Coluna a mais (hoje `origem_do_tipo`) entra no banco em `perfil.extras` como JSON. Se o arquivo não existir, a tabela é semeada de `PERFIS_BAIXADOS.txt`, `perfis_concluidos.txt` e `seguidores.json`.

**`registro\facetas.tsv`**: `faceta`, `tipo` (fechada, lista, texto, numero), `vocabulario` (valores separados por `|` ou caminho de arquivo), `meio`, `versao`, `acerto`, `custo_por_reel`, `lentes`, `descricao`. Faceta que tem camada e não tem linha aqui entra na tabela `faceta` com `registrada` = 0.

**`registro\de_para.tsv`**: `faceta`, `codigo`, `extenso`, `outro_codigo`, `definicao`, `fonte`. Concilia o rótulo por extenso (de `categorias\CATEGORIAS.md`) com o código (3 letras para tema e formato; slug da ficha para gancho, com a letra do `CATEGORIAS.md` em `outro_codigo`). Escrito por `semear_registro.py` (que também semeia `etapas.tsv` e `facetas.tsv`); depois disso é editado à mão e não é regenerado sem `--refazer`.

**`registro\etapas.tsv`**: as etapas da esteira (seção 4). **`registro\consultas.jsonl`**: uma linha por consulta feita (`quando`, `consulta`, `modo`, `lente`, `devolvidos` lista de códigos, `usados` lista de códigos); quem grava é o `achar.py`.

## 3. Tabelas do banco

Tipos SQLite. Toda tabela ligada a Reel usa `codigo` como chave ou chave estrangeira lógica.

| Tabela | Colunas |
|---|---|
| `reel` | `codigo` PK, `perfil`, `pasta` (`dados`, `dados_sem_fala`, `dados_excluidos`), `url`, `data`, `duracao_s`, `palavras`, `visualizacoes`, `curtidas`, `comentarios`, `legenda`, `gancho_tela`, `gancho_fonte`, `texto_tela` (gancho mais OCR, sem repetição), `transcricao`, `tem_transcricao` (0 ou 1), `motivo_exclusao`, `coletado_em` (AAAA-MM-DD), `coletado_em_fonte` (`campo`, `log`, `grade`, `arquivo`), `arquivo`, `repeticoes` (linhas a mais com o mesmo código) |
| `perfil` | `perfil` PK, as 13 colunas do `perfis.tsv`, `extras` (JSON), `origem` (`perfis.tsv` ou `semeado`) |
| `foto` | `codigo`, `data_foto`, `visualizacoes`, `curtidas`, `comentarios`, `fonte`; PK (`codigo`, `data_foto`) |
| `faceta` | `faceta` PK, `tipo`, `vocabulario`, `meio`, `versao`, `acerto`, `custo_por_reel`, `lentes`, `descricao`, `registrada` |
| `valor` | `codigo`, `faceta`, `ordem`, `valor`, `valor_original`, `meio`, `versao`, `confianca`, `data`, `procedencia` (arquivo e data, "categorias/faxina.jsonl@2026-12-12"), `obs`, `corrente` (0 ou 1) |
| `peca` | `codigo`, `ordem`, `tipo`, `ini`, `fim`, `texto`, `resumo`, `funcao`, `registro`, `versao`, `procedencia`, `corrente` |
| `aproveitamento` | `codigo`, `lente`, `serve`, `nota`, `como_viraria`, `o_que_aproveitar`, `motivo`, `versao`, `data`, `procedencia`, `reel_em_dados` (0 = o Reel já saiu de `dados\`) |
| `de_para` | as colunas do `de_para.tsv` |
| `esteira` | `codigo`, `etapa`, `estado` (`feito`, `pendente`, `erro`), `data`, `erro`; PK (`codigo`, `etapa`) |
| `esteira_erro` | `parada` (1 a 8, as do R3 seção 8; 0 = outra), `etapa`, `codigo` (pode ser nulo), `perfil`, `motivo`, `procedencia` |
| `etapa` | as colunas do `etapas.tsv` |
| `rastro_coleta` | `codigo`, `perfil`, `origem` (`grade` = código visto na grade do perfil; `erro` = linha do `reels_erro.jsonl`), `detalhe`. Inclui códigos que não estão em `reel` |
| `grade_perfil` | `perfil` PK, `data` (do arquivo da grade), `completa`, `n` |
| `consulta` | `quando`, `consulta`, `modo`, `lente`, `devolvidos`, `usados` |
| `obra_assunto`, `profissional` | `codigo` PK, `campos` (JSON), `meio`, `versao`, `data`, `procedencia`. Vazias até a passada |
| `discussao`, `obra`, `dor` | `id` PK, `nome`, `campos` (JSON), `versao`, `data`. Vazias até a onda 4 |
| `texto` (FTS5) | `codigo` (não indexado), `transcricao`, `legenda`, `texto_tela`; tokenizador `unicode61 remove_diacritics 2` ("sessao" acha "sessão") |
| `meta` | `chave`, `valor` (hora da construção, manifesto, contagens; fica fora da comparação entre reconstruções) |

Como ler o valor que vale: `SELECT valor FROM valor WHERE codigo=? AND faceta=? AND corrente=1`. Camadas antigas entram com `versao` = "v1" e nomes terminados em `_v1` (`formato_v1`, `tema_v1`, `gancho_tipo_v1`, `temas_v1`, ...). O "roteiro de verdade" é a faceta `roteiro_de_verdade`, com até três linhas por Reel (faxina, categorias, Raposa); `corrente` segue essa ordem. A nota da Raposa fica em `aproveitamento` (lente `raposa`).

Camadas de 14 e 15/12 (versão "v1", procedência = arquivo@data, meio `ia`): `limpeza\natureza.jsonl` vira `natureza_v1` e `fora_de_roteiro_v1` (confiança em texto, modelo e motivo vão em `obs` como JSON); `passada_livre\fichas_livres.jsonl` (chave `id` = código) vira uma faceta por campo, com nome `<campo>_livre_v1` (`tese_livre_v1`, `gancho_livre_v1`, `temas_livres_v1`, ...). Campo vazio não gera linha. Os blocos da ficha livre entram em `peca` com `tipo` = `livre_pct` (em `ini` vai a porcentagem de início, não segundos; `resumo` = o que o bloco faz) e só ficam `corrente` = 1 quando o Reel não tem outra peça corrente. A etapa `passada_leve` conta como feita quem tem `natureza` ou `natureza_v1`; a etapa `passada_livre` conta quem tem `tese_livre_v1`.

Busca por texto: `SELECT codigo FROM texto WHERE texto MATCH '"valor da sessao"'`.

## 4. Esteira

`registro\etapas.tsv`, uma linha por etapa: `etapa`, `ordem`, `base`, `feito`, `portao` (sim ou não), `comando`, `observacao`.

- `base` diz a quem a etapa se aplica: `todos`, `com_transcricao`, ou `sql:<SELECT que devolve codigo>`.
- `feito` diz quem já passou: `todos`, `camada:<faceta>` (tem valor corrente nessa faceta), `lista:<arquivo relativo a acervo\, um código por linha>`, ou `sql:<SELECT que devolve codigo>`.
- `comando` (opcional) é o que `esteira.py --rodar` chama para os pendentes; etapa com `portao` = sim só roda com `--liberar <etapa>`.

`esteira.py` recalcula as tabelas `esteira` e `esteira_erro`; `construir_banco.py` chama ele no fim. `quadro.py` lê o banco e grava `QUADRO.md`.

## 5. Como acrescentar sem editar o código da OS 01

| Você quer | Faça |
|---|---|
| Uma faceta nova | grave `camadas\<faceta>.jsonl` (`acervo_io.gravar_camada`), acrescente a linha em `registro\facetas.tsv`, rode `construir_banco.py` |
| Uma etapa nova, ou dizer como uma etapa existente fica "feita" | edite a linha em `registro\etapas.tsv`, rode `esteira.py` |
| Uma tabela nova | ponha `esquema\NN_nome.sql` (só `CREATE TABLE IF NOT EXISTS` e `CREATE INDEX IF NOT EXISTS`) e `scripts\extensoes\NN_nome.py` com `def construir(con, io):` que lê os SEUS arquivos de fonte dentro de `acervo\` e enche a tabela. O construtor roda os `.sql` e depois as extensões, em ordem de nome. A extensão precisa dar o mesmo resultado a cada rodada e não pode gravar arquivo |
| Uma foto de desempenho | grave `fotos\AAAA-MM-DD.jsonl` e reconstrua |
| Uma lente | pasta `lentes\<lente>\`; as notas entram em `aproveitamento` por extensão |

Exceção (OS 05): `scripts\extensoes\20_ficha_livre.py` lê `E:\PerfilGabriel\referencias_reels\passada_livre\fichas_livres.jsonl`, que mora fora de `acervo\`, só para leitura (chave `id` = código; linha que não fecha é pulada; código repetido: a última vale) e enche `ficha_livre` (`codigo` PK, um campo por chave de texto, as listas em JSON, `procedencia`) e a FTS5 `texto_ficha` (`codigo` não indexado; `tese`, `em_uma_frase`, `crenca_contestada`, `virada`, `exemplo_central`, `temas_conceitos`, `autores_obras`, `gancho`; mesmo tokenizador do `texto`). `21_consultas.py` refaz a tabela `consulta` de `registro\consultas.jsonl`, que o `scripts\achar.py` grava (campos extras `filtros` e `teste` são aceitos).

Vetores (OS 11): `vetores\transcricao.npy/.json` (um vetor do começo da fala, uid `<codigo>#ini`, e um por janela de 150 palavras, `<codigo>#w<n>`) e `vetores\ficha.npy/.json` (tese + em_uma_frase + crenca_contestada, uid `<codigo>#ficha`); modelo `intfloat/multilingual-e5-small`, 384 dimensões, float16; o `.json` traz uid e hash do texto de cada linha. `vetores\feitos.txt` (um código por linha) alimenta a etapa `vetorizado`. Camadas de `scripts\vetores_acervo.py --derivar` (meio `script`, versão `v1`, valor = lista de códigos, `obs` com as similaridades): `duplica_vetor` (cosseno do começo da fala acima do limiar da `obs`), `vizinhos_fala` (10 mais próximos pelo centroide da fala) e `vizinhos_tese` (10 mais próximos pelo vetor da ficha); os vizinhos não incluem o próprio Reel nem duplicatas. A busca por sentido é o `--sentido` do `achar.py`.

Ficha leve v2 (OS O2 ESQUEMA): o vocabulário é `registro\vocabulario_v2.json` (fonte); `registro\facetas.tsv` tem uma linha por faceta (meio `a_medir`, versão `v2`) e por campo de bloco, este com nome `<bloco>_<campo>` (`profissional_pilar`, `obra_assunto_obra`). A passada grava uma camada por faceta, `camadas\<faceta>.jsonl`, como qualquer outra. `scripts\extensoes\30_ficha_leve.py` junta as camadas `profissional_*` e `obra_assunto_*` nas tabelas `profissional` e `obra_assunto` (`campos` = JSON `{campo: valor}`; sem as camadas, as tabelas ficam vazias). Derivados do vocabulário, refeitos por script: `esquema\ficha_leve_v2.schema.json` (`montar_esquema_ficha.py`, modos `inteiro` e `complemento`), `registro\prompt_ficha_leve_v2.md` (`montar_prompt.py`), pacotes de Reels (`montar_pacotes.py`; gabarito em `gabarito\pacotes\`, piloto em `_construcao\onda3\pacotes\`) e o validador `validar_ficha_leve.py <saida.jsonl> --pacote <lote.json>`.

Regras para quem grava: nunca escreva direto no `acervo.sqlite` o que não consegue refazer de um arquivo (a próxima reconstrução apaga). Para ler Reels use `acervo_io.percorrer_reels()`, que tolera linha pela metade. Para ler o banco use `acervo_io.abrir_banco()` (abre só para leitura por padrão).

## 6. Comandos

```
PY=/c/Users/gabri/AppData/Local/Python/bin/python.exe
$PY -I -X utf8 E:/PerfilGabriel/referencias_reels/acervo/scripts/construir_banco.py            # reconstrói tudo
$PY -I -X utf8 .../construir_banco.py --amostra 200 --saida <outro.sqlite>                     # teste
$PY -I -X utf8 .../esteira.py        # recalcula a esteira
$PY -I -X utf8 .../quadro.py         # grava QUADRO.md
$PY -I -X utf8 .../conferir_banco.py # aceite: reconstrói duas vezes, compara, confere que nada de fora mudou
```

A esteira tem também o estado `erro` em `coletado` para código que não está em `reel` (visto na grade de perfil concluído ou no `reels_erro.jsonl` e sem dado gravado) e `pendente` para código de grade de perfil ainda não concluído. Por isso `esteira` tem mais códigos que `reel`; o número de Reels do acervo é `SELECT COUNT(*) FROM reel`.

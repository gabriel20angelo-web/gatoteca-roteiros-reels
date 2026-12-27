"""Semeia os arquivos de registro da OS 01: de_para.tsv, etapas.tsv e facetas.tsv.

Uso: semear_registro.py [--refazer]
Cada arquivo só é escrito se não existir. Com --refazer, o que existe é copiado para
<nome>.bak-AAAA-MM-DD e reescrito. Depois de semeados, os três são editados à mão.

de_para.tsv sai das tabelas de categorias\\CATEGORIAS.md (código e rótulo por extenso de
tema, formato e gancho) e do dicionário GANCHO de maquina\\scripts\\montar_ficha.py (rótulo
por extenso -> slug da ficha), lido por análise do código-fonte, sem importar o script.
"""
import ast
import datetime
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io

CATEGORIAS = os.path.join(io.RAIZ, "categorias", "CATEGORIAS.md")
MONTAR = os.path.join(io.RAIZ, "maquina", "scripts", "montar_ficha.py")

SECOES = {"## Temas": "tema_v1", "## Formatos": "formato_v1", "## Tipos de gancho": "gancho_tipo_v1"}

ETAPAS = [
    ("coletado", 1, "todos", "todos", "não", "", "código conhecido em uma das três pastas"),
    ("com_transcricao", 2, "todos", "sql:SELECT codigo FROM reel WHERE tem_transcricao=1", "não", "",
     "sem transcrição: dados_sem_fala (mistura sem fala com curto com fala) e dados_excluidos"),
    ("registrado", 3, "todos", "todos", "não", "", "linha na tabela reel"),
    ("medido", 4, "com_transcricao", "camada:views_z", "não", "", "metricas.py (item 0.3), sem token"),
    ("vetorizado", 5, "com_transcricao", "lista:vetores/codigos.txt", "não", "", "onda 1, sem token"),
    ("facetas_por_regra", 6, "com_transcricao", "camada:idioma", "não", "", "regras.py (item 0.4), sem token"),
    ("passada_leve", 7, "com_transcricao", "camada:natureza", "sim", "", "portão: gasto do Gabriel"),
    ("pecas_e_agregados", 8, "com_transcricao", "sql:SELECT DISTINCT codigo FROM peca WHERE versao<>'v1'", "não", "",
     "onda 4; os blocos antigos (v1) não contam"),
    ("ficha_completa", 9, "sql:SELECT DISTINCT codigo FROM valor WHERE faceta IN ('ficha_v1','esqueleto_v1')",
     "camada:ficha_v1", "sim", "", "só sob demanda: a base é quem já tem esqueleto ou ficha"),
]

FACETAS = [
    ("roteiro_de_verdade", "fechada", "sim|nao", "ia", "v1", "três veredictos lado a lado: faxina, categorias, Raposa; corrente nessa ordem"),
    ("tema_v1", "fechada", "registro/de_para.tsv", "ia", "v1", "tema macro em código de 3 letras (categorias e ficha)"),
    ("formato_v1", "fechada", "registro/de_para.tsv", "ia", "v1", "os 13 formatos da máquina, em código"),
    ("gancho_tipo_v1", "fechada", "registro/de_para.tsv", "ia", "v1", "os 7 tipos de gancho, em slug"),
    ("temas_v1", "lista", "maquina/vocab/temas.tsv", "ia", "v1", "slugs finos da ficha"),
    ("abordagens_v1", "lista", "maquina/vocab/abordagens.tsv", "ia", "v1", "da ficha"),
    ("autores_v1", "lista", "maquina/vocab/autores.tsv", "ia", "v1", "slug; o papel vai em obs"),
    ("obras_v1", "lista", "maquina/vocab/obras.tsv", "ia", "v1", "slug; o tipo vai em obs"),
    ("conceitos_v1", "lista", "", "ia", "v1", "campo livre da ficha: só para busca"),
    ("registro_dominante_v1", "fechada", "", "ia", "v1", "da ficha"),
    ("publico_v1", "fechada", "", "ia", "v1", "da ficha"),
    ("humor_v1", "fechada", "", "ia", "v1", "categoria do humor.jsonl; o motivo vai em obs"),
    ("humor_tipo_v1", "fechada", "", "ia", "v1", "tipo do humor.jsonl, quando há"),
    ("humor_cat_v1", "fechada", "", "ia", "v1", "campo humor do reels_categorizados.jsonl"),
    ("nota_qualidade_roteiro_v1", "numero", "0 a 5", "ia", "v1", "categorias e ficha"),
    ("nota_psicologia_v1", "numero", "0 a 5", "ia", "v1", "categorias e ficha"),
    ("nota_sociedade_ideias_v1", "numero", "0 a 5", "ia", "v1", "categorias e ficha"),
    ("resumo_v1", "texto", "", "ia", "v1", "resumo do reels_categorizados.jsonl"),
    ("em_uma_frase_v1", "texto", "", "ia", "v1", "da ficha"),
    ("tese_v1", "texto", "", "ia", "v1", "da ficha"),
    ("crenca_contestada_v1", "texto", "", "ia", "v1", "da ficha"),
    ("virada_v1", "texto", "", "ia", "v1", "da ficha"),
    ("exemplo_central_v1", "texto", "", "ia", "v1", "da ficha"),
    ("forma_central_v1", "texto", "", "ia", "v1", "campo livre da ficha: só para busca"),
    ("gancho_fala_v1", "texto", "", "script", "v1", "primeira frase, da ficha"),
    ("ficha_v1", "texto", "", "ia", "v1", "id da ficha em maquina/fichas"),
    ("esqueleto_v1", "texto", "", "script", "v1", "id do esqueleto em maquina/fichas/_esqueletos"),
]


def ler_categorias():
    """Devolve {faceta: [(codigo, extenso, definicao)]} das três tabelas do CATEGORIAS.md."""
    saida = {f: [] for f in SECOES.values()}
    atual = None
    for ln in open(CATEGORIAS, encoding="utf-8").read().split("\n"):
        if ln.startswith("## "):
            atual = SECOES.get(ln.strip())
            continue
        if ln.startswith("### "):
            atual = None
            continue
        if not atual:
            continue
        m = re.match(r"^\| ([A-Z]{1,3}) \| ([^|]+) \| ([^|]*) \|", ln)
        if m:
            saida[atual].append((m.group(1), m.group(2).strip(), m.group(3).strip()))
    return saida


def ler_gancho():
    """Dicionário GANCHO do montar_ficha.py (extenso -> slug), sem executar o script."""
    arv = ast.parse(open(MONTAR, encoding="utf-8").read())
    for no in arv.body:
        if isinstance(no, ast.Assign) and any(getattr(t, "id", "") == "GANCHO" for t in no.targets):
            return ast.literal_eval(no.value)
    return {}


def linhas_de_para():
    cat = ler_categorias()
    gancho = ler_gancho()
    fonte_cat = "categorias/CATEGORIAS.md"
    linhas = []
    for fac in ("tema_v1", "formato_v1"):
        for cod, ext, defi in cat[fac]:
            linhas.append((fac, cod, ext, "", defi, fonte_cat))
    vistos = set()
    for letra, ext, defi in cat["gancho_tipo_v1"]:
        slug = gancho.get(ext)
        vistos.add(ext)
        linhas.append(("gancho_tipo_v1", slug or "", ext, letra, defi,
                       fonte_cat + " + maquina/scripts/montar_ficha.py" if slug else fonte_cat + " (sem slug no montar_ficha.py)"))
    for ext, slug in gancho.items():
        if ext not in vistos:
            linhas.append(("gancho_tipo_v1", slug, ext, "", "", "maquina/scripts/montar_ficha.py (sem linha no CATEGORIAS.md)"))
    return linhas


def escrever(nome, cabecalho, linhas, refazer):
    arq = os.path.join(io.REGISTRO, nome)
    if os.path.exists(arq):
        if not refazer:
            print("mantido (já existe):", arq)
            return
        shutil.copy2(arq, arq + ".bak-" + datetime.date.today().isoformat())
    io.gravar_tsv(arq, cabecalho, linhas)
    print("gravado:", arq, len(linhas), "linhas")


def main():
    refazer = "--refazer" in sys.argv
    escrever("de_para.tsv", ["faceta", "codigo", "extenso", "outro_codigo", "definicao", "fonte"], linhas_de_para(), refazer)
    escrever("etapas.tsv", ["etapa", "ordem", "base", "feito", "portao", "comando", "observacao"], ETAPAS, refazer)
    escrever("facetas.tsv", ["faceta", "tipo", "vocabulario", "meio", "versao", "acerto", "custo_por_reel", "lentes", "descricao"],
             [(f, t, v, m, ver, "", "", "", d) for f, t, v, m, ver, d in FACETAS], refazer)


if __name__ == "__main__":
    main()

"""Confere a pasta de uma lente (só lê, não grava nada).

Uso:
  python -X utf8 conferir_lente.py <pasta da lente> [--json]

Confere, pelo formato de acervo/lentes/LEIA_LENTE.md:
  1. lente.json abre com json.load;
  2. os 10 pontos da seção 2.11 do plano estão presentes, cada um com pelo menos um campo;
  3. todo campo (objeto com "estado") tem estado pronto, proposto ou espera;
  4. pronto tem "fonte" (lista de objetos com "caminho"); proposto tem "porque"; espera tem "espera_de";
  5. todo caminho absoluto citado existe, salvo os de chave terminada em "_a_criar";
  6. nenhum caminho do vault Teoria, no json nem nos .md da pasta.
Sai com código 1 se alguma conferência falhar. Imprime a contagem de campos por estado.
"""
import json
import os
import re
import sys

PONTOS = [
    "publico_e_naturezas",
    "pesos_e_riscos",
    "regras_de_escrita",
    "conferidores",
    "lastro",
    "receitas_de_sorteio",
    "ponte_entre_sementes",
    "adaptacao_dos_formatos",
    "destino",
    "vocabulario_extra",
]
ESTADOS = ("pronto", "proposto", "espera")
RE_CAMINHO = re.compile(r"^[A-Za-z]:[\\/]")
RE_TEORIA = re.compile(r"obsidian[\\/]+teoria", re.IGNORECASE)


def texto_cheio(v):
    return isinstance(v, str) and v.strip() != ""


def andar(no, rota, achados):
    """Devolve (campos, strings) achados: campos = [(rota, dict)], strings = [(rota, chave, texto)]."""
    if isinstance(no, dict):
        if "estado" in no:
            achados["campos"].append((rota, no))
        for k, v in no.items():
            if isinstance(v, str):
                achados["strings"].append((rota + "." + k, k, v))
            else:
                andar(v, rota + "." + k, achados)
    elif isinstance(no, list):
        for i, v in enumerate(no):
            if isinstance(v, str):
                chave = rota.rsplit(".", 1)[-1]
                achados["strings"].append((rota + "[%d]" % i, chave, v))
            else:
                andar(v, rota + "[%d]" % i, achados)


def conferir(pasta):
    falhas = []
    arq = os.path.join(pasta, "lente.json")
    if not os.path.isfile(arq):
        return ["lente.json não existe em " + pasta], {}
    try:
        with open(arq, encoding="utf-8") as f:
            lente = json.load(f)
    except Exception as e:  # json quebrado
        return ["lente.json não abre: %s" % e], {}

    pontos = lente.get("pontos")
    if not isinstance(pontos, dict):
        return ["falta o objeto 'pontos'"], {}

    for p in PONTOS:
        if p not in pontos:
            falhas.append("ponto ausente: " + p)
    for p in pontos:
        if p not in PONTOS:
            falhas.append("ponto desconhecido (mova para 'extras'): " + p)

    achados = {"campos": [], "strings": []}
    andar(lente, "lente", achados)

    for p in PONTOS:
        if p in pontos:
            sub = {"campos": [], "strings": []}
            andar(pontos[p], p, sub)
            if not sub["campos"]:
                falhas.append("ponto sem nenhum campo com estado: " + p)

    contagem = {e: 0 for e in ESTADOS}
    for rota, campo in achados["campos"]:
        est = campo.get("estado")
        if est not in ESTADOS:
            falhas.append("%s: estado inválido %r" % (rota, est))
            continue
        contagem[est] += 1
        if est == "pronto":
            fonte = campo.get("fonte")
            ok = isinstance(fonte, list) and fonte and all(
                isinstance(x, dict) and texto_cheio(x.get("caminho")) for x in fonte)
            if not ok:
                falhas.append("%s: pronto sem fonte (lista de objetos com caminho)" % rota)
        elif est == "proposto":
            if not texto_cheio(campo.get("porque")):
                falhas.append("%s: proposto sem porque" % rota)
        elif est == "espera":
            if not texto_cheio(campo.get("espera_de")):
                falhas.append("%s: espera sem espera_de" % rota)

    n_caminhos = 0
    for rota, chave, s in achados["strings"]:
        if RE_TEORIA.search(s):
            falhas.append("%s: caminho do vault Teoria" % rota)
        if RE_CAMINHO.match(s.strip()):
            if chave.endswith("_a_criar"):
                continue
            n_caminhos += 1
            if not os.path.exists(s.strip()):
                falhas.append("%s: caminho não existe: %s" % (rota, s))

    for nome in sorted(os.listdir(pasta)):
        if nome.lower().endswith(".md"):
            with open(os.path.join(pasta, nome), encoding="utf-8", errors="replace") as f:
                for i, linha in enumerate(f, 1):
                    if RE_TEORIA.search(linha):
                        falhas.append("%s, linha %d: caminho do vault Teoria" % (nome, i))

    resumo = {"campos": sum(contagem.values()), "por_estado": contagem,
              "pontos_presentes": sum(1 for p in PONTOS if p in pontos),
              "caminhos_conferidos": n_caminhos}
    return falhas, resumo


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    falhas, resumo = conferir(args[0])
    if "--json" in sys.argv:
        print(json.dumps({"falhas": falhas, "resumo": resumo}, ensure_ascii=False, indent=1))
    else:
        if resumo:
            print("pontos presentes: %d de %d" % (resumo["pontos_presentes"], len(PONTOS)))
            print("campos: %d (pronto %d, proposto %d, espera %d)" % (
                resumo["campos"], resumo["por_estado"]["pronto"],
                resumo["por_estado"]["proposto"], resumo["por_estado"]["espera"]))
            print("caminhos conferidos: %d" % resumo["caminhos_conferidos"])
        for f in falhas:
            print("FALHA " + f)
        print("OK" if not falhas else "FALHOU: %d" % len(falhas))
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()

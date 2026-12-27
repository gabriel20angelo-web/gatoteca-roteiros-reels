"""Esteira do acervo: em que etapa está cada Reel (plano, seção 2.8; contrato, seção 4).

Uso:
  esteira.py                      recalcula as tabelas esteira e esteira_erro no banco
  esteira.py --banco <arquivo>    idem, em outro banco (teste)
  esteira.py --rodar [--liberar <etapa> ...]
                                  chama o comando de cada etapa que tem pendentes, na ordem;
                                  para na primeira etapa com portão que não foi liberada

Lê só o banco, registro\\etapas.tsv e os arquivos de lista citados nas etapas. Grava só no banco.
As 8 paradas mudas da esteira antiga (R3, seção 8) viram linhas de esteira_erro com o motivo.
"""
import os
import shlex
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io

ETAPAS_TSV = os.path.join(io.REGISTRO, "etapas.tsv")
ETAPA_FICHA = "ficha_completa"
ETAPA_COLETA = "coletado"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS etapa (etapa TEXT PRIMARY KEY, ordem INTEGER, base TEXT, feito TEXT, portao TEXT, comando TEXT, observacao TEXT);
CREATE TABLE IF NOT EXISTS esteira (codigo TEXT, etapa TEXT, estado TEXT, data TEXT, erro TEXT, PRIMARY KEY (codigo, etapa));
CREATE TABLE IF NOT EXISTS esteira_erro (parada INTEGER, etapa TEXT, codigo TEXT, perfil TEXT, motivo TEXT, procedencia TEXT);
CREATE INDEX IF NOT EXISTS esteira_etapa ON esteira (etapa, estado);
CREATE INDEX IF NOT EXISTS esteira_erro_parada ON esteira_erro (parada);
"""


def ler_etapas(fonte=None):
    fonte = fonte or io.Fonte()
    if not fonte.existe(ETAPAS_TSV):
        return []
    et = fonte.tsv(ETAPAS_TSV)
    for e in et:
        try:
            e["ordem"] = int(e.get("ordem") or 0)
        except ValueError:
            e["ordem"] = 0
    return sorted(et, key=lambda e: (e["ordem"], e["etapa"]))


def _conjunto(con, regra, todos, com_tr, fonte, avisos, etapa):
    regra = (regra or "").strip()
    if regra in ("", "todos"):
        return set(todos)
    if regra == "com_transcricao":
        return set(com_tr)
    try:
        if regra.startswith("camada:"):
            return {r[0] for r in con.execute("SELECT DISTINCT codigo FROM valor WHERE faceta=? AND corrente=1", (regra[7:].strip(),))}
        if regra.startswith("sql:"):
            return {r[0] for r in con.execute(regra[4:])}
        if regra.startswith("lista:"):
            arq = os.path.join(io.ACERVO, regra[6:].strip().replace("/", os.sep))
            if not fonte.existe(arq):
                return set()
            return {ln.strip() for ln, _ in fonte.linhas(arq) if ln.strip()}
    except Exception as e:  # regra mal escrita não derruba a esteira: vira aviso
        avisos.append((etapa, "regra %r falhou: %s" % (regra, e)))
        return set()
    avisos.append((etapa, "regra desconhecida: %r" % regra))
    return set()


def calcular(con, fonte=None):
    """Recalcula etapa, esteira e esteira_erro. Devolve um resumo {etapa: {estado: n}}."""
    fonte = fonte or io.Fonte()
    con.executescript(ESQUEMA)
    con.execute("DELETE FROM etapa")
    con.execute("DELETE FROM esteira")
    con.execute("DELETE FROM esteira_erro")
    etapas = ler_etapas(fonte)
    con.executemany("INSERT INTO etapa VALUES (?,?,?,?,?,?,?)",
                    [(e["etapa"], e["ordem"], e.get("base"), e.get("feito"), e.get("portao"), e.get("comando"), e.get("observacao")) for e in etapas])

    reels = {r[0]: (r[1], r[2], r[3], r[4]) for r in con.execute("SELECT codigo, perfil, pasta, tem_transcricao, coletado_em FROM reel")}
    todos = set(reels)
    com_tr = {c for c, v in reels.items() if v[2]}
    em_dados = {c for c, v in reels.items() if v[1] == "dados"}
    avisos = []
    linhas = {}
    for e in etapas:
        base = _conjunto(con, e.get("base"), todos, com_tr, fonte, avisos, e["etapa"]) & todos
        feito = _conjunto(con, e.get("feito"), todos, com_tr, fonte, avisos, e["etapa"])
        for c in base:
            data = reels[c][3] if e["etapa"] == ETAPA_COLETA else None
            linhas[(c, e["etapa"])] = [c, e["etapa"], "feito" if c in feito else "pendente", data, None]

    erros = []  # (parada, etapa, codigo, perfil, motivo, procedencia)

    def perfil_de(c):
        return reels[c][0] if c in reels else None

    # Camadas antigas: quem tem categoria, blocos, esqueleto, ficha
    cat = {r[0] for r in con.execute("SELECT DISTINCT codigo FROM valor WHERE procedencia LIKE 'categorias/reels_categorizados.jsonl%'")}
    blocos = {r[0] for r in con.execute("SELECT DISTINCT codigo FROM peca WHERE procedencia LIKE 'moldes/%'")}
    ficha = {r[0] for r in con.execute("SELECT DISTINCT codigo FROM valor WHERE faceta='ficha_v1'")}
    esq = {r[0] for r in con.execute("SELECT DISTINCT codigo FROM valor WHERE faceta='esqueleto_v1'")}
    ficha_com_faceta = {r[0] for r in con.execute(
        "SELECT DISTINCT codigo FROM valor WHERE procedencia LIKE 'maquina/fichas/%' AND faceta IN ('formato_v1','tema_v1','gancho_tipo_v1') AND valor IS NOT NULL")}

    # 1. Sem categoria e sem blocos: invisível para o montar_ficha.py
    for c in sorted(em_dados - cat - blocos - ficha):
        erros.append((1, ETAPA_FICHA, c, perfil_de(c), "sem categoria e sem blocos: o montar_ficha.py ignora o Reel sem mensagem", "maquina/scripts/montar_ficha.py"))
    # 2. Com categoria e sem blocos: esqueleto sai com blocos vazios e a ficha falha na validação
    for c in sorted((cat - blocos - ficha) & todos):
        erros.append((2, ETAPA_FICHA, c, perfil_de(c), "com categoria e sem blocos: o esqueleto sai sem blocos e a ficha falha na validação, sem lista de pendentes", "categorias/reels_categorizados.jsonl"))
    # 3. Esqueleto que nunca virou ficha
    for c in sorted(esq - ficha):
        erros.append((3, ETAPA_FICHA, c, perfil_de(c), "esqueleto sem ficha: o fichar.py --todos tenta de novo a cada rodada e não avisa", "maquina/fichas/_esqueletos"))
    # 4. Parada por cota (sem dado por Reel)
    erros.append((4, ETAPA_FICHA, None, None, "parada por cota: o fichar.py imprime uma linha e sai; fora do manutencao_pd.py, ninguém retoma. Não há registro por Reel para contar", "maquina/scripts/fichar.py"))
    # 5. Exclusão sem cascata: camada aponta para Reel que não está mais em dados
    q = ("SELECT codigo, procedencia FROM valor WHERE versao='v1' AND faceta<>'esqueleto_v1' GROUP BY codigo, procedencia "
         "UNION SELECT codigo, procedencia FROM aproveitamento GROUP BY codigo, procedencia "
         "UNION SELECT codigo, procedencia FROM peca WHERE versao='v1' GROUP BY codigo, procedencia")
    for c, proc in sorted(con.execute(q).fetchall(), key=lambda r: (r[0], r[1] or "")):
        if c in em_dados:
            continue
        onde = ("está em " + reels[c][1]) if c in reels else "não está em pasta nenhuma"
        erros.append((5, "registrado", c, perfil_de(c), "exclusão sem cascata: a camada tem linha para um Reel que saiu de dados (" + onde + ")", proc))
    # 6. Coleta: erro registrado sem dado, grade sem registro, grade incompleta
    conc = {r[0] for r in con.execute("SELECT perfil FROM perfil WHERE situacao LIKE 'conclu%'")}
    try:
        rastro = con.execute("SELECT codigo, perfil, origem, detalhe FROM rastro_coleta ORDER BY codigo, origem").fetchall()
        grades = con.execute("SELECT perfil, data, completa, n FROM grade_perfil ORDER BY perfil").fetchall()
    except Exception:
        rastro, grades = [], []
    for c, perfil, origem, detalhe in rastro:
        if c in todos:
            continue
        if origem == "erro":
            motivo = "erro na coleta sem dado gravado: " + (detalhe or "")
            erros.append((6, ETAPA_COLETA, c, perfil, motivo, "reels_erro.jsonl"))
            linhas[(c, ETAPA_COLETA)] = [c, ETAPA_COLETA, "erro", None, motivo]
        elif origem == "grade" and (c, ETAPA_COLETA) not in linhas:
            if perfil in conc:
                motivo = "na grade de perfil concluído e sem registro em pasta nenhuma (curto, abaixo do corte de views, sem vídeo ou indisponível: o coletor não diz qual)"
                erros.append((6, ETAPA_COLETA, c, perfil, motivo, "_sessao/grades/%s.json" % perfil))
                linhas[(c, ETAPA_COLETA)] = [c, ETAPA_COLETA, "erro", None, motivo]
            else:
                linhas[(c, ETAPA_COLETA)] = [c, ETAPA_COLETA, "pendente", None, None]
    for perfil, data, completa, n in grades:
        if not completa and perfil in conc:
            erros.append((6, ETAPA_COLETA, None, perfil, "grade incompleta aceita e perfil dado como concluído (%s códigos na grade de %s)" % (n, data), "_sessao/grades/%s.json" % perfil))
    # 7. Ficha sem facetas
    for c in sorted(ficha - ficha_com_faceta):
        erros.append((7, ETAPA_FICHA, c, perfil_de(c), "ficha sem facetas: anotada em blocos e nunca categorizada (formato, tema e gancho nulos)", "maquina/fichas"))
    # 8. Não havia um lugar com o estado de cada Reel
    erros.append((8, "registrado", None, None, "não havia um lugar que dissesse em que passo cada Reel está: passa a ser a tabela esteira", "acervo/acervo.sqlite"))
    for etapa, msg in avisos:
        erros.append((0, etapa, None, None, msg, "acervo/registro/etapas.tsv"))

    # Parada que trava a etapa vira estado "erro" na esteira
    for parada, etapa, c, _p, motivo, _proc in erros:
        if parada in (2, 3, 7) and (c, etapa) in linhas:
            linhas[(c, etapa)][2] = "erro"
            linhas[(c, etapa)][4] = motivo

    con.executemany("INSERT INTO esteira VALUES (?,?,?,?,?)", [tuple(linhas[k]) for k in sorted(linhas)])
    con.executemany("INSERT INTO esteira_erro VALUES (?,?,?,?,?,?)", erros)
    con.commit()
    resumo = {}
    for etapa, estado, n in con.execute("SELECT etapa, estado, COUNT(*) FROM esteira GROUP BY etapa, estado"):
        resumo.setdefault(etapa, {})[estado] = n
    return resumo


def rodar(con, liberadas):
    for e in ler_etapas():
        pend = con.execute("SELECT COUNT(*) FROM esteira WHERE etapa=? AND estado='pendente'", (e["etapa"],)).fetchone()[0]
        cmd = (e.get("comando") or "").strip()
        if not pend or not cmd:
            continue
        if (e.get("portao") or "").lower().startswith("s") and e["etapa"] not in liberadas:
            print("PORTÃO: a etapa %r tem %d pendentes e só roda com --liberar %s. Parei aqui." % (e["etapa"], pend, e["etapa"]))
            return 2
        print("rodando %r (%d pendentes): %s" % (e["etapa"], pend, cmd))
        con.close()
        r = subprocess.run(shlex.split(cmd, posix=False))
        if r.returncode != 0:
            print("a etapa %r devolveu erro %d. Parei aqui." % (e["etapa"], r.returncode))
            return 1
        con = io.abrir_banco(escrita=True)
        calcular(con)
    return 0


def main():
    a = sys.argv[1:]
    banco = a[a.index("--banco") + 1] if "--banco" in a else io.BANCO
    liberadas = {a[i + 1] for i, x in enumerate(a) if x == "--liberar" and i + 1 < len(a)}
    con = io.abrir_banco(banco, escrita=True)
    resumo = calcular(con)
    for e in ler_etapas():
        print("%-20s %s" % (e["etapa"], resumo.get(e["etapa"], {})))
    if "--rodar" in a:
        sys.exit(rodar(con, liberadas))
    con.close()


if __name__ == "__main__":
    main()

"""Grava acervo\\QUADRO.md: em que etapa está cada Reel, por etapa, por perfil e por lente.

Uso: quadro.py [--banco <arquivo>] [--saida <arquivo.md dentro de acervo>]
Lê só o banco. Todo número sai de consulta ao banco; o quadro diz de quando é a construção.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io

PARADAS = {
    1: "Reel sem categoria e sem blocos é invisível para a máquina",
    2: "Com categoria e sem blocos: a ficha falha na validação",
    3: "Esqueleto que nunca virou ficha",
    4: "Parada por cota no fichamento",
    5: "Exclusão sem cascata nas camadas",
    6: "Perdas mudas da coleta",
    7: "Ficha sem facetas",
    8: "Não havia um lugar com o estado de cada Reel",
    0: "Regra de etapa com problema",
}


def n(x):
    return "{:,}".format(x or 0).replace(",", ".")


def main():
    a = sys.argv[1:]
    banco = a[a.index("--banco") + 1] if "--banco" in a else io.BANCO
    saida = a[a.index("--saida") + 1] if "--saida" in a else os.path.join(io.ACERVO, "QUADRO.md")
    if not io.dentro_do_acervo(saida):
        raise SystemExit("a saída precisa ficar dentro de acervo\\")
    con = io.abrir_banco(banco)
    meta = {r[0]: r[1] for r in con.execute("SELECT chave, valor FROM meta")}
    etapas = con.execute("SELECT etapa, ordem, portao, observacao FROM etapa ORDER BY ordem, etapa").fetchall()
    L = []
    w = L.append
    w("# Quadro do acervo")
    w("")
    w("Gerado por `acervo\\scripts\\quadro.py` a partir do `acervo.sqlite` construído em %s%s. Refazer: `construir_banco.py` e depois `quadro.py`."
      % (meta.get("construido_em", "?"), " (AMOSTRA de %s linhas por arquivo)" % meta["amostra"] if meta.get("amostra") else ""))
    w("")
    tot = con.execute("SELECT COUNT(*), SUM(tem_transcricao), COUNT(DISTINCT perfil) FROM reel").fetchone()
    pastas = dict(con.execute("SELECT pasta, COUNT(*) FROM reel GROUP BY pasta").fetchall())
    w("- Reels no banco: **%s** códigos, de %s perfis (%s em `dados`, %s em `dados_sem_fala`, %s em `dados_excluidos`); %s com transcrição."
      % (n(tot[0]), n(tot[2]), n(pastas.get("dados")), n(pastas.get("dados_sem_fala")), n(pastas.get("dados_excluidos")), n(tot[1])))
    sit = con.execute("SELECT COALESCE(situacao,'(sem situação)'), COUNT(*) FROM perfil GROUP BY 1 ORDER BY 2 DESC").fetchall()
    w("- Perfis no registro: %s (%s)." % (n(sum(s[1] for s in sit)), "; ".join("%s %s" % (s[1], s[0]) for s in sit)))
    fontes = con.execute("SELECT coletado_em_fonte, COUNT(*) FROM reel GROUP BY 1 ORDER BY 2 DESC").fetchall()
    w("- Data de coleta: estimada em todos os que não trazem o campo. De onde veio: %s." % "; ".join("%s %s" % (f[0], n(f[1])) for f in fontes))
    w("- Linhas de arquivo puladas por estarem pela metade: %s. Códigos com linha repetida: %s."
      % (meta.get("linhas_puladas", "{}"), meta.get("codigos_repetidos", "{}")))
    w("")
    w("## Por etapa")
    w("")
    w("| Etapa | Feitos | Pendentes | Erros | Portão | Observação |")
    w("|---|---|---|---|---|---|")
    est = {}
    for etapa, estado, q in con.execute("SELECT etapa, estado, COUNT(*) FROM esteira GROUP BY etapa, estado"):
        est.setdefault(etapa, {})[estado] = q
    for etapa, _o, portao, obs in etapas:
        e = est.get(etapa, {})
        w("| %s | %s | %s | %s | %s | %s |" % (etapa, n(e.get("feito")), n(e.get("pendente")), n(e.get("erro")), portao or "", obs or ""))
    w("")
    w("Pendente em `coletado` é código que está na grade de um perfil ainda não concluído e não foi baixado. Erro em `coletado` é código que a coleta viu e não gravou em pasta nenhuma.")
    w("")
    w("## Paradas mudas da esteira antiga (R3, seção 8)")
    w("")
    w("Cada uma é uma linha por Reel (ou por perfil) na tabela `esteira_erro`, com o motivo. Consulta: `SELECT * FROM esteira_erro WHERE parada=N`.")
    w("")
    w("| # | Parada | Linhas | Motivo (como está gravado) | Exemplos |")
    w("|---|---|---|---|---|")
    for parada, q in con.execute("SELECT parada, COUNT(*) FROM esteira_erro GROUP BY parada ORDER BY parada").fetchall():
        motivo = con.execute("SELECT motivo, COUNT(*) FROM esteira_erro WHERE parada=? GROUP BY motivo ORDER BY 2 DESC LIMIT 1", (parada,)).fetchone()[0]
        ex = [r[0] for r in con.execute("SELECT COALESCE(codigo, perfil) FROM esteira_erro WHERE parada=? AND COALESCE(codigo, perfil) IS NOT NULL ORDER BY 1 LIMIT 3", (parada,))]
        w("| %s | %s | %s | %s | %s |" % (parada, PARADAS.get(parada, ""), n(q), (motivo or "")[:170].replace("|", "/"), ", ".join(ex)))
    w("")
    w("## Roteiro de verdade: os três veredictos")
    w("")
    w("| De onde | sim | não |")
    w("|---|---|---|")
    for proc_, in con.execute("SELECT DISTINCT procedencia FROM valor WHERE faceta='roteiro_de_verdade' ORDER BY 1").fetchall():
        s = con.execute("SELECT SUM(valor='sim'), SUM(valor<>'sim') FROM valor WHERE faceta='roteiro_de_verdade' AND procedencia=?", (proc_,)).fetchone()
        w("| %s | %s | %s |" % (proc_, n(s[0]), n(s[1])))
    des = con.execute("SELECT COUNT(*) FROM (SELECT codigo FROM valor WHERE faceta='roteiro_de_verdade' GROUP BY codigo HAVING COUNT(DISTINCT valor)>1)").fetchone()[0]
    varios = con.execute("SELECT COUNT(*) FROM (SELECT codigo FROM valor WHERE faceta='roteiro_de_verdade' GROUP BY codigo HAVING COUNT(*)>1)").fetchone()[0]
    w("")
    w("Reels com mais de um veredicto: %s. Com veredictos que discordam: %s. Consulta do desencontro: `SELECT codigo, group_concat(valor || ' (' || procedencia || ')') FROM valor WHERE faceta='roteiro_de_verdade' GROUP BY codigo HAVING COUNT(DISTINCT valor)>1`."
      % (n(varios), n(des)))
    w("")
    w("## Por lente")
    w("")
    w("| Lente | Linhas | Com o Reel ainda em `dados` | Já fora de `dados` | Nota média |")
    w("|---|---|---|---|---|")
    for r in con.execute("SELECT lente, COUNT(*), SUM(reel_em_dados), SUM(reel_em_dados=0), ROUND(AVG(nota),2) FROM aproveitamento GROUP BY lente ORDER BY lente").fetchall():
        w("| %s | %s | %s | %s | %s |" % (r[0], n(r[1]), n(r[2]), n(r[3]), r[4]))
    w("")
    w("## Camadas no banco")
    w("")
    w("| Faceta | Reels | Linhas | Versão | Registrada |")
    w("|---|---|---|---|---|")
    # varredura sequencial da tabela e conta em Python: o GROUP BY com COUNT(DISTINCT) pelo índice (faceta, valor)
    # lê uma linha por vez em ordem aleatória e, em disco giratório ocupado, levava dezenas de minutos
    reg = dict(con.execute("SELECT faceta, registrada FROM faceta").fetchall())
    ac = {}
    for fac, cod, ver in con.execute("SELECT faceta, codigo, versao FROM valor NOT INDEXED"):
        a = ac.setdefault(fac, [set(), 0, None])
        a[0].add(cod)
        a[1] += 1
        if ver is not None and (a[2] is None or ver < a[2]):
            a[2] = ver
    for fac in sorted(ac):
        a = ac[fac]
        w("| %s | %s | %s | %s | %s |" % (fac, n(len(a[0])), n(a[1]), a[2] or "", "sim" if reg.get(fac) else "não"))
    pc = con.execute("SELECT COUNT(DISTINCT codigo), COUNT(*) FROM peca").fetchone()
    w("")
    w("Peças (blocos antigos, v1): %s linhas de %s Reels. Fotos de desempenho: %s linhas."
      % (n(pc[1]), n(pc[0]), n(con.execute("SELECT COUNT(*) FROM foto").fetchone()[0])))
    w("")
    w("## Por perfil")
    w("")
    w("Cada célula: feitos/base da etapa (a base é a quem a etapa se aplica). `coletado` traz também pendentes (p) e erros (e) quando há.")
    w("")
    nomes = [e[0] for e in etapas]
    w("| Perfil | Situação | " + " | ".join(nomes) + " |")
    w("|---|---|" + "---|" * len(nomes))
    por = {}
    # junções feitas em Python (mapas lidos em varredura): o join por linha lia o banco em ordem aleatória, lento em disco ocupado
    de_reel = dict(con.execute("SELECT codigo, perfil FROM reel NOT INDEXED").fetchall())
    de_rastro = {}
    for cod, per in con.execute("SELECT codigo, perfil FROM rastro_coleta NOT INDEXED"):
        if per is not None and (cod not in de_rastro or per < de_rastro[cod]):
            de_rastro[cod] = per
    cont_pe = {}
    for cod, etapa, estado in con.execute("SELECT codigo, etapa, estado FROM esteira NOT INDEXED"):
        perfil = de_reel.get(cod) or de_rastro.get(cod)
        k = (perfil, etapa, estado)
        cont_pe[k] = cont_pe.get(k, 0) + 1
    for (perfil, etapa, estado), k in cont_pe.items():
        por.setdefault(perfil or "(sem perfil)", {}).setdefault(etapa, {})[estado] = k
    sits = dict(con.execute("SELECT perfil, situacao FROM perfil").fetchall())
    for perfil in sorted(set(por) | set(sits), key=lambda s: s.lower()):
        cel = []
        for etapa in nomes:
            e = por.get(perfil, {}).get(etapa, {})
            base = sum(e.values())
            if not base:
                cel.append("")
                continue
            t = "%s/%s" % (e.get("feito", 0), base)
            if etapa == "coletado":
                t = "%s" % e.get("feito", 0)
                if e.get("pendente"):
                    t += " +%sp" % e["pendente"]
                if e.get("erro"):
                    t += " +%se" % e["erro"]
            elif e.get("erro"):
                t += " (%se)" % e["erro"]
            cel.append(t)
        w("| %s | %s | %s |" % (perfil, sits.get(perfil) or "", " | ".join(cel)))
    w("")
    con.close()
    tmp = saida + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))
    os.replace(tmp, saida)
    print("gravado:", saida, len(L), "linhas")


if __name__ == "__main__":
    main()

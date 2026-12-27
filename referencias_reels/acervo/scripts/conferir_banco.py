"""Aceite do banco (OS 01). Reconstrói duas vezes e confere.

Uso: conferir_banco.py
1. Tira a foto (tamanho e data) dos arquivos antigos; reconstrói o acervo.sqlite e mede o tempo.
2. Conta os códigos direto dos arquivos das três pastas, por expressão regular (sem usar o leitor
   do construtor), até os mesmos tamanhos do manifesto: é a contagem independente do mesmo instante.
3. Reconstrói de novo com o mesmo manifesto em _construcao\\segunda.sqlite e compara a contagem e
   o resumo (sha256 do conteúdo ordenado) de cada tabela, fora a meta.
4. Confere que nenhuma gravação caiu fora de acervo\\ e que os arquivos antigos que não são da
   coleta ficaram com o mesmo tamanho e a mesma data.
5. Busca "valor da sessão" na tabela de texto.
Grava _construcao\\aceite_os01.txt e imprime o mesmo.
"""
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io

AQUI = os.path.dirname(os.path.abspath(__file__))
CONSTRUIR = os.path.join(AQUI, "construir_banco.py")
SEGUNDA = os.path.join(io.CONSTRUCAO, "segunda.sqlite")
RX = re.compile(rb'"codigo"\s*:\s*"([^"]+)"')


def foto_antigos():
    """Tamanho e data dos arquivos antigos que a coleta não mexe."""
    saida = {}
    padroes = ["categorias/*", "moldes/*", "maquina/fichas/*.json", "maquina/fichas/_esqueletos/*.json", "maquina/vocab/*",
               "maquina/scripts/*.py", "scripts/*.py", "limpeza/natureza.jsonl", "passada_livre/fichas_livres.jsonl", "PERFIS_BAIXADOS.txt","seguidores.json", "ESTADO.md"]
    for p in padroes:
        for arq in glob.glob(os.path.join(io.RAIZ, p.replace("/", os.sep))):
            if os.path.isfile(arq):
                s = os.stat(arq)
                saida[io.rel(arq)] = (s.st_size, s.st_mtime_ns)
    return saida


def contar_independente(manifesto):
    cods = set()
    linhas = 0
    por_pasta = {}
    for pasta in io.PASTAS:
        for arq in sorted(glob.glob(os.path.join(io.RAIZ, pasta, "*.jsonl"))):
            k = io.rel(arq)
            if k not in manifesto["arquivos"]:
                continue
            with open(arq, "rb") as f:
                bruto = f.read(manifesto["arquivos"][k][0])
            for ln in bruto.split(b"\n"):
                if not ln.strip():
                    continue
                try:
                    json.loads(ln)
                except ValueError:
                    continue
                m = RX.search(ln)
                if m:
                    linhas += 1
                    cods.add(m.group(1).decode("utf-8"))
                    por_pasta[pasta] = por_pasta.get(pasta, 0) + 1
    return cods, linhas, por_pasta


def rodar(args):
    t = time.time()
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", CONSTRUIR] + args, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, time.time() - t, (r.stdout or "") + (r.stderr or "")


def main():
    S = []

    def w(*a):
        s = " ".join(str(x) for x in a)
        S.append(s)
        print(s)

    antes = foto_antigos()
    cod1, seg1, out1 = rodar([])
    w("1. Reconstrução inteira: código de saída %d, %.1f s (relógio de parede, com a coleta rodando)." % (cod1, seg1))
    if cod1 != 0:
        w(out1[-1500:])
        raise SystemExit(1)
    rel1 = json.load(open(os.path.join(io.CONSTRUCAO, "ultima_construcao.json"), encoding="utf-8"))
    man = json.load(open(os.path.join(io.CONSTRUCAO, "manifesto.json"), encoding="utf-8"))
    w("   etapas (s acumulados):", json.dumps(rel1["tempos"], sort_keys=True))
    w("   contagens:", json.dumps(rel1["contagens"], sort_keys=True))

    cods, linhas, por_pasta = contar_independente(man)
    con = sqlite3.connect("file:" + io.BANCO.replace("\\", "/") + "?mode=ro", uri=True)
    no_banco = con.execute("SELECT COUNT(*) FROM reel").fetchone()[0]
    conj_banco = {r[0] for r in con.execute("SELECT codigo FROM reel")}
    w("2. Códigos: banco %d; contagem independente dos arquivos %d (linhas %d: %s). %s"
      % (no_banco, len(cods), linhas, json.dumps(por_pasta, sort_keys=True), "BATE" if conj_banco == cods else "NÃO BATE"))
    if conj_banco != cods:
        w("   só no banco:", sorted(conj_banco - cods)[:5], "só nos arquivos:", sorted(cods - conj_banco)[:5])

    cod2, seg2, out2 = rodar(["--manifesto", os.path.join(io.CONSTRUCAO, "manifesto.json"), "--saida", SEGUNDA])
    rel2 = json.load(open(os.path.join(io.CONSTRUCAO, "ultima_construcao_segunda.json"), encoding="utf-8"))
    r1, r2 = rel1["resumo_por_tabela"], rel2["resumo_por_tabela"]
    dif = sorted(t for t in set(r1) | set(r2) if r1.get(t) != r2.get(t))
    w("3. Segunda reconstrução (mesmo manifesto): código %d, %.1f s. Tabelas comparadas: %d. Diferentes: %s. %s"
      % (cod2, seg2, len(r1), dif or "nenhuma", "IGUAL" if not dif and cod2 == 0 else "DIFERENTE"))
    for t in sorted(r1):
        w("   %-16s %8d linhas  %s  %s" % (t, r1[t][0], r1[t][1], "=" if r1.get(t) == r2.get(t) else "<> " + str(r2.get(t))))

    depois = foto_antigos()
    mudou = sorted(k for k in set(antes) | set(depois) if antes.get(k) != depois.get(k))
    w("4. Gravações vistas pelo gancho de auditoria: %d na primeira e %d na segunda; fora de acervo\\: %d e %d."
      % (rel1["gravacoes_vistas"], rel2["gravacoes_vistas"], len(rel1["gravacoes_fora_do_acervo"]), len(rel2["gravacoes_fora_do_acervo"])))
    w("   Arquivos antigos fotografados antes e depois (categorias, moldes, fichas, esqueletos, vocab, scripts, listas): %d; mudaram: %d %s"
      % (len(antes), len(mudou), mudou[:5] if mudou else ""))

    for q in ('"valor da sessão"', '"valor da sessao"', 'valor sessão', 'NEAR(valor sessão, 5)'):
        k = con.execute("SELECT COUNT(*) FROM texto WHERE texto MATCH ?", (q,)).fetchone()[0]
        w("5. Busca %s na tabela texto: %d linhas." % (q, k))
    ex = con.execute("SELECT t.codigo, r.perfil, snippet(texto, -1, '[', ']', ' ... ', 8) FROM texto t JOIN reel r ON r.codigo=t.codigo WHERE texto MATCH ? ORDER BY rank LIMIT 3",
                     ('"valor da sessão"',)).fetchall()
    for c, p, s in ex:
        w("   %s (%s): %s" % (c, p, " ".join(s.split())[:140]))
    con.close()
    try:
        os.remove(SEGUNDA)
    except OSError:
        pass
    ok = cod1 == 0 and cod2 == 0 and conj_banco == cods and not dif and not mudou and not rel1["gravacoes_fora_do_acervo"] and not rel2["gravacoes_fora_do_acervo"]
    w("RESULTADO:", "PASSOU" if ok else "FALHOU")
    with open(os.path.join(io.CONSTRUCAO, "aceite_os01.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(S) + "\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

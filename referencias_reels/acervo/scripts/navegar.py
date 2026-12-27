"""navegar.py (OS 06): pagina local do acervo. So biblioteca padrao; escuta so em 127.0.0.1.

Uso:  navegar.py [--porta 8765] [--banco caminho.sqlite]
Abre: http://127.0.0.1:8765/
Reusa achar.buscar (filtros e modos) e achar.usei (registro\\consultas.jsonl). Banco so para leitura.
"""
import argparse
import html
import json
import os
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io  # noqa: E402
import achar  # noqa: E402

BANCO = {"caminho": None}
TRAVA = threading.Lock()
E = html.escape
HOSTS_OK = ("127.0.0.1", "localhost")

CSS = """body{font-family:Segoe UI,Arial,sans-serif;max-width:1100px;margin:1em auto;padding:0 1em;color:#222;line-height:1.45}
h1{font-size:1.4em}form.busca{background:#f3f3f0;padding:.8em;border-radius:6px}
form.busca label{display:inline-block;margin:.25em .8em .25em 0;font-size:.9em}
input[type=text]{width:22em}table{border-collapse:collapse;width:100%}td,th{border-bottom:1px solid #ddd;padding:.35em .4em;
vertical-align:top;font-size:.92em;text-align:left}.aviso{background:#fff4d6;padding:.3em .6em;margin:.3em 0;border-radius:4px}
.ok{background:#e0f3e0;padding:.3em .6em;border-radius:4px}.pequeno{color:#666;font-size:.85em}pre{white-space:pre-wrap}
details{margin:.4em 0}h2{font-size:1.15em;margin-top:1.3em}"""


def con_ro():
    return io.abrir_banco(BANCO["caminho"])


def pagina(titulo, corpo):
    return ("<!doctype html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\"><title>%s</title><style>%s</style></head>"
            "<body><h1><a href=\"/\">Acervo de Reels</a> %s</h1>%s</body></html>" % (E(titulo), CSS, E(titulo), corpo))


def opcoes(valores, atual, vazio="(todos)"):
    s = "<option value=\"\">%s</option>" % vazio
    for v in valores:
        s += "<option value=\"%s\"%s>%s</option>" % (E(str(v)), " selected" if str(v) == str(atual or "") else "", E(str(v)))
    return s


def facetas_fechadas(con):
    """[(nome, [valores])] das facetas fechadas do banco (a pagina cresce com a tabela faceta)."""
    saida = []
    for (nome,) in con.execute("SELECT faceta FROM faceta WHERE tipo='fechada' ORDER BY faceta").fetchall():
        vs = [r[0] for r in con.execute("SELECT valor FROM valor WHERE faceta=? AND corrente=1 AND valor IS NOT NULL "
                                        "GROUP BY valor ORDER BY COUNT(*) DESC LIMIT 80", (nome,))]
        if vs:
            saida.append((nome, sorted(vs)))
    return saida


def formulario(q):
    con = con_ro()
    try:
        perfis = [r[0] for r in con.execute("SELECT perfil FROM perfil ORDER BY perfil")]
        nats = [r[0] for r in con.execute("SELECT valor FROM valor WHERE faceta='natureza_v1' AND corrente=1 GROUP BY valor ORDER BY valor")]
        facs = facetas_fechadas(con)
    finally:
        con.close()
    g = lambda k: (q.get(k) or [""])[0]  # noqa: E731
    f = "<form class=\"busca\" method=\"get\" action=\"/\">"
    f += "<label>Texto <input type=\"text\" name=\"texto\" value=\"%s\"></label>" % E(g("texto"))
    f += "<label>Modo <select name=\"modo\">%s</select></label>" % opcoes(achar.MODOS, g("modo") or "teses", "")
    f += "<label>Perfil <select name=\"perfil\">%s</select></label>" % opcoes(perfis, g("perfil"))
    f += "<label>Natureza <select name=\"natureza\">%s</select></label>" % opcoes(nats, g("natureza"))
    f += "<label>Ordem <select name=\"ordem\">%s</select></label>" % opcoes(("relevancia", "desempenho", "data"), g("ordem"), "(padrão)")
    f += "<label>Máximo por perfil <input type=\"text\" size=\"3\" name=\"max_por_perfil\" value=\"%s\"></label>" % E(g("max_por_perfil"))
    f += "<label>Limite <input type=\"text\" size=\"3\" name=\"limite\" value=\"%s\"></label>" % E(g("limite") or "20")
    f += "<label><input type=\"checkbox\" name=\"maduro\" value=\"1\"%s> só maduros</label>" % (" checked" if g("maduro") else "")
    f += "<label><input type=\"checkbox\" name=\"frase\" value=\"1\"%s> palavras em sequência</label>" % (" checked" if g("frase") else "")
    f += "<br>"
    for nome, vs in facs:
        f += "<label>%s <select name=\"f_%s\">%s</select></label>" % (E(nome), E(nome), opcoes(vs, g("f_" + nome)))
    f += "<br><button type=\"submit\">Buscar</button> <span class=\"pequeno\">Busca com texto fica registrada em registro\\consultas.jsonl.</span></form>"
    return f


def filtros_de(q):
    g = lambda k: (q.get(k) or [""])[0].strip()  # noqa: E731
    f = {"limite": 20}
    if g("limite").isdigit():
        f["limite"] = max(1, min(int(g("limite")), 500))
    if g("perfil"):
        f["perfil"] = [g("perfil")]
    if g("natureza"):
        f["natureza"] = g("natureza")
    if g("ordem"):
        f["ordem"] = g("ordem")
    if g("max_por_perfil").isdigit() and int(g("max_por_perfil")) > 0:
        f["max_por_perfil"] = int(g("max_por_perfil"))
    if g("maduro"):
        f["maduro"] = True
    if g("frase"):
        f["frase"] = True
    fac = ["%s=%s" % (k[2:], v[0]) for k, v in q.items() if k.startswith("f_") and v and v[0].strip()]
    if fac:
        f["faceta"] = fac
    if BANCO["caminho"]:
        f["banco"] = BANCO["caminho"]
    return f


def fmt_num(v, casas=None):
    if v is None:
        return ""
    try:
        return ("%.*f" % (casas, float(v))) if casas is not None else "{:,}".format(int(v)).replace(",", ".")
    except (TypeError, ValueError):
        return E(str(v))


def corte(s, n=160):
    s = " ".join(str(s or "").split())
    return E(s if len(s) <= n else s[: n - 1] + "...")


def pagina_busca(q):
    corpo = formulario(q)
    texto = (q.get("texto") or [""])[0]
    modo = (q.get("modo") or [""])[0]
    if not modo:
        modo = "teses"
    if not q.get("modo") and not texto:
        corpo += "<p class=\"pequeno\">Escolha o modo, digite palavras e busque. Busca vazia lista os mais recentes do modo.</p>"
    f = filtros_de(q)
    try:
        with TRAVA:
            res = achar.buscar(modo, texto, f, registrar=bool(texto.strip()))
    except Exception as ex:  # noqa: BLE001
        return pagina("busca", corpo + "<p class=\"aviso\">Erro na busca: %s</p>" % E(str(ex)))
    for a in res["avisos"]:
        corpo += "<p class=\"aviso\">%s</p>" % E(a)
    corpo += "<p>%d achados, mostrando %d (%.2f s).</p>" % (res["total"], len(res["linhas"]), res["tempo_s"])
    linhas = res["linhas"]
    if modo == "perfis":
        corpo += "<table><tr><th>Perfil</th><th>Tipo</th><th>Reels</th><th>Público</th><th>O que vende</th></tr>"
        for l in linhas:
            corpo += "<tr><td><a href=\"/?modo=teses&amp;perfil=%s\">%s</a></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                urllib.parse.quote(str(l["perfil"])), E(str(l["perfil"])), E(str(l.get("tipo") or "")), l["n_reels"],
                corte(l.get("publico"), 90), corte(l.get("o_que_vende"), 90))
        return pagina("busca", corpo + "</table>")
    cods = [l["codigo"] for l in linhas if l.get("codigo")]
    extra = {}
    if cods:
        con = con_ro()
        try:
            if con.execute("SELECT 1 FROM sqlite_master WHERE name='ficha_livre'").fetchone():
                for i in range(0, len(cods), 500):
                    lote = cods[i:i + 500]
                    for r in con.execute("SELECT codigo, gancho, tese FROM ficha_livre WHERE codigo IN (%s)" % ",".join("?" * len(lote)), lote):
                        extra[r["codigo"]] = r
        finally:
            con.close()
    corpo += "<table><tr><th>Código</th><th>Perfil</th><th>Views</th><th>Desempenho</th><th>Gancho</th><th>Tese</th><th>Instagram</th></tr>"
    for l in linhas:
        c = l.get("codigo")
        ex = extra.get(c)
        z = l.get("views_z", l.get("razao"))
        gancho = (ex["gancho"] if ex else None) or l.get("gancho_ficha") or l.get("gancho_tela") or ""
        tese = (ex["tese"] if ex else None) or l.get("tese") or ""
        extra_txt = ""
        if modo == "dores" and l.get("frase"):
            extra_txt = "<br><span class=\"pequeno\">dor %s: %s</span>" % (E(str(l.get("nome"))), corte(l["frase"], 140))
        url = l.get("url") or "https://www.instagram.com/reel/%s/" % c
        corpo += "<tr><td><a href=\"/reel/%s\">%s</a></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s%s</td><td><a href=\"%s\" rel=\"noopener\">abrir</a></td></tr>" % (
            urllib.parse.quote(str(c)), E(str(c)), E(str(l.get("perfil") or "")), fmt_num(l.get("visualizacoes")),
            fmt_num(z, 2), corte(gancho, 120), corte(tese, 170), extra_txt, E(str(url)))
    return pagina("busca", corpo + "</table>")


def pagina_reel(codigo, msg=""):
    con = con_ro()
    try:
        r = con.execute("SELECT * FROM reel WHERE codigo=?", (codigo,)).fetchone()
        if r is None:
            return None
        corpo = ("<p class=\"ok\">%s</p>" % E(msg)) if msg else ""
        url = r["url"] or "https://www.instagram.com/reel/%s/" % codigo
        corpo += "<p><a href=\"%s\" rel=\"noopener\">Abrir no Instagram</a> | <a href=\"/?modo=teses&amp;perfil=%s\">outros Reels do perfil</a></p>" % (
            E(url), urllib.parse.quote(str(r["perfil"])))
        corpo += ("<form method=\"post\" action=\"/usei\"><input type=\"hidden\" name=\"codigo\" value=\"%s\">"
                  "<button type=\"submit\">usei</button> <span class=\"pequeno\">marca este Reel como usado na última consulta que o devolveu.</span></form>" % E(codigo))
        corpo += "<h2>Campos do Reel</h2><table>"
        longos = ("transcricao", "legenda", "texto_tela")
        for k in r.keys():
            if k in longos:
                continue
            corpo += "<tr><th>%s</th><td>%s</td></tr>" % (E(k), E(str(r[k])) if r[k] is not None else "")
        corpo += "</table>"
        for k in longos:
            if r[k]:
                corpo += "<details><summary>%s</summary><pre>%s</pre></details>" % (E(k), E(str(r[k])))
        # ficha livre
        fl = con.execute("SELECT * FROM ficha_livre WHERE codigo=?", (codigo,)).fetchone() if con.execute(
            "SELECT 1 FROM sqlite_master WHERE name='ficha_livre'").fetchone() else None
        corpo += "<h2>Ficha livre</h2>"
        if fl is None:
            corpo += "<p class=\"pequeno\">Este Reel não tem ficha livre.</p>"
        else:
            corpo += "<table>"
            for k in fl.keys():
                v = fl[k]
                if k in ("codigo", "blocos") or v in (None, "", "[]"):
                    continue
                try:
                    p = json.loads(v)
                    if isinstance(p, list):
                        v = "; ".join(str(x) for x in p)
                except (TypeError, ValueError):
                    pass
                corpo += "<tr><th>%s</th><td>%s</td></tr>" % (E(k), E(str(v)))
            corpo += "</table>"
            blocos = []
            try:
                blocos = json.loads(fl["blocos"] or "[]")
            except ValueError:
                pass
            if blocos:
                corpo += "<h2>Blocos (posição em % do Reel)</h2><table><tr><th>n</th><th>início</th><th>o que faz</th></tr>"
                for b in blocos:
                    if isinstance(b, dict):
                        corpo += "<tr><td>%s</td><td>%s%%</td><td>%s</td></tr>" % (E(str(b.get("n", ""))), E(str(b.get("inicio_pct", ""))), E(str(b.get("faz", ""))))
                corpo += "</table>"
        # facetas correntes
        corpo += "<h2>Valores de faceta correntes</h2><table><tr><th>Faceta</th><th>Valor</th><th>Meio</th><th>Versão</th></tr>"
        for v in con.execute("SELECT faceta, valor, meio, versao FROM valor WHERE codigo=? AND corrente=1 AND valor IS NOT NULL ORDER BY faceta, ordem", (codigo,)):
            corpo += "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (E(v["faceta"]), corte(v["valor"], 400), E(str(v["meio"] or "")), E(str(v["versao"] or "")))
        corpo += "</table>"
        # duplica
        dup = []
        for (v,) in con.execute("SELECT valor FROM valor WHERE codigo=? AND faceta='duplica' AND corrente=1 AND valor IS NOT NULL ORDER BY ordem", (codigo,)):
            try:
                p = json.loads(v)
                dup += [str(x) for x in p] if isinstance(p, list) else [str(p)]
            except ValueError:
                dup.append(str(v))
        corpo += "<h2>Reels quase iguais (duplica)</h2>"
        if dup:
            corpo += "<ul>" + "".join("<li><a href=\"/reel/%s\">%s</a></li>" % (urllib.parse.quote(d), E(d)) for d in dup) + "</ul>"
        else:
            corpo += "<p class=\"pequeno\">Nenhum.</p>"
        # OS 11: duplicata por vetor e vizinhos (camadas duplica_vetor, vizinhos_fala, vizinhos_tese)
        for faceta, titulo in (("duplica_vetor", "Reels que começam igual (duplica por vetor)"),
                               ("vizinhos_fala", "Vizinhos pela fala (o que foi dito)"),
                               ("vizinhos_tese", "Vizinhos pela tese (a ideia)")):
            cods = [str(v) for (v,) in con.execute("SELECT valor FROM valor WHERE codigo=? AND faceta=? AND corrente=1 AND valor IS NOT NULL ORDER BY ordem", (codigo, faceta))]
            corpo += "<h2>%s</h2>" % E(titulo)
            if not cods:
                corpo += "<p class=\"pequeno\">Nenhum.</p>"
                continue
            corpo += "<ul>"
            for c in cods:
                t = con.execute("SELECT r.perfil, f.tese FROM reel r LEFT JOIN ficha_livre f USING(codigo) WHERE r.codigo=?", (c,)).fetchone() \
                    if con.execute("SELECT 1 FROM sqlite_master WHERE name='ficha_livre'").fetchone() else None
                resto = " @%s: %s" % (t["perfil"], corte(t["tese"] or "", 140)) if t else ""
                corpo += "<li><a href=\"/reel/%s\">%s</a>%s</li>" % (urllib.parse.quote(c), E(c), resto)
            corpo += "</ul>"
        return pagina(codigo, corpo)
    finally:
        con.close()


class Manejador(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _host_ok(self):
        h = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        return h in HOSTS_OK

    def _enviar(self, codigo, texto, tipo="text/html; charset=utf-8", extra=None):
        b = texto.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(b)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if not self._host_ok():
            return self._enviar(403, pagina("recusado", "<p>Host recusado.</p>"))
        u = urllib.parse.urlparse(self.path)
        q = urllib.parse.parse_qs(u.query)
        try:
            if u.path == "/":
                return self._enviar(200, pagina_busca(q))
            if u.path.startswith("/reel/"):
                cod = urllib.parse.unquote(u.path[6:])
                p = pagina_reel(cod, (q.get("msg") or [""])[0])
                if p is None:
                    return self._enviar(404, pagina("não achei", "<p>Reel %s não existe no banco.</p>" % E(cod)))
                return self._enviar(200, p)
        except Exception as ex:  # noqa: BLE001
            return self._enviar(500, pagina("erro", "<p class=\"aviso\">Erro: %s</p>" % E(str(ex))))
        return self._enviar(404, pagina("não achei", "<p>Página inexistente.</p>"))

    def do_POST(self):
        if not self._host_ok():
            return self._enviar(403, pagina("recusado", "<p>Host recusado.</p>"))
        if self.path != "/usei":
            return self._enviar(404, pagina("não achei", "<p>Página inexistente.</p>"))
        n = min(int(self.headers.get("Content-Length") or 0), 10000)
        d = urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
        cod = (d.get("codigo") or [""])[0].strip()
        if not cod:
            return self._enviar(400, pagina("erro", "<p class=\"aviso\">Faltou o código.</p>"))
        with TRAVA:
            ok, msg = achar.usei(cod)
        self._enviar(303, "", extra={"Location": "/reel/%s?msg=%s" % (urllib.parse.quote(cod), urllib.parse.quote(msg if ok else "não marcou: " + msg))})


def criar_servidor(porta=8765, banco=None):
    BANCO["caminho"] = banco
    return ThreadingHTTPServer(("127.0.0.1", porta), Manejador)


def principal(argv=None):
    ap = argparse.ArgumentParser(description="Página local do acervo (OS 06).")
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--banco", help="outro .sqlite (teste)")
    a = ap.parse_args(argv)
    srv = criar_servidor(a.porta, a.banco)
    print("Acervo em http://127.0.0.1:%d/  (Ctrl+C para parar)" % a.porta)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(principal())

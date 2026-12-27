"""achar.py (OS 05): busca do acervo por palavra, com 9 modos. Contrato: acervo\\CONTRATO.md; plano 2.10.

Uso:
  achar.py MODO "texto" [--perfil P] [--natureza N] [--faceta nome=valor] [--ordem desempenho|data|relevancia]
                        [--max-por-perfil N] [--maduro] [--lente L] [--limite N] [--json] [--para-gerador]
                        [--frase] [--sentido] [--teste]
  achar.py usei CODIGO          marca o Reel como usado na ultima consulta que o devolveu
Modos: ganchos teses discussoes exemplos obras frases perfis chamadas.

Como funcao (OS 06 e OS 11 importam):
  import achar; r = achar.buscar("teses", "valor da sessao", {"limite": 20, "perfil": ["x"]}, registrar=False)
  r = {"modo", "texto", "linhas": [...], "total": N achados antes do limite, "avisos": [...], "tempo_s"}
Filtros (dict): perfil (texto ou lista), natureza, faceta (lista de "nome=valor"), ordem, max_por_perfil,
maduro (bool), lente, limite (padrao 20), para_gerador (bool), frase (bool), sentido (bool), sentido_fonte
(ambas, fala, ficha), banco (caminho).
Sentido (OS 11): ordena pelo cosseno entre a pergunta e os vetores de vetores_acervo.py (melhor unidade por Reel;
linha ganha "sim" e "unidade"); todos os filtros valem; com para_gerador so o vetor da ficha; sem vetores, avisa e cai
no texto. Carrega o modelo local (cerca de 0,5 GB, uns segundos): fora do teste, rode sob vaga de memoria.
Texto: cada palavra vira um termo FTS5 (todas precisam aparecer); sem acento e sem caixa. --frase exige a sequencia.
Anti-cópia: para_gerador devolve so tese, crenca, forma e blocos "faz"; um campo com 6 palavras seguidas iguais
as da transcricao, legenda ou texto de tela do mesmo Reel e cortado na saida.
So le o banco; so grava registro\\consultas.jsonl.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import sqlite3
import sys
import time
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io  # noqa: E402

MODOS = ("ganchos", "teses", "discussoes", "exemplos", "obras", "frases", "dores", "perfis", "chamadas")
DORES = os.path.join(io.ACERVO, "lastro", "gestao-clinica", "dores.jsonl")
CONSULTAS = os.path.join(io.REGISTRO, "consultas.jsonl")
N_COPIA = 6
LIMITE_PADRAO = 20
TOPO_SEGMENTO = 600
TOPO_SENTIDO = 2000  # busca por sentido: quantos Reels (os mais proximos) entram em total/limite


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn")


def tokens(s):
    return re.findall(r"[a-z0-9]+", sem_acento(str(s).lower()))


def palavras_copia(s):
    return re.findall(r"[0-9a-zà-ÿ]+", (s or "").lower())


def copia(fonte, frase, n=N_COPIA):
    """Primeira sequencia de n palavras da frase que aparece igual na fonte, ou ''."""
    pf, pt = palavras_copia(frase), palavras_copia(fonte)
    if len(pf) < n or len(pt) < n:
        return ""
    gr = {tuple(pt[i:i + n]) for i in range(len(pt) - n + 1)}
    for i in range(len(pf) - n + 1):
        if tuple(pf[i:i + n]) in gr:
            return " ".join(pf[i:i + n])
    return ""


def _lista(v):
    if v in (None, ""):
        return []
    if isinstance(v, list):
        return v
    try:
        x = json.loads(v)
        return x if isinstance(x, list) else [x]
    except (ValueError, TypeError):
        return [v]


def _expr(toks, frase=False, colunas=None):
    if frase and len(toks) > 1:
        e = '"%s"' % " ".join(toks)
    else:
        e = " AND ".join('"%s"' % t for t in toks)
    if colunas:
        e = "{%s} : (%s)" % (" ".join(colunas), e)
    return e


class Busca:
    def __init__(self, modo, texto, f):
        self.modo = modo
        self.texto = (texto or "").strip()
        self.f = f
        self.avisos = []
        self.con = io.abrir_banco(f.get("banco"))
        self.toks = tokens(self.texto)
        self._facetas = {}

    # ---------- apoio ----------
    def aviso(self, a):
        if a not in self.avisos:
            self.avisos.append(a)

    def tem_tabela(self, nome):
        return self.con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (nome,)).fetchone() is not None

    def fts(self, tabela, colunas):
        """{codigo: bm25} dos que casam com o texto; vazio com aviso se a tabela nao existe."""
        if not self.toks:
            return {}
        if not self.tem_tabela(tabela):
            self.aviso("banco sem a tabela %s (reconstrua o banco)" % tabela)
            return {}
        e = _expr(self.toks, self.f.get("frase"), colunas)
        saida = {}
        try:
            for cod, r in self.con.execute("SELECT codigo, bm25(%s) FROM %s WHERE %s MATCH ?" % (tabela, tabela, tabela), (e,)):
                if cod not in saida or r < saida[cod]:
                    saida[cod] = r
        except sqlite3.OperationalError as ex:
            self.aviso("busca recusada pelo FTS5: %s" % ex)
        return saida

    def faceta(self, nome):
        """{codigo: [valores]} da faceta corrente (ordem preservada); {} se nao ha linhas."""
        if nome not in self._facetas:
            d = {}
            for cod, v in self.con.execute("SELECT codigo, valor FROM valor WHERE faceta=? AND corrente=1 ORDER BY codigo, ordem", (nome,)):
                d.setdefault(cod, []).append(v)
            self._facetas[nome] = d
        return self._facetas[nome]

    def faceta_resolvida(self, nome):
        for n in (nome, nome + "_l1", nome + "_v1", nome + "_livre_v1"):
            if self.faceta(n):
                return n
        return None

    def perfis_map(self):
        if not hasattr(self, "_perfis"):
            self._perfis = dict(self.con.execute("SELECT codigo, perfil FROM reel"))
        return self._perfis

    def hidratar(self, codigos, colunas):
        codigos = list(codigos)
        saida = {}
        for i in range(0, len(codigos), 500):
            lote = codigos[i:i + 500]
            q = "SELECT codigo, %s FROM reel WHERE codigo IN (%s)" % (", ".join(colunas), ",".join("?" * len(lote)))
            for r in self.con.execute(q, lote):
                saida[r[0]] = dict(zip(colunas, r[1:]))
        return saida

    # ---------- filtros ----------
    def filtrar(self, cods):
        f = self.f
        pm = self.perfis_map()
        cods = [c for c in cods if c in pm]  # so Reel do acervo
        if f.get("perfil"):
            ps = f["perfil"] if isinstance(f["perfil"], (list, tuple)) else str(f["perfil"]).split(",")
            ps = {p.strip().lstrip("@").lower() for p in ps if p.strip()}
            cods = [c for c in cods if (pm[c] or "").lower() in ps]
        if f.get("natureza"):
            nome = "natureza_l1" if self.faceta("natureza_l1") else "natureza_v1"
            d = self.faceta(nome)
            if not d:
                self.aviso("natureza: faceta ainda vazia, filtro nao aplicado")
            else:
                alvo = {sem_acento(x).lower().strip() for x in str(f["natureza"]).split(",")}
                cods = [c for c in cods if any(sem_acento(str(v)).lower().strip() in alvo for v in d.get(c, []))]
                if nome != "natureza_l1":
                    self.aviso("natureza: camada natureza_l1 ainda nao existe; usado natureza_v1")
        for par in f.get("faceta") or []:
            if "=" not in par:
                self.aviso("faceta sem '=': %r ignorada" % par)
                continue
            nome, val = par.split("=", 1)
            real = self.faceta_resolvida(nome.strip())
            if not real:
                self.aviso("faceta %s: ainda vazia, filtro nao aplicado" % nome.strip())
                continue
            if real != nome.strip():
                self.aviso("faceta %s resolvida como %s" % (nome.strip(), real))
            d = self.faceta(real)
            alvo = {sem_acento(x).lower().strip() for x in val.split(",")}
            cods = [c for c in cods if any(sem_acento(str(v)).lower().strip() in alvo for v in d.get(c, []))]
        if f.get("maduro"):
            d = self.faceta("maduro")
            if not d:
                self.aviso("maduro: faceta ainda vazia, filtro nao aplicado")
            else:
                cods = [c for c in cods if any(str(v) in ("1", "1.0", "True", "sim") for v in d.get(c, []))]
        if f.get("lente"):
            self.aviso("lente %s: ainda sem lente que filtre; aceita e nao filtra" % f["lente"])
        return cods

    def sentido(self):
        """OS 11: {codigo: (similaridade, unidade)} pela pergunta, ou None (com aviso) se cai na busca por texto."""
        if not self.texto:
            self.aviso("--sentido sem texto: ignorado")
            return None
        fonte = self.f.get("sentido_fonte") or "ambas"
        if self.f.get("para_gerador"):
            fontes = ("ficha",)  # o gerador so usa o vetor da ficha (anti-copia)
        else:
            fontes = {"ficha": ("ficha",), "fala": ("transcricao",)}.get(fonte, ("transcricao", "ficha"))
        try:
            import vetores_acervo as va
            r, avisos = va.ranking_sentido(self.texto, fontes)
        except Exception as ex:  # sem numpy, sem modelo, arquivo ruim: cai no texto
            r, avisos = None, ["falha nos vetores (%s)" % ex]
        for a in avisos:
            self.aviso(a)
        if r is None:
            self.aviso("--sentido: sem vetores; busca por texto no lugar")
            return None
        return r

    def metrica(self):
        """(nome, {codigo: numero}) usada em --ordem desempenho."""
        for nome in ("views_z", "razao"):
            d = self.faceta(nome)
            if d:
                m = {}
                for c, v in d.items():
                    try:
                        m[c] = float(v[0])
                    except (TypeError, ValueError):
                        pass
                return nome, m
        self.aviso("desempenho: views_z e razao ainda vazias; ordenado por visualizacoes")
        return "visualizacoes", {c: v for c, v in self.con.execute("SELECT codigo, visualizacoes FROM reel") if v is not None}

    def ordenar(self, cods, score=None, prioridade=None):
        """cods ja filtrados; score {cod: bm25 menor melhor}; prioridade {cod: 0 melhor}."""
        ordem = self.f.get("ordem") or ("relevancia" if self.toks and score else "data")
        score = score or {}
        prioridade = prioridade or {}
        if ordem == "desempenho":
            nome, m = self.metrica()
            chave = lambda c: (c not in m, -m.get(c, 0.0), c)
        elif ordem == "data":
            datas = dict(self.con.execute("SELECT codigo, data FROM reel"))
            return sorted(sorted(cods), key=lambda c: str(datas.get(c) or ""), reverse=True)
        else:
            chave = lambda c: (prioridade.get(c, 0), score.get(c, 0.0), c)
        return sorted(cods, key=chave)

    def limitar(self, cods):
        pm = self.perfis_map()
        mp = self.f.get("max_por_perfil")
        if mp:
            cont, saida = {}, []
            for c in cods:
                p = pm.get(c)
                cont[p] = cont.get(p, 0) + 1
                if cont[p] <= int(mp):
                    saida.append(c)
            cods = saida
        return cods

    # ---------- universos sem texto ----------
    def universo(self, sql):
        return [r[0] for r in self.con.execute(sql)]

    # ---------- montagem de linhas ----------
    def base(self, cods, extra_cols=()):
        cols = ["perfil", "url", "data", "visualizacoes"] + list(extra_cols)
        h = self.hidratar(cods, cols)
        nome, m = self._metrica_exibir()
        linhas = []
        for c in cods:
            r = h.get(c, {})
            linha = {"codigo": c, "perfil": r.get("perfil"), "url": r.get("url"), "data": r.get("data"),
                     "visualizacoes": r.get("visualizacoes")}
            if m is not None:
                linha[nome] = m.get(c)
            linhas.append((linha, r))
        return linhas

    def _metrica_exibir(self):
        for nome in ("views_z", "razao"):
            d = self.faceta(nome)
            if d:
                m = {}
                for c, v in d.items():
                    try:
                        m[c] = float(v[0])
                    except (TypeError, ValueError):
                        pass
                return nome, m
        return None, None

    def ficha(self, cods):
        saida = {}
        if not self.tem_tabela("ficha_livre"):
            self.aviso("banco sem a tabela ficha_livre (reconstrua o banco)")
            return saida
        cods = list(cods)
        for i in range(0, len(cods), 500):
            lote = cods[i:i + 500]
            cur = self.con.execute("SELECT * FROM ficha_livre WHERE codigo IN (%s)" % ",".join("?" * len(lote)), lote)
            nomes = [d[0] for d in cur.description]
            for r in cur:
                saida[r[0]] = dict(zip(nomes, r))
        return saida

    def para_gerador(self, cods):
        """Campos abstratos, com a trava de 6 palavras contra a fonte do mesmo Reel."""
        fichas = self.ficha(cods)
        fontes = self.hidratar(cods, ["perfil", "transcricao", "legenda", "texto_tela"])
        linhas = []
        for c in cods:
            fi = fichas.get(c)
            fr = fontes.get(c, {})
            fonte = " ".join(str(fr.get(k) or "") for k in ("transcricao", "legenda", "texto_tela"))
            cortados = []

            def seguro(nome, txt):
                if txt and copia(fonte, txt):
                    cortados.append(nome)
                    return None
                return txt
            if fi:
                faz = []
                for b in _lista(fi.get("blocos")):
                    t = b.get("faz") if isinstance(b, dict) else None
                    if t:
                        faz.append(seguro("blocos", t))
                linha = {"codigo": c, "perfil": fr.get("perfil"), "tese": seguro("tese", fi.get("tese")),
                         "crenca_contestada": seguro("crenca_contestada", fi.get("crenca_contestada")),
                         "forma": seguro("forma", fi.get("forma_livre")), "blocos_faz": [x for x in faz if x]}
            else:
                linha = {"codigo": c, "perfil": fr.get("perfil"), "tese": None, "crenca_contestada": None, "forma": None,
                         "blocos_faz": [], "sem_ficha": True}
            if cortados:
                linha["cortado_por_copia"] = sorted(set(cortados))
            linhas.append(linha)
        return linhas

    # ---------- modos ----------
    def executar(self):
        m = self.modo
        if self.f.get("sentido") and m in ("perfis", "dores", "frases"):
            self.aviso("--sentido nao se aplica ao modo %s; busca por palavra" % m)
        if m == "perfis":
            return self.m_perfis()
        if m == "dores":
            return self.m_dores()
        if m == "frases":
            self.aviso("frases: vazio por ora (entra na onda 3)")
            return [], 0
        return getattr(self, "m_" + m)()

    def _fechar(self, cods, score, prioridade, total_antes, montar):
        sim = self.sentido() if self.f.get("sentido") else None
        if sim is not None:  # por sentido: todos os Reels com vetor, ordenados pela similaridade; filtros valem igual
            cods = list(sim)
            score = {c: -s for c, (s, _) in sim.items()}
            prioridade = None
        cods = self.filtrar(cods)
        cods = self.ordenar(cods, score, prioridade)
        if sim is not None:
            cods = cods[:TOPO_SENTIDO]
        cods = self.limitar(cods)
        total = len(cods)
        cods = cods[: int(self.f.get("limite") or LIMITE_PADRAO)]
        if self.f.get("para_gerador"):
            base = {l["codigo"]: l for l, _ in self.base(cods)}
            linhas = []
            for l in self.para_gerador(cods):
                l = dict(l)
                for k in ("url", "data"):
                    if k in base.get(l["codigo"], {}):
                        l[k] = base[l["codigo"]][k]
                linhas.append(l)
        else:
            linhas = montar(cods)
        if sim is not None:
            for l in linhas:
                s = sim.get(l.get("codigo"))
                if s:
                    l["sim"] = round(s[0], 4)
                    if not self.f.get("para_gerador"):
                        l["unidade"] = s[1]
        return linhas, total

    def m_ganchos(self):
        a = dict(self.fts("texto_ficha", ["gancho"]))
        for c, r in self.fts("texto", ["texto_tela"]).items():
            a[c] = min(r, a[c]) if c in a else r
        b = self.fts("texto", ["texto_tela", "transcricao"])  # uma consulta so: as palavras podem estar uma na tela e outra na fala
        if self.toks:
            score = dict(b)
            score.update(a)
            prio = {c: (0 if c in a else 1) for c in score}
            cods = list(score)
            # entre os que so casam na fala, sobe quem casa nas primeiras 25 palavras
            resto = sorted((c for c in cods if prio[c] == 1), key=lambda c: score[c])[:TOPO_SEGMENTO]
            h = self.hidratar(resto, ["transcricao"])
            ts = set(self.toks)
            for c in resto:
                ini = set(tokens(" ".join((h.get(c, {}).get("transcricao") or "").split()[:25])))
                if ts <= ini:
                    prio[c] = 0
        else:
            cods = self.universo("SELECT codigo FROM reel WHERE gancho_tela IS NOT NULL AND gancho_tela<>'' "
                                 "UNION SELECT codigo FROM ficha_livre WHERE gancho IS NOT NULL AND gancho<>''") \
                if self.tem_tabela("ficha_livre") else self.universo("SELECT codigo FROM reel WHERE gancho_tela<>''")
            score, prio = {}, {}

        def montar(cods):
            fi = self.ficha(cods)
            out = []
            for l, r in self.base(cods, ["gancho_tela", "transcricao"]):
                l["gancho_tela"] = r.get("gancho_tela")
                l["fala_25"] = " ".join((r.get("transcricao") or "").split()[:25])
                l["gancho_ficha"] = (fi.get(l["codigo"]) or {}).get("gancho")
                out.append(l)
            return out
        return self._fechar(cods, score, prio, None, montar)

    def _por_ficha(self, colunas, campos, universo_sql):
        if self.toks:
            score = self.fts("texto_ficha", colunas)
            cods = list(score)
        else:
            score = {}
            cods = self.universo(universo_sql) if self.tem_tabela("ficha_livre") else []
            if not cods:
                self.aviso("sem ficha livre no banco (reconstrua o banco)")

        def montar(cods):
            fi = self.ficha(cods)
            out = []
            for l, r in self.base(cods):
                for k in campos:
                    l[k] = (fi.get(l["codigo"]) or {}).get(k)
                out.append(l)
            return out
        return cods, score, montar

    def m_teses(self):
        cods, score, montar = self._por_ficha(["tese", "em_uma_frase", "crenca_contestada", "virada"], ["tese", "crenca_contestada"],
                                              "SELECT codigo FROM ficha_livre WHERE tese<>''")
        return self._fechar(cods, score, None, None, montar)

    def m_discussoes(self):
        self.aviso("discussoes: por ora so as teses agrupadas pela busca; os polos chegam na onda 4")
        cods, score, montar = self._por_ficha(["tese", "em_uma_frase", "crenca_contestada", "virada"], ["tese", "crenca_contestada"],
                                              "SELECT codigo FROM ficha_livre WHERE tese<>''")

        def montar2(cs):
            out = montar(cs)
            for l in out:
                l["grupo"] = self.texto or "(sem texto)"
            return out
        return self._fechar(cods, score, None, None, montar2)

    def m_exemplos(self):
        cods, score, montar = self._por_ficha(["exemplo_central"], ["exemplo_central"],
                                              "SELECT codigo FROM ficha_livre WHERE exemplo_central<>''")
        return self._fechar(cods, score, None, None, montar)

    def m_obras(self):
        score = self.fts("texto_ficha", ["autores_obras"])
        cods = set(score)
        camada = None
        for nome in ("obras_l1", "obras", "obra_assunto"):
            if self.faceta(nome):
                camada = nome
                break
        if camada:
            d = self.faceta(camada)
            for c, vs in d.items():
                if not self.toks or set(self.toks) <= set(tokens(" ".join(str(v) for v in vs))):
                    cods.add(c)
                    score.setdefault(c, 0.0)
        else:
            self.aviso("obras: camada de obras da OS 04 ainda nao existe; so autores e obras da ficha")
        if not self.toks and self.tem_tabela("ficha_livre"):
            cods |= set(self.universo("SELECT codigo FROM ficha_livre WHERE (obras<>'[]' AND obras IS NOT NULL) OR (autores<>'[]' AND autores IS NOT NULL)"))

        def montar(cs):
            fi = self.ficha(cs)
            out = []
            d = self.faceta(camada) if camada else {}
            for l, r in self.base(cs):
                f = fi.get(l["codigo"]) or {}
                l["obras"] = _lista(f.get("obras"))
                l["autores"] = _lista(f.get("autores"))
                if camada:
                    l["camada_obras"] = d.get(l["codigo"])
                out.append(l)
            return out
        return self._fechar(list(cods), score, None, None, montar)

    def m_chamadas(self):
        com = None
        for nome in ("comercial", "comercial_l1"):
            if self.faceta(nome):
                com = nome
                break
        if not com:
            self.aviso("chamadas: camada comercial ainda nao existe; so as ultimas 30 palavras da fala")
        d = self.faceta(com) if com else {}
        if self.toks:
            score = self.fts("texto", ["transcricao"])
            if com:
                for c, vs in d.items():
                    if set(self.toks) <= set(tokens(" ".join(str(v) for v in vs))):
                        score.setdefault(c, 0.0)
            cods = list(score)
            prio = {c: (0 if c in d else 1) for c in cods}
            resto = sorted((c for c in cods if prio[c] == 1), key=lambda c: score[c])[:TOPO_SEGMENTO]
            h = self.hidratar(resto, ["transcricao"])
            ts = set(self.toks)
            for c in resto:
                fim = set(tokens(" ".join((h.get(c, {}).get("transcricao") or "").split()[-30:])))
                if ts <= fim:
                    prio[c] = 0
        else:
            cods = self.universo("SELECT codigo FROM reel WHERE tem_transcricao=1")
            score = {}
            prio = {c: (0 if c in d else 1) for c in cods}

        def montar(cs):
            out = []
            for l, r in self.base(cs, ["transcricao"]):
                l["chamada_30"] = " ".join((r.get("transcricao") or "").split()[-30:])
                if com:
                    l["comercial"] = d.get(l["codigo"])
                out.append(l)
            return out
        return self._fechar(cods, score, prio, None, montar)

    def m_dores(self):
        if not os.path.isfile(DORES):
            self.aviso("dores.jsonl nao encontrado")
            return [], 0
        achados = []
        with open(DORES, "rb") as fh:
            for ln in fh.read().decode("utf-8-sig", errors="replace").split("\n"):
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    o = json.loads(ln)
                except ValueError:
                    continue
                nome_tok = tokens(o.get("nome", ""))
                for fr in o.get("frases") or []:
                    if not isinstance(fr, dict) or not fr.get("codigo"):
                        continue
                    alvo = " ".join(nome_tok + tokens(fr.get("frase", "")))
                    if not self.toks or all(t in alvo for t in self.toks):  # trecho de palavra vale
                        achados.append((o.get("id"), o.get("nome"), fr))
        por_cod = {}
        for did, nome, fr in achados:
            por_cod.setdefault(fr["codigo"], []).append((did, nome, fr))
        cods = self.filtrar(list(por_cod))
        cods = self.ordenar(cods)
        cods = self.limitar(cods)
        total = len(cods)
        cods = cods[: int(self.f.get("limite") or LIMITE_PADRAO)]
        out = []
        pm = self.perfis_map()
        for c in cods:
            for did, nome, fr in por_cod[c]:
                l = {"codigo": c, "perfil": pm.get(c), "dor": did, "nome": nome}
                if not self.f.get("para_gerador"):
                    l["frase"] = fr.get("frase")
                out.append(l)
        return out, total

    def m_perfis(self):
        if self.f.get("natureza") or self.f.get("faceta") or self.f.get("maduro"):
            self.aviso("perfis: filtros de faceta e natureza nao se aplicam a perfil; ignorados")
        if self.f.get("lente"):
            self.aviso("lente %s: ainda sem lente que filtre; aceita e nao filtra" % self.f["lente"])
        cur = self.con.execute("SELECT * FROM perfil ORDER BY perfil")
        nomes = [d[0] for d in cur.description]
        n_reels = dict(self.con.execute("SELECT perfil, COUNT(*) FROM reel GROUP BY perfil"))
        ps = None
        if self.f.get("perfil"):
            p = self.f["perfil"] if isinstance(self.f["perfil"], (list, tuple)) else str(self.f["perfil"]).split(",")
            ps = {x.strip().lstrip("@").lower() for x in p}
        out = []
        for r in cur:
            d = dict(zip(nomes, r))
            if ps is not None and d["perfil"].lower() not in ps:
                continue
            if self.toks:
                alvo = " ".join(tokens(" ".join(str(d.get(k) or "") for k in nomes if k not in ("extras", "origem"))))
                if not all(t in alvo for t in self.toks):  # trecho de palavra vale: "psicologo" acha "psicologos"
                    continue
            d["n_reels"] = n_reels.get(d["perfil"], 0)
            out.append(d)
        out.sort(key=lambda d: (-d["n_reels"], d["perfil"]))
        total = len(out)
        return out[: int(self.f.get("limite") or LIMITE_PADRAO)], total


def buscar(modo, texto="", filtros=None, registrar=False):
    """Busca em um modo. Devolve dict (ver topo do arquivo). registrar=True acrescenta a linha em consultas.jsonl."""
    t0 = time.time()
    if modo not in MODOS:
        raise ValueError("modo desconhecido: %s (use um de %s)" % (modo, ", ".join(MODOS)))
    f = dict(filtros or {})
    b = Busca(modo, texto, f)
    try:
        linhas, total = b.executar()
    finally:
        b.con.close()
    res = {"modo": modo, "texto": texto, "linhas": linhas, "total": total, "avisos": b.avisos,
           "tempo_s": round(time.time() - t0, 3)}
    if registrar:
        registrar_consulta(modo, texto, f, [l["codigo"] for l in linhas if l.get("codigo")])
    return res


def registrar_consulta(modo, texto, f, devolvidos):
    os.makedirs(io.REGISTRO, exist_ok=True)
    visto, dev = set(), []
    for c in devolvidos:
        if c not in visto:
            visto.add(c)
            dev.append(c)
    filtros = {k: v for k, v in f.items() if v not in (None, False, [], "") and k not in ("banco", "teste")}
    linha = {"quando": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "consulta": texto, "modo": modo,
             "lente": f.get("lente") or None, "devolvidos": dev, "usados": []}
    if filtros:
        linha["filtros"] = filtros
    if f.get("teste"):
        linha["teste"] = True
    with open(CONSULTAS, "ab") as fh:
        fh.write((json.dumps(linha, ensure_ascii=False) + "\n").encode("utf-8"))


def usei(codigo):
    """Marca codigo como usado na consulta mais recente que o devolveu (ou na ultima, com aviso)."""
    if not os.path.isfile(CONSULTAS):
        return False, "ainda nao ha consultas registradas"
    with open(CONSULTAS, "rb") as fh:
        linhas = fh.read().decode("utf-8-sig", errors="replace").split("\n")
    objs = []
    for i, ln in enumerate(linhas):
        try:
            o = json.loads(ln) if ln.strip() else None
        except ValueError:
            o = None
        objs.append(o)
    idx = [i for i, o in enumerate(objs) if isinstance(o, dict)]
    if not idx:
        return False, "arquivo de consultas vazio"
    alvo = next((i for i in reversed(idx) if codigo in (objs[i].get("devolvidos") or [])), None)
    aviso = ""
    if alvo is None:
        alvo = idx[-1]
        aviso = " (aviso: nao estava entre os devolvidos; marcado na ultima consulta)"
    o = objs[alvo]
    usados = o.setdefault("usados", [])
    if codigo not in usados:
        usados.append(codigo)
    linhas[alvo] = json.dumps(o, ensure_ascii=False)
    bak = CONSULTAS + ".bak-" + datetime.date.today().isoformat()
    if not os.path.exists(bak):
        shutil.copy2(CONSULTAS, bak)
    tmp = CONSULTAS + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write("\n".join(linhas).encode("utf-8"))
    os.replace(tmp, CONSULTAS)
    return True, "marcado na consulta de %s (%s %r)%s" % (o.get("quando"), o.get("modo"), o.get("consulta"), aviso)


def _cortar(s, n=170):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "..."


def imprimir(res):
    m = res["modo"]
    for a in res["avisos"]:
        print("AVISO: " + a)
    print("%s %r: %d achados, mostrando %d (%.2f s)" % (m, res["texto"], res["total"], len(res["linhas"]), res["tempo_s"]))
    for l in res["linhas"]:
        if m == "perfis":
            print("- %s [%s] %d Reels | publico: %s | vende: %s" % (l["perfil"], l.get("tipo"), l["n_reels"], _cortar(l.get("publico"), 60), _cortar(l.get("o_que_vende"), 70)))
            continue
        z = l.get("views_z", l.get("razao"))
        cab = "- %s @%s%s" % (l.get("codigo"), l.get("perfil"), "" if z is None else "  (%s %.2f)" % ("z" if "views_z" in l else "razao", z))
        if "sim" in l:
            cab += "  [sentido %.3f %s]" % (l["sim"], l.get("unidade", "ficha"))
        print(cab)
        if "blocos_faz" in l:
            for k in ("tese", "crenca_contestada", "forma"):
                if l.get(k):
                    print("    %s: %s" % (k, _cortar(l[k])))
            for i, t in enumerate(l["blocos_faz"], 1):
                print("    bloco %d: %s" % (i, _cortar(t, 130)))
            if l.get("cortado_por_copia"):
                print("    (cortado por copia: %s)" % ", ".join(l["cortado_por_copia"]))
        elif m == "ganchos":
            print("    tela: %s" % _cortar(l.get("gancho_tela")))
            print("    fala: %s" % _cortar(l.get("fala_25")))
            if l.get("gancho_ficha"):
                print("    ficha: %s" % _cortar(l["gancho_ficha"]))
        elif m in ("teses", "discussoes"):
            print("    tese: %s" % _cortar(l.get("tese")))
            print("    crenca: %s" % _cortar(l.get("crenca_contestada")))
        elif m == "exemplos":
            print("    exemplo: %s" % _cortar(l.get("exemplo_central")))
        elif m == "obras":
            print("    obras: %s | autores: %s" % (_cortar(", ".join(map(str, l.get("obras") or [])), 90), _cortar(", ".join(map(str, l.get("autores") or [])), 70)))
            if l.get("camada_obras"):
                print("    camada: %s" % _cortar(l["camada_obras"]))
        elif m == "chamadas":
            print("    fim: %s" % _cortar(l.get("chamada_30")))
            if l.get("comercial"):
                print("    comercial: %s" % _cortar(l["comercial"]))
        elif m == "dores":
            print("    dor %s: %s" % (l.get("dor"), l.get("nome")))
            if l.get("frase"):
                print("    frase: %s" % _cortar(l["frase"]))


def principal(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Busca do acervo (OS 05).")
    ap.add_argument("modo", help="um de: %s, ou 'usei'" % " ".join(MODOS))
    ap.add_argument("texto", nargs="?", default="", help="texto livre (ou o codigo, em 'usei')")
    ap.add_argument("--perfil", action="append")
    ap.add_argument("--natureza")
    ap.add_argument("--faceta", action="append", metavar="NOME=VALOR")
    ap.add_argument("--ordem", choices=("relevancia", "desempenho", "data"))
    ap.add_argument("--max-por-perfil", type=int)
    ap.add_argument("--maduro", action="store_true")
    ap.add_argument("--lente")
    ap.add_argument("--limite", type=int, default=LIMITE_PADRAO)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--para-gerador", action="store_true")
    ap.add_argument("--frase", action="store_true", help="exige as palavras em sequencia")
    ap.add_argument("--sentido", action="store_true", help="busca por sentido (vetores da OS 11; sem eles, cai no texto)")
    ap.add_argument("--sentido-fonte", choices=("ambas", "fala", "ficha"), help="com --sentido: so a fala, so a ficha, ou as duas (padrao)")
    ap.add_argument("--teste", action="store_true", help="marca a linha do registro como teste")
    ap.add_argument("--banco", help="outro .sqlite (teste)")
    a = ap.parse_args(argv)
    if a.modo == "usei":
        if not a.texto:
            print("uso: achar.py usei CODIGO")
            return 2
        ok, msg = usei(a.texto.strip())
        print(msg)
        return 0 if ok else 1
    if a.modo not in MODOS:
        print("modo desconhecido: %s (use um de %s ou usei)" % (a.modo, ", ".join(MODOS)))
        return 2
    perfis = []
    for p in a.perfil or []:
        perfis += [x for x in p.split(",") if x.strip()]
    f = {"perfil": perfis or None, "natureza": a.natureza, "faceta": a.faceta, "ordem": a.ordem,
         "max_por_perfil": a.max_por_perfil, "maduro": a.maduro, "lente": a.lente, "limite": a.limite,
         "para_gerador": a.para_gerador, "frase": a.frase, "sentido": a.sentido, "sentido_fonte": a.sentido_fonte, "banco": a.banco, "teste": a.teste}
    res = buscar(a.modo, a.texto, f, registrar=True)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        imprimir(res)
    return 0


if __name__ == "__main__":
    sys.exit(principal())

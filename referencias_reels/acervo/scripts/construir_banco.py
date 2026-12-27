"""Reconstrói o acervo.sqlite do zero, a partir dos arquivos (contrato: acervo\\CONTRATO.md).

Uso:
  construir_banco.py                         reconstrói acervo\\acervo.sqlite
  construir_banco.py --amostra 50 --saida X  teste: 50 linhas por arquivo de Reels, em outro banco
  construir_banco.py --manifesto M.json      lê os arquivos até os tamanhos gravados em M
                                             (duas reconstruções com o mesmo manifesto veem o mesmo conteúdo,
                                             mesmo com a coleta gravando)
  construir_banco.py --sem-extensoes         não roda esquema\\*.sql nem scripts\\extensoes\\*.py

Só grava dentro de acervo\\: o banco (primeiro em <saida>.construindo, depois troca) e
_construcao\\manifesto.json e ultima_construcao.json. Um gancho de auditoria do Python anota toda
abertura para escrita e toda troca ou remoção de arquivo; o que cair fora de acervo\\ aborta.
"""
import glob
import hashlib
import importlib.util
import json
import os
import re
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io
import esteira

COLUNAS_PERFIL = ["tipo", "publico", "o_que_vende", "anuncia_para_quem", "favorito", "lentes", "por_que_entrou",
                  "regra_de_coleta", "filtro_de_coleta", "situacao", "ressalva", "seguidores", "seguidores_em"]

ESQUEMA = """
CREATE TABLE reel (codigo TEXT PRIMARY KEY, perfil TEXT, pasta TEXT, url TEXT, data TEXT, duracao_s REAL, palavras INTEGER,
  visualizacoes INTEGER, curtidas INTEGER, comentarios INTEGER, legenda TEXT, gancho_tela TEXT, gancho_fonte TEXT,
  texto_tela TEXT, transcricao TEXT, tem_transcricao INTEGER, motivo_exclusao TEXT, coletado_em TEXT,
  coletado_em_fonte TEXT, arquivo TEXT, repeticoes INTEGER);
CREATE INDEX reel_perfil ON reel (perfil);
CREATE INDEX reel_pasta ON reel (pasta);
CREATE TABLE perfil (perfil TEXT PRIMARY KEY, tipo TEXT, publico TEXT, o_que_vende TEXT, anuncia_para_quem TEXT, favorito TEXT,
  lentes TEXT, por_que_entrou TEXT, regra_de_coleta TEXT, filtro_de_coleta TEXT, situacao TEXT, ressalva TEXT,
  seguidores INTEGER, seguidores_em TEXT, extras TEXT, origem TEXT);
CREATE TABLE foto (codigo TEXT, data_foto TEXT, visualizacoes INTEGER, curtidas INTEGER, comentarios INTEGER, fonte TEXT,
  PRIMARY KEY (codigo, data_foto));
CREATE TABLE faceta (faceta TEXT PRIMARY KEY, tipo TEXT, vocabulario TEXT, meio TEXT, versao TEXT, acerto TEXT,
  custo_por_reel TEXT, lentes TEXT, descricao TEXT, registrada INTEGER);
CREATE TABLE valor (codigo TEXT, faceta TEXT, ordem INTEGER, valor TEXT, valor_original TEXT, meio TEXT, versao TEXT,
  confianca REAL, data TEXT, procedencia TEXT, obs TEXT, corrente INTEGER);
CREATE INDEX valor_cf ON valor (codigo, faceta);
CREATE INDEX valor_fv ON valor (faceta, valor);
CREATE TABLE peca (codigo TEXT, ordem INTEGER, tipo TEXT, ini REAL, fim REAL, texto TEXT, resumo TEXT, funcao TEXT,
  registro TEXT, versao TEXT, procedencia TEXT, corrente INTEGER);
CREATE INDEX peca_c ON peca (codigo);
CREATE TABLE aproveitamento (codigo TEXT, lente TEXT, serve TEXT, nota REAL, como_viraria TEXT, o_que_aproveitar TEXT,
  motivo TEXT, versao TEXT, data TEXT, procedencia TEXT, reel_em_dados INTEGER);
CREATE INDEX aprov_cl ON aproveitamento (codigo, lente);
CREATE TABLE de_para (faceta TEXT, codigo TEXT, extenso TEXT, outro_codigo TEXT, definicao TEXT, fonte TEXT);
CREATE TABLE consulta (quando TEXT, consulta TEXT, modo TEXT, lente TEXT, devolvidos TEXT, usados TEXT);
CREATE TABLE obra_assunto (codigo TEXT PRIMARY KEY, campos TEXT, meio TEXT, versao TEXT, data TEXT, procedencia TEXT);
CREATE TABLE profissional (codigo TEXT PRIMARY KEY, campos TEXT, meio TEXT, versao TEXT, data TEXT, procedencia TEXT);
CREATE TABLE discussao (id TEXT PRIMARY KEY, nome TEXT, campos TEXT, versao TEXT, data TEXT);
CREATE TABLE obra (id TEXT PRIMARY KEY, nome TEXT, campos TEXT, versao TEXT, data TEXT);
CREATE TABLE dor (id TEXT PRIMARY KEY, nome TEXT, campos TEXT, versao TEXT, data TEXT);
CREATE TABLE rastro_coleta (codigo TEXT, perfil TEXT, origem TEXT, detalhe TEXT);
CREATE INDEX rastro_c ON rastro_coleta (codigo);
CREATE TABLE grade_perfil (perfil TEXT PRIMARY KEY, data TEXT, completa INTEGER, n INTEGER);
CREATE TABLE meta (chave TEXT PRIMARY KEY, valor TEXT);
CREATE VIRTUAL TABLE texto USING fts5 (codigo UNINDEXED, transcricao, legenda, texto_tela, tokenize="unicode61 remove_diacritics 2");
"""

# Prioridade para "corrente" quando a mesma faceta vem de mais de um lugar (menor vence).
PRIO_CAMADA_NOVA = 0
PRIO = {"faxina": 10, "ficha": 11, "categorias": 12, "raposa": 13, "humor": 14, "esqueleto": 15, "natureza": 16, "livre": 17}

GRAVACOES = []  # (evento, caminho) vistos pelo gancho de auditoria


def _gancho(evento, args):
    try:
        if evento == "open":
            caminho, modo = args[0], args[1]
            if isinstance(caminho, (str, bytes)) and isinstance(modo, str) and any(m in modo for m in "wax+"):
                GRAVACOES.append(("open:" + modo, os.fsdecode(caminho)))
        elif evento in ("os.rename", "os.remove", "os.mkdir", "os.rmdir", "os.truncate", "shutil.copyfile", "shutil.move"):
            for x in args[:2]:
                if isinstance(x, (str, bytes)):
                    GRAVACOES.append((evento, os.fsdecode(x)))
        elif evento == "sqlite3.connect":
            x = args[0]
            if isinstance(x, (str, bytes)) and "mode=ro" not in os.fsdecode(x):
                GRAVACOES.append((evento, os.fsdecode(x)))
    except Exception:
        pass


def fora_do_acervo():
    base = os.path.normcase(io.ACERVO)
    saida = []
    for ev, c in GRAVACOES:
        if c in (":memory:", ""):
            continue
        a = os.path.normcase(os.path.abspath(c))
        if not (a == base or a.startswith(base + os.sep)):
            saida.append((ev, c))
    return saida


def proc(fonte, caminho):
    return "%s@%s" % (io.rel(caminho), fonte.data(caminho))


def texto_de_tela(o):
    """Gancho de tela mais as linhas de OCR, sem repetição, na ordem do tempo."""
    partes, vistos = [], set()

    def junta(s):
        s = " ".join(str(s).split())
        k = io.sem_acento(s)
        if s and k not in vistos:
            vistos.add(k)
            partes.append(s)

    junta(o.get("gancho_tela") or "")
    q = o.get("ocr_quadros")
    if isinstance(q, dict):
        def chave(k):
            try:
                return float(k)
            except ValueError:
                return 1e9
        for k in sorted(q, key=chave):
            v = q[k]
            for s in (v if isinstance(v, list) else [v]):
                if isinstance(s, str):
                    junta(s)
    return " / ".join(partes)


def ler_grades(codigos_conhecidos):
    """Grades do coletor (_sessao\\grades): só leitura. Devolve {perfil: {data, completa, codigos}}."""
    saida = {}
    pasta = os.path.join(io.RAIZ, "_sessao", "grades")
    for arq in sorted(glob.glob(os.path.join(pasta, "*.json"))):
        perfil = os.path.basename(arq)[:-5]
        try:
            data = io.data_do_arquivo(arq)
            with open(arq, "rb") as f:
                o = json.loads(f.read().decode("utf-8", errors="replace"))
            cods = [c for c in (o.get("codigos") or []) if isinstance(c, str)]
            saida[perfil] = {"data": data, "completa": bool(o.get("completa")), "codigos": cods}
        except Exception:
            continue  # grade sendo regravada: fica para a próxima reconstrução
    return saida


def datas_dos_logs(fonte, codigos):
    """Primeira data em que cada código aparece nos logs da coleta (linhas 'DD/MM HH:MM:SS ...')."""
    rx_data = re.compile(r"^(\d\d)/(\d\d) \d\d:\d\d:\d\d")
    rx_sep = re.compile(r"[^A-Za-z0-9_-]+")
    achadas = {}
    ano = 2026
    for arq in sorted(glob.glob(os.path.join(io.RAIZ, "coleta*.log"))):
        if not fonte.existe(arq):
            continue
        for ln, _ in fonte.linhas(arq):
            m = rx_data.match(ln)
            if not m:
                continue
            d = "%d-%s-%s" % (ano, m.group(2), m.group(1))
            for t in rx_sep.split(ln[15:]):
                if t in codigos and (t not in achadas or d < achadas[t]):
                    achadas[t] = d
    return achadas


def camadas_cortadas():
    arq = os.path.join(io.REGISTRO, "camadas_cortadas.txt")
    if not os.path.exists(arq):
        return set()
    return {l.strip() for l in open(arq, encoding="utf-8") if l.strip() and not l.startswith("#")}


class Valores:
    def __init__(self):
        self.linhas = []

    def add(self, codigo, faceta, valor, prio, meio, versao, data, procedencia, original=None, confianca=None, obs=None):
        if isinstance(valor, list):
            itens = valor if valor else [None]
        else:
            itens = [valor]
        for i, v in enumerate(itens):
            o = obs
            if isinstance(v, dict):
                # item de lista com slug (autores, obras): o slug é o valor, o resto vai em obs
                if "slug" in v:
                    o = json.dumps({k: x for k, x in v.items() if k != "slug"}, ensure_ascii=False, sort_keys=True)
                    v = v["slug"]
                else:
                    v = json.dumps(v, ensure_ascii=False, sort_keys=True)
            elif isinstance(v, bool):
                v = "sim" if v else "nao"
            elif v is not None:
                v = str(v)
            self.linhas.append([codigo, faceta, i, v, original, meio, versao, confianca, data, procedencia, o, prio])

    def gravar(self, con):
        melhor = {}
        for ln in self.linhas:
            k = (ln[0], ln[1])
            if k not in melhor or ln[11] < melhor[k]:
                melhor[k] = ln[11]
        saida = []
        cort = camadas_cortadas()
        for ln in self.linhas:
            corr = 1 if ln[11] == melhor[(ln[0], ln[1])] else 0
            if ln[1] in cort:
                corr = 0  # camada cortada: o dado fica na tabela, fora de busca, lente e pagina (fecho 17/12)
            saida.append(tuple(ln[:11]) + (corr,))
        saida.sort(key=lambda t: tuple("" if x is None else str(x) for x in t))
        con.executemany("INSERT INTO valor VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", saida)
        return len(saida)


def construir(saida, amostra=None, manifesto=None, extensoes=True):
    t0 = time.time()
    tempos = {}
    travado = manifesto is not None
    fonte = io.Fonte((manifesto or {}).get("arquivos"), travado=travado)
    tmp = saida + ".construindo"
    if os.path.exists(tmp):
        os.remove(tmp)
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    con = sqlite3.connect(tmp)
    con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;")
    con.executescript(ESQUEMA)
    cont = {}

    # 1. Reels
    reels, repet = {}, {}
    for pasta, arq, o in io.percorrer_reels(fonte, amostra=amostra):
        c = o["codigo"]
        if c in reels:
            repet[c] = repet.get(c, 0) + 1
            continue
        reels[c] = (pasta, arq, o)
    tempos["ler_reels"] = time.time() - t0

    grades = (manifesto or {}).get("grades") if travado else ler_grades(reels)
    grades = grades or {}
    logs = datas_dos_logs(fonte, reels)
    tempos["logs_e_grades"] = time.time() - t0

    linhas, fts = [], []
    for c in sorted(reels):
        pasta, arq, o = reels[c]
        perfil = o.get("perfil") or os.path.basename(arq)[:-6]
        tr = o.get("transcricao") or ""
        tela = texto_de_tela(o)
        leg = o.get("legenda_post") or ""
        if o.get("coletado_em"):
            quando, de_onde = str(o["coletado_em"])[:10], "campo"
        elif c in logs:
            quando, de_onde = logs[c], "log"
        elif perfil in grades:
            quando, de_onde = grades[perfil]["data"], "grade"
        else:
            quando, de_onde = fonte.data(arq), "arquivo"
        linhas.append((c, perfil, pasta, o.get("url") or "https://www.instagram.com/reel/%s/" % c, o.get("data"),
                       o.get("duracao_s"), len(tr.split()) if tr else None, o.get("visualizacoes"), o.get("curtidas"),
                       o.get("comentarios"), leg or None, o.get("gancho_tela") or None, o.get("gancho_fonte"),
                       tela or None, tr or None, 1 if tr.strip() else 0, o.get("motivo") if pasta == "dados_excluidos" else None,
                       quando, de_onde, io.rel(arq), repet.get(c, 0)))
        if tr or leg or tela:
            fts.append((c, tr, leg, tela))
    con.executemany("INSERT INTO reel VALUES (" + ",".join("?" * 21) + ")", linhas)
    con.executemany("INSERT INTO texto (codigo, transcricao, legenda, texto_tela) VALUES (?,?,?,?)", fts)
    cont["reel"] = len(linhas)
    tempos["reel_e_texto"] = time.time() - t0

    # 2. Rastro da coleta: grades e erros
    rastro = []
    for perfil in sorted(grades):
        g = grades[perfil]
        con.execute("INSERT INTO grade_perfil VALUES (?,?,?,?)", (perfil, g["data"], 1 if g["completa"] else 0, len(g["codigos"])))
        if not amostra:
            for c in sorted(set(g["codigos"])):
                rastro.append((c, perfil, "grade", None))
    arq_erro = os.path.join(io.RAIZ, "reels_erro.jsonl")
    if fonte.existe(arq_erro):
        erros = {}
        for o in fonte.jsonl(arq_erro):
            if o.get("codigo"):
                e = erros.setdefault(o["codigo"], [o.get("perfil"), [], 0])
                e[2] += 1
                if o.get("erro") and o["erro"] not in e[1]:
                    e[1].append(str(o["erro"]))
        for c in sorted(erros):
            rastro.append((c, erros[c][0], "erro", "%d vez(es): %s" % (erros[c][2], " | ".join(erros[c][1])[:300])))
    con.executemany("INSERT INTO rastro_coleta VALUES (?,?,?,?)", rastro)

    # 3. Perfis
    arq_perfis = os.path.join(io.REGISTRO, "perfis.tsv")
    perfis = {}
    if fonte.existe(arq_perfis):
        for r in fonte.tsv(arq_perfis):
            p = r.get("perfil")
            if not p:
                continue
            extras = {k: v for k, v in r.items() if k not in COLUNAS_PERFIL and k != "perfil" and v}
            seg = r.get("seguidores") or ""
            seg = int(seg) if seg.isdigit() else None
            perfis[p] = [p] + [r.get(k) or None for k in COLUNAS_PERFIL[:11]] + [seg, r.get("seguidores_em") or None,
                                                                              json.dumps(extras, ensure_ascii=False, sort_keys=True) if extras else None, "perfis.tsv"]
    else:
        def lista(nome):
            arq = os.path.join(io.RAIZ, nome)
            if not fonte.existe(arq):
                return []
            return [ln.strip() for ln, _ in fonte.linhas(arq) if ln.strip() and not ln.startswith("#")]
        conc = set(lista("perfis_concluidos.txt"))
        seg = {}
        arq_seg = os.path.join(io.RAIZ, "seguidores.json")
        if fonte.existe(arq_seg):
            try:
                seg = json.loads(fonte.texto(arq_seg))
            except ValueError:
                seg = {}
        for p in lista("PERFIS_BAIXADOS.txt") + sorted(conc):
            if p in perfis:
                continue
            s = seg.get(p) or {}
            perfis[p] = [p] + [None] * 9 + ["concluído" if p in conc else "pendente", None, s.get("seguidores"), s.get("data"), None, "semeado"]
    for p in sorted({ln[1] for ln in linhas}):
        if p not in perfis:  # perfil com Reel e sem linha no registro
            perfis[p] = [p] + [None] * 9 + [None, "sem linha no registro de perfis", None, None, None, "dos dados"]
    con.executemany("INSERT INTO perfil VALUES (" + ",".join("?" * 16) + ")", [tuple(perfis[p]) for p in sorted(perfis)])
    cont["perfil"] = len(perfis)

    # 4. Registros: de_para, consultas, fotos
    de_para = {}
    arq_dp = os.path.join(io.REGISTRO, "de_para.tsv")
    if fonte.existe(arq_dp):
        for r in fonte.tsv(arq_dp):
            con.execute("INSERT INTO de_para VALUES (?,?,?,?,?,?)", (r.get("faceta"), r.get("codigo"), r.get("extenso"),
                                                                    r.get("outro_codigo") or None, r.get("definicao") or None, r.get("fonte") or None))
            if r.get("codigo"):
                de_para[(r.get("faceta"), io.sem_acento(r.get("extenso")))] = r["codigo"]
    arq_cons = os.path.join(io.REGISTRO, "consultas.jsonl")
    if fonte.existe(arq_cons):
        for o in fonte.jsonl(arq_cons):
            con.execute("INSERT INTO consulta VALUES (?,?,?,?,?,?)", (o.get("quando"), o.get("consulta"), o.get("modo"), o.get("lente"),
                                                                     json.dumps(o.get("devolvidos") or [], ensure_ascii=False),
                                                                     json.dumps(o.get("usados") or [], ensure_ascii=False)))
    nfoto = 0
    for arq in sorted(glob.glob(os.path.join(io.FOTOS, "*.jsonl"))):
        dia = os.path.basename(arq)[:-6]
        if not re.match(r"^\d{4}-\d\d-\d\d$", dia) or not fonte.existe(arq):
            continue
        for o in fonte.jsonl(arq):
            if o.get("codigo"):
                con.execute("INSERT OR REPLACE INTO foto VALUES (?,?,?,?,?,?)", (o["codigo"], dia, o.get("visualizacoes"), o.get("curtidas"),
                                                                                 o.get("comentarios"), o.get("fonte")))
                nfoto += 1
    cont["foto_linhas"] = nfoto

    # 5. Camadas novas (acervo\camadas)
    V = Valores()
    for arq in sorted(glob.glob(os.path.join(io.CAMADAS, "*.jsonl"))):
        if not fonte.existe(arq):
            continue
        faceta = os.path.basename(arq)[:-6]
        todas = [o for o in fonte.jsonl(arq) if o.get("codigo")]
        ultimo = {o["codigo"]: i for i, o in enumerate(todas)}
        for i, o in enumerate(todas):
            V.add(o["codigo"], faceta, o.get("valor"), PRIO_CAMADA_NOVA if ultimo[o["codigo"]] == i else PRIO_CAMADA_NOVA + 1,
                  o.get("meio"), o.get("versao"), o.get("data"), proc(fonte, arq), confianca=o.get("confianca"), obs=o.get("obs"))

    # 6. Camadas antigas, versão v1
    em_dados = {c for c, v in reels.items() if v[0] == "dados"}

    def traduz(faceta, extenso):
        if extenso is None:
            return None, None, None
        cod = de_para.get((faceta, io.sem_acento(extenso)))
        return (cod, extenso, None) if cod else (extenso, extenso, "sem linha no de_para")

    def so_amostra(c):
        return amostra and c not in reels

    arq = os.path.join(io.RAIZ, "categorias", "reels_categorizados.jsonl")
    if fonte.existe(arq):
        p, d = proc(fonte, arq), fonte.data(arq)
        n = 0
        for o in fonte.jsonl(arq):
            c = o.get("codigo")
            if not c or so_amostra(c):
                continue
            n += 1
            for fac, campo in (("tema_v1", "tema"), ("formato_v1", "formato"), ("gancho_tipo_v1", "tipo_gancho")):
                v, orig, obs = traduz(fac, o.get(campo))
                V.add(c, fac, v, PRIO["categorias"], "ia", "v1", d, p, original=orig, obs=obs)
            V.add(c, "roteiro_de_verdade", o.get("roteiro_de_verdade"), PRIO["categorias"], "ia", "v1", d, p)
            V.add(c, "resumo_v1", o.get("resumo"), PRIO["categorias"], "ia", "v1", d, p)
            V.add(c, "humor_cat_v1", o.get("humor"), PRIO["categorias"], "ia", "v1", d, p)
            for k in ("qualidade_roteiro", "psicologia", "sociedade_ideias"):
                V.add(c, "nota_%s_v1" % k, o.get(k), PRIO["categorias"], "ia", "v1", d, p, obs=o.get("nota_motivo") if k == "qualidade_roteiro" else None)
        cont["camada_categorias"] = n

    arq = os.path.join(io.RAIZ, "categorias", "faxina.jsonl")
    if fonte.existe(arq):
        p, d = proc(fonte, arq), fonte.data(arq)
        n = 0
        for o in fonte.jsonl(arq):
            c = o.get("codigo")
            if not c or so_amostra(c):
                continue
            n += 1
            V.add(c, "roteiro_de_verdade", o.get("roteiro_de_verdade"), PRIO["faxina"], "ia", "v1", d, p, obs=o.get("motivo"))
        cont["camada_faxina"] = n

    arq = os.path.join(io.RAIZ, "categorias", "humor.jsonl")
    if fonte.existe(arq):
        p, d = proc(fonte, arq), fonte.data(arq)
        n = 0
        for o in fonte.jsonl(arq):
            c = o.get("codigo")
            if not c or so_amostra(c):
                continue
            n += 1
            V.add(c, "humor_v1", o.get("categoria"), PRIO["humor"], "ia", "v1", d, p, obs=o.get("motivo"))
            if o.get("tipo"):
                V.add(c, "humor_tipo_v1", o.get("tipo"), PRIO["humor"], "ia", "v1", d, p)
        cont["camada_humor"] = n

    arq = os.path.join(io.RAIZ, "categorias", "raposa.jsonl")
    if fonte.existe(arq):
        p, d = proc(fonte, arq), fonte.data(arq)
        ap = []
        for o in fonte.jsonl(arq):
            c = o.get("codigo")
            if not c or so_amostra(c):
                continue
            V.add(c, "roteiro_de_verdade", o.get("roteiro_de_verdade"), PRIO["raposa"], "ia", "v1", d, p)
            ap.append((c, "raposa", None, o.get("raposa"), o.get("como_viraria"), o.get("o_que_aproveitar"), o.get("motivo"), "v1", d, p,
                       1 if c in em_dados else 0))
        con.executemany("INSERT INTO aproveitamento VALUES (?,?,?,?,?,?,?,?,?,?,?)", sorted(ap, key=lambda t: t[0]))
        cont["camada_raposa"] = len(ap)

    # Blocos: código repetido entre arquivos, vale o último (como o agregar.py)
    pecas = []
    anot = {}
    for arq in sorted(glob.glob(os.path.join(io.RAIZ, "moldes", "anotados_*.jsonl"))):
        if not fonte.existe(arq):
            continue
        for o in fonte.jsonl(arq):
            if o.get("codigo") and not so_amostra(o["codigo"]):
                anot[o["codigo"]] = (arq, o)
    for c in sorted(anot):
        arq, o = anot[c]
        for i, b in enumerate(o.get("blocos") or [], 1):
            if isinstance(b, dict):
                pecas.append([c, i, b.get("b"), b.get("ini"), b.get("fim"), b.get("trecho"), None, None, None, "v1", proc(fonte, arq), 1])
    cont["camada_blocos"] = len(anot)
    pecas_de = {}
    for ln in pecas:
        pecas_de.setdefault(ln[0], []).append(ln)

    # Fichas e esqueletos
    campos_ficha = (("tema_v1", "tema_macro"), ("temas_v1", "temas"), ("abordagens_v1", "abordagens"), ("formato_v1", "formato"),
                    ("gancho_tipo_v1", "gancho_tipo"), ("registro_dominante_v1", "registro_dominante"), ("publico_v1", "publico"),
                    ("autores_v1", "autores"), ("obras_v1", "obras"), ("conceitos_v1", "conceitos"), ("em_uma_frase_v1", "em_uma_frase"),
                    ("tese_v1", "tese"), ("crenca_contestada_v1", "crenca_contestada"), ("virada_v1", "virada"),
                    ("exemplo_central_v1", "exemplo_central"), ("forma_central_v1", "forma_central"), ("gancho_fala_v1", "gancho_fala"))
    pasta_fichas = os.path.join(io.RAIZ, "maquina", "fichas")
    nf = 0
    com_ficha = set()
    for arq in sorted(glob.glob(os.path.join(pasta_fichas, "ref-*.json"))):
        if travado and not fonte.existe(arq):
            continue
        try:
            o = json.loads(fonte.texto(arq))
        except ValueError:
            fonte.puladas[io.rel(arq)] = 1
            continue
        c = o.get("codigo")
        if not c or so_amostra(c):
            continue
        nf += 1
        com_ficha.add(c)
        p = "maquina/fichas/%s@%s" % (os.path.basename(arq), fonte.data(arq))
        d = (o.get("fichado_por") or {}).get("data") or fonte.data(arq)
        V.add(c, "ficha_v1", o.get("id"), PRIO["ficha"], "ia", "v1", d, p, obs=json.dumps(o.get("fichado_por") or {}, ensure_ascii=False, sort_keys=True))
        for fac, campo in campos_ficha:
            v = o.get(campo)
            if v in (None, "", []):
                continue
            V.add(c, fac, v, PRIO["ficha"], "ia", "v1", d, p)
        for k, v in sorted((o.get("notas") or {}).items()):
            if v is not None:
                V.add(c, "nota_%s_v1" % k, v, PRIO["ficha"], "ia", "v1", d, p)
        blocos = [b for b in (o.get("blocos") or []) if isinstance(b, dict)]
        if blocos:
            for ln in pecas_de.get(c, ()):  # a ficha traz os mesmos blocos com texto e resumo: ela passa a valer
                ln[11] = 0
            for b in blocos:
                pecas.append([c, b.get("ordem"), b.get("b"), b.get("ini"), b.get("fim"), b.get("texto"), b.get("resumo") or None,
                              b.get("funcao") or None, b.get("registro") or None, "v1", p, 1])
    cont["camada_fichas"] = nf
    ne = 0
    for arq in sorted(glob.glob(os.path.join(pasta_fichas, "_esqueletos", "ref-*.json"))):
        nome = os.path.basename(arq)[:-5]
        c = nome[-11:]
        if c not in reels or not nome.endswith("-" + c):
            try:
                c = json.loads(fonte.texto(arq)).get("codigo")
            except ValueError:
                c = None
        if not c or so_amostra(c):
            continue
        ne += 1
        V.add(c, "esqueleto_v1", nome, PRIO["esqueleto"], "script", "v1", io.data_do_arquivo(arq) if not travado else (manifesto.get("esqueletos") or {}).get(nome),
              "maquina/fichas/_esqueletos")
    cont["esqueletos"] = ne

    # Limpeza (natureza de cada Reel) e passada livre (ficha livre): camadas v1 com procedência
    arq = os.path.join(io.RAIZ, "limpeza", "natureza.jsonl")
    nn = 0
    if fonte.existe(arq):
        p, d0 = proc(fonte, arq), fonte.data(arq)
        for o in fonte.jsonl(arq):
            c = o.get("codigo")
            if not c or so_amostra(c):
                continue
            nn += 1
            d = o.get("data") or d0
            obs = json.dumps({k: o[k] for k in ("confianca", "modelo", "motivo") if o.get(k) is not None}, ensure_ascii=False, sort_keys=True)
            V.add(c, "natureza_v1", o.get("natureza"), PRIO["natureza"], "ia", "v1", d, p, obs=obs)
            if o.get("fora_de_roteiro") is not None:
                V.add(c, "fora_de_roteiro_v1", o.get("fora_de_roteiro"), PRIO["natureza"], "ia", "v1", d, p, obs=obs)
    cont["camada_natureza"] = nn
    arq = os.path.join(io.RAIZ, "passada_livre", "fichas_livres.jsonl")
    nl = 0
    if fonte.existe(arq):
        p, d = proc(fonte, arq), fonte.data(arq)
        com_peca = {ln[0] for ln in pecas if ln[11]}
        livres = {}
        for o in fonte.jsonl(arq):  # código repetido: vale o último
            if o.get("id"):
                livres[o["id"]] = o
        for c in sorted(livres):
            o = livres[c]
            if so_amostra(c):
                continue
            nl += 1
            for k in sorted(o):
                if k in ("id", "blocos"):
                    continue
                v = o[k]
                if v in (None, "", [], {}):
                    continue  # vazio não vira linha (como nas fichas v1)
                nome = (k if "livre" in k else k + "_livre") + "_v1"
                V.add(c, nome, v, PRIO["livre"], "ia", "v1", d, p)
            ordem = 0
            tem_corrente = c in com_peca
            for b in o.get("blocos") or []:
                if isinstance(b, dict):
                    ordem += 1
                    # tipo "livre_pct": em "ini" vai a porcentagem de início do bloco, não segundos
                    pecas.append([c, b.get("n") or ordem, "livre_pct", b.get("inicio_pct"), None, None, b.get("faz"), None, None, "v1", p,
                                  0 if tem_corrente else 1])
    cont["camada_livre"] = nl
    pecas.sort(key=lambda t: tuple("" if x is None else str(x) for x in t))
    con.executemany("INSERT INTO peca VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", [tuple(x) for x in pecas])
    cont["valor_linhas"] = V.gravar(con)
    tempos["camadas"] = time.time() - t0

    # 7. Registro de facetas
    arq_fac = os.path.join(io.REGISTRO, "facetas.tsv")
    registradas = set()
    if fonte.existe(arq_fac):
        for r in fonte.tsv(arq_fac):
            if r.get("faceta") and r["faceta"] not in registradas:
                registradas.add(r["faceta"])
                con.execute("INSERT INTO faceta VALUES (?,?,?,?,?,?,?,?,?,1)", (r["faceta"], r.get("tipo") or None, r.get("vocabulario") or None,
                                                                               r.get("meio") or None, r.get("versao") or None, r.get("acerto") or None,
                                                                               r.get("custo_por_reel") or None, r.get("lentes") or None, r.get("descricao") or None))
    for fac, meio, versao in con.execute("SELECT faceta, MIN(meio), MIN(versao) FROM valor GROUP BY faceta ORDER BY faceta").fetchall():
        if fac not in registradas:
            con.execute("INSERT INTO faceta VALUES (?,?,?,?,?,?,?,?,?,0)", (fac, None, None, meio, versao, None, None, None, "sem linha em registro/facetas.tsv"))
    con.commit()

    # 8. Tabelas e importadores de quem chegou depois
    rodadas = []
    if extensoes:
        for arq in sorted(glob.glob(os.path.join(io.ACERVO, "esquema", "*.sql"))):
            con.executescript(fonte.texto(arq))
            rodadas.append(io.rel(arq))
        for arq in sorted(glob.glob(os.path.join(io.ACERVO, "scripts", "extensoes", "*.py"))):
            if os.path.basename(arq).startswith("_"):
                continue
            spec = importlib.util.spec_from_file_location("extensao_" + os.path.basename(arq)[:-3], arq)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.construir(con, io)
            con.commit()
            rodadas.append(io.rel(arq))
    tempos["extensoes"] = time.time() - t0

    # 9. Esteira
    resumo_esteira = esteira.calcular(con, fonte)
    tempos["esteira"] = time.time() - t0

    # 10. Meta e troca
    manifesto_novo = {"arquivos": fonte.manifesto, "grades": grades,
                      "esqueletos": {r[0]: r[1] for r in con.execute("SELECT valor, data FROM valor WHERE faceta='esqueleto_v1'")}}
    meta = {"construido_em": time.strftime("%Y-%m-%d %H:%M:%S"), "amostra": str(amostra or ""),
            "linhas_puladas": json.dumps(fonte.puladas, ensure_ascii=False, sort_keys=True),
            "codigos_repetidos": json.dumps(repet, sort_keys=True), "extensoes": json.dumps(rodadas),
            "segundos": "%.1f" % (time.time() - t0)}
    con.executemany("INSERT INTO meta VALUES (?,?)", sorted(meta.items()))
    con.commit()
    con.execute("INSERT INTO texto (texto) VALUES ('optimize')")
    con.commit()
    con.close()
    for tentativa in range(5):
        try:
            os.replace(tmp, saida)
            break
        except PermissionError:
            time.sleep(1)
    else:
        raise SystemExit("não consegui trocar o banco (alguém está com ele aberto): o novo ficou em " + tmp)
    tempos["total"] = time.time() - t0
    return {"contagens": cont, "tempos": {k: round(v, 2) for k, v in tempos.items()}, "puladas": fonte.puladas, "repetidos": repet,
            "esteira": resumo_esteira, "manifesto": manifesto_novo, "arquivos_lidos": len(set(fonte.lidos)), "extensoes": rodadas}


def resumo_do_banco(caminho):
    """Contagem e resumo (sha256 do conteúdo ordenado) por tabela, fora a meta."""
    con = sqlite3.connect("file:" + caminho.replace("\\", "/") + "?mode=ro", uri=True)
    saida = {}
    nomes = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'texto_%' AND name NOT LIKE 'conc_texto_%' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for t in nomes:
        if t == "meta":
            continue
        cols = [r[1] for r in con.execute('PRAGMA table_info("%s")' % t)]
        h = hashlib.sha256()
        n = 0
        for row in con.execute('SELECT %s FROM "%s" ORDER BY %s' % (",".join('"%s"' % c for c in cols), t, ",".join(str(i + 1) for i in range(len(cols))))):
            h.update(json.dumps(row, ensure_ascii=False).encode("utf-8"))
            n += 1
        saida[t] = [n, h.hexdigest()[:16]]
    con.close()
    return saida


def main():
    a = sys.argv[1:]

    def opc(nome):
        return a[a.index(nome) + 1] if nome in a else None

    saida = opc("--saida") or io.BANCO
    if not io.dentro_do_acervo(saida):
        raise SystemExit("a saída precisa ficar dentro de acervo\\: " + saida)
    amostra = int(opc("--amostra")) if opc("--amostra") else None
    manifesto = None
    if opc("--manifesto"):
        manifesto = json.load(open(opc("--manifesto"), encoding="utf-8"))
    sys.addaudithook(_gancho)
    r = construir(saida, amostra=amostra, manifesto=manifesto, extensoes="--sem-extensoes" not in a)
    os.makedirs(io.CONSTRUCAO, exist_ok=True)
    principal = os.path.normcase(os.path.abspath(saida)) == os.path.normcase(io.BANCO)
    sufixo = "" if principal else "_" + os.path.basename(saida).replace(".sqlite", "")
    if manifesto is None:
        with open(os.path.join(io.CONSTRUCAO, "manifesto%s.json" % sufixo), "w", encoding="utf-8") as f:
            json.dump(r["manifesto"], f, ensure_ascii=False, sort_keys=True)
    fora = fora_do_acervo()
    rel = {k: v for k, v in r.items() if k != "manifesto"}
    rel["saida"] = saida
    rel["gravacoes_vistas"] = len(GRAVACOES)
    rel["gravacoes_fora_do_acervo"] = fora
    rel["resumo_por_tabela"] = resumo_do_banco(saida)
    with open(os.path.join(io.CONSTRUCAO, "ultima_construcao%s.json" % sufixo), "w", encoding="utf-8") as f:
        json.dump(rel, f, ensure_ascii=False, indent=1, sort_keys=True)
    print("banco:", saida)
    print("contagens:", r["contagens"])
    print("linhas puladas:", sum(r["puladas"].values()), "| códigos repetidos:", len(r["repetidos"]))
    print("tempo total: %.1f s" % r["tempos"]["total"])
    print("gravações vistas: %d | fora de acervo\\: %d" % (len(GRAVACOES), len(fora)))
    if fora:
        for ev, c in fora[:10]:
            print("  FORA:", ev, c)
        sys.exit(3)


if __name__ == "__main__":
    main()

"""Funções comuns do acervo (contrato: acervo\\CONTRATO.md).

Quem usa: construir_banco.py, esteira.py, quadro.py e os scripts das ordens seguintes.
- Fonte: lê arquivos que crescem enquanto são lidos (a coleta está rodando), até um tamanho
  fixado num manifesto, tolerando linha pela metade e contando o que pulou.
- percorrer_reels(): os Reels das três pastas.
- abrir_banco(): abre o acervo.sqlite (só leitura por padrão).
- ler_camada() / gravar_camada(): camadas de faceta em acervo\\camadas\\<faceta>.jsonl.
Só grava dentro de acervo\\.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import datetime
import glob
import json
import os
import sqlite3
import unicodedata

RAIZ = _os.path.normpath(_BASE + "/referencias_reels")
ACERVO = os.path.join(RAIZ, "acervo")
BANCO = os.path.join(ACERVO, "acervo.sqlite")
CAMADAS = os.path.join(ACERVO, "camadas")
FOTOS = os.path.join(ACERVO, "fotos")
REGISTRO = os.path.join(ACERVO, "registro")
CONSTRUCAO = os.path.join(ACERVO, "_construcao")
PASTAS = ("dados", "dados_sem_fala", "dados_excluidos", "dados_curtos")
MEIOS = ("regra", "classificador", "ia", "humano", "script", "haiku", "sonnet", "gabarito")


def rel(caminho):
    """Caminho relativo à raiz do acervo de Reels, com barra normal (vai para a procedência)."""
    return os.path.relpath(caminho, RAIZ).replace("\\", "/")


def dentro_do_acervo(caminho):
    a = os.path.normcase(os.path.abspath(caminho))
    return a.startswith(os.path.normcase(ACERVO) + os.sep)


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn").lower()


def data_do_arquivo(caminho):
    return datetime.date.fromtimestamp(os.path.getmtime(caminho)).isoformat()


class Fonte:
    """Leitor com tamanho fixado.

    manifesto: dicionário {caminho relativo: [bytes, data de modificação]}. Arquivo que está no
    manifesto é lido só até aquele tamanho (JSONL e log só crescem no fim), então duas leituras
    com o mesmo manifesto veem o mesmo conteúdo. Arquivo fora do manifesto é registrado nele
    com o tamanho da hora (a não ser que o manifesto esteja travado: aí o arquivo não existe).
    """

    def __init__(self, manifesto=None, travado=False):
        self.manifesto = dict(manifesto or {})
        self.travado = travado
        self.puladas = {}
        self.lidos = []

    def existe(self, caminho):
        if self.travado:
            return rel(caminho) in self.manifesto
        return os.path.isfile(caminho)

    def _limite(self, caminho):
        k = rel(caminho)
        if k not in self.manifesto:
            if self.travado:
                return None
            self.manifesto[k] = [os.path.getsize(caminho), data_do_arquivo(caminho)]
        return self.manifesto[k][0]

    def data(self, caminho):
        """Data de modificação gravada no manifesto (AAAA-MM-DD)."""
        self._limite(caminho)
        v = self.manifesto.get(rel(caminho))
        return v[1] if v else None

    def bytes(self, caminho):
        lim = self._limite(caminho)
        if lim is None:
            return b""
        self.lidos.append(rel(caminho))
        with open(caminho, "rb") as f:
            return f.read(lim)

    def texto(self, caminho):
        return self.bytes(caminho).decode("utf-8-sig", errors="replace")

    def linhas(self, caminho):
        """Linhas de texto inteiras. A última, se não termina em quebra de linha, vem marcada."""
        bruto = self.bytes(caminho)
        partes = bruto.split(b"\n")
        fim_inteiro = bruto.endswith(b"\n") or not bruto
        for i, p in enumerate(partes):
            ultima = i == len(partes) - 1
            if ultima and (fim_inteiro or not p):
                break
            yield p.decode("utf-8-sig" if i == 0 else "utf-8", errors="replace").rstrip("\r"), (ultima and not fim_inteiro)

    def jsonl(self, caminho):
        """Objetos de um JSONL. Linha que não fecha é pulada e contada em self.puladas."""
        k = rel(caminho)
        for ln, _meia in self.linhas(caminho):
            ln = ln.strip()
            if not ln:
                continue
            try:
                o = json.loads(ln)
            except ValueError:
                self.puladas[k] = self.puladas.get(k, 0) + 1
                continue
            if isinstance(o, dict):
                yield o
            else:
                self.puladas[k] = self.puladas.get(k, 0) + 1

    def tsv(self, caminho):
        """Linhas de um TSV com cabeçalho, como dicionários. Linha de comentário (#) é ignorada."""
        linhas = [ln for ln in self.texto(caminho).splitlines() if ln.strip() and not ln.startswith("#")]
        if not linhas:
            return []
        cab = [c.strip() for c in linhas[0].split("\t")]
        saida = []
        for ln in linhas[1:]:
            cel = ln.split("\t")
            saida.append({c: (cel[i].strip() if i < len(cel) else "") for i, c in enumerate(cab)})
        return saida

    def total_puladas(self):
        return sum(self.puladas.values())


def arquivos_de_reels(pastas=PASTAS):
    """Lista ordenada de (pasta, caminho) dos JSONL de perfil nas três pastas."""
    saida = []
    for p in pastas:
        for arq in sorted(glob.glob(os.path.join(RAIZ, p, "*.jsonl"))):
            saida.append((p, arq))
    return saida


def percorrer_reels(fonte=None, pastas=PASTAS, amostra=None):
    """Gera (pasta, caminho, objeto) para cada linha de Reel com código.

    amostra=N limita a N linhas por arquivo (modo de teste). Linha quebrada ou sem código é
    pulada e contada em fonte.puladas. Não deduplica: quem chama decide.
    """
    fonte = fonte or Fonte()
    for pasta, arq in arquivos_de_reels(pastas):
        if not fonte.existe(arq):
            continue
        n = 0
        for o in fonte.jsonl(arq):
            if not o.get("codigo"):
                k = rel(arq)
                fonte.puladas[k] = fonte.puladas.get(k, 0) + 1
                continue
            yield pasta, arq, o
            n += 1
            if amostra and n >= amostra:
                break


def abrir_banco(caminho=None, escrita=False):
    """Abre o banco. Só leitura por padrão; escrita=True é para o construtor e a esteira."""
    caminho = caminho or BANCO
    if escrita:
        con = sqlite3.connect(caminho)
    else:
        con = sqlite3.connect("file:" + caminho.replace("\\", "/") + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def caminho_camada(faceta):
    return os.path.join(CAMADAS, faceta + ".jsonl")


def ler_camada(faceta, fonte=None):
    """Lista das linhas da camada (dicionários), na ordem do arquivo. Vazia se não existe."""
    arq = caminho_camada(faceta)
    fonte = fonte or Fonte()
    if not fonte.existe(arq):
        return []
    return [o for o in fonte.jsonl(arq) if o.get("codigo")]


def gravar_camada(faceta, linhas, meio=None, versao=None, data=None):
    """Grava ou atualiza acervo\\camadas\\<faceta>.jsonl.

    linhas: dicionários com pelo menos codigo e valor. meio, versao e data, se dados aqui,
    preenchem o que faltar em cada linha. Troca as linhas dos códigos dados, mantém as outras,
    ordena por código e grava por arquivo temporário. Devolve (novas, trocadas, total).
    """
    if not faceta or any(c in faceta for c in '\\/:*?"<>| '):
        raise ValueError("nome de faceta inválido: %r" % faceta)
    os.makedirs(CAMADAS, exist_ok=True)
    arq = caminho_camada(faceta)
    atuais = {}
    for o in ler_camada(faceta):
        atuais[o["codigo"]] = o
    novas = trocadas = 0
    for o in linhas:
        o = dict(o)
        if not o.get("codigo") or "valor" not in o:
            raise ValueError("linha de camada sem codigo ou sem valor: %r" % (o,))
        o.setdefault("meio", meio)
        o.setdefault("versao", versao)
        o.setdefault("confianca", None)
        o.setdefault("data", data or datetime.date.today().isoformat())
        if o["meio"] not in MEIOS:
            raise ValueError("meio inválido %r (use um de %s)" % (o["meio"], ", ".join(MEIOS)))
        if o["codigo"] in atuais:
            if atuais[o["codigo"]] != o:
                trocadas += 1
        else:
            novas += 1
        atuais[o["codigo"]] = o
    tmp = arq + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for c in sorted(atuais):
            f.write(json.dumps(atuais[c], ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, arq)
    return novas, trocadas, len(atuais)


def gravar_tsv(caminho, cabecalho, linhas):
    """Grava um TSV dentro de acervo\\ (recusa caminho de fora)."""
    if not dentro_do_acervo(caminho):
        raise ValueError("só grava dentro de acervo\\: " + caminho)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write("\t".join(cabecalho) + "\n")
        for ln in linhas:
            f.write("\t".join(" ".join(("" if v is None else str(v)).split()) for v in ln) + "\n")
    os.replace(tmp, caminho)

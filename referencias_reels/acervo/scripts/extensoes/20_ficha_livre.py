"""OS 05: enche ficha_livre e texto_ficha a partir de passada_livre\\fichas_livres.jsonl.
Excecao registrada no CONTRATO (secao 5): o arquivo da passada mora fora de acervo\\; so leitura.
Linha que nao fecha e pulada. Codigo repetido: a ultima linha vale. Mesmo resultado a cada rodada."""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", ".."))
import os, json

ARQ = _os.path.normpath(_BASE + "/referencias_reels/passada_livre/fichas_livres.jsonl")
TEXTOS = ("tese", "em_uma_frase", "crenca_contestada", "virada", "exemplo_central", "forma_livre", "gancho",
          "pergunta_plantada", "tela_x_fala", "acrescenta")
LISTAS = ("temas_livres", "conceitos", "abordagem_livre", "autores", "obras", "legenda_rotulos", "blocos")


def _t(v):
    if v is None:
        return None
    if isinstance(v, str):
        return v
    return json.dumps(v, ensure_ascii=False, sort_keys=True)


def _juntar(v):
    if isinstance(v, list):
        return " ; ".join(str(x) for x in v if x)
    return str(v) if v else ""


def construir(con, io):
    if not os.path.isfile(ARQ):
        return
    fichas = {}
    with open(ARQ, "rb") as f:
        bruto = f.read().decode("utf-8-sig", errors="replace")
    for ln in bruto.split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            o = json.loads(ln)
        except ValueError:
            continue
        if isinstance(o, dict) and o.get("id"):
            fichas[o["id"]] = o
    proc = "passada_livre/fichas_livres.jsonl@" + io.data_do_arquivo(ARQ)
    for cod in sorted(fichas):
        o = fichas[cod]
        con.execute(
            "INSERT INTO ficha_livre VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (cod,) + tuple(_t(o.get(c)) for c in TEXTOS) + tuple(_t(o.get(c)) for c in LISTAS)
            + (_t(o.get("bloco_que_paga")), _t(o.get("publico")), proc))
        con.execute(
            "INSERT INTO texto_ficha (codigo, tese, em_uma_frase, crenca_contestada, virada, exemplo_central,"
            " temas_conceitos, autores_obras, gancho) VALUES (?,?,?,?,?,?,?,?,?)",
            (cod, o.get("tese") or "", o.get("em_uma_frase") or "", o.get("crenca_contestada") or "",
             o.get("virada") or "", o.get("exemplo_central") or "",
             _juntar(o.get("temas_livres")) + " ; " + _juntar(o.get("conceitos")),
             _juntar(o.get("autores")) + " ; " + _juntar(o.get("obras")),
             o.get("gancho") or ""))

"""Nota da lente por script (OS O5; spec plano/acervo_geral_1312/execucao/NOTA_LENTE_SPEC.md).

Uma conta so para as quatro lentes; o que muda esta no lente.json (extras.campos_da_nota
e extras.parametros_da_nota). Sem IA. Banco lido em modo somente leitura.

Uso:
  nota_lente.py --lente raposa --saida X.tsv                  (todos os Reels, sem gravar)
  nota_lente.py --lente raposa --reel ID [ID...] --saida X.md
  nota_lente.py --lente raposa --amostra 20 --semente 1712 [--estrato] --saida X.md
  nota_lente.py --lente raposa --gravar                       (grava em aproveitamento, com trava)
--estrato: metade da amostra entre os que entram (sim/molde), metade entre os que caem.
"""
import os as _os, sys as _sys  # caminhos relativos ao repo (REELS_BASE vale antes)
_BASE = _os.environ.get("REELS_BASE") or _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", ".."))
import argparse, json, os, random, sqlite3, sys, datetime
from decimal import Decimal, ROUND_HALF_UP

RAIZ = _os.path.normpath(_BASE + "/referencias_reels/acervo")
BANCO = os.path.join(RAIZ, "acervo.sqlite")
LOCK = os.path.join(RAIZ, "_construcao", "BANCO.lock")
TMP = _os.path.normpath(_BASE + "/_trabalho_tmp")


def erro(msg):
    sys.exit("ERRO nota_lente: " + msg)


def vg(d):
    return d.get("valor") if isinstance(d, dict) else d


def carregar_lente(nome):
    p = os.path.join(RAIZ, "lentes", nome, "lente.json")
    if not os.path.exists(p):
        erro("lente inexistente: " + p)
    L = json.load(open(p, encoding="utf-8"))
    ex = L.get("extras", {})
    if "campos_da_nota" not in ex or "parametros_da_nota" not in ex:
        erro("faltam extras.campos_da_nota ou extras.parametros_da_nota em " + p)
    return L, vg(ex["campos_da_nota"]), vg(ex["parametros_da_nota"])


def num(x, casas=2, sinal=False):
    """Numero com virgula; corta zeros finais ate o minimo de 1 casa."""
    s = f"{float(x):.{casas}f}"
    if "." in s:
        a, b = s.split(".")
        b = b.rstrip("0").ljust(1, "0")
        s = a + "." + b
    if sinal and float(x) >= 0:
        s = "+" + s
    return s.replace(".", ",")


def num2(x):  # sempre duas casas (pesos)
    return f"{float(x):.2f}".replace(".", ",")


def arred1(x):
    return float(Decimal(repr(round(x, 6))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def pegar_pesos(P, C, par):
    """Devolve funcao peso(valor)->float conforme o tipo de assunto da lente."""
    pesos = P["pesos_e_riscos"]
    tipo = C["assunto_tipo"]
    if tipo == "tema":
        pt = vg(pesos["pesos_de_tema"])
        pad = float(pt.get("padrao", 1.0))
        exc = pt.get("excecoes", {})
        return lambda v: float(exc.get(v, pad)) if v is not None else pad
    if tipo == "pilar":
        pp = pesos["pesos_de_pilar"]
        return lambda v: float(vg(pp[v])) if v in pp else None
    if tipo == "forma":
        pf = pesos["pesos_de_forma"]
        return lambda v: float(vg(pf[v])) if v in pf else None
    erro("assunto_tipo desconhecido: " + str(tipo))


class Conta:
    def __init__(self, nome):
        self.nome = nome
        self.L, self.C, self.par = carregar_lente(nome)
        self.P = self.L["pontos"]
        self.versao_lente = self.L.get("versao")
        pn = vg(self.P["publico_e_naturezas"]["naturezas_aceitas"])
        self.aceitas = pn["aceitas"]
        self.molde_nat = pn.get("so_como_molde", [])
        self.reflexao_com_obra = ("reflexao" in str(pn.get("mais", ""))) and "obra_assunto" in str(pn.get("mais", ""))
        pa = vg(self.P["publico_e_naturezas"]["publico_aceito_na_faceta"])
        self.pub_ok, self.pub_meio = pa["aceitos"], pa.get("meio_ponto", [])
        self.peso = pegar_pesos(self.P, self.C, self.par)
        self.mult = self.par.get("multiplicador_do_assunto", self.par.get("multiplicador_do_pilar"))
        if self.mult is None:
            erro("falta multiplicador_do_assunto/multiplicador_do_pilar")
        for k in ("ponto_publico_aceito", "ponto_publico_misto", "multiplicador_views_z",
                  "views_z_limite", "ponto_de_posicao", "teto_de_molde", "corte"):
            if k not in self.par:
                erro("falta parametro " + k)
        self.riscos = {}
        for k, d in self.P["pesos_e_riscos"].get("riscos_barrados", {}).items():
            if not isinstance(d, dict):
                continue
            v = d.get("valor", d)
            na = v.get("na_nota", "") if isinstance(v, dict) else ""
            self.riscos[k] = (d.get("estado"), "derruba" in str(na))
        self.comerciais_molde = self.par.get("comerciais_molde")
        self.pilares_pos = self.par.get("pilares_da_posicao", [])
        self.fator = self.C.get("fator_extra")
        self.tipos_obra = None
        if self.fator:
            self.tipos_obra = vg(self.P["pesos_e_riscos"]["pesos_de_tipo_de_obra"])
        self.forma_ausente = float(self.par.get("forma_ausente", 1.0))

    # f: dict faceta -> lista de valores (nao nulos); obra: bool (tem linha em obra_assunto)
    def calcular(self, f, obra):
        C, par = self.C, self.par
        um = lambda k: (f.get(C[k]) or [None])[0] if C.get(k) else None
        nat = um("natureza")
        if nat is None:
            return None
        # portao 1
        if nat not in self.aceitas and nat not in self.molde_nat:
            if not (self.reflexao_com_obra and nat == "reflexao" and obra):
                return ("nao", None, f"caiu porque a natureza é {nat}, fora das aceitas.")
        # portao 2
        riscos = f.get(C["risco"], [])
        for r in riscos:
            est, derruba = self.riscos.get(r, (None, False))
            if est in ("pronto", "proposto") and derruba:
                return ("nao", None, f"caiu porque {r}.")
        nao_conf = [r for r, (est, _) in self.riscos.items() if est == "espera" and r in
                    ("partidario", "acusacao_a_pessoa_real", "caso_clinico", "tema_sensivel")]
        # portao 3 (gestao-clinica)
        if C["assunto_tipo"] == "pilar" and not f.get(C["assunto"]):
            return ("nao", None, "caiu porque não fala de gestão nem da profissão.")
        # assunto
        vals = f.get(C["assunto"], [])
        if C["assunto_tipo"] == "forma":
            forma = (vals or [None])[0]
            pf = self.peso(forma) if forma else None
            if pf is None:
                pf = self.forma_ausente
            tipo = (f.get(self.fator) or [None])[0]
            pt = self.tipos_obra.get(tipo) if tipo else None
            pt = 1.0 if pt is None else float(pt)
            pw = pf * pt
            rot = f"forma {forma or 'ausente'} x {tipo or 'sem tipo'} (peso {num2(pw)}, x2 = {num2(self.mult * pw)})"
        else:
            if vals:
                cand = [(self.peso(v), v) for v in vals]
                cand = [(p, v) for p, v in cand if p is not None]
                if not cand:
                    return ("nao", None, f"caiu porque {C['assunto_tipo']} sem peso na lente.")
                pw, v = max(cand, key=lambda t: t[0])
                nome = f"{C['assunto_tipo']} {v}"
            else:
                pw, nome = self.peso(None), "sem tema"
            rot = f"{nome} (peso {num2(pw)}, x2 = {num2(self.mult * pw)})"
        p_ass = self.mult * pw
        # publico
        pub = um("publico")
        if pub in self.pub_ok:
            p_pub = par["ponto_publico_aceito"]
        elif pub in self.pub_meio:
            p_pub = par["ponto_publico_misto"]
        else:
            p_pub = 0.0
        rot_pub = f"{pub} ({num(p_pub, 2, True)})" if pub else "sem público (+0,0)"
        # views
        z = um("views_z")
        mad = um("maduro")
        if z is None:
            p_v, rot_v = 0.0, "sem medida de desempenho"
        elif str(mad) == "0":
            p_v, rot_v = 0.0, "não maduro"
        else:
            z = float(z)
            lim = par["views_z_limite"]
            p_v = par["multiplicador_views_z"] * max(-lim, min(lim, z))
            rot_v = f"views_z {num(z)} ({num(p_v, 2, True)})"
        # posicao
        p_pos, rot_pos, extra = 0.0, "sem ponto de posição", []
        if C["assunto_tipo"] == "pilar":
            pil = vals[0] if vals else None
            if C.get("posicao") and pil in self.pilares_pos:
                fun = (f.get("profissional_funcao") or [None])[0]
                if fun != "venda":
                    p_pos = par["ponto_de_posicao"]
                    rot_pos = f"posição pelo pilar (+{num(p_pos)})"
                    if fun is None:
                        rot_pos += ", função não conferida"
        elif C["assunto_tipo"] == "forma":
            if f.get("obra_assunto_pergunta_de_debate") or (f.get("obra_assunto_trecho_citado") or [None])[0] == "sim":
                p_pos = par["ponto_de_posicao"]
                rot_pos = f"pergunta de debate ou trecho (+{num(p_pos)})"
        else:
            if C.get("posicao") and par.get("ponto_de_posicao", 0):
                pass
        soma = p_ass + p_pub + p_v + p_pos
        nota = arred1(max(0.0, min(5.0, soma)))
        # molde
        com = um("comercial")
        if self.comerciais_molde is not None:
            c_molde = com in self.comerciais_molde
        else:
            c_molde = com not in (None, "nenhuma")
        publi_sim = (f.get(C.get("publi")) or [None])[0] == "sim" if C.get("publi") else False
        nat_molde = nat in self.molde_nat
        molde = c_molde or publi_sim or nat_molde
        partes = [rot, rot_pub, rot_v, rot_pos]
        sufixo = ""
        if nao_conf:
            sufixo += "; " + ", ".join(nao_conf) + " não conferido"
        if C["assunto_tipo"] == "pilar" and C.get("promessa_de_renda"):
            sufixo += "; promessa de renda não conferida"
        if molde:
            nota = min(nota, float(par["teto_de_molde"]))
            if c_molde:
                por = f"comercial {com}"
            elif publi_sim:
                por = "profissional_e_publi = sim"
            else:
                por = f"natureza {nat} só serve de molde"
            return ("molde", nota, f"entrou como molde porque {por}; " + "; ".join(partes) +
                    f"; teto de molde{sufixo}. Nota {num(nota, 1)}.")
        if nota >= par["corte"]:
            return ("sim", nota, f"entrou porque {nat} aceita; " + "; ".join(partes) +
                    f"{sufixo}. Nota {num(nota, 1)}.")
        return ("nao", nota, "caiu porque " + "; ".join(partes) +
                f"{sufixo}; nota {num(nota, 1)} ficou abaixo do corte ({num(par['corte'], 1)}).")


def carregar_facetas(con, campos, codigos=None):
    fac = set(v for v in campos if v)
    fac |= {"profissional_funcao", "obra_assunto_pergunta_de_debate", "obra_assunto_trecho_citado"}
    q = "select codigo,faceta,valor from valor where corrente=1 and faceta in (%s) order by codigo,faceta,ordem" % ",".join("?" * len(fac))
    dados = {}
    for cod, fa, va in con.execute(q, sorted(fac)):
        d = dados.setdefault(cod, {})
        if va is not None:
            d.setdefault(fa, []).append(va)
    return dados


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lente", required=True)
    ap.add_argument("--reel", nargs="*")
    ap.add_argument("--amostra", type=int)
    ap.add_argument("--semente", type=int, default=1712)
    ap.add_argument("--estrato", action="store_true")
    ap.add_argument("--saida")
    ap.add_argument("--gravar", action="store_true")
    ap.add_argument("--banco", default=BANCO)
    a = ap.parse_args()

    ct = Conta(a.lente)
    con = sqlite3.connect("file:" + a.banco.replace("\\", "/") + "?mode=ro", uri=True)
    campos = [v for k, v in ct.C.items() if k in ("natureza", "publico", "risco", "comercial", "publi",
              "assunto", "views_z", "maduro", "fator_extra") and isinstance(v, str)]
    fac = carregar_facetas(con, campos)
    obra = {r[0] for r in con.execute("select codigo from obra_assunto")}
    nat = ct.C["natureza"]
    universo = sorted(c for c, d in fac.items() if d.get(nat))
    res = {}
    for c in universo:
        r = ct.calcular(fac[c], c in obra)
        if r:
            res[c] = r
    contagem = {}
    for s, _, _ in res.values():
        contagem[s] = contagem.get(s, 0) + 1

    alvo = sorted(res)
    if a.reel:
        faltam = [c for c in a.reel if c not in res]
        if faltam:
            erro("Reel sem natureza ou fora do banco: " + ",".join(faltam))
        alvo = list(a.reel)
    elif a.amostra:
        rng = random.Random(a.semente)
        if a.estrato:
            ent = [c for c in alvo if res[c][0] != "nao"]
            cai = [c for c in alvo if res[c][0] == "nao"]
            n1 = a.amostra // 2
            alvo = sorted(rng.sample(ent, min(n1, len(ent))) + rng.sample(cai, min(a.amostra - n1, len(cai))))
        else:
            alvo = sorted(rng.sample(alvo, min(a.amostra, len(alvo))))

    hoje = datetime.date.today().isoformat()
    if a.saida:
        os.makedirs(os.path.dirname(os.path.abspath(a.saida)), exist_ok=True)
        with open(a.saida, "w", encoding="utf-8", newline="\n") as fo:
            if a.saida.lower().endswith(".md"):
                fo.write(f"# Amostra da nota, lente {a.lente} (nota_lente.py, lente.json versao {ct.versao_lente})\n\n")
                fo.write(f"Semente {a.semente}; {len(alvo)} Reels" + ("; metade entre os que entram, metade entre os que caem" if a.estrato else "") + ".\n")
                fo.write("Contagem no universo: " + ", ".join(f"{k} {v}" for k, v in sorted(contagem.items())) + ".\n\n")
                fo.write("| codigo | serve | nota | motivo |\n|---|---|---|---|\n")
                for c in alvo:
                    s, n, m = res[c]
                    fo.write(f"| {c} | {s} | {'' if n is None else num(n, 1)} | {m} |\n")
            else:
                fo.write("codigo\tserve\tnota\tmotivo\n")
                for c in alvo:
                    s, n, m = res[c]
                    fo.write(f"{c}\t{s}\t{'' if n is None else n}\t{m}\n")
    print(a.lente, "universo", len(res), "contagem", contagem)

    if a.gravar:
        if os.path.exists(LOCK):
            erro("BANCO.lock existe; espere e rode de novo")
        open(LOCK, "w").write(f"nota_lente.py gravar {a.lente} {datetime.datetime.now().isoformat()}")
        try:
            w = sqlite3.connect(a.banco)
            w.execute("delete from aproveitamento where lente=? and versao='script_v1'", (a.lente,))
            proc = f"nota_lente.py@{hoje}; lente.json versao {ct.versao_lente}"
            reels = {r[0] for r in w.execute("select codigo from reel")}
            w.executemany("insert into aproveitamento(codigo,lente,serve,nota,motivo,versao,data,procedencia,reel_em_dados) values(?,?,?,?,?,?,?,?,?)",
                          [(c, a.lente, s, n, m, "script_v1", hoje, proc, 1 if c in reels else 0) for c, (s, n, m) in res.items()])
            w.commit()
            w.close()
            print("gravado", len(res))
        finally:
            os.remove(LOCK)


if __name__ == "__main__":
    main()

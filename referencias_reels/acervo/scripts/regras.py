# -*- coding: utf-8 -*-
"""regras.py (OS 04, 15/12/2026): facetas que um script decide sem IA.

Lê os Reels do banco (acervo.sqlite, só leitura), aplica regras de texto e grava uma camada por
faceta em acervo\\camadas\\<faceta>.jsonl com meio = "regra" e versao = "r1". Onde a regra só
propõe (a IA ou a onda 2 confirma), a confiança fica abaixo de 0,7 e obs começa com "proposto".

Facetas: transcricao_cortada, idioma, gancho_fala_forma, gancho_tela_forma, porta, comercial,
origem, estrutura, quem_fala, quadro, autores, obras e natureza_l1 (importada de
limpeza\\natureza.jsonl, meio = "ia", versao = "l1-1412").

Uso:
  regras.py                              todas as facetas, grava em acervo\\camadas
  regras.py --faceta idioma --faceta porta
  regras.py --amostra 300 --saida E:\\...\\acervo\\_construcao\\regras_teste   (teste, fora de camadas)
  --amostra sem --saida não grava nada (só mostra o resumo)

Reexecutável: duas rodadas dão as mesmas camadas (a data de uma linha que não mudou é mantida).
Só grava dentro de acervo\\.
"""
import argparse
import collections
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acervo_io as io

VERSAO = "r1"
MEIO = "regra"
CORTE_S = 180  # regra da OS 07: transcrição cortada se e somente se duracao_s > 180
VOCAB_DIR = os.path.join(io.RAIZ, "maquina", "vocab")
NATUREZA_ARQ = os.path.join(io.RAIZ, "limpeza", "natureza.jsonl")
CONF_NATUREZA = {"alta": 0.9, "media": 0.7, "média": 0.7, "baixa": 0.5}

FACETAS = {
    # nome: (tipo, vocabulario, meio, versao, descricao)
    "transcricao_cortada": ("fechada", "sim|nao", "regra", "r1",
                            "true se duracao_s > 180 (o Whisper ouve só 0 a 180 s); false; null sem como saber"),
    "idioma": ("fechada", "pt|en|outro", "regra", "r1", "fração de palavras funcionais pt, en e es; fração em obs"),
    "gancho_fala_forma": ("fechada", "pergunta|afirmacao|ordem|cena|citacao|lista prometida|confissao|nenhum",
                          "regra", "r1", "forma da abertura da fala (pontuação e primeiras palavras)"),
    "gancho_tela_forma": ("fechada", "pergunta|afirmacao|ordem|cena|citacao|lista prometida|confissao|nenhum",
                          "regra", "r1", "forma do gancho de tela (pontuação e primeiras palavras)"),
    "porta": ("fechada", "voce|eu|terceiro|paciente|geral", "regra", "r1",
              "pessoa gramatical da abertura; proposto"),
    "comercial": ("fechada", "nenhuma|produto proprio embutido|publi de terceiro|chamada de curso|convite para evento",
                  "regra", "r1", "expressões de chamada e oferta (R1 tabela 7) na fala final, legenda e tela; proposto"),
    "origem": ("fechada", "fala direta|corte de aula ou podcast|reacao a clipe|resposta a pergunta|texto lido|encenacao",
               "regra", "r1", "pistas: nome e ofício na tela, trecho do curso na legenda, fala e tela; proposto"),
    "estrutura": ("fechada", "lista|comparacao|pergunta e resposta|narrativa|circular", "regra", "r1",
                  "ordinais e marcas de comparação, abertura de cena, abertura e fecho; proposto; sem pista, sem linha"),
    "quem_fala": ("fechada", "dono|convidado|clipe alheio|personagem de obra|misto", "regra", "r1",
                  "pistas de legenda e tela; proposto"),
    "quadro": ("texto", "", "regra", "r1", "título (antes de dois-pontos, no gancho de tela ou na legenda) que se repete no perfil; proposto"),
    "autores": ("lista", "maquina/vocab/autores.tsv", "regra", "r1", "slugs do vocabulário achados no texto; nome inteiro 0,9, só sobrenome 0,7"),
    "obras": ("lista", "maquina/vocab/obras.tsv", "regra", "r1", "slugs do vocabulário achados no texto"),
    "natureza_l1": ("fechada", "reflexao|obra|publi|humor|sem_fala_propria|atualidade|vlog|tutorial", "ia", "l1-1412",
                    "importada de limpeza/natureza.jsonl; confiança alta 0,9, média 0,7, baixa 0,5; obs = motivo"),
}

HOJE = datetime.date.today().isoformat()


# ---------------------------------------------------------------- utilidades de texto

def norm(s):
    return io.sem_acento(s or "")


def fold_caso(s):
    """Tira os acentos mas mantém maiúsculas e minúsculas."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if unicodedata.category(c) != "Mn")


def palavras_de(s):
    return re.findall(r"[a-z']+", norm(s))


def aparar(s, n):
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def fechar(valor, conf, obs, proposto=False):
    """Regra do contrato da OS: confiança abaixo de 0,7 vem com obs começando por proposto."""
    if proposto and conf is not None and conf >= 0.7:
        conf = 0.65
    if conf is not None and conf < 0.7 and not (obs or "").startswith("proposto"):
        obs = "proposto: " + (obs or "")
    return {"valor": valor, "confianca": conf, "obs": aparar(obs, 200)}


# ---------------------------------------------------------------- carga

def carregar_reels(amostra=None):
    con = io.abrir_banco()
    sql = ("SELECT codigo, perfil, pasta, duracao_s, palavras, legenda, gancho_tela, texto_tela, transcricao, "
           "tem_transcricao FROM reel ORDER BY codigo")
    linhas = [dict(r) for r in con.execute(sql)]
    con.close()
    if amostra and amostra < len(linhas):
        passo = len(linhas) / float(amostra)
        linhas = [linhas[int(i * passo)] for i in range(amostra)]
    for r in linhas:
        for k in ("legenda", "gancho_tela", "texto_tela", "transcricao"):
            r[k] = r[k] or ""
    return linhas


# ---------------------------------------------------------------- 1. transcricao_cortada

def f_transcricao_cortada(reels):
    out = {}
    for r in reels:
        d = r["duracao_s"]
        if not r["tem_transcricao"]:
            out[r["codigo"]] = fechar(None, None, "sem transcrição (pasta %s)" % r["pasta"])
        elif d is None:
            out[r["codigo"]] = fechar(None, None, "transcrição sem duração: não dá para saber")
        elif d > CORTE_S:
            ritmo = (r["palavras"] or 0) / float(CORTE_S)
            out[r["codigo"]] = fechar(True, 0.95, "duracao_s %.1f > %d; %s palavras; ritmo %.2f pal/s sobre %d s"
                                      % (d, CORTE_S, r["palavras"], ritmo, CORTE_S))
        else:
            out[r["codigo"]] = fechar(False, 1.0, "duracao_s %.1f <= %d" % (d, CORTE_S))
    return out


# ---------------------------------------------------------------- 2. idioma

PT = set(("que nao uma para com voce mas mais como esta isso ele ela tambem entao porque quando muito seu sua sao "
          "tem foi so ja pra ne ai eles dela dele pelo pela nas dos das tinha era vai vou quem onde aqui gente "
          "coisa pessoas eu meu minha um em os de da").split())
EN = set(("the and you that this are was have with they what your but not from just like about because when would "
          "there their been were will").split())
ES = set(("los las una pero usted estoy tambien muy cuando tu nosotros ellos hay esto eso pues aqui ahora").split())


def f_idioma(reels):
    out = {}
    for r in reels:
        if not r["tem_transcricao"] or not r["transcricao"].strip():
            continue
        t = palavras_de(r["transcricao"])
        n = len(t)
        if n == 0:
            continue
        fr = {"pt": sum(1 for w in t if w in PT) / n, "en": sum(1 for w in t if w in EN) / n,
              "es": sum(1 for w in t if w in ES) / n}
        ordem = sorted(fr, key=lambda k: (-fr[k], k))
        top, seg = ordem[0], ordem[1]
        obs = "pt %.3f; en %.3f; es %.3f; %d palavras" % (fr["pt"], fr["en"], fr["es"], n)
        if fr[top] < 0.06:
            out[r["codigo"]] = fechar("outro", 0.5, obs + "; nenhuma lista chega a 0,06")
            continue
        valor = {"pt": "pt", "en": "en", "es": "outro"}[top]
        if n < 20:
            conf = 0.6
            obs += "; texto curto"
        elif fr[top] >= 0.12 and fr[top] >= 2.5 * fr[seg]:
            conf = 0.95
        else:
            conf = 0.65
            obs += "; margem pequena"
        out[r["codigo"]] = fechar(valor, conf, obs)
    return out


# ---------------------------------------------------------------- 3. forma do gancho

LISTA_RE = re.compile(r"\b(\d{1,2}|dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|doze)\s+(?:[a-z]+\s+){0,2}"
                      r"(coisas|sinais|motivos|dicas|passos|jeitos|razoes|formas|erros|livros|frases|habitos|maneiras|"
                      r"perguntas|filmes|series|sintomas|mitos|verdades|licoes|regras|caminhos|ideias|autores|exercicios|"
                      r"tecnicas|sinal|motivo|dica|passo|jeito|razao|forma|erro|livro|frase|habito|maneira|pergunta|"
                      r"filme|serie|sintoma|mito|verdade|licao|regra|caminho|ideia|autor|exercicio|tecnica|palavras|"
                      r"expressoes|atitudes|comportamentos|frases)\b")
INTERROG_TELA = re.compile(r"^(por que|porque voce|sera que|voce ja|qual|quais|quem|e se|o que|alguem ja|voce sabe|"
                           r"voce sabia|como voce|como saber|como lidar|onde|quando)\b")
CONFISSAO_RE = re.compile(r"^(eu\s+)?(confesso|admito|errei|tenho vergonha|a verdade e que eu|eu tambem|ja chorei|ja fui|"
                          r"ja tive|eu ja|eu passei|eu demorei|eu fui|eu era|eu cansei|eu sofri|eu tinha|eu sempre|"
                          r"eu nunca|eu tenho|eu quase|eu descobri|eu percebi|eu cresci|eu aprendi|vou ser sincer|"
                          r"vou confessar|vou te contar)\b")
ORDEM_RE = re.compile(r"^(pare|para de|pense|olha|olhe|escuta|escute|veja|repara|perceba|lembre|lembra|nunca|jamais|"
                      r"faca|deixe|aprenda|saiba|preste|se liga|observe|anote|salve|comente|conheca|descubra|evite|"
                      r"pergunte|tente|experimente|respire|cuide|chega de|nao faca|nao deixe|nao tente|nao precisa|"
                      r"nao espere|nao se|nao confunda|nao aceite|pega|pegue|bora|guarde|compartilhe|manda|mande)\b")
CENA_RE = re.compile(r"^(imagine|imagina|era uma vez|outro dia|ontem|hoje cedo|hoje de manha|uma vez|um dia|"
                     r"semana passada|esses dias|estava|tinha um|tinha uma|cheguei|entrei|acordei|sabe aquela|"
                     r"sabe quando|a cena|na sala|no consultorio|domingo|segunda-feira|dia desses|quando eu era|"
                     r"quando eu tinha|uma paciente|um paciente|uma amiga|um amigo|minha mae|meu pai)\b")
CITACAO_NORM_RE = re.compile(r"^(ja dizia|como dizia|dizia|como diz|segundo|diz o ditado|o ditado|ja disse|disse|"
                             r"escreveu|nas palavras de)\b")
CITACAO_AUTOR_RE = re.compile(r"^([A-ZÀ-Ú][\wà-ú\-]+\s){1,3}(dizia|disse|escreveu|afirmou|afirma|diz|escrevia|falou)\b")
NAO_AUTOR = {"Eu", "Ela", "Ele", "Você", "Minha", "Meu", "Mas", "Então", "Aí", "Quando", "Porque"}


def abertura(texto, maxp=30):
    t = " ".join((texto or "").split())
    if not t:
        return ""
    partes = re.split(r"(?<=[.?!…])\s+", t)
    acc = []
    for p in partes[:3]:
        acc.append(p)
        if len(" ".join(acc).split()) >= 4:
            break
    return " ".join(" ".join(acc).split()[:maxp])


def forma_gancho(texto, tela):
    """Devolve (valor, conf, obs). tela=True relaxa a pontuação (OCR quase não tem)."""
    ab = abertura(texto)
    n = norm(ab)
    n = re.sub(r"[^a-z0-9' -]", " ", n)
    n = " ".join(n.split())
    if len(n.split()) < 2:
        return "nenhum", 0.9, "menos de 2 palavras"
    trecho = aparar(ab, 70)
    if LISTA_RE.search(n[:80]):
        return "lista prometida", 0.85, "número e substantivo de lista; " + trecho
    primeiro = ab.split()[0] if ab.split() else ""
    if ab[:1] in "\"“‘'«" or CITACAO_NORM_RE.match(n) or (CITACAO_AUTOR_RE.match(ab) and primeiro not in NAO_AUTOR):
        return "citacao", 0.75, "abre com citação ou atribuição; " + trecho
    if "?" in ab:
        return "pergunta", 0.9, "tem ponto de interrogação; " + trecho
    if tela and INTERROG_TELA.match(n):
        return "pergunta", 0.7, "abre com palavra interrogativa (tela sem pontuação); " + trecho
    if CONFISSAO_RE.match(n):
        return "confissao", 0.7, "abre em primeira pessoa confessional; " + trecho
    if ORDEM_RE.match(n):
        return "ordem", 0.7, "abre com verbo no imperativo; " + trecho
    if CENA_RE.match(n):
        return "cena", 0.7, "abre com marca de cena; " + trecho
    return "afirmacao", 0.6, "sem pista, afirmação por omissão; " + trecho


def f_gancho_fala_forma(reels):
    out = {}
    for r in reels:
        if not r["tem_transcricao"] or not r["transcricao"].strip():
            continue
        v, c, o = forma_gancho(r["transcricao"], tela=False)
        out[r["codigo"]] = fechar(v, c, o)
    return out


def f_gancho_tela_forma(reels):
    out = {}
    for r in reels:
        g = r["gancho_tela"].strip()
        if not g:
            if r["pasta"] == "dados":
                out[r["codigo"]] = fechar("nenhum", 0.9, "sem gancho de tela")
            continue
        v, c, o = forma_gancho(g, tela=True)
        out[r["codigo"]] = fechar(v, c, o)
    return out


# ---------------------------------------------------------------- 4. porta, comercial, origem, estrutura, quem_fala, quadro

VOCE = set("voce voces seu sua seus suas te tu teu tua contigo ce".split())
EU = set("eu meu minha meus minhas me mim comigo".split())
TERC = set("ele ela eles elas dele dela deles delas".split())
GERAL = set("gente ninguem todos todo mundo".split())
PACIENTE_RE = re.compile(r"\b(paciente|pacientes|consultorio|atendo|atendimento|na sessao|em sessao|clinica)\b")


def f_porta(reels):
    out = {}
    for r in reels:
        base = r["transcricao"] if r["tem_transcricao"] and r["transcricao"].strip() else r["gancho_tela"]
        if not base.strip():
            continue
        t = palavras_de(" ".join(base.split()[:50]))
        n = " ".join(t)
        sc = {"voce": sum(1 for w in t if w in VOCE), "eu": sum(1 for w in t if w in EU),
              "terceiro": sum(1 for w in t if w in TERC),
              "paciente": 2 * len(PACIENTE_RE.findall(n)),
              "geral": sum(1 for w in t if w in GERAL) + len(re.findall(r"\b(as pessoas|a gente|todo mundo)\b", n))}
        ordem = ["voce", "paciente", "eu", "terceiro", "geral"]
        melhor = max(ordem, key=lambda k: (sc[k], -ordem.index(k)))
        if sc[melhor] == 0:
            melhor = "geral"
        obs = "; ".join("%s %d" % (k, sc[k]) for k in ordem) + "; 50 primeiras palavras"
        out[r["codigo"]] = fechar(melhor, 0.5, obs, proposto=True)
    return out


APELO_CURSO = r"(link na bio|inscri|vagas|matricula|lista de espera|comenta|comente|clique|garanta|turma|link na descricao)"
PUBLI_RE = re.compile(r"(#publi\b|#ad\b|\bpubli\b|publicidade|parceria paga|em parceria com|\bcupom\b|codigo de desconto|"
                      r"use o codigo|patrocin)")
CURSO_RE = re.compile(r"\b(curso|mentoria|supervisao|formacao|treinamento|aula)\b")
EVENTO_RE = re.compile(r"\b(evento|palestra|congresso|imersao|encontro|webinar|live|jornada|seminario|aula gratuita|workshop)\b")
APELO_EVENTO = re.compile(r"(inscri|ingresso|vagas|participe|te espero|link na bio|dia \d)")
PRODUTO_RE = re.compile(r"(e-?book|meu livro|meu novo livro|minha newsletter|newsletter|lista de espera|\bagende\b|agendar|"
                        r"agenda aberta|vagas abertas|atendimento online|minha consultoria|link na bio|link na descricao|"
                        r"me chama no direct|me chama no whatsapp)")
COMENTA_RE = re.compile(r"\bcoment(a|e|ar)\s+[\"“]?[A-ZÇ]{3,}\b")


def f_comercial(reels):
    out = {}
    for r in reels:
        fala = r["transcricao"] if r["tem_transcricao"] else ""
        fim = " ".join(fala.split()[-60:])
        fontes = [("legenda", r["legenda"]), ("fala final", fim), ("tela", r["texto_tela"] or r["gancho_tela"])]
        if not any(t.strip() for _, t in fontes):
            continue
        achado = None
        for onde, t in fontes:
            n = norm(t)
            if not n.strip():
                continue
            if PUBLI_RE.search(n):
                achado = ("publi de terceiro", PUBLI_RE.search(n).group(0), onde)
                break
        if not achado:
            for onde, t in fontes:
                n = norm(t)
                m = CURSO_RE.search(n)
                if m and re.search(APELO_CURSO, n):
                    achado = ("chamada de curso", m.group(0) + " + " + re.search(APELO_CURSO, n).group(0), onde)
                    break
        if not achado:
            for onde, t in fontes:
                n = norm(t)
                m = EVENTO_RE.search(n)
                if m and APELO_EVENTO.search(n):
                    achado = ("convite para evento", m.group(0) + " + " + APELO_EVENTO.search(n).group(0), onde)
                    break
        if not achado:
            for onde, t in fontes:
                n = norm(t)
                m = PRODUTO_RE.search(n) or COMENTA_RE.search(t)
                if m:
                    achado = ("produto proprio embutido", m.group(0), onde)
                    break
        if achado:
            out[r["codigo"]] = fechar(achado[0], 0.55, "pista \"%s\" em %s" % (achado[1], achado[2]), proposto=True)
        else:
            out[r["codigo"]] = fechar("nenhuma", 0.5, "nenhuma expressão de chamada ou oferta em legenda, fala final e tela",
                                      proposto=True)
    return out


OFICIO = (r"(Dr\.?|Dra\.?|Prof\.?|Profa\.?|Psic[óo]log[oa]|Psicanalista|Psiquiatra|Fil[óo]sof[oa]|Escritor[a]?|"
          r"Neurocientista|Historiador[a]?|Soci[óo]log[oa])")
NOME = r"((?:[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wáéíóúâêôãõç]+\s?){1,3})"
OFICIO_NOME_RE = re.compile(OFICIO + r"\s+" + NOME)
NOME_OFICIO_RE = re.compile(NOME + r",?\s*[-–]?\s*([Pp]sic[óo]log|[Pp]sican|[Pp]siqui|[Ff]il[óo]sof|[Ee]scritor|[Nn]eurocient)")
ORIGEM_LEGENDA = re.compile(r"(trecho d[oae]s? (meu |minha |nosso |nossa )?(curso|aula|podcast|entrevista|episodio|live|palestra|"
                            r"seminario|video|formacao)|corte d[oae]|(do|no) podcast|entrevista (com|para|ao|no|d[oae])|"
                            r"episodio (d[oae]|completo|\d)|aula d[oae]|da aula|do curso|live com|conversa com|"
                            r"bate-papo com)")
REACAO_RE = re.compile(r"(reagindo|reacao|react\b|reagi|respondendo ao video|resposta ao video)")
RESPOSTA_RE = re.compile(r"(respondendo|resposta a|resposta para|alguem perguntou|me perguntaram|pergunta d[oae]|"
                         r"perguntou se|pergunta que recebi|pergunta de seguidor)")
ENCENACAO_RE = re.compile(r"(#pov|\bpov\b|encenacao|esquete|\bskit\b|quando o paciente|quando a paciente)")


NOME_FALSO = set("explica responde diz fala comenta opina analisa recado sala problema pergunta resposta dica "
                 "dicas conta mostra ensina esclarece alerta".split())


def nome_oficio_na_tela(tela, perfil):
    """Nome e ofício no texto de tela, quando o nome não é o do dono do perfil. Devolve o trecho ou ''."""
    handle = norm(perfil)
    for rx, g in ((OFICIO_NOME_RE, 2), (NOME_OFICIO_RE, 1)):
        m = rx.search(tela or "")
        if not m:
            continue
        nome = m.group(g).strip()
        toks = [t for t in palavras_de(nome) if len(t) >= 4]
        if toks and any(t in handle for t in toks):
            continue
        if any(t in NOME_FALSO for t in palavras_de(nome)):
            continue
        return aparar(m.group(0), 50)
    return ""


def f_origem_e_quem_fala(reels):
    org, qf = {}, {}
    for r in reels:
        leg = norm(r["legenda"])
        tela = r["texto_tela"] or r["gancho_tela"]
        tela_n = norm(tela)
        fala = r["transcricao"] if r["tem_transcricao"] else ""
        nome = nome_oficio_na_tela(tela, r["perfil"])
        tem_fala = bool(fala.strip())
        cues = []
        valor = None
        if ENCENACAO_RE.search(leg) or ENCENACAO_RE.search(tela_n):
            valor = "encenacao"
            cues.append("marca de encenação na legenda ou tela")
        elif REACAO_RE.search(leg) or REACAO_RE.search(tela_n):
            valor = "reacao a clipe"
            cues.append("marca de reação na legenda ou tela")
        elif ORIGEM_LEGENDA.search(leg) or nome:
            valor = "corte de aula ou podcast"
            if ORIGEM_LEGENDA.search(leg):
                cues.append("legenda \"%s\"" % ORIGEM_LEGENDA.search(leg).group(0))
            if nome:
                cues.append("tela com nome e ofício \"%s\"" % nome)
        elif RESPOSTA_RE.search(leg) or RESPOSTA_RE.search(norm(" ".join(fala.split()[:30]))):
            valor = "resposta a pergunta"
            cues.append("marca de resposta na legenda ou no começo da fala")
        elif tem_fala:
            tw = set(w for w in palavras_de(tela) if len(w) >= 4)
            fw = set(palavras_de(fala))
            if len(tw) >= 8 and sum(1 for w in tw if w in fw) / len(tw) >= 0.7:
                valor = "texto lido"
                cues.append("%d%% das palavras da tela estão na fala" % round(100 * sum(1 for w in tw if w in fw) / len(tw)))
            else:
                valor = "fala direta"
                cues.append("sem pista de corte, reação, resposta ou encenação")
        if valor:
            conf = 0.4 if valor == "fala direta" else 0.55
            org[r["codigo"]] = fechar(valor, conf, "; ".join(cues), proposto=True)
        # quem_fala
        if not (tem_fala or valor):
            continue
        qcues = []
        if valor == "reacao a clipe":
            q = "misto"
            qcues.append("reação: clipe alheio e fala do dono")
        elif re.search(r"(trecho d[eo] (filme|serie|livro)|cena d[eo]|personagem)", leg):
            q = "personagem de obra"
            qcues.append("legenda cita cena ou personagem")
        elif valor == "corte de aula ou podcast" and nome:
            q = "convidado"
            qcues.append("tela com nome e ofício de outra pessoa")
        elif re.search(r"(clipe|video d[oae]|trecho de video|repost)", leg):
            q = "clipe alheio"
            qcues.append("legenda fala de clipe ou vídeo de outro")
        elif tem_fala:
            q = "dono"
            qcues.append("sem pista de outra voz")
        else:
            continue
        qf[r["codigo"]] = fechar(q, 0.4 if q == "dono" else 0.5, "; ".join(qcues), proposto=True)
    return org, qf


ORD_RE = re.compile(r"\b(primeir[oa]|segund[oa]|terceir[oa]|quart[oa]|quint[oa])\b")
COMPARA_RE = re.compile(r"(diferenca entre|uma coisa e|por outro lado|ao passo que|enquanto uns|\bversus\b|\bvs\b)")
NARRA_RE = re.compile(r"^(era uma vez|outro dia|ontem|uma vez|semana passada|um dia|quando eu era|eu estava|estava|"
                      r"tinha um|tinha uma|lembro|esses dias|dia desses)\b")
RESPOSTA_INICIO = re.compile(r"^(porque|e que|a resposta|simples|sim\b|nao,|isso acontece|isso e|e porque|acontece que|"
                             r"na verdade)")
STOP_LONGAS = set("voce quando porque entao muito sempre ainda tambem essa esse isso aquilo outra outro".split())


def f_estrutura(reels):
    out = {}
    for r in reels:
        fala = r["transcricao"] if r["tem_transcricao"] else ""
        base = fala if fala.strip() else r["texto_tela"]
        if not base.strip():
            continue
        n = norm(base)
        ords = sorted(set(x[:4] for x in ORD_RE.findall(n)))
        ords_num = set(re.findall(r"(?:^|\s)([1-9])[.)º°]\s", " " + (r["texto_tela"] or "")))
        if len(ords) >= 3 or len(ords_num) >= 3:
            out[r["codigo"]] = fechar("lista", 0.65, "ordinais: %s" % (", ".join(ords) if len(ords) >= 3 else "numeração na tela"),
                                      proposto=True)
            continue
        m = COMPARA_RE.search(n)
        if m:
            out[r["codigo"]] = fechar("comparacao", 0.55, "marca \"%s\"" % m.group(0), proposto=True)
            continue
        ab = abertura(fala) if fala.strip() else ""
        sentencas = re.split(r"(?<=[.?!…])\s+", " ".join(fala.split())) if fala.strip() else []
        if "?" in ab and len(sentencas) >= 2:
            seg = norm(" ".join(sentencas[1:3]))
            if "?" not in sentencas[1] and RESPOSTA_INICIO.match(seg.strip()):
                out[r["codigo"]] = fechar("pergunta e resposta", 0.55, "abre em pergunta e a frase seguinte responde", proposto=True)
                continue
        nab = " ".join(re.sub(r"[^a-z0-9' ]", " ", norm(ab)).split())
        if NARRA_RE.match(nab):
            out[r["codigo"]] = fechar("narrativa", 0.55, "abre com marca de relato: " + aparar(ab, 60), proposto=True)
            continue
        if len(sentencas) >= 4:
            pri = set(w for w in palavras_de(sentencas[0]) if len(w) >= 5 and w not in STOP_LONGAS)
            fim = set(palavras_de(" ".join(" ".join(fala.split()).split()[-25:])))
            if len(pri) >= 3 and sum(1 for w in pri if w in fim) / len(pri) >= 0.6:
                out[r["codigo"]] = fechar("circular", 0.5,
                                          "%d de %d palavras da primeira frase voltam no fim" % (sum(1 for w in pri if w in fim), len(pri)),
                                          proposto=True)
    return out


QUADRO_SEP = re.compile(r"\s*[:|•]\s*|\s+[-–—]\s+")
QUADRO_SEM = set("ps obs importante atencao dica dicas legenda vem mais para hoje ontem como sera que".split())


def titulo_candidato(texto, primeira_linha=False):
    t = (texto or "").strip()
    if not t:
        return None
    if primeira_linha:
        t = t.splitlines()[0]
    t = " ".join(t.split())
    partes = QUADRO_SEP.split(t, maxsplit=1)
    if len(partes) < 2:
        return None
    ini, resto = partes[0].strip(), partes[1].strip()
    if not (1 <= len(ini.split()) <= 6) or len(resto.split()) < 3 or len(ini) < 4:
        return None
    return ini


def f_quadro(reels):
    cand = {}
    por_perfil = collections.defaultdict(list)
    total_perfil = collections.Counter()
    for r in reels:
        total_perfil[r["perfil"]] += 1
        for onde, t in (("tela", titulo_candidato(r["gancho_tela"])), ("legenda", titulo_candidato(r["legenda"], True))):
            if t:
                chave = re.sub(r"\d+", "#", norm(t)).strip()
                chave = " ".join(re.sub(r"[^a-z# ]", " ", chave).split())
                if chave and chave not in QUADRO_SEM and len(chave) >= 4:
                    cand.setdefault(r["codigo"], []).append((onde, chave, t))
                    por_perfil[(r["perfil"], chave)].append(r["codigo"])
    formas = collections.defaultdict(collections.Counter)
    perfil_de = {r["codigo"]: r["perfil"] for r in reels}
    for cod, lista in cand.items():
        for onde, chave, t in lista:
            limpo = " ".join(re.sub(r"\d+", " ", t.replace("/", " ")).split())
            formas[(perfil_de[cod], chave)][limpo] += 1
    out = {}
    for r in reels:
        for onde, chave, t in cand.get(r["codigo"], []):
            qtd = len(set(por_perfil[(r["perfil"], chave)]))
            if qtd >= 5 and qtd / float(total_perfil[r["perfil"]]) >= 0.03:
                f = formas[(r["perfil"], chave)]
                titulo = sorted(f, key=lambda x: (-f[x], x))[0]
                out[r["codigo"]] = fechar(titulo, 0.5, "título repetido em %d Reels do perfil (%s)" % (qtd, onde), proposto=True)
                break
    return out


# ---------------------------------------------------------------- 5. autores e obras

AUTORES_FORA = set("santos david davis nascimento pessoa esther brown han saxon harding".split())


def ler_tsv(caminho):
    return io.Fonte().tsv(caminho)


class Vocabulario:
    """Casamento com autores.tsv e obras.tsv. Forma de uma palavra só vale capitalizada no texto."""

    def __init__(self):
        self.autores = ler_tsv(os.path.join(VOCAB_DIR, "autores.tsv"))
        self.obras = ler_tsv(os.path.join(VOCAB_DIR, "obras.tsv"))
        self.formas_autor = {}   # forma dobrada (minúscula) -> [(slug, tipo)]
        self.slugs_autor = {a["slug"] for a in self.autores}
        for a in self.autores:
            formas = [a["nome"]] + [s for s in (a.get("sinonimos") or "").split("|") if s.strip()]
            for f in formas:
                f = f.strip()
                n_tok = len(f.split())
                tipo = "nome" if (f == a["nome"] or n_tok >= 2) else "sobrenome"
                if n_tok == 1 and (norm(f) in AUTORES_FORA or len(f) < 3):
                    continue
                self.formas_autor.setdefault(norm(f), []).append((a["slug"], tipo, n_tok))
        self.formas_obra = {}    # forma dobrada -> [(slug, precisa_autor, autores_possiveis)]
        for o in self.obras:
            if "a confirmar" in o["titulo"]:
                continue
            titulo = re.sub(r"\s*\([^)]*\)\s*", " ", o["titulo"]).strip()
            formas = [titulo] + [s for s in (o.get("sinonimos") or "").split("|") if s.strip()]
            cands = [a for a in self.slugs_autor if a == o["autor_slug"] or a.endswith("-" + o["autor_slug"])]
            for f in formas:
                f = f.strip()
                if len(f) <= 3 or re.match(r"^(oc|cw)\s?\d", norm(f)):
                    continue
                n_tok = len(f.split())
                precisa = n_tok <= 2 or norm(f).startswith("seminario")
                self.formas_obra.setdefault(norm(f), []).append((o["slug"], precisa, cands, f))
        self.rx_multi = self._rx([f for f in self.formas_autor if len(f.split()) >= 2], True)
        self.rx_uni = self._rx([f for f in self.formas_autor if len(f.split()) == 1], False)
        self.rx_obra = self._rx(list(self.formas_obra), True)
        self.rx_obra_uni = None

    @staticmethod
    def _rx(formas, ignorar_caso):
        if not formas:
            return None
        formas = sorted(set(formas), key=lambda x: -len(x))
        if ignorar_caso:
            corpo = "|".join(re.escape(f).replace(r"\ ", r"[\s\-]+") for f in formas)
            return re.compile(r"(?<![A-Za-z0-9])(" + corpo + r")(?![A-Za-z0-9])", re.I)
        # uma palavra: capitalizada no texto; a forma já está dobrada em minúscula
        corpo = "|".join("[" + f[0].upper() + f[0].lower() + "]" + re.escape(f[1:]) for f in formas)
        return re.compile(r"(?<![A-Za-z0-9])(" + corpo + r")(?![A-Za-z0-9])")

    def achar_autores(self, texto):
        """Lista de (slug, tipo, trecho) na ordem da primeira aparição."""
        achados = {}
        if self.rx_multi:
            for m in self.rx_multi.finditer(texto):
                f = re.sub(r"[\s\-]+", " ", m.group(1).lower())
                for slug, tipo, _ in self.formas_autor.get(f, self.formas_autor.get(m.group(1).lower(), [])):
                    achados.setdefault(slug, (m.start(), tipo, m.group(1)))
        if self.rx_uni:
            for m in self.rx_uni.finditer(texto):
                if m.group(1)[0].isupper():
                    for slug, tipo, _ in self.formas_autor.get(m.group(1).lower(), []):
                        achados.setdefault(slug, (m.start(), tipo, m.group(1)))
        return [(s, v[1], v[2]) for s, v in sorted(achados.items(), key=lambda kv: (kv[1][0], kv[0]))]

    def achar_obras(self, texto, slugs_autores):
        achados = {}
        if self.rx_obra:
            for m in self.rx_obra.finditer(texto):
                f = re.sub(r"[\s\-]+", " ", m.group(1).lower())
                for slug, precisa, cands, forma in self.formas_obra.get(f, []):
                    if precisa and not any(c in slugs_autores for c in cands):
                        continue
                    achados.setdefault(slug, (m.start(), m.group(1), precisa))
        return [(s, v[1], v[2]) for s, v in sorted(achados.items(), key=lambda kv: (kv[1][0], kv[0]))]


def texto_de_busca(r):
    return fold_caso("\n".join(t for t in (r["legenda"], r["transcricao"] if r["tem_transcricao"] else "", r["texto_tela"]) if t))


def f_autores_obras(reels, voc=None):
    voc = voc or Vocabulario()
    aut, obr = {}, {}
    achados = {}
    for r in reels:
        t = texto_de_busca(r)
        if not t.strip():
            continue
        a = voc.achar_autores(t)
        o = voc.achar_obras(t, {s for s, _, _ in a})
        achados[r["codigo"]] = (a, o)
        if a:
            conf = 0.9 if all(tipo == "nome" for _, tipo, _ in a) else 0.7
            obs = "; ".join("%s (%s)" % (tr, tp) for _, tp, tr in a[:6])
            aut[r["codigo"]] = fechar([s for s, _, _ in a], conf, obs)
        if o:
            conf = 0.9 if all(not p for _, _, p in o) else 0.8
            obs = "; ".join(tr for _, tr, _ in o[:6])
            obr[r["codigo"]] = fechar([s for s, _, _ in o], conf, obs)
    return aut, obr, voc, achados


# ---------------------------------------------------------------- 6. natureza_l1

def f_natureza_l1():
    """Importa limpeza\\natureza.jsonl (só leitura). Última linha de cada código vale."""
    fonte = io.Fonte()
    por_codigo = {}
    lidas = 0
    for o in fonte.jsonl(NATUREZA_ARQ):
        if not o.get("codigo"):
            continue
        lidas += 1
        por_codigo[o["codigo"]] = o
    linhas = {}
    for c, o in por_codigo.items():
        conf = CONF_NATUREZA.get(o.get("confianca"))
        linhas[c] = {"valor": o.get("natureza"), "confianca": conf, "obs": aparar(o.get("motivo") or "", 400),
                     "data": o.get("data") or HOJE}
    return linhas, lidas, fonte.total_puladas()


# ---------------------------------------------------------------- gravação

def montar_linhas(resultado, meio, versao):
    saida = []
    for c in sorted(resultado):
        r = resultado[c]
        o = {"codigo": c, "valor": r["valor"], "meio": meio, "versao": versao, "confianca": r["confianca"],
             "data": r.get("data") or HOJE}
        if r.get("obs"):
            o["obs"] = r["obs"]
        saida.append(o)
    return saida


def mesma_linha(a, b):
    return all(a.get(k) == b.get(k) for k in ("valor", "meio", "versao", "confianca", "obs"))


def gravar(faceta, resultado, meio, versao, saida_dir=None):
    """Grava a camada. Mantém a data de linha que não mudou. Tira as linhas r1 que a regra não gera mais."""
    linhas = montar_linhas(resultado, meio, versao)
    if saida_dir:
        os.makedirs(saida_dir, exist_ok=True)
        arq = os.path.join(saida_dir, faceta + ".jsonl")
        atuais = {}
        if os.path.isfile(arq):
            for ln in open(arq, encoding="utf-8"):
                try:
                    o = json.loads(ln)
                except ValueError:
                    continue
                atuais[o["codigo"]] = o
    else:
        arq = io.caminho_camada(faceta)
        atuais = {o["codigo"]: o for o in io.ler_camada(faceta)}
    for ln in linhas:
        ant = atuais.get(ln["codigo"])
        if ant and mesma_linha(ant, ln) and ant.get("data"):
            ln["data"] = ant["data"]
    manter = {c: o for c, o in atuais.items() if not (o.get("meio") == meio and o.get("versao") == versao)}
    novos = {ln["codigo"]: ln for ln in linhas}
    final = dict(manter)
    final.update(novos)
    if not io.dentro_do_acervo(arq):
        raise ValueError("só grava dentro de acervo\\: " + arq)
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    tmp = arq + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        for c in sorted(final):
            f.write(json.dumps(final[c], ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, arq)
    return len(novos), len(final), arq


def resumo(faceta, resultado):
    dist = collections.Counter()
    proposto = 0
    for r in resultado.values():
        v = r["valor"]
        if isinstance(v, list):
            dist["(lista de %d)" % min(len(v), 5)] += 1
        else:
            dist[str(v)] += 1
        if (r.get("obs") or "").startswith("proposto"):
            proposto += 1
    com_valor = sum(1 for r in resultado.values() if r["valor"] is not None)
    return "%s: linhas %d; com valor %d; proposto %d; valores %s" % (
        faceta, len(resultado), com_valor, proposto, dict(dist.most_common(12)))


def main():
    ap = argparse.ArgumentParser(description="Facetas por regra (OS 04).")
    ap.add_argument("--faceta", action="append", choices=sorted(FACETAS), help="uma faceta (repetível); sem isto, todas")
    ap.add_argument("--amostra", type=int, help="usa só N Reels do banco (teste); sem --saida não grava")
    ap.add_argument("--saida", help="pasta (dentro de acervo\\) para gravar as camadas no lugar de acervo\\camadas")
    a = ap.parse_args()
    escolhidas = a.faceta or sorted(FACETAS)
    if a.amostra and not a.saida:
        gravar_de_verdade = False
    else:
        gravar_de_verdade = True
    if a.saida and not io.dentro_do_acervo(os.path.join(a.saida, "x")):
        sys.exit("--saida tem de ficar dentro de acervo\\")
    saida_dir = a.saida

    reels = carregar_reels(a.amostra)
    print("Reels lidos do banco: %d" % len(reels))
    resultados = {}
    if "transcricao_cortada" in escolhidas:
        resultados["transcricao_cortada"] = f_transcricao_cortada(reels)
    if "idioma" in escolhidas:
        resultados["idioma"] = f_idioma(reels)
    if "gancho_fala_forma" in escolhidas:
        resultados["gancho_fala_forma"] = f_gancho_fala_forma(reels)
    if "gancho_tela_forma" in escolhidas:
        resultados["gancho_tela_forma"] = f_gancho_tela_forma(reels)
    if "porta" in escolhidas:
        resultados["porta"] = f_porta(reels)
    if "comercial" in escolhidas:
        resultados["comercial"] = f_comercial(reels)
    if "origem" in escolhidas or "quem_fala" in escolhidas:
        org, qf = f_origem_e_quem_fala(reels)
        if "origem" in escolhidas:
            resultados["origem"] = org
        if "quem_fala" in escolhidas:
            resultados["quem_fala"] = qf
    if "estrutura" in escolhidas:
        resultados["estrutura"] = f_estrutura(reels)
    if "quadro" in escolhidas:
        resultados["quadro"] = f_quadro(reels)
    if "autores" in escolhidas or "obras" in escolhidas:
        aut, obr, _, _ = f_autores_obras(reels)
        if "autores" in escolhidas:
            resultados["autores"] = aut
        if "obras" in escolhidas:
            resultados["obras"] = obr
    if "natureza_l1" in escolhidas:
        nat, lidas, puladas = f_natureza_l1()
        if a.amostra:
            cods = {r["codigo"] for r in reels}
            nat = {c: v for c, v in nat.items() if c in cods}
        resultados["natureza_l1"] = nat
        print("natureza_l1: %d linhas lidas na origem, %d códigos únicos, %d linhas puladas" % (lidas, len(nat), puladas))
    for f in sorted(resultados):
        print(resumo(f, resultados[f]))
        if gravar_de_verdade:
            meio, versao = FACETAS[f][2], FACETAS[f][3]
            n, tot, arq = gravar(f, resultados[f], meio, versao, saida_dir)
            print("  gravado: %s (%d linhas desta regra, %d no arquivo)" % (arq, n, tot))


if __name__ == "__main__":
    main()

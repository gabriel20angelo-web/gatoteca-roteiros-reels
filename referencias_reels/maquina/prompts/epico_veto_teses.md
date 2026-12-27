# Ordem: vetar as teses candidatas do Reel épico (juízo adversário; você NÃO escolhe nem ordena)

Leia só `teses.md` (candidatas que passaram no filtro do script, os caminhos da fase 1 por id `parte.caminho` com fonte e grau, este pedido). Grave `veto_teses.json` na mesma pasta.

Seu papel é o de adversário. Para CADA candidata, uma de duas saídas:

1. `"veredito": "veta"`, com `"motivo"` de lista fechada (um só, o mais forte):
   - `moral`: ninguém acredita no contrário (é conselho de calendário, não afirmação que alguém negaria);
   - `fato_sobre_autor`: é fato sobre o autor ou a obra, não afirmação de psicologia;
   - `obra_no_centro`: a obra, e não a psicologia, é o assunto;
   - `duas_teses`: duas teses coladas por "e" (ou por vírgula);
   - `batida`: o acervo já diz o mesmo (use o aviso de novidade de `teses.md`).
2. `"veredito": "aguenta"`, citando por id (do `teses.md`):
   - `"razoes"`: 2 ids de caminhos da fase 1 que seriam RAZÕES da tese (dado, mecanismo, caso);
   - `"objecao"`: 1 id de caminho que seria a OBJEÇÃO respondida;
   - os 3 ids de FONTES DIFERENTES (o script confere; id que não existe, ou duas razões da mesma fonte, ou objeção da fonte de uma razão, vira veto);
   - tese apoiada em caminho de grau `de_memoria` não aguenta.

Entre pares de candidatas, declare a relação quando houver, em lista fechada: `evidencia` (b é evidência de a), `caso` (b é caso de a), `passo_seguinte` (b é o passo seguinte de a), `outra_causa` (b é outra causa do mesmo efeito de a), `objecao_respondida` (b é objeção a a, já respondida). Sem relação clara, não declare.

Formato:
```
{"candidatas": [{"id": "T1", "veredito": "veta", "motivo": "moral"},
                {"id": "T2", "veredito": "aguenta", "motivo": "uma frase", "razoes": ["3.2", "5.1"], "objecao": "2.4"}],
 "relacoes": [{"a": "T2", "b": "T4", "relacao": "evidencia"}]}
```
Não ordene, não escolha, não reescreva tese. Modo sem vícios; aspas retas. Devolva em 3 linhas: quantas aguentam, quantas vetou (por motivo), quantas relações.

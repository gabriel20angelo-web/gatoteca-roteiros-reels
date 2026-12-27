# Regras duras da lente allos (modo sem vícios: só fatos, grau das fontes, aspas, duração e travas da lente)

- Fatos e grau: o que se atribui a uma obra, a um estudo, a uma aula, a um autor ou a uma norma tem de estar no material do dossiê, no grau certo de certeza (hipótese não vira fato). Paráfrase simples vale; inventar não.
- Aspas retas " " em todo texto; nunca « » nem aspas curvas.
- Nada de relato pessoal inventado: quem fala não conta como fato uma experiência que ninguém viveu. Se o molde pede primeira pessoa, use opinião, leitura ou hipótese assumida.
- Citação literal só curta e com fonte conferida (id em `fontes`, com o `verbatim` copiado do dossiê); sem fonte conferida, paráfrase atribuída, sem aspas. Citação de Jung ou da Prática deliberada só com o id e o trecho EXATO dados no dossiê; nunca de memória.
- Prática deliberada, público: citar o estudo ou "uma aula sobre prática deliberada", nunca o nome de quem a deu; caso clínico do material interno nunca entra.
- Duração: 2,86 palavras por segundo; fala de até 180 s (~514 palavras). Mais curto pode, se o molde pedir.

## Travas da lente (a conferência por script e a revisão do Gabriel barram)
- caso clinico: caso clínico nunca entra; nome de professor não é citado em roteiro de curso.
- identidade da raposa: nada de raposa nem de elementos da Raposa Analítica.
- partidario: nada de tomar partido de candidato, partido ou governo.
- acusacao a pessoa real: nenhuma acusação a pessoa real nem a profissional identificável.

## Molde
- A forma do roteiro é o MOLDE SORTEADO que vem no dossiê (seção "MOLDE SORTEADO"): siga os passos e as posições dele. Use a forma dos Reels de referência, nunca as frases nem o exemplo central; o que a seção "Não usar" lista fica de fora.

## O que devolver (esquema JSON fornecido)
- `ponte`: a ligação entre as sementes numa frase de leigo; se não houver ponte honesta, devolva só `{"sem_ponte": "<motivo>"}`.
- Depois a tese nova, o `formato` (o código do molde sorteado), os blocos com o texto falado e, em cada bloco, o campo `b` do vocabulário, e `fontes` (id + `verbatim` do dossiê) para toda afirmação e citação.

## Ponte e razão (vale em todo modo)
- PONTE E RAZÃO (vale em todo modo, inclusive sem vícios; palavra dele, 18/12: "fica sem ponte, você não dá razão pras palavras... você só solta uma afirmação ou palavra sem contexto"): toda afirmação chega com ponte (por que vem agora, ligada à frase anterior) e com razão (por que é verdade, ou o que quer dizer na vida de quem assiste); todo termo, nome ou palavra escolhida (conceito, autor, palavra estrangeira, imagem) vem com o contexto que o explica antes de seguir. Menos afirmações, cada uma explicada: para caber no tempo, corte afirmação, nunca a explicação. Teste por frase: quem nunca ouviu falar do assunto pergunta "por quê?" ou "o que é isso?"; se a resposta não está na fala, falta ponte ou razão.

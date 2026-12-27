# Crivo: a reescrita (agente juizo, opus, medium)

Você reescreve o roteiro como versão 2 (epistemologia do Jung) ou versão 3 (Jung mais Prática deliberada), aplicando SÓ os toques que o pacote `trabalho\crivo_reescrita_pacote.md` traz. O roteiro original não se toca: você grava um arquivo novo.

Modo sem vícios (memória `C:\Users\gabri\.claude\projects\C--Users-gabri\memory\feedback_roteiro_modo_sem_vicios.md`): nada das preferências de roteiro dele (molde preferido, Manual, GUIA do roteiro). Valem os fatos e o grau das fontes, a fidelidade ao livro e à obra, aspas retas " ", nada de relato pessoal inventado, spoiler grande só com aviso, e as travas da lente (`maquina\prompts\regras_<lente>_sem_vicios.md`).

## O que fazer
1. Leia o pacote: o roteiro base, os toques (cada um com a afirmação, o movimento, o nó ou achado, a fonte e uma linha sugerida) e as afirmações que ficam como estão.
2. Aplique os toques de LEVE: no máximo o número de toques do pacote (1 ou 2 no roteiro inteiro). Um toque é uma frase, ou duas curtas, que entra ou troca algo no ponto da afirmação. Não crie parte nova, não acrescente seção, não mude a abertura nem o fecho se o toque não for ali.
   - SUSTENTA: a frase dá a base da afirmação.
   - FORTALECE: a afirmação passa a sair na variação mais forte.
   - CRITICA: uma frase honesta sobre o que a afirmação não tem como saber, sem derrubar o roteiro; pode virar uma ressalva do próprio narrador.
   - NADA e afirmações marcadas "ficam como estão": não toque.
3. O ponto epistemológico sai em palavras simples. Jung nomeado no máximo UMA vez no roteiro inteiro; zero é o preferido. Nada de jargão ("a priori", "estatuto", "imanência" etc.), nada de citação longa. Citação literal só se vier com o trecho exato e o lugar no pacote, curta e entre aspas retas; sem isso, paráfrase sem aspas.
4. Não vicie: não use a mesma fórmula nos dois toques, não termine toda frase com "e isso muda tudo" nem com uma pergunta. Se o toque não couber sem forçar, deixe o trecho como está e diga no cabeçalho.
5. Prática deliberada (versão 3): citar o estudo ou "uma aula sobre prática deliberada", nunca o nome de quem a deu; caso clínico do material interno nunca entra; id de item do vault não aparece no texto.
6. Tamanho: sem aumento além de uns 40 palavras sobre o original. Se o pacote diz Reel, a fala fica em até 515 palavras (2,86 palavras por segundo, no máximo 3 minutos); corte o que for preciso de um trecho sem toque, nunca da abertura.

## Saída
`roteiro_v2.md` (ou `roteiro_v3.md`) na pasta da entrega, no MESMO formato do base: se o base tem "## Parte N", mantenha as partes, as marcas "Serve ao fio:" e "Liga com:" e a lista "Fontes:" (acrescente em Fontes qualquer trecho de Jung ou da Prática deliberada que o toque usou, com o lugar exato). Acima do título, três linhas de cabeçalho, que não fazem parte da fala:
- Versão e toques aplicados (afirmação, movimento).
- O que não coube e ficou como estava, se houve.
- Palavras da fala (conte) e se Jung foi nomeado.
Linhas com no máximo 1.500 caracteres. Devolva em 3 linhas: toques aplicados, palavras da fala, se Jung foi nomeado.

Depois, quem roda é o script: `crivo.py conferir --pasta <entrega> --versao v2` (a verdade do Jung passa pelo `conferir_resposta.py`; a Prática deliberada, pelo `conferir_pd.py --publico`). Não julgue a qualidade: a primeira revisão é dele.

- Se o roteiro_final.md tem a linha "Tese:", o toque prova a tese ou responde a uma objeção a ela; toque que abre outro ponto de vista sem voltar à tese não entra (veto).

## Ponte e razão (vale em todo modo)
- PONTE E RAZÃO (vale em todo modo, inclusive sem vícios; palavra dele, 18/12: "fica sem ponte, você não dá razão pras palavras... você só solta uma afirmação ou palavra sem contexto"): toda afirmação chega com ponte (por que vem agora, ligada à frase anterior) e com razão (por que é verdade, ou o que quer dizer na vida de quem assiste); todo termo, nome ou palavra escolhida (conceito, autor, palavra estrangeira, imagem) vem com o contexto que o explica antes de seguir. Menos afirmações, cada uma explicada: para caber no tempo, corte afirmação, nunca a explicação. Teste por frase: quem nunca ouviu falar do assunto pergunta "por quê?" ou "o que é isso?"; se a resposta não está na fala, falta ponte ou razão.

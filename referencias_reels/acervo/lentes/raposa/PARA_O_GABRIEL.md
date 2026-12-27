# Lente da Raposa: o que é seu decidir

Feito em 17/12/2026 (OS O5). Esta lente não inventa nada: ela copia para um arquivo o que o gerador já faz hoje quando você pede um roteiro da Raposa (as regras do GUIA, o teto de 179,5 s, o sorteio de uma ficha com um verbete de Jung, a ponte pelo corpus de Jung). A prova de que copiou certo é gerar o mesmo dossiê antes e depois, com o mesmo sorteio. O que é novo é só a nota dos Reels por script. Ficaram quatro escolhas suas; nenhuma trava o resto.

O arquivo é `lente.json`, nesta pasta. A conta está em `nota.md`.

## 1. As 407 notas antigas ficam ao lado da nova?

Hoje há 407 Reels com nota da Raposa escrita por IA, de 0 a 5. A nota nova sai por conta, sem IA. Proposta: as duas ficam lado a lado, cada uma com a sua versão, e a busca usa a nova (que existe para todo Reel com facetas, uns 13 mil, e não só para 407).

Exemplo: um Reel que a IA deu 4 e a conta dá 2,3 aparece na lista antiga e some da nova. Se você preferir a antiga onde ela existir, é uma linha no `lente.json`.

## 2. Que riscos derrubam o Reel da lista

Propus derrubar: partidário, acusação a pessoa real e caso clínico. O código de hoje não faz isso na nota (não havia nota por script); no roteiro, o caso clínico já é barrado pelo `conferir_pd --publico`, que roda em toda ficha.

Exemplo: um Reel muito bom sobre luto, em que a psicóloga conta "uma paciente me disse ontem...". Com a regra, ele não aparece como referência. Sem ela, aparece com a nota normal.

## 3. Quem conta como público da Raposa

Propus: leigo vale +1; paciente, leitor e misto valem +0,5; estudante e psicólogo não somam (mas não derrubam).

Exemplo: dois Reels iguais em tudo, um falando "você que sente ciúme" (leigo) e outro "colega, quando o paciente traz ciúme" (psicólogo). O primeiro fica 1 ponto acima.

## 4. Pesar tema

Hoje todo tema vale 1,00, porque o sorteio é uniforme e eu não quis mudar o comportamento. Se você quiser que, por exemplo, sonhos ou sombra pesem mais, basta subir o número do tema no `lente.json`, e o Reel desse tema sobe na lista.

## Uma coisa que eu vi no código e deixei igual

O dossiê da Raposa mistura itens da Prática deliberada como "mediadores" da ponte, e o da Allos mistura verbetes de Jung. A lente reproduz isso de propósito, porque mudar agora quebraria a prova de que a lente copia o código. Separar os dois acervos por lente é decisão sua, no degrau 3 da mudança.

# Spec — `eyes_round` (Fase 4 · T01)

Data: 2026-12-10 · Status: em produção (aguardando aprovação artística)

## Referência
- **Fonte:** `references/original/ref_03_editor_eyes_tab.png`, aba *Eyes*, 6º ícone (2ª linha, 1ª coluna; caixa 93×93 px em x=5, y=340).
  Recorte: `previews/phase-04-task-01/reference/ref03_eyes_round_x8.png`.
- **Calibração:** ícone do oval na mesma aba (0,190×0,254 R) vs oval medido no render real da esfera (0,183×0,271 R) → escala ícone:render ≈ 1:1 (fato medido).
- **Natureza da fonte:** ícone de UI (disco cinza de raio 31,5 px), não um render. Posições verticais dos ícones **não** coincidem com o render (o oval do ícone está a +0,21 R; no render real, a +0,10 R). Por isso só usamos medidas **relativas ao oval** (hipótese explícita).

## Medidas (fato medido no ícone, em R do disco)
| Item | Valor |
|---|---|
| Silhueta | esclera branca quase circular, 13×12 px → 0,41 × 0,38 R (aspecto 1,08 horizontal) |
| Centro | ±0,29 R, +0,265 R → relativo ao oval do ícone: dx = +0,083 R, dz = +0,057 R |
| Pupila | disco escuro ~3×3 px (núcleo + AA) → 0,11 R; deslocada para cima e para a **esquerda da tela** (−0,18 L, +0,21 A da esclera) nos **dois** olhos |
| Simetria | olhos espelhados em posição; pupilas **não** espelhadas (mesma direção = olhar para o lado) |
| Cores | esclera branca, pupila escura (ícones de 2 tons mantêm as cores no render: ver frog/ringed na ref_01) |
| Detalhes internos | nenhum brilho/realce visível no ícone; sem contorno escuro (verificado pixel a pixel) |

## Implementação (interpretação declarada)
- Esclera `#F4F4F2` (branco levemente quente), pupila `#222222` (mesma cor e material do oval).
- Uma malha por olho com 2 slots de material (esclera, pupila); a pupila **não** se sobrepõe à esclera
  (anel da esclera + disco da pupila compartilham a borda → sem z-fighting).
- **Fechado:** linha escura de 0,23 R × 0,019 R (mesma espessura do oval fechado). A pupila se espalha sobre a linha e cada vértice da esclera vai para o ponto da borda da linha do seu ângulo (faces degeneradas, área zero).
  *Interpretação:* o estado fechado não é observável na referência; escolhemos a linha escura para manter a família visual (todos os olhos fecham numa linha escura).
- **Relaxado:** reutiliza o traço `expr_relaxed_closed` (mesmo tamanho do traço do corpo; centrado no olho do estilo; a linha de transição casa com a linha fechada deste estilo).
- **Olhar:** o olho inteiro desliza na superfície (tabela de olhar do contrato). A pupila **não** se move dentro da esclera (fora do escopo; anotado como possível evolução).

## Não observável / suposições
- Aparência fechada, meio-fechada e relaxada; comportamento da pupila no olhar; brilho especular.
- Contraste da esclera branca em corpos brancos/claros: a referência só mostra fundo cinza. Ver decisão pendente no relatório.

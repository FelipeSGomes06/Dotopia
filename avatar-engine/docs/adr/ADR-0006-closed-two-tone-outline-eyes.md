# ADR-0006 — Olho de 2 tons fechado, estilos por contorno e faixa de borda

Data: 2026-12-11 · Status: proposta (Fase 4 · T02, aguardando revisão)

## Contexto
- T01: no estado fechado, a esclera dos olhos Round e Vertical Pupil colapsava sobre a linha escura (faces de área zero,
  coplanares). Com corretivos de olhar e `blink_bulge` elas reabriam e apareciam como pontos claros na linha
  (regressão facial Round/VP 0/7).
- Os 4 estilos restantes (Winged, Starry, Ringed, Half-lidded) não são elipse + disco: o gerador de anéis da T01 não serve.
- Em corpos brancos, a esclera branca se confunde com o corpo.

## Decisão
1. **Fechado de 2 tons**, chave `closed_depth_m` por estilo (0,2 mm):
   - no fechado, a esclera vai para **dentro** da linha (segmento central, `SCLERA_INSIDE` = 0,8 da meia-largura) e **atrás**
     dela;
   - a esclera ganha a sua **própria cópia** do anel da borda da pupila (aresta dividida, "twins"). A cópia coincide com a
     pupila em todo estado, exceto no fechado;
   - depois do lift adaptativo, `hide_closed_sclera` nivela os vértices escuros fechados e põe todo vértice claro 0,2 mm
     abaixo da superfície escura amostrada (vértices, meios de aresta, centróides). Isso vale também no estado `zero`.
   - Linha fechada em superellipse (`closed_exp` 2,6): pontas mais cheias, estáveis no AA.
2. **Estilos por contorno**: `eye_styles.<id>.outline.regions` (formas `superellipse`, `winged`, `tee`). Cada estilo é
   triangulado por CDT do contorno mais uma grade hexagonal interna (`conform.outline_patch`):
   - a densidade é dada por estilo (`n` por região, `mesh_h_R` para fonte e runtime);
   - em 2 tons, a cópia da borda escura e o mapeamento fechado seguem a regra 1;
   - em 1 tom, o fechado é um achatamento vertical em torno de `closed_axis_v`.
3. **Meio-piscar** `half_shape: "squash"`: o meio-piscar é a forma aberta achatada pela metade, com força λ por
   (estilo, corpo). λ é limitado porque o caminho quadrático do `blink_bulge` afunda na curvatura (0,55 mm na fonte;
   no runtime, o afundamento com λ = 0 mais 0,1 mm). A variante "pálpebra" (corte reto) foi medida inviável no contrato
   atual (−1,2 a −1,6 mm).
4. **Faixa de borda** (`rim_R` 0,012, camada `sclera_rim`):
   - substitui o anel externo da esclera, e a pupila cede um anel para a esclera. O número de triângulos não muda
     (Round runtime 264).
   - Cor por regra genérica: luminância relativa do corpo ≥ 0,8 → `#D0D0CC`; senão, igual à esclera, e o compose funde a
     faixa no slot da esclera (2 primitivas).
5. **Gate de construção**: o step-down de limites movido só pelo runtime foi removido (a T01 registrou 0 ganhos em 7
   tentativas). O step-down pela fonte continua igual. `--rt-step-probe` restaura o comportamento antigo.

## Consequências
- Corpos claros têm 3 primitivas por olho de 2 tons (draw calls +1 por olho só nesses corpos).
- O renderer continua sem ramos por estilo: tudo é malha + morphs (`blink`, `hide`, `blink_bulge`, corretivos).
- O meio-piscar natural com pálpebra exige um morph intermediário no contrato (decisão pendente, não implementada).
- Controle negativo: `--face-variant t01closed` reconstrói a mesma face com o fechamento da T01. A regressão facial
  precisa continuar detectando os pontos claros nesse controle.

## Adendo (2026-12-12): isolamento de falhas e checkpoint persistente
- `build_eye_styles` constrói cada (estilo, corpo) isolado:
  - uma exceção vira `STYLE_FAILED` no log e entra em `previews/phase-04-task-02/logs/retry_queue.json`, com traceback, horário e tentativas;
  - o lote continua, e o arquivo de face válido anterior não é tocado;
  - um sucesso posterior marca a entrada como `resolved`.
- `--skip-done` pula combinações já construídas nesta tarefa (face com mtime ≥ início da T02). A cadeia
  `run_phase4_t02.sh` usa por padrão (`SKIP_DONE=` desliga).
- Hook genérico `DOTOPIA_PROGRESS_CMD`: depois de cada build, roda o gerador do checkpoint.
  - Na T02 é `scripts/validate/p4t02_progress.py`.
  - Ele reconstrói, só a partir do disco, `reports/phase-04/task-02-state.json` e `reports/phase-04/task-02-progress.md`.
  - Notas manuais ficam em `reports/phase-04/task-02-progress-notes.json`.

# Roadmap — DOTOPIA V1 (escopo de assets)

Data: 2026-12-12 · Revisão: r2 (V1 Release Sprint) · r1 (2026-12-11, prompt da Fase 4 · Task 02) preservada no histórico abaixo.
Status: **permanente** até nova decisão explícita.

## Escopo final do V1 (r2, decidido no V1 Release Sprint, 2026-12-12)
Prazo: 2026-12-13 12:00 BRT. Prioridade: entregar, não aperfeiçoar.

| Item | V1 | Estado (2026-12-12) |
|---|---|---|
| Corpos | 11 (sphere, bunny, capsule, rounded_triangle, flower, frog, heart, butterfly, rosette, rounded_polygon, rounded_diamond) | aprovados artisticamente na Fase 3; reaproveitados sem remodelar |
| Cores | 10 | catálogo |
| Estilos de olho | **2: `eyes_oval`, `eyes_dot`** | reaproveitados (Fase 3 · T04 / Fase 4 · T01, pacotes selados) |
| Materiais | Smooth (padrão e fallback) e Fuzzy | reaproveitados |
| Acessórios | **4: nenhum, `acc_headphones`, `acc_crown` (novo), `acc_bow_tie` (novo)** | coroa e gravata aprovadas no RC (2026-12-12) |
| Eyewear | **nenhum** (só `eyewear_none`) | — |
| Avatares especiais | nenhum | — |
| Combinações teóricas | 11 × 10 × 2 × 2 × 4 = **1.760** | composição modular em runtime; nada pré-gerado |

## Backlog pós-V1 (adiado, **não apagado**)
- Estilos de olho `eyes_round`, `eyes_vertical_pupil` (Fase 4 · T01, em revisão) e `eyes_winged`, `eyes_starry`,
  `eyes_ringed`, `eyes_half_lidded` (Fase 4 · T02, **suspensa em checkpoint** em 2026-12-12 09:50; estado em
  `reports/phase-04/task-02-progress.md`, comando de retomada em `reports/phase-04/task-02-progress-notes.json`).
- Todos os eyewear; acessórios restantes do catálogo; avatares especiais.
- Refino avançado de materiais; regressão exaustiva de tamanhos pequenos; otimização facial avançada (folgas de
  centroide, flutuação estrita 1 mm, AA 32 px); animações não essenciais.
- No catálogo, cada item tem `release: "v1"` ou `"post_v1"`.

## Fases
| Fase | Conteúdo | Status |
|---|---|---|
| 0 | Ambiente | concluída |
| 1 | Golden Model (esfera) | aprovada |
| 2 | Sistema modular | aprovada |
| 3 | Coleção de corpos (11) | encerrada |
| 4 | Cosméticos | T01 entregue (aguarda aprovação); T02 **suspensa** (pós-V1) |
| V1 RC | Release candidate: Oval/Dot + coroa + gravata + pacote de integração | **aprovado pelo Breno (2026-12-12); produção de assets da V1 encerrada** |
| 5 | Materiais e animações | pós-V1 |
| 6 | Customização e QA | pós-V1 (parte essencial feita no RC) |
| ~~7~~ | ~~Avatares customizados especiais~~ | **removida do V1 (2026-12-11)** |

## Decisão: Fase 7 fora do V1
- A antiga Fase 7 (9 avatares customizados especiais) **não faz parte do V1**. Esses avatares **não** são gerados.
- Motivo (registrado do prompt): o V1 entrega o **sistema** de customização e o catálogo compartilhado; avatares
  especiais seriam conteúdo de personagem, contra a direção de produto (nenhum personagem é foco).
- Pixie e Red continuam como **exemplos** de composição (`preset_pixie` = preset de teste de integração).

## Histórico — escopo r1 (2026-12-11), substituído pelo r2
11 corpos, 8 estilos de olho, 6 eyewear (com "nenhum"), 9 acessórios (com "nenhum"), 10 cores, Smooth e Fuzzy,
expressões/animações, customização modular, integração Minecraft e UI polida (dev externo).

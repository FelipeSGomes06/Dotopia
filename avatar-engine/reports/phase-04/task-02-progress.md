# DOTOPIA · Fase 4 · T02 — progresso e recuperação

Gerado automaticamente por `scripts/validate/p4t02_progress.py` em 2026-12-12 09:50:39 (estado lido do disco).
Manifesto de máquina: `reports/phase-04/task-02-state.json`. Notas manuais: `reports/phase-04/task-02-progress-notes.json`.

## Estado
- Etapa ativa: **SUSPENSA (2026-12-12 09:50) — V1 Release Sprint: T02 arquivada como trabalho adiado (pós-V1). Nada foi apagado.**
- Estilos novos construídos: **11/44** · Round/VP reconstruídos: **12/22**
- Contagem: built 23, pending 33, reused_t01 11, stale_t01 10
- Próxima ação: Retomar só depois do V1, com aprovação. Estado exato: Round/VP reconstruídos em sphere, frog, heart, rounded_triangle, butterfly, bunny (12/22); build de eyes_round capsule interrompido antes de salvar (arquivo T01 intacto); estilos novos 11/44 válidos (starry frog/heart invalidados pela escala por corpo; cópias em superseded/).
- Comando: `BODIES=capsule,flower,rosette,rounded_polygon,rounded_diamond,rounded_triangle,butterfly,heart,frog,sphere,bunny TAG=resume SKIP=7,8,9,10,11 bash scripts/run_phase4_t02.sh 1   (idempotente: --skip-done)`

## Bloqueios e dependências
- Fora do escopo V1 (Round, VP, Winged, Starry, Ringed, Half-lidded adiados por decisão do Breno, 2026-12-12)
- Starry: builds anteriores de sapo/coração (escala 1) substituídos; cópias em previews/phase-04-task-02/superseded/
- Flutuações acima da meta seguem como exceções documentadas (backlog), nunca como resolvidas

## Iterações
- starry: 1 de 3: ajuste de escala por corpo (regra de pegada, sem mudar a forma); lift por caminho testado e rejeitado (meia piscada flutuaria 3,4 mm); sem novas iterações (estratégia enxuta, 2026-12-12)
- winged: 2 (ponta: iteração 2 = retângulo arredondado)
- half_lidded: 1 (reamostragem do contorno por perímetro)
- round_vp_two_tone: protótipo esfera: 9 builds; transferência de anel pupila→esclera

## Combinações (flutuação em mm; meta fonte ≤ 1, runtime ≤ 1 estrito / ≤ 1,5 provisório)

| combinação | estado | limites | fonte | runtime | classe | obs. |
|---|---|---|---|---|---|---|
| round × sphere | built | [12.0, 8.0] | 0.0 | 1.65 | exception |  |
| vertical_pupil × sphere | built | [12.0, 8.0] | 0.128 | 1.54 | exception |  |
| dot × sphere | reused_t01 | [12.0, 8.0] | 0.0 | 1.329 | provisional |  |
| winged × sphere | built | [12.0, 8.0] | 0.0 | 1.711 | exception |  |
| starry × sphere | built | [12.0, 8.0] | 0.105 | 2.239 | exception | escala 1,0 (inalterado) |
| ringed × sphere | built | [12.0, 8.0] | 0.0 | 1.563 | exception |  |
| half_lidded × sphere | built | [12.0, 8.0] | 0.0 | 1.708 | exception |  |
| round × frog | built | [6.0, 4.0] | 0.606 | 1.396 | provisional |  |
| vertical_pupil × frog | built | [4.0, 3.0] | 0.803 | 1.01 | provisional |  |
| dot × frog | reused_t01 | [6.0, 4.0] | 0.257 | 0.457 | strict |  |
| winged × frog | built | [6.0, 4.0] | 0.312 | 0.891 | strict |  |
| starry × frog | pending |  |  |  |  |  |
| ringed × frog | built | [6.0, 4.0] | 0.381 | 1.217 | provisional |  |
| half_lidded × frog | built | [6.0, 4.0] | 0.578 | 1.882 | exception |  |
| round × heart | built | [3.0, 2.0] | 1.748 | 1.507 | exception · fonte > 1 |  |
| vertical_pupil × heart | built | [4.0, 3.0] | 0.751 | 1.924 | exception |  |
| dot × heart | reused_t01 | [10.0, 7.0] | 0.46 | 1.104 | provisional |  |
| winged × heart | built | [8.0, 6.0] | 0.979 | 1.956 | exception |  |
| starry × heart | pending |  |  |  |  |  |
| ringed × heart | built | [6.0, 4.0] | 0.688 | 0.939 | strict |  |
| half_lidded × heart | built | [4.0, 3.0] | 0.67 | 1.813 | exception |  |
| round × rounded_triangle | built | [3.0, 2.0] | 0.802 | 1.704 | exception |  |
| vertical_pupil × rounded_triangle | built | [6.0, 4.0] | 0.753 | 1.17 | provisional |  |
| dot × rounded_triangle | reused_t01 | [8.0, 6.0] | 0.329 | 1.304 | provisional |  |
| winged × rounded_triangle | built | [8.0, 6.0] | 0.893 | 3.302 | exception |  |
| starry × rounded_triangle | pending |  |  |  |  |  |
| ringed × rounded_triangle | pending |  |  |  |  |  |
| half_lidded × rounded_triangle | pending |  |  |  |  |  |
| round × butterfly | built | [3.0, 2.0] | 0.408 | 0.528 | strict |  |
| vertical_pupil × butterfly | built | [3.0, 2.0] | 0.39 | 0.706 | strict |  |
| dot × butterfly | reused_t01 | [8.0, 6.0] | 0.175 | 0.601 | strict |  |
| winged × butterfly | pending |  |  |  |  |  |
| starry × butterfly | pending |  |  |  |  |  |
| ringed × butterfly | pending |  |  |  |  |  |
| half_lidded × butterfly | pending |  |  |  |  |  |
| round × bunny | built | [12.0, 8.0] | 0.0 | 1.417 | provisional |  |
| vertical_pupil × bunny | built | [12.0, 8.0] | 0.1 | 1.56 | exception |  |
| dot × bunny | reused_t01 | [12.0, 8.0] | 0.0 | 1.16 | provisional |  |
| winged × bunny | pending |  |  |  |  |  |
| starry × bunny | pending |  |  |  |  |  |
| ringed × bunny | pending |  |  |  |  |  |
| half_lidded × bunny | pending |  |  |  |  |  |
| round × capsule | stale_t01 | [12.0, 8.0] | 0.643 | 1.124 | provisional |  |
| vertical_pupil × capsule | stale_t01 | [12.0, 8.0] | 0.921 | 1.358 | provisional |  |
| dot × capsule | reused_t01 | [12.0, 8.0] | 0.05 | 0.442 | strict |  |
| winged × capsule | pending |  |  |  |  |  |
| starry × capsule | pending |  |  |  |  |  |
| ringed × capsule | pending |  |  |  |  |  |
| half_lidded × capsule | pending |  |  |  |  |  |
| round × flower | stale_t01 | [4.0, 3.0] | 0.689 | 1.147 | provisional |  |
| vertical_pupil × flower | stale_t01 | [8.0, 6.0] | 0.5 | 0.842 | strict |  |
| dot × flower | reused_t01 | [8.0, 6.0] | 0.061 | 0.442 | strict |  |
| winged × flower | pending |  |  |  |  |  |
| starry × flower | pending |  |  |  |  |  |
| ringed × flower | pending |  |  |  |  |  |
| half_lidded × flower | pending |  |  |  |  |  |
| round × rosette | stale_t01 | [4.0, 3.0] | 0.812 | 0.992 | strict |  |
| vertical_pupil × rosette | stale_t01 | [10.0, 7.0] | 0.797 | 0.769 | strict |  |
| dot × rosette | reused_t01 | [12.0, 8.0] | 0.424 | 0.704 | strict |  |
| winged × rosette | pending |  |  |  |  |  |
| starry × rosette | pending |  |  |  |  |  |
| ringed × rosette | pending |  |  |  |  |  |
| half_lidded × rosette | pending |  |  |  |  |  |
| round × rounded_polygon | stale_t01 | [4.0, 3.0] | 0.358 | 0.461 | strict |  |
| vertical_pupil × rounded_polygon | stale_t01 | [6.0, 4.0] | 0.672 | 0.713 | strict |  |
| dot × rounded_polygon | reused_t01 | [12.0, 8.0] | 0.296 | 0.573 | strict |  |
| winged × rounded_polygon | pending |  |  |  |  |  |
| starry × rounded_polygon | pending |  |  |  |  |  |
| ringed × rounded_polygon | pending |  |  |  |  |  |
| half_lidded × rounded_polygon | pending |  |  |  |  |  |
| round × rounded_diamond | stale_t01 | [6.0, 4.0] | 0.758 | 0.947 | strict |  |
| vertical_pupil × rounded_diamond | stale_t01 | [6.0, 4.0] | 0.826 | 1.039 | provisional |  |
| dot × rounded_diamond | reused_t01 | [12.0, 8.0] | 0.256 | 0.796 | strict |  |
| winged × rounded_diamond | pending |  |  |  |  |  |
| starry × rounded_diamond | pending |  |  |  |  |  |
| ringed × rounded_diamond | pending |  |  |  |  |  |
| half_lidded × rounded_diamond | pending |  |  |  |  |  |

## Entregáveis
- compositions_t02_list: 37/77
- glb_files: 0
- validation_json: 5
- face_regression_results: 1
- small_size_results: 0
- renders_png: 0
- videos: 0
- sheets: 0
- report: False
- review_package_files: 0
- canonical_zip: False
- zip_parts: 0
- sealed: False

## Restante
- 7 builds representativos (triângulo: starry, ringed, half_lidded; borboleta: 4 estilos novos)
- 6 corpos restantes: Round/VP (reconstrução T02) + 4 estilos novos
- controles negativos (passo 3)
- composição, GLB + reimportação, validação, renders, vídeos, regressão facial, tamanhos pequenos, regressão final
- inventário, folhas 00–12, backlog, handoff r7, docs, relatório, pacote, ZIP + partes, selo, envio

## Tempos por etapa

| id | etapa | início | fim | s | resultado |
|---|---|---|---|---|---|
| 1 | preflight | 2026-12-11 17:51:57 | 2026-12-11 19:23:51 | 5514 | preflight ok; escopo V1, roadmap, specs |
| 2 | proto_round_sphere | 2026-12-11 18:06:57 | 2026-12-11 18:38:40 | 1904 | Round esfera: 9 builds de prototipo; regressao PASS |
| 3 | proto_new_styles | 2026-12-11 18:41:06 | 2026-12-11 19:23:52 | 2566 | esfera: 4 estilos + Round; fixes: T reamostrado, asa, anel da pupila, sem probe de step-down runtime |
| 4 | s1_rebuild_round_vp | 2026-12-11 19:23:52 | 2026-12-11 21:05:31 | 6099 | 10 built |
| 5 | s2_build_new | 2026-12-11 21:05:31 | 2026-12-12 01:22:17 | 15406 | 13 built |
| 6 | s1_rebuild_round_vp | 2026-12-12 09:46:56 |  |  |  |

# Golden Model — Sphere: plano de implementação

Data: 2026-12-08 · Revisão: r1 · Status: **plano proposto (aguardando aprovação; bloqueado pela instalação do Blender)**

Configuração: `body_sphere` · `color_white` · `eyes_oval` · `eyewear_none` · `acc_none` · `mat_smooth`
Referência principal: `references/original/ref_02_editor_shape_tab_sphere_white.png` (+ `ref_03..06` para consistência).

## 1. Especificação técnica (derivada de `reference-analysis.md §3`)

| Elemento | Valor alvo | Base |
|---|---|---|
| Corpo | esfera, diâmetro 1,0 (R = 0,5) | [F] bbox 113×112 px |
| Topologia fonte | quad-sphere, 6 subdivisões (~24.576 quads), Subdivision Surface no render | evitar polos no rosto |
| Topologia runtime | quad-sphere ~1.500–3.000 tris | budget provisório |
| Olhos | 2 ovais verticais, largura 0,19 R, altura 0,27 R, profundidade de casca ~0,004 | [F] |
| Posição dos olhos | azimute ±11,8°, elevação +5,7° (centros a 0,41 R de distância, 0,10 R acima do centro em projeção) | [F] |
| Cor dos olhos | #232323 sRGB, roughness alta, especular quase nulo | [F] #222–#252525 |
| Inclinação dos olhos | a medir em upscale na iteração 1 (parece ~0°) | [H] |
| Material | `mat_smooth`, albedo `color_white` | §3 |

## 2. Etapas

| # | Etapa | Script | Saída |
|---|---|---|---|
| 1 | Biblioteca comum: cena limpa, unidades, eixos, coleções | `scripts/lib/dotopia/scene.py` | — |
| 2 | Gerar corpo quad-sphere | `scripts/generate/body_sphere.py` | `source/bodies/body_sphere.blend` |
| 3 | Gerar olhos ovais conformados à superfície (shell fino, bordas suaves) | `scripts/generate/eyes_oval.py` | `source/eyes/eyes_oval.blend` |
| 4 | Material smooth (Principled) + paleta | `scripts/lib/dotopia/materials.py` | `source/materials/mat_library.blend` |
| 5 | Rig semântico + anchors | `scripts/lib/dotopia/rig.py` | armature no `.blend` do corpo |
| 6 | Iluminação de comparação: key alto-esquerda (calibrado pelo highlight em −0,48R/−0,53R), fill frio azul-violeta, fundo #1E1E2E | `scripts/render/studio.py` | — |
| 7 | Renders: câmera **ortográfica** front/side/back/three_quarter (1024²) + câmera **perspectiva** de apresentação + turntable 36 frames | `scripts/render/render_views.py` | `previews/body_sphere/iter-NN/` |
| 8 | Comparação métrica com `ref_02` (ver §4) + contact sheet lado a lado | `scripts/validate/compare_reference.py` | `metrics.json`, `comparison.png` |
| 9 | Inspeção visual das imagens, lista de discrepâncias, refino | — | iterações 1…≤5 |
| 10 | Animações `idle` e `blink` + preview em vídeo/frames | `scripts/generate/anim_common.py` | `source/animations/common.blend`, `previews/.../anim/` |
| 11 | Relatório `reports/phase-01/task-01-report.md` + parada para aprovação | — | — |
| 12 | (Após aprovação do formato) export GLB + reimport check | `scripts/export/export_runtime.py`, `scripts/validate/reimport_check.py` | `exports/` |

## 3. Material `mat_smooth` — hipótese inicial

- Base color: `color_white` (#FFFFFF → linear 1,0) — ajustar para ~0,92–0,95 se os meios-tons estourarem.
- Roughness 0,40; Specular IOR Level 0,4; Coat 0; Sheen 0,1 (maciez na borda); Subsurface pequeno (raio curto) para suavizar o terminador.
- O tom lavanda das sombras vem da **luz** (fill frio + ambiente escuro azulado), não do albedo — para que `color_pink` etc. não fiquem contaminados.
- Calibração: amostrar o render nos mesmos 8 pontos normalizados usados em `ref_02` e minimizar ΔE.

## 4. Critérios de aceitação

Objetivos (automáticos):
- Silhueta: IoU ≥ 0,98 vs máscara da referência (normalizada pelo diâmetro).
- Olhos: erro de centro ≤ 0,03 R; erro de largura/altura ≤ 10%.
- Cor: ΔE2000 médio ≤ 4 nos 8 pontos amostrados (referência é PNG comprimido de UI; tolerância realista).
- Malha: manifold, normais consistentes, 0 faces degeneradas; tris runtime dentro do budget.

Artísticos (inspeção + aprovação do Breno):
- Shading macio, highlight controlado sem aparência plástica.
- Olhos legíveis e "pintados" na superfície, sem flutuar nem afundar, em todos os ângulos.
- Consistência em 360° no turntable.
- Idle leve (bob ~3% do diâmetro, ~2,4 s); blink ~150 ms, natural.

## 5. Riscos específicos
- Referência com 113 px: precisão de cor/forma limitada; o critério final é visual.
- Vistas lateral/traseira não existem: costas da esfera são triviais, mas espessura dos olhos é interpretação.
- O look do app parece usar shading tipo matcap; Cycles físico pode exigir luzes "artísticas" para reproduzir.

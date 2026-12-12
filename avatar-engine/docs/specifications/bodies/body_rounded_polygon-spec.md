# Especificação — `body_rounded_polygon` (Fase 3 · Batch III · T04)

Medição: `docs/specifications/data/body_batch3_analysis.json`. Ajuste: `scripts/generate/fit_batch3_bodies.py` →
`source/bodies/body_rounded_polygon.params.json`. Legenda: **[fato]** · **[interpretação]** · **[hipótese]**.

| Item | Valor |
|---|---|
| Identificador | `body_rounded_polygon` (catálogo: `radial_body`, ui_order 10; nota "polígono irregular rotacionado") |
| Referências | (1) `ref_02`, ícone (linha 3, coluna 5), recorte (403, 330)–(490, 415); (2) `ref_01`, preset azul felpudo com boina (linha 2, coluna 2), recorte (224, 335)–(312, 422) — topo oculto pela boina |
| Lados / cantos [fato] | **6** cantos (picos da taxa de giro da tangente) em 11°, 76°, 137,5°, 193°, 258°, 317,5°; raios de canto 0,42–0,46 hw; lados quase retos (bojo 0,7–1,0 % da corda) |
| Orientação [fato] | o ajuste converge para um **hexágono regular girado 15°** (normais dos lados 45° + 60°·k, desvio ≤ 0,2°; recuos iguais 0,964 hw ± 0,0006): o "irregular" percebido vem da rotação (nem topo plano, nem ponta no topo) |
| Proporção / tamanho [fato] | largura/altura 1,000; largura = 0,984 × o ícone da esfera → **0,984 m** |
| Simetria [fato] | espelho esquerda/direita IoU 0,904 (**não** simétrico em espelho); simetria central (cantos opostos a 180° ± 2°) |
| Côncavo / convexo [fato] | convexo em todo o contorno |
| Construção | hexágono convexo ⊕ disco (soma de Minkowski; raio de canto 0,476 hw), convexo por construção; suavização gaussiana periódica 2,5° remove o salto de curvatura nos pontos de tangência |
| Ajuste [fato] | RMS 0,9 mm (1,05 mm após suavizar), desvio máx. 2,9 mm |
| Render da galeria | a boina cobre o topo → contorno do render não comparável (aspecto 1,14; 8 "cantos" falsos na boina); usado só para os olhos |
| Posição do rosto | espaçamento medido ±0,257 hw (simetrizado; olhos em −0,310 / +0,204 hw por perspectiva) → **±0,253 R** [fato]; altura +0,415 hw sobre o centróide **visível** (topo cortado → centróide baixo) corrigida em ≈ −0,08 → **+0,33 R** [interpretação/estimativa] |
| Perfil de profundidade [interpretação] | meia-profundidade 0,37 m (= triângulo); perfil elíptico por direção; `fade` [0; 1] (domo frontal liso) → volume arredondado, não extrusão |
| Regiões de encaixe | fones nas laterais (cantos a ~11° e ~193° ficam perto da altura das conchas: contato medido pelo gate); topo num canto (76°) — chapéus assentam inclinados (restrição registrada) |
| Malha runtime | `runtime_target_faces` 2000 (1900 gerou quads dobrados na lateral esquerda: diedro 179°) |
| Inobservável | profundidade; rotação nas vistas lateral/traseira (assumido: o mesmo hexágono em todas as direções do plano frontal) |

## Resultados do build (T04) [fato, medido]
| Medida | Valor |
|---|---|
| Malha fonte | 76.932 tris, manifold, Euler 2; continuidade máx. 0,88° (limite 3°) |
| Malha runtime | 3.560 tris (alvo 2.000 faces; com 1.900 o QuadriFlow dobrava um grupo de quads em x ≈ −0,47, diedro 179°); continuidade máx. 1,73° (limite 8°) |
| Silhueta frontal (IoU) | fonte × referência **0,9954** · fonte × runtime 0,9987 · runtime × referência 0,9950 |
| Olhar | `surface_slide+corrective_morphs`, ±12° / ±8°, rolagem 0; `blink_bulge` sim |
| Validação densa (25 × 17) | olho fonte ≤ 0,55 mm · olho runtime ≤ 0,86 mm · folga mínima 0,609 mm |
| Tamanhos pequenos | AA reprova em 3/4 · 32 px (olho direito "some" no relaxado pela métrica; ver relatório T04 §7: o brilho especular infla a referência da piscada) |

# Especificação — `body_rounded_triangle` (Fase 3 · Batch I)

Fonte de medição: `docs/specifications/data/body_batch1_analysis.json`. Parâmetros: `source/bodies/body_rounded_triangle.params.json`.

| Item | Valor |
|---|---|
| Referências de origem | (1) `ref_02`, ícone da aba Forma (linha 1, coluna 3), recorte (195, 230)–(285, 312) — **silhueta**; (2) `ref_01`, preset amarelo da galeria (óculos redondos + gravata-borboleta), recorte (222, 232)–(310, 318) — **altura dos olhos** e confirmação 3D |
| Silhueta frontal medida | triângulo de pontas arredondadas: raio dos cantos 0,39 meia-largura (ápice 0,394; base 0,388/0,388); lados levemente convexos (sagita 0,034–0,044 da corda); centróide 0,10 H abaixo do centro da caixa |
| Largura / altura | ícone **1,10** (1,040 m × 0,941 m); render da galeria 1,19 (enviesado: a gravata cobre a base e o fuzzy alarga a borda) |
| Simetria | espelho IoU 0,93 (ícone) — tratada como simétrica; série de Fourier com k = 3, 6, 9… simetrizada em torno da vertical |
| Curvatura / Fourier | r(θ)/meia-largura = 0,8845 + 0,1751 cos 3φ + 0,0294 cos 6φ − 0,0044 cos 12φ … (φ a partir da vertical) |
| Regiões convexas / côncavas | convexa em todo o contorno (lados quase retos) |
| Traços distintivos | ápice arredondado, base larga, lados retos-convexos, volume "inflado" no render da galeria |
| Perfil de profundidade (proposta) | domo elipsoidal por direção: (r/ρ(θ))² + (y/0,37)² = 1 → meia-profundidade 0,37 m no centro, zero na silhueta |
| Posição do rosto | olhos a +0,385 R (medido: centro das lentes do preset, +0,37 meia-largura acima do centróide); espaçamento ±0,206 R = esfera (lentes deslocadas lateralmente no preset: não mensurável) |
| Regiões de encaixe | fones nos lados inclinados (copo no ponto mais largo do vão), banda elíptica sobre o ápice; topo = ápice |
| Algoritmo | `radial_body` / estrela de Fourier medida (`dotopia.bodies.star_field`); malha fonte surface nets + runtime quadriflow |
| Inobservável / suposições | profundidade, laterais e traseira; olhos atrás dos óculos na única referência 3D |

## Atualização — Fase 3 · T02 (2026-12-10): superfície suavizada
- [fato] A série de Fourier medida da T01 (12 harmônicos) tinha 60 extremos de curvatura e trechos côncavos
  (curvatura mínima −1,75): ondulações visíveis com zebra e luz rasante, contra o item "convexa em todo o contorno".
- Nova silhueta frontal, convexa por construção (`scripts/generate/fit_smooth_triangle.py`): interseção de 3 discos
  (lados levemente curvos) somada a um disco de raio r (cantos circulares, r = 0,385 da meia-largura), suavizada
  (gaussiana periódica, σ 2,5°) e guardada como tabela radial de 1.440 amostras (`kind: radial_table`,
  Catmull-Rom periódica em `dotopia.bodies.star_radius`). Agora são 5 extremos de curvatura, com mínimo +0,02.
- Ajuste à série da T01: RMS 1,1 mm, desvio máx. 2,3 mm. IoU frontal com a referência 0,9579 → 0,9581.
  Série original preservada em `harmonics_raw_t01` (não usada).
- Profundidade, lateral e traseira inalteradas (mesma `half_depth_m`).

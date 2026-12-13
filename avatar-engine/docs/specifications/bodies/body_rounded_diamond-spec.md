# Especificação — `body_rounded_diamond` (Fase 3 · Batch III · T04)

Medição: `docs/specifications/data/body_batch3_analysis.json`. Ajuste: `scripts/generate/fit_batch3_bodies.py` →
`source/bodies/body_rounded_diamond.params.json`. Legenda: **[fato]** · **[interpretação]** · **[hipótese]**.

| Item | Valor |
|---|---|
| Identificador | `body_rounded_diamond` (catálogo: `radial_body`, ui_order 11; nota "quadrado a 45°") |
| Referências | (1) `ref_02`, ícone (linha 4, coluna 1), recorte (0, 434)–(75, 520): a ponta esquerda fica a ~1–2 px da borda da captura (alvo do ajuste = perfil médio com o espelho); (2) `ref_01`, preset amarelo com óculos escuros e chapéu cônico (linha 2, coluna 3) — **não mensurável** como silhueta (chapéu amarelo funde com o topo; óculos atravessam o corpo) |
| Orientação [fato] | normais dos lados em 45,0°, 135,1°, 224,9°, 315,0° → **quadrado a 45°** (cantos em cima, embaixo e nas laterais) |
| Cantos [fato] | 4; raio 0,31–0,34 hw (ajuste: 0,337 hw); lados retos (bojo ≤ 0,6 % da corda) |
| Proporção / tamanho [fato] | largura/altura 1,000; largura = 1,004 × o ícone da esfera → **1,004 m** |
| Simetria [fato] | espelho IoU 0,982 → simétrico; recuos superior/inferior 0,808 / 0,805 hw (diferença 0,4 %) |
| Côncavo / convexo [fato] | convexo |
| Construção | quadrado a 45° ⊕ disco (Minkowski), espelhado, suavização 2,5° |
| Ajuste [fato] | RMS 2,6 mm, desvio máx. 4,5 mm; IoU frontal fonte × ícone 0,977 (o menor dos três: anti-aliasing/recorte do ícone na borda da captura) |
| Volume [interpretação] | meia-profundidade 0,36 m; perfil elíptico por direção (vista lateral = elipse) e `fade` [0; 1] → frente em domo, sem faces planas nem arestas: **não** é gema, pirâmide nem losango extrudado |
| Posição do rosto | olhos ocultos pelos óculos escuros do preset; linha dos óculos ≈ +0,18 hw do centro estimado (corpo inferido pela largura 44 px e ponta inferior) → **+0,17 R** [proxy]; espaçamento = esfera ±0,206 R [interpretação] |
| Regiões de encaixe | fones nas laterais (cantos a 0°/180°: o gate de folga decide); topo = canto superior (chapéus apoiam numa ponta arredondada — restrição registrada) |
| Inobservável | profundidade; arredondamento atrás; tamanho real dos olhos |

## Resultados do build (T04) [fato, medido]
| Medida | Valor |
|---|---|
| Malha fonte | 70.060 tris, manifold, Euler 2; continuidade máx. 0,77° (limite 3°) |
| Malha runtime | 3.864 tris, **espelhada** a partir da metade +x (`mesh.runtime_mirror_x`); continuidade máx. 3,66° (limite 8°) |
| Silhueta frontal (IoU) | fonte × referência **0,9768** · fonte × runtime 0,9990 · runtime × referência 0,9767 |
| Olhar | `surface_slide+corrective_morphs`, ±12° / ±8°, rolagem 0; `blink_bulge` sim |
| Validação densa (25 × 17) | olho fonte ≤ 0,35 mm · olho runtime **1,04 mm** (> 1 mm estrito; ≤ 1,5 mm provisório) · folga mínima 0,611 mm |
| Iterações | 1: runtime sem espelho → olho direito com folga de centróide 0,445 mm e flutuação 1,44 mm; 2: runtime espelhado → 0,68 mm / 1,04 mm |
| Falha inesperada | `eyes_clearance_target_all_morphs_and_gaze`: 0,563 mm no olho fonte direito, só num ponto médio diagonal da tabela calculado como média de 2 cantos; com interpolação bilinear densa = 0,610 mm (`previews/phase-03-task-04/validation/diamond_clearance_probe.json`) |
| Observação | referência do preset coberta por chapéu e óculos → altura dos olhos estimada (linha dos óculos) |

# Especificação — `body_rosette` (Fase 3 · Batch III · T04)

Medição: `docs/specifications/data/body_batch3_analysis.json` (`analyze_body_shapes.py --batch 3`).
Ajuste: `scripts/generate/fit_batch3_bodies.py` → `source/bodies/body_rosette.params.json` (`smooth_construction`).
Legenda: **[fato]** · **[interpretação]** · **[hipótese]**.

| Item | Valor |
|---|---|
| Identificador | `body_rosette` (catálogo: `radial_body`, ui_order 9) |
| Referências | (1) `ref_02`, ícone da aba Forma (linha 3, coluna 4), recorte (298, 330)–(385, 415); (2) `ref_01`, preset vermelho felpudo com monóculo (linha 1, coluna 5), recorte (432, 232)–(518, 318) |
| Lóbulos [fato] | **12** no ícone (máximos de r(θ) a cada 30,0° ± 1,8°; harmônico 12 dominante, \|c₁₂\| = 0,032 hw); render: 12 vales / 13 máximos (pelo de fibras cria um pico extra) com \|c₁₂\| = 0,029 → mesma contagem |
| Orientação [fato] | um lóbulo no topo (picos em 0°, 90°, 180°, 270° incluídos) → simétrico em espelho esquerda/direita |
| Proporção / tamanho [fato] | largura/altura 1,000 (ícone), 1,003 (render); largura = 1,003 × o ícone da esfera → **1,003 m** |
| Simetria [fato] | espelho IoU 0,988 (ícone) / 0,995 (render) |
| Côncavo / convexo [fato] | 12 vales rasos: profundidade pico–vale 0,069 do raio médio (≈ 0,047 hw da envoltória convexa); abertura ~6° cada |
| Distinção da flor [fato] | flor (T01): 6 lóbulos profundos (\|c₆\| = 0,070), fase 45°+60°n; rosette: 12 lóbulos rasos (\|c₁₂\| = 0,032), lóbulo no topo → contorno "biscoito ondulado", não pétalas |
| Construção [interpretação do método] | união suave (log-sum-exp, C∞) de um disco central (0,871 hw) e 12 discos (0,239 hw) num anel de 0,760 hw; suavidade com **piso 0,045 hw** (iteração 2) → vale com raio ≈ 0,12 hw (≈ 6 cm); sem série de Fourier truncada (sem ondulação nem vinco) |
| Ajuste [fato] | RMS 1,8 mm, desvio máx. 5,9 mm (iteração 1, sem piso: 1,05 / 3,0 mm, mas vale ≈ 2,4 cm reprovava a continuidade) |
| Posição do rosto [fato] | olhos do preset em (−0,262; +0,289) e (+0,195; +0,289) hw do centróide (o 3º componente escuro é o monóculo) → **±0,228 R, +0,289 R** (simetrizado) |
| Perfil de profundidade [interpretação] | meia-profundidade 0,40 m; perfil elíptico por direção; modulação da silhueta só em r/ρ ∈ [0,5; 1] (`fade`), como a flor → o rosto é um domo liso e os lóbulos aparecem na borda |
| Regiões de encaixe | rosto centro-alto; fones nas laterais (lóbulos a 0° e 180°); topo num lóbulo (restrição: chapéus apoiam numa borda ondulada) |
| Inobservável | profundidade real; se os lóbulos continuam atrás (assumido: sim, simetria radial em torno do eixo frontal) |

## Resultados do build (T04) [fato, medido]
| Medida | Valor |
|---|---|
| Malha fonte | 80.232 tris, manifold, Euler 2; continuidade (excesso sobre a curvatura analítica) máx. 1,28° (limite 3°) |
| Malha runtime | 3.774 tris (QuadriFlow, alvo 1.900 faces); continuidade máx. 2,99° (limite 8°) |
| Silhueta frontal (IoU) | fonte × referência **0,9935** · fonte × runtime 0,9958 · runtime × referência 0,9917 |
| Olhar | `surface_slide+corrective_morphs`, ±12° / ±8°, rolagem 0; `blink_bulge` sim |
| Validação densa (25 × 17) | olho fonte ≤ 0,41 mm · olho runtime 0,91 / 0,75 mm (esq./dir.) · folga mínima 0,664 mm |
| Iterações | 1: suavidade livre (vale ≈ 2,4 cm) → runtime 11,6° (reprovado); 2: piso 0,045 hw → fonte 1,28°, runtime 2,99° |

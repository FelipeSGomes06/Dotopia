# Especificação — `body_frog` (Fase 3 · Batch II · T03)

Medição: `docs/specifications/data/body_batch2_analysis.json` (`scripts/validate/analyze_body_shapes.py --batch 2`).
Ajuste: `docs/specifications/data/body_batch2_fit.json` (`scripts/generate/fit_batch2_bodies.py`).
Parâmetros: `source/bodies/body_frog.params.json`. Legenda: **[fato]** medido · **[interpretação]** artística · **[hipótese]**.

| Item | Valor |
|---|---|
| Referências | (1) `ref_02`, ícone da aba Forma (linha 1, coluna 5), recorte (402, 232)–(490, 310); (2) `ref_01`, preset verde da galeria (linha 2, coluna 1), recorte (14, 335)–(104, 420): silhueta 3D e olhos (a gravata-borboleta preta é acessório e fica fora da máscara do corpo) |
| Silhueta frontal medida [fato] | corpo largo e baixo + **2 protuberâncias superiores** (contagem por varredura de linhas: 2 corridas nas 9 linhas do topo); protuberâncias = círculos de raio 0,289 / 0,283 meia-largura (hw) em (±0,44; +0,60) hw do centróide (render: 0,31 hw em (±0,49; +0,48)); corpo ≈ superelipse (n 2,3 no ícone) |
| Largura / altura [fato] | 1,213 (ícone) / 1,272 (render); largura = 1,039 × o ícone da esfera → **1,039 m** (meia-largura 0,5195 m) |
| Simetria [fato] | espelho IoU 0,993 (ícone) / 0,990 (render) → simétrico; modelado simétrico |
| Côncavo / convexo [fato] | entalhe central entre as protuberâncias (profundidade 0,305 hw em relação ao fecho convexo); 2 "ombros" côncavos rasos onde as protuberâncias encontram o corpo (0,09 hw); resto convexo |
| Traços distintivos | as protuberâncias **são parte do corpo** (catálogo: "protuberâncias dos olhos fazem parte do corpo"); sem pernas, narinas, boca nem anatomia realista (nada disso existe na referência) |
| Posição do rosto [fato + regra] | render: olhos em (±0,448; +0,457) hw, sobre as protuberâncias (centro do lóbulo (±0,481; +0,476)); a diferença olho−lóbulo (0,03; 0,02 hw) é < 1 px no render de ~85 px → **centro do olho = centro da protuberância**: ±0,455 R, +0,628 R. Tamanho medido 0,209 × 0,279 hw ≈ `eyes_oval` (0,176 × 0,261 hw) |
| Expressão relaxada [interpretação] | sem referência do sapo relaxado; traço escalado 0,7 em torno do olho (`stroke_scale`), porque no tamanho do template sai da protuberância |
| Perfil de profundidade [interpretação] | corpo: superelipsóide com meia-profundidade 0,36 m (seção elíptica em profundidade); protuberâncias: esferas de raio 0,146 m **avançadas 0,14 m** (iteração 2: com 0,03 m o olho atravessava o vinco protuberância/corpo — flutuação 15 mm a ±3°) |
| Algoritmo | família `sdf_body`, `kind: blob_union`: união log-sum-exp (C∞) de superelipsóide + 2 esferas; silhueta frontal ajustada ao ícone (IoU 0,986; filete mínimo k = 0,045 hw = 2,3 cm para não formar vinco) |
| Regiões de encaixe | olhos nas protuberâncias; fones nas laterais do corpo, banda sobre o topo (passa acima das protuberâncias — ver contrato); topo (`head_anchor`) no entalhe entre as protuberâncias (restrição para chapéus: ver relatório) |
| Inobservável | vista lateral/traseira/superior; quanto as protuberâncias avançam (escolhido para o olho assentar inteiro na protuberância); se o corpo afina atrás |

## Resultados do build (T03) [fato, medido]
| Item | Valor |
|---|---|
| Malhas | fonte 71.896 tris; runtime 3.960 tris (QuadriFlow + espelhamento da metade +x: `mesh.runtime_mirror_x`) |
| Silhueta frontal | IoU fonte × referência 0,984; runtime × referência 0,983; fonte × runtime 0,998 |
| Olhar | `surface_slide+corrective_morphs`, ±6° / ±4° (fixo; medido: 6/4 → fonte 0,35 / runtime 1,95 mm; 4/3 → 0,14 / 1,88; 3/2 → 0,08 / 1,72) |
| Morphs | olho 11 (`blink`, `hide`, `blink_bulge`, 8 corretivos); traço 11 |
| Flutuação densa | fonte 0,31 mm ✅; runtime **2,53 mm ❌** (teto provisório 1,5); folga mínima 0,582 mm (grade densa; lift com centroides, `lift_centroids`) |
| Regressão facial | 1 quadro com fragmento: 269, vista rasante, transição `relax_out` (linha de 1 px na ponta do olho) ❌ |
| Encaixe | fones: banda +0,12 R (passa sobre as protuberâncias); copo inclinado; óculos: ponte atravessa o vão entre os olhos (`eyewear_bridge_spans_gap`) |
| Iterações | forma 2 (avanço das protuberâncias 0,03 → 0,14 m); rosto: `stroke_scale` 0,7, `blink_bulge`, malha runtime espelhada, `lift_centroids` (limite de iterações atingido) |

## Resultados do build (T04) — correção do rosto runtime [fato, medido]
| Medida | T03 | T04 |
|---|---|---|
| Malha fonte | 71.896 tris | **idêntica** (hash `frog_source_mesh_unchanged` PASS) |
| Malha runtime | 3.960 tris | **4.432 tris** (refino local sob os olhos, `mesh.runtime_refine` raio 0,11 m, 1 corte; exceção de orçamento 4.500) |
| Flecha das facetas sob o olho | 2,32 mm | 0,58 mm |
| Olho runtime, flutuação densa | 2,53 mm | **0,95 mm** (≤ 1 mm estrito) |
| Folga mínima densa | 0,582 mm | **0,651 mm** |
| Folga no interior dos triângulos (repouso) | — | positiva (ver `previews/phase-03-task-04/diag/frog.json`) |
| Olhar | ±6° / ±4° | ±6° / ±4° (mantido) |
| Regressão facial quadro 269 (2 configurações) | FAIL | **PASS** |
| Continuidade runtime (excesso) | 6,9° | **13,8°** (> 8°: falha aberta, na borda fino/grosso do refino) |
| Traço relaxed runtime, flutuação | — | 1,75 mm (o critério de 1,5 mm é do olho aberto; registrado) |

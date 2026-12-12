# Especificação — `body_heart` (Fase 3 · Batch II · T03)

Medição: `docs/specifications/data/body_batch2_analysis.json`. Ajuste: `docs/specifications/data/body_batch2_fit.json`.
Parâmetros: `source/bodies/body_heart.params.json`. Legenda: **[fato]** · **[interpretação]** · **[hipótese]**.

| Item | Valor |
|---|---|
| Referências | (1) `ref_02`, ícone da aba Forma (linha 2, coluna 1, recortado pela borda), recorte (0, 330)–(75, 415); (2) `ref_01`, preset magenta com óculos escuros redondos (linha 1, coluna 4), recorte (326, 232)–(414, 318) |
| Silhueta frontal medida [fato] | 2 lóbulos superiores arredondados + entalhe central + ponta inferior arredondada; harmônico dominante k = 3 (amplitude 0,19 do raio médio); o ajuste final (iteração 3) dá lóbulos de raio 0,510 hw em (±0,491; +0,288) hw e ponta de raio 0,487 hw em (0; −0,461) — lados retos tangentes |
| Largura / altura [fato] | razão 1,163 (ícone) / 1,150 (render) pela largura e altura máximas de cobertura (a coluna central passa pelo entalhe: subestima a altura); largura = 0,875 × o ícone da esfera → **0,875 m** |
| Simetria [fato] | espelho IoU 0,980 (ícone) / 0,993 (render) → simétrico |
| Côncavo / convexo [fato] | **um** entalhe central no topo (profundidade 0,275 hw no ícone, 0,245 no render; abertura ~41–46°); resto convexo |
| Traços distintivos | entalhe macio (filete mínimo k = 0,11 hw na iteração 3; o ajuste livre chegava a 0,010 hw = vinco; com 0,05 hw o entalhe reprovava no critério de continuidade), ponta inferior macia, sem bordas vivas |
| Posição do rosto | altura = linha dos óculos do preset (−0,08 hw do centróide → **−0,07 R**) [fato, usado como proxy: olhos cobertos pelas lentes]; espaçamento = esfera (±0,206 R) [interpretação] |
| Perfil de profundidade [interpretação] | meia-profundidade 0,34 m; estrela radial com perfil elíptico por direção → o entalhe vira um **vale macio** que atravessa a profundidade (coração 3D, não extrusão plana); modulação em todo o raio (fade [0; 1]) |
| Algoritmo | família `radial_body`, `kind: radial_table`: silhueta = 2 "cápsulas desiguais" (lóbulo → ponta) unidas por log-sum-exp, ajustadas ao ícone (IoU 0,984 na iteração 3; 0,991 na iteração 1); tabela radial de 1440 amostras, gaussiana periódica de 4° (os lados da cápsula são G1 círculo→reta) |
| Regiões de encaixe | olhos no centro-baixo do rosto; fones nas laterais dos lóbulos; topo no entalhe (restrição para chapéus) |
| Inobservável | profundidade; espessura da ponta; se os lóbulos se estendem atrás |

## Resultados do build (T03) [fato, medido]
| Item | Valor |
|---|---|
| Malhas | fonte 56.748 tris; runtime 3.552 tris |
| Silhueta frontal | IoU fonte × referência 0,968 (iteração 1: 0,972); fonte × runtime 0,998 |
| Continuidade | excesso de diedro: fonte 1,7° (< 3°), runtime 2,0° (< 8°); iteração 1 reprovava (18° / 21°) |
| Olhar | `surface_slide+corrective_morphs`, ±10° / ±7° (regra do build com lift: 12/8 dava fonte 1,10 mm) |
| Morphs | olho 11 (com `blink_bulge`); traço 11 |
| Flutuação densa | fonte 0,65 mm ✅; runtime 1,20 mm (✅ provisório, ❌ estrito); folga mínima 0,606 mm |
| Iterações | forma 3 (filete do entalhe 0,05 → 0,08 → 0,11 hw; suavização 2° → 3° → 4°) |

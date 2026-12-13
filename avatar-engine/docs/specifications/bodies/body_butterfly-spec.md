# Especificação — `body_butterfly` (Fase 3 · Batch II · T03)

Medição: `docs/specifications/data/body_batch2_analysis.json`. Ajuste: `docs/specifications/data/body_batch2_fit.json`.
Parâmetros: `source/bodies/body_butterfly.params.json`. Legenda: **[fato]** · **[interpretação]** · **[hipótese]**.

| Item | Valor |
|---|---|
| Referências | `ref_02`, ícone da aba Forma (linha 2, coluna 2), recorte (88, 330)–(178, 415). **Não há render 3D da borboleta** na galeria: só o ícone 2D |
| Silhueta frontal medida [fato] | **4 lóbulos em X** (harmônico dominante k = 4, amplitude 0,14): superiores (±0,47; +0,32) hw, raio 0,465; inferiores (±0,535; −0,29) hw, raio 0,466 → os inferiores são um pouco mais afastados; ajuste com elipses: superiores (±0,463; +0,345) 0,468 × 0,433 hw, inferiores (±0,476; −0,319) 0,527 × 0,432 hw, filete k = 0,097 hw (IoU 0,982) |
| Largura / altura [fato] | 1,304; largura = 0,944 × o ícone da esfera → **0,944 m** |
| Simetria [fato] | espelho IoU 0,997 → simétrica esquerda/direita; não simétrica em cima/baixo (lóbulos inferiores mais largos) — preservado |
| Côncavo / convexo [fato] | 4 entalhes: superior 0,193 hw (o mais fundo), inferior 0,129, laterais 0,11 (cintura a +0,04 hw); 4 lóbulos convexos |
| Traços distintivos | lóbulos fundidos num volume só; **sem antenas, patas, asas separadas nem padrões** (ausentes na referência) |
| Posição do rosto [interpretação] | sem referência com olhos: espaçamento e altura da esfera/cápsula (±0,206 R, +0,10 R), logo acima da cintura |
| Perfil de profundidade [interpretação] | meia-profundidade 0,33 m; estrela radial com perfil elíptico; modulação só em r/ρ ∈ [0,35; 1] (iteração 2): o centro é um domo liso e os entalhes viram vales macios na faixa externa (com [0; 1] o vale superior chegava ao rosto) |
| Algoritmo | família `radial_body`, `kind: radial_table` (4 elipses unidas por log-sum-exp → tabela radial, gaussiana 0,75°, 8 extremos de curvatura) |
| Regiões de encaixe | olhos no domo central; fones na cintura lateral (entalhe) — ver contrato; topo no entalhe superior (restrição para chapéus) |
| Inobservável | tudo fora da vista frontal; leitura 3D dos lóbulos (escolhida: relevo de borda, não asas soltas) |

## Resultados do build (T03) [fato, medido]
| Item | Valor |
|---|---|
| Malhas | fonte 60.704 tris; runtime 3.778 tris |
| Silhueta frontal | IoU fonte × referência 0,981; fonte × runtime 0,997 |
| Olhar | `surface_slide+corrective_morphs`, ±8° / ±6° (regra do build com lift: 10/7 dava fonte 1,91 mm) |
| Morphs | olho 11 (com `blink_bulge`); traço 11 |
| Flutuação densa | fonte 0,75 mm ✅; runtime 1,42 mm (✅ provisório, ❌ estrito); folga mínima 0,648 mm |
| Iterações | forma 2 (`fade` [0; 1] → [0,35; 1]: rosto num domo liso) |

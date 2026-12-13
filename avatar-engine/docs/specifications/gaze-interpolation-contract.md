# Contrato de interpolação do olhar (Fase 4 · T01)

Data: 2026-12-10 · Implementação de referência: `scripts/lib/dotopia/facefit.py` (`lookup`, `lookup_weights`,
`contract_states`, `diagonal_stress_states`). Usada **igual** pelo build (`avatar_components`), pelos validadores
(`validate_avatar`, `validate_gaze_correctives`), pela amostragem das animações (`gazepose`) e descrita no contrato
exportado (`slots.eyes.gaze_table`, `gaze_correctives`).

## Regras (o renderer implementa exatamente isto)
1. **Domínio:** yaw e pitch são **limitados** (clamp) ao intervalo da tabela; sem extrapolação.
2. **Célula:** `i` = maior índice com `yaw_deg[i] <= yaw` (limitado a `0..ny-2`), idem `j` para pitch;
   `u = (yaw - yaw_deg[i]) / (yaw_deg[i+1] - yaw_deg[i])`, `v` análogo, ambos em [0, 1].
3. **Pesos bilineares:** `w00 = (1-u)(1-v)`, `w10 = u(1-v)`, `w01 = (1-u)v`, `w11 = uv`.
4. **Rotação:** quaternions dos 4 cantos (`q_xyzw`); cada um com o sinal alinhado ao canto `(i, j)` (se `dot < 0`, negar);
   soma ponderada; **normalizar** (nlerp bilinear).
5. **Translação:** combinação bilinear das 4 translações.
6. **Pesos corretivos (`gaze_corr_i`):** combinação bilinear dos 4 cantos; **com sinal**, faixa nominal [-1, 1],
   **sem clamp** (a bilinear de valores em [-1, 1] já fica em [-1, 1]).
7. **Acoplamento com expressões:** inalterado (T02): `c = clamp(blink + relax_line + relax_vanish + 0,5·relax_mid, 0, 1)`;
   `w(gaze_corr_i) = w_i·(1-c)`, `w(gaze_corr_i_closed) = w_i·c`.
   **Fase 4 · T01 (estilos de 2 tons):** olhos que listam `morphs_half` também recebem `w(gaze_corr_i_half) = w_i·4c(1-c)`
   (gêmeo do meio-piscar; zero em c = 0 e c = 1). Olhos sem `morphs_half` ignoram a chave.
8. **Eixos:** tabela `gaze_table_gltf` em eixos glTF; `p' = R(q)·p + t`, `p` relativo ao bone `body`.

## Conjunto de estados validado
- **Gate:** `contract_states(sub=4)`: todos os pontos `(k/4, l/4)` de todas as células pela regra acima (nós, meios de aresta,
  centros de célula com os 4 cantos e pontos a 1/4 e 3/4).
- **Diagnóstico separado (stress test):** `diagonal_stress_states`: médias de **2 cantos diagonais** `(i, j)/(i+1, j+1)`
  (transformação **e** pesos). É o estado que o validador da T02–T04 usava; **não** é gerado pela interpolação do contrato.
  Continua medido e reportado, fora do gate.

## Prova de que o estado diagonal não é alcançável (`scripts/validate/interp_equivalence.py`)
Para cada olho (fonte, 11 corpos): distância máxima por vértice entre o estado diagonal (com os morphs corretivos aplicados)
e o estado alcançável mais próximo da mesma célula, por busca grossa→fina (6 níveis de 11×11, janela /5 por nível).
É **inalcançável** quando essa distância é maior que o passo da última grade (limite de Lipschitz da amostragem).
Hipótese declarada: o mínimo é único por célula (o olho desliza ~30 mm por célula; busca local suficiente).

Diferença entre a implementação legada (matriz bilinear + polar SVD) e a do contrato: máx. 0.0261 mm por vértice,
0.0064° de rotação.

| Corpo | Olho | Δ legado→contrato (mm) | Δ rotação (°) | Distância mín. diagonal→estado alcançável (mm) | Passo da busca (mm) | Inalcançável |
|---|---|---|---|---|---|---|
| sphere | right | 0.0257 | 0.0064 | 0.3045 | 0.00155 | sim |
| sphere | left | 0.0257 | 0.0064 | 0.3048 | 0.00155 | sim |
| bunny | right | 0.0261 | 0.0064 | 0.2961 | 0.00157 | sim |
| bunny | left | 0.0261 | 0.0064 | 0.2963 | 0.00157 | sim |
| capsule | right | 0.0014 | 0.0002 | 0.0011 | 0.00084 | sim |
| capsule | left | 0.0014 | 0.0002 | 0.0017 | 0.00084 | sim |
| rounded_triangle | right | 0.0025 | 0.0004 | 0.0243 | 0.00065 | sim |
| rounded_triangle | left | 0.0025 | 0.0004 | 0.0148 | 0.00065 | sim |
| flower | right | 0.0003 | 0.0000 | 0.0011 | 0.00056 | sim |
| flower | left | 0.0003 | 0.0000 | 0.0006 | 0.00056 | sim |
| frog | right | 0.0035 | 0.0005 | 0.0712 | 0.00041 | sim |
| frog | left | 0.0035 | 0.0005 | 0.0707 | 0.00041 | sim |
| heart | right | 0.0026 | 0.0004 | 0.0181 | 0.00078 | sim |
| heart | left | 0.0026 | 0.0004 | 0.0156 | 0.00078 | sim |
| butterfly | right | 0.0002 | 0.0000 | 0.0009 | 0.00056 | sim |
| butterfly | left | 0.0002 | 0.0000 | 0.0007 | 0.00056 | sim |
| rosette | right | 0.0014 | 0.0002 | 0.0057 | 0.00084 | sim |
| rosette | left | 0.0014 | 0.0002 | 0.0054 | 0.00084 | sim |
| rounded_polygon | right | 0.0013 | 0.0002 | 0.0291 | 0.00084 | sim |
| rounded_polygon | left | 0.0016 | 0.0002 | 0.0218 | 0.00084 | sim |
| rounded_diamond | right | 0.0023 | 0.0004 | 0.0368 | 0.00086 | sim |
| rounded_diamond | left | 0.0023 | 0.0004 | 0.0399 | 0.00086 | sim |

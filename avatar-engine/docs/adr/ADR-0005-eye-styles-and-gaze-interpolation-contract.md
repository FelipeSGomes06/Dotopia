# ADR-0005 — Estilos de olho por metadados e contrato de interpolação do olhar

Data: 2026-12-11 · Status: proposta (Fase 4 · T01, aguardando revisão)

## Contexto
A Fase 4 introduz estilos de olho (round, dot, vertical pupil) que precisam funcionar nos 11 corpos sem duplicar corpos
e sem ramos por corpo/estilo no renderer. A validação do losango (Fase 3) mostrou que o validador interpolava o olhar de
um jeito diferente do runtime: estados diagonais "inalcançáveis" eram testados.

## Decisão
1. **Estilo = metadado** em `faces.params.json → eye_styles.<id>` (camadas, tamanhos relativos ao oval, pupila, linha fechada,
   `runtime_mesh`). Um gerador genérico (`conform.eye_patch`) produz todos os estilos; o oval mantém seu caminho.
2. **Dois tons = uma malha** com `material_index` por face (0 esclera, 1 pupila) → 2 primitivas glTF, sem sobreposição.
3. **Contrato de interpolação do olhar** (`facefit.lookup`): nlerp bilinear de quaternions + translação bilinear + pesos
   bilineares com sinal, limitados. O conjunto de estados do gate é `facefit.contract_states(sub=4)`; os estados diagonais
   de estresse são só diagnóstico. Doc: `docs/specifications/gaze-interpolation-contract.md`.
4. **Corretivos half** opcionais (`gaze_corr_i_half`, peso w·4c(1−c)) dentro do mesmo contrato.

## Consequências
- O renderer do mod precisa aplicar o mesmo contrato (lookup bilinear + pesos acoplados). Sem isso, as garantias de
  flutuação/clearance não valem (hipótese até a integração).
- Olhos de 2 tons custam 264 tris runtime por olho (24×6), contra 64 do oval runtime.
- Alguns estilos reduzem a amplitude de olhar em corpos curvos (round: 3°/2° em borboleta, coração e triângulo).

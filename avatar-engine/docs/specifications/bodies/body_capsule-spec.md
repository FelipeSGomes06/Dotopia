# Especificação — `body_capsule` (Fase 3 · Batch I)

Fonte de medição: `scripts/validate/analyze_body_shapes.py` → `docs/specifications/data/body_batch1_analysis.json`.
Parâmetros: `source/bodies/body_capsule.params.json` · campo: `dotopia.bodies.capsule_field`.

| Item | Valor |
|---|---|
| Referência de origem | `ref_02_editor_shape_tab_sphere_white.png`, ícone da aba Forma (linha 1, coluna 4), recorte (298, 230)–(388, 312). Não existe render 3D da cápsula nas referências |
| Silhueta frontal medida | estádio: largura 55,9 px × altura 38,0 px; tampas = semicírculos de raio 0,684 meia-largura, centrados a ±0,311; topo reto (sagita 0,0036 da corda) |
| Largura / altura | **1,47** (ícone) · escala: ícone da esfera 54,6 px = 1 m → largura 1,025 m, altura 0,697 m |
| Simetria | espelho esquerda/direita IoU 0,988 (simétrica); cima/baixo simétrica |
| Curvatura | zero no trecho reto (≈0,32 m), 1/0,35 m⁻¹ nas tampas; a descontinuidade de curvatura do estádio é suavizada (clamp suave k = 0,07 m) |
| Regiões convexas / côncavas | totalmente convexa; nenhuma região côncava |
| Traços distintivos | proporção horizontal e topo/base retos com pontas totalmente arredondadas |
| Perfil de profundidade (proposta) | seção elíptica: meia-profundidade 0,335 m (0,96 × meia-altura), barriga +3 % no centro; vista superior = pílula; vista lateral = elipse 0,70 × 0,67 m |
| Posição do rosto | olhos `eyes_oval` a ±0,206 R, +0,10 R do centro (mesmo espaçamento da esfera; altura ≈ esfera) — **interpretação** |
| Regiões de encaixe | fones nas pontas (ponto mais largo no vão do copo), banda em arco elíptico; topo plano para chapéus; laterais = pontas |
| Algoritmo | `sdf_body` / segmento varrido: `sqrt(g(|x|-L)² + z² + (y·b/c)²) - b`, com `g` = clamp suave (sem salto de curvatura); malha fonte por surface nets (célula 12 mm) + runtime quadriflow |
| Inobservável / suposições | profundidade, vista lateral, superior e traseira; posição e tamanho dos olhos; escala relativa (ícones supostos na mesma escala) |

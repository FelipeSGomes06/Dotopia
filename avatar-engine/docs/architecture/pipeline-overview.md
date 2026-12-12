# Pipeline de produção DOTOPIA — visão geral

Data: 2026-12-08 · Revisão: r1 · Status: **proposta (aguardando aprovação)**

## 1. Fluxo

```
references/original ──► spec (docs/specifications/<asset>.md)
                              │
catalog/catalog.json ──► scripts/generate/*.py  (Blender CLI, bpy, determinístico)
                              │  gera source/<categoria>/<id>.blend
                              ▼
                       scripts/render/render_views.py  ──► previews/<id>/iter-NN/{front,side,back,three_quarter}.png
                              │                                 + turntable/
                              ▼
                       scripts/validate/compare_reference.py ──► métricas (silhueta, posição dos olhos, ΔE de cor)
                              │                                   + contact sheet lado a lado com a referência
                              ▼
                     inspeção visual (Claude) ──► refino (≤5 iterações) ──► aprovação Breno
                              │
                              ▼
                       scripts/export/export_runtime.py ──► exports/models/*.glb + exports/attachment-profiles/*.json
                              │
                              ▼
                       scripts/validate/reimport_check.py (reimporta GLB e compara geometria/transformações)
```

Todas as etapas rodam por `blender -b --factory-startup -P <script> -- <args>`: `--factory-startup` isola o pipeline de add-ons e preferências do usuário → reprodutível.
Blender embute Python + `numpy`, então métricas de imagem rodam dentro do Blender, sem instalar pacotes no sistema.

## 2. Estratégia de modelagem

Os 11 corpos se dividem em duas famílias geométricas:

### 2.1 `radial_body` — silhueta inflada sobre quad-sphere
Para corpos cuja silhueta frontal é **star-shaped** em relação ao centro: sphere, capsule, heart, flower, rosette, rounded_polygon, rounded_diamond, rounded_triangle, butterfly.

1. Parte de um **quad-sphere** (cubo subdividido e projetado na esfera) → só quads, **sem polos** (polos de UV-sphere causam pinçamento de shading justamente na região do rosto).
2. Cada vértice com direção `d` é deformado: no plano frontal (X-Z), raio = `R(θ)`, onde `R` é o contorno 2D paramétrico do corpo (cantos arredondados, lóbulos, assimetrias); na profundidade (Y), aplica-se um perfil de espessura `T(θ, ρ)` tipo superelipse → volume de "almofada" visto nos renders da galeria.
3. Relaxamento (Laplacian/Corrective Smooth) para distribuir quads uniformemente e eliminar compressão nas reentrâncias (ex.: fenda do coração).
4. Subdivision Surface para a fonte; versão decimada controlada para runtime.

Vantagens: topologia idêntica entre corpos (mesmo grid), UV consistente, normais estáveis, contorno 100% paramétrico (fácil de ajustar a partir da referência).

### 2.2 `sdf_body` — união suave implícita
Para corpos com partes salientes que quebram o star-shape: **bunny** (orelhas) e **frog** (protuberâncias dos olhos).

1. Primitivas definidas como SDF (esfera/elipsoide/cápsula curva) combinadas com **smooth-min** → junção orgânica com filete, sem "primitivas interseccionando".
2. Malha extraída (Geometry Nodes de grids SDF do Blender 5.x — **a verificar após instalação** — ou fallback: Voxel Remesh + suavização).
3. Retopologia com Quadriflow (embutido no Blender) → quads limpos; reprojeção (Shrinkwrap) na superfície implícita.

Orelhas do bunny e olhos do frog **fazem parte da malha do corpo**, conforme spec.

### 2.3 Cosméticos
- **Olhos:** malhas finas próprias (ovais, arcos, esclera+pupila em camadas), conformadas à superfície do rosto e presas a `eye_left`/`eye_right`. Ver ADR-0003.
- **Óculos e acessórios:** modelados por curvas (bevel com perfil) e primitivas suavizadas; espessura real; encaixe via `AttachmentProfile` por corpo, com variante específica quando a transformação não basta (ex.: headphones no bunny passa entre as orelhas).

## 3. Estratégia de materiais

Duas metas de qualidade (spec §8):

| | Source (Blender/Cycles/EEVEE) | Runtime (Minecraft) |
|---|---|---|
| **smooth** | Principled BSDF: albedo da paleta, roughness ~0,35–0,5, specular moderado, leve subsurface/sheen para maciez; iluminação de estúdio com key alto-esquerda + fill frio | **Tier A:** matcap "lit sphere" (textura 256² compartilhada, cinza) × cor da paleta × luz do mundo. **Tier B:** shader de entidade vanilla com normais suaves + AO baked |
| **fuzzy** | Principled com sheen alto + bump de ruído fino; para renders promocionais, opcionalmente pelos curtos (Curves/Hair) | Matcap fuzzy (fresnel suave, sem especular) + textura de detalhe de pelo tileável (512²) + opcional **fur shells** (4–8 cascas com alpha cutout) para borda felpuda da Pixie |

- Cor **não** é baked: a mesma malha serve às 10 cores via tint (uniform/vertex color). Texturas são compartilhadas entre todos os corpos.
- Sem simulação de pelos individuais em runtime.
- A escolha Tier A/B depende do PoC do renderer (ver contrato de integração). ADR-0004.

## 4. Composição modular (DMAS)

```
Avatar = body_<id> + eyes_<id> (+ expression state) + eyewear_<id> + acc_<id> + color_<id> + mat_<id>
```

- **Nada é composto offline**: exportamos componentes independentes + `AttachmentProfile` por corpo. O mod compõe em runtime.
- `catalog/catalog.json` é a fonte única de IDs, compatibilidades e overrides.
- `AttachmentProfile` (`schemas/attachment-profile.schema.json`): por corpo, posição/rotação/escala de cada anchor; overrides por componente (`acc_headphones@body_bunny`); restrições; referência a variante de geometria quando necessário.
- **Hierarquia rígida, sem skinning** (ADR-0002): cada peça é uma malha estática presa a um bone. Squash/stretch = escala do bone. Runtime vira "árvore de transformações + malhas estáticas".
- `scripts/compose/compose_avatar.py` monta qualquer combinação no Blender **apenas para preview/QA** (contact sheets), usando exatamente os mesmos profiles que o mod usará.

## 5. Animação

- Camadas separadas: corpo (`hover`, `body_motion`), olhos (gaze/blink), expressão (troca de variante de olho + transforms), acessórios (`secondary_motion`).
- Clipes autorados no Blender (keyframes de bones) e exportados como dados TRS por bone.
- Movimentos contínuos (bob do idle, gaze para o jogador, intervalo aleatório de blink) são melhor **procedurais em runtime**: entregamos parâmetros (amplitude, período, curvas) + previews de referência.
- Timing é interpretação original até chegar referência de movimento.

## 6. Validação

- **Objetiva (automática):** IDs do catálogo, compatibilidades, contagem de combinações, normais consistentes, malha manifold, sem faces degeneradas, contagem de tris dentro do budget, reimport de GLB idêntico.
- **Comparativa (métrica):** silhueta (IoU com máscara da referência), posição/tamanho dos olhos em unidades de R, ΔE (CIEDE2000) em pontos amostrados normalizados.
- **Artística (inspeção):** renders reais inspecionados + contact sheet lado a lado com a referência. Aprovação humana obrigatória.

## Fase 2 · Task 02 — nomes genéricos dos scripts (2026-12-09)
Scripts renomeados para nomes orientados ao sistema (relatórios históricos mantêm os nomes antigos):

| Antes (T01) | Agora (T02) |
|---|---|
| `scripts/generate/pixie_components.py` | `scripts/generate/avatar_components.py` |
| `scripts/render/render_pixie.py` | `scripts/render/render_avatar.py` |
| `scripts/validate/validate_pixie.py` | `scripts/validate/validate_avatar.py` |
| `scripts/export/export_pixie_glb.py` | `scripts/export/export_avatar_glb.py` |
| composição `pixie_golden` | `preset_pixie` (preset de teste de integração) |

Novos: `scripts/generate/build_materials.py`, `scripts/validate/{material_metrics,accessory_metrics,face_regression,
validate_contracts,collect_regression}.py`, `scripts/validate/{run_face_regression,run_phase1_regression}.sh`,
`scripts/render/{run_accessory_shading,render_avatar_final}.sh`, `scripts/render/make_avatar_sheets.ps1`,
`scripts/run_material_iteration.ps1`, `scripts/package_review_phase2_task02.ps1`; biblioteca
`dotopia.{materials,meshsdf,clearance,contract,expressions}`.

Ordem de produção: `build_materials` → `avatar_components` (corpos, rostos, fones, contratos) →
`compose_dotopia` (gate de clearance) → renders/métricas → `export_avatar_glb` → `validate_avatar`.

# 15 — Respostas às perguntas Q1–Q14

Formato: **Status · Evidência · Arquivos · Limitação · Impacto · Recomendação**. "PENDENTE (Felipe)" = depende de decisão de produto.

---

## Q1 — Versão exata do Minecraft, loader, mappings e Java

- **Status**: VERIFIED.
- **Evidência**: Minecraft **Java 26.4**; **Fabric Loader 0.20.1**; **Fabric API 0.169.2+26.4**; **Fabric Loom 1.19.7**; mappings **oficiais Mojang sem remapeamento** (sem Yarn/Intermediary; jar `minecraft-merged-deobf-26.4.jar`); **Java 25** (`release 25`); **Gradle 9.8.2**. Log: `Loading Minecraft 26.4 with Fabric Loader 0.20.1`.
- **Arquivos**: `gradle.properties:8-17`, `build.gradle:1-34`, `fabric.mod.json:13-18`, `gradle/wrapper/gradle-wrapper.properties:3`.
- **Limitação**: Fabric API rotulada "26.4-rc-1" no GitHub (README:17), validada no 26.4 final.
- **Impacto**: APIs de render recentes (extract/submit, renderpearl, Vulkan) — tutoriais antigos (≤1.21.4) **não se aplicam**.
- **Recomendação**: fixar estas versões durante toda a integração; usar `javap` no jar do cache para conferir assinaturas.

## Q2 — O renderer permite malhas trianguladas arbitrárias? VBO cacheado, VertexConsumer por frame ou outro?

- **Status**: Renderer do mod NOT IMPLEMENTED. Capacidade da plataforma VERIFIED (assinaturas).
- **Evidência**: `PrimitiveTopology.TRIANGLES` existe; `submitCustomGeometry(PoseStack, RenderType, CustomGeometryRenderer)` entrega um `VertexConsumer` por frame; `RenderType.create(String, RenderSetup)` acessível via Fabric transitive AW; `RenderPipeline.Builder.withPrimitiveTopology`.
- **Arquivos**: `evidence/mc-26.4-render-api-surface.md`.
- **Limitação**: topologia das `RenderTypes.entity*` vanilla UNKNOWN (provável QUADS). API pública para VBO persistente de mod não foi explorada (UNKNOWN).
- **Impacto**: caminho viável = **VertexConsumer por frame** (CPU → buffers transitórios do Minecraft), o que também simplifica morphs.
- **Recomendação**: PoC com RenderType próprio em `TRIANGLES`; se falhar, emitir cada triângulo como quad degenerado em RenderType vanilla.

## Q3 — É possível usar shaders próprios para matcap e matcap split?

- **Status**: Possível (VERIFIED existência de API); não implementado.
- **Evidência**: `RenderPipeline.Builder.withVertexShader/withFragmentShader(Identifier)`, `withShaderDefine`, `withBindGroupLayout`, `RenderSetup.nonOitBuilder(RenderPipeline)`; shaders vanilla GLSL 330 em `assets/minecraft/shaders/core`.
- **Limitação**: compilação nos dois backends (OpenGL e Vulkan) e o caminho exato de recursos para namespace de mod são INFERRED; declaração de samplers extras (matcap) via bind group layout não explorada.
- **Impacto**: matcap smooth exige 1 sampler extra; split exige 2–3 (ou atlas).
- **Recomendação**: PoC 1: copiar `entity.vsh/fsh`, trocar `vertexColor` por amostra de matcap usando a normal em espaço de câmera, manter lightmap e fog; testar OpenGL e Vulkan.

## Q4 — Requisito de compatibilidade com Iris, OptiFine, Sodium e outros mods gráficos

- **Status**: PENDENTE (Felipe) + UNKNOWN técnico.
- **Evidência**: nenhum desses mods é dependência ou está em `run/mods` (vazio); disponibilidade deles para 26.4 não verificada.
- **Limitação**: shaderpacks costumam substituir shaders vanilla e podem não reconhecer pipelines de mods.
- **Impacto**: alto se o público usa shaderpacks.
- **Recomendação**: definir requisito mínimo = "vanilla OpenGL + Vulkan"; implementar **modo básico** (RenderType vanilla, sem shader próprio) como fallback configurável.

## Q5 — Existe suporte real a GLB/glTF, morph targets e animações de morph?

- **Status**: **NOT IMPLEMENTED** (nem no mod, nem no Minecraft, nem nas dependências).
- **Evidência**: busca por classes `gltf|glb|morph|wavefront` no jar do Minecraft: nenhuma; `build.gradle` sem bibliotecas.
- **Impacto**: loader GLB, amostrador de animação e blending de morphs precisam ser escritos (ou dependência adicionada).
- **Recomendação**: loader mínimo para o subconjunto exportado (ver `10_` §2), validado por um checker no pipeline de assets.

## Q6 — Quantos companions simultâneos o sistema deve suportar?

- **Status**: PENDENTE (Felipe).
- **Evidência**: arquitetura atual permite **vários Dots por mundo** (`Actions.Dot`, ponte compartilhada), tipicamente 1 por jogador + amigos. Nenhum limite explícito de Dots; limites indiretos: 64 ações na fila, 64 pedidos na ponte.
- **Impacto**: custo de CPU (morph + emissão) cresce linearmente.
- **Recomendação**: projetar para **até 4 avatares visíveis** (host + 3 amigos) com LOD/culling; medir 16 como estresse.

## Q7 — Tamanho físico do companion em blocos, incluindo distância do chão

- **Status**: PENDENTE (Felipe). Não há tamanho atual (sem corpo).
- **Evidência do briefing**: raio normalizado 0,5 (1 bloco de diâmetro em escala 1), centro a 0,75 da origem → base a 0,25 do chão; escala final definida pelo mod.
- **Impacto**: tamanho define legibilidade facial (Q14), colisão visual com o jogador e z-fighting (Q11).
- **Recomendação**: começar com escala 0,6–0,8 (≈0,6–0,8 bloco de diâmetro), hover base 0,25 × escala, posição ombro-lateral do host; ajustar em teste visual.

## Q8 — É possível combinar animações de nós, movimento procedural e morphs faciais?

- **Status**: Possível (INFERRED, baseado na emissão por frame); não implementado.
- **Evidência**: emissão por frame permite calcular TRS (clipes + procedural) e pesos de morph antes de emitir; o rig do briefing separa `hover`, `body_motion`, `secondary_motion`, `eyes_gaze`.
- **Recomendação**: ordem por frame: amostrar clipes → somar camadas procedurais nos nós dedicados → resolver gaze → blending de morphs → aplicar matrizes → emitir.

## Q9 — Como combinar o lightmap do Minecraft com materiais matcap?

- **Status**: Proposta técnica (PROPOSED) baseada no shader vanilla (VERIFIED).
- **Evidência**: `entity.vsh` calcula `lightMapColor = sample_lightmap(Sampler2, UV2)`; `entity.fsh` faz `color *= lightMapColor` e `apply_fog` no final.
- **Recomendação**: `final = matcap(n_view) × albedo(cor) × lightMapColor` → fog. Para fuzzy: `(difuso × lightmap) + (highlight × lightmap × k)` para que o brilho não "acenda" no escuro. Luz por instância: `LightCoordsUtil.getLightCoords(level, BlockPos do avatar)`.

## Q10 — Composição dinâmica por componentes ou modelos completos pré-compostos?

- **Status**: PENDENTE (Breno/Felipe); recomendação técnica PROPOSED.
- **Evidência**: 95 040 combinações (11×8×6×9×10×2); emissão por frame não tem custo extra por compor em runtime além de mais `submit`s.
- **Recomendação**: **composição dinâmica** com cache de dados de malha por componente; pré-composição só como otimização opcional (ex.: corpo+olhos fundidos por material).

## Q11 — Precisão do depth buffer, near plane, polygon offset; olhos conformados sem z-fighting com folga de 0,6 mm

- **Status**: Parcial. Depth bias VERIFIED; near plane INFERRED; formato do depth UNKNOWN.
- **Evidência**: `DepthStencilState(CompareOp, boolean, float depthBiasScaleFactor, float depthBiasConstant)`; `RenderTypes.entityCutoutZOffset`/`entitySolidZOffsetForward` existem; literal `0.05f` presente em `GameRenderer` (near plane histórico do Minecraft — INFERRED).
- **Estimativa (não medida)**, depth 24 bits, near 0,05, projeção padrão: resolução ≈ `z² / (0,05 · 2²⁴)` → 0,02 mm a 4 blocos, 0,3 mm a 16, ~0,7 mm a 24. Com folga de 0,6 mm em escala 1, z-fighting pode surgir por volta de **~20+ blocos**; com escala 0,5, por volta de **~15 blocos**.
- **Recomendação**: pipeline dos olhos com depth bias negativo e/ou desenhar olhos depois do corpo com `LEQUAL`; aumentar a folga para escala de runtime; LOD que troque olhos conformados por versão "decal" além de ~16 blocos. Confirmar com teste visual nos dois backends.

## Q12 — O renderer consegue aplicar translação e rotação a `eye_left`/`eye_right` junto com morphs faciais?

- **Status**: Possível (INFERRED); não implementado.
- **Evidência**: cada nó recebe sua matriz no `PoseStack` antes de emitir sua malha; morphs são somados aos vértices antes da matriz.
- **Recomendação**: olhos como malhas filhas de `eye_left/right` (TRS do gaze) com morphs `blink/hide` próprios; correções `gaze_corr_*` aplicadas à malha da face/corpo.

## Q13 — Pesos negativos de morph são suportados? Alternativas?

- **Status**: NOT IMPLEMENTED; viável trivialmente em CPU.
- **Recomendação**: não fazer clamp de pesos no loader/amostrador; alternativa sem morphs negativos: targets "espelhados" com pesos positivos (dobra o número de targets) ou substituir corretivos por ajustes de TRS dos olhos.

## Q14 — Tamanho esperado em pixels; anti-aliasing; estabilidade facial em 32/64/128 px sem AA

- **Status**: Cálculo (INFERRED) + AA VERIFIED ausente.
- **Evidência**: nenhuma classe/opção de MSAA/FXAA/SMAA/TAA no Minecraft 26.4 (jar e strings de idioma). FOV vertical padrão 70°.
- **Cálculo** (1080p, FOV 70°): `px ≈ 771 · altura_em_blocos / distância`. Corpo de 1 bloco: **128 px a ~6 blocos, 64 px a ~12, 32 px a ~24**. Com escala 0,7: 128 px a ~4,2 blocos, 64 a ~8,4, 32 a ~16,9.
- **Impacto**: sem AA, traços finos (linhas de expressão `relax_line`, bordas de olhos) vão "cintilar" abaixo de ~64 px.
- **Recomendação**: traços faciais com espessura mínima de ~2 px na distância de uso (≥ 1/32 da altura do corpo para 64 px); LOD facial (simplificar/ocultar traços finos < 48 px); evitar sub-pixel em silhuetas; testar capturas a 32/64/128 px nos dois backends.

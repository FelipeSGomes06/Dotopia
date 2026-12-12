# 09 — Renderer: análise detalhada (prioridade máxima)

## 0. Conclusão em uma frase

**O mod Dotopia não possui renderer, modelo, textura, shader, render layer nem qualquer submissão de vértices.** VERIFIED (código-fonte completo lido; nenhum import de `net.minecraft.client.renderer.*`, `com.mojang.blaze3d.*` ou `fabric.api.client.rendering.*`; nenhum asset gráfico no repositório; README:6 e `docs/DOT_MINECRAFT.md:7`).

Portanto, este documento tem duas partes:

1. **O que existe hoje** (nada gráfico) e os únicos pontos visuais atuais.
2. **O que o Minecraft 26.4 + Fabric API 0.169.2 oferecem**, verificado no bytecode das dependências do próprio projeto, e **onde/como** um renderer de avatar se encaixaria — tudo marcado como PROPOSED/INFERRED quando não executado.

---

## 1. Inventário gráfico atual (VERIFIED)

| Item do briefing | Situação no mod |
|---|---|
| Classe de renderer / registro | Não existe |
| Modelo / formato | Não existe |
| Texturas / materiais / shaders | Não existem |
| Render layers / RenderType / pipeline | Não existem |
| Vertex format / VertexConsumer / VBO / BufferBuilder | Não usados |
| PoseStack / matrizes / transformações | Não usados |
| Iluminação / lightmap / overlay / fog / sombras | Não usados |
| Culling / render distance / 1ª e 3ª pessoa | Não aplicável |
| Resource reload / cache / liberação de GPU | Não aplicável |

Únicos elementos visuais produzidos pelo mod:

| Elemento | Onde | Thread |
|---|---|---|
| Linhas de chat (`<jogador> -> Dot: ...`, `[Dot] ...`, `[Dot] /cmd`) | `DotopiaClient.java:192-193`, `WorldOps.java:71,149,238-240` | server (broadcast) |
| Mensagens de sistema ao host (avisos amarelos/vermelhos) | `DotopiaClient.java:109-115`, `VoiceInput.java:80,135` | client |
| *Overlay message* (barra de ação) durante gravação/transcrição | `VoiceInput.java:71,84,115,118,128` (`mc.gui.hud.setOverlayMessage`) | client |

---

## 2. Pipeline de renderização do Minecraft 26.4 relevante ao avatar

Fonte: `javap` sobre `~/.gradle/caches/fabric-loom/minecraftMaven/net/minecraft/minecraft-merged-deobf/26.4/minecraft-merged-deobf-26.4.jar` e `fabric-rendering-v1-30.0.3+766e951ba2.jar`, e shaders extraídos do jar. Listagem completa em `evidence/mc-26.4-render-api-surface.md`.

### 2.1 Camadas

```mermaid
flowchart TB
    state["Estado do jogo<br/>(Entity / estado do mod)"]
    extract["Extract (Render thread)<br/>EntityRenderer.extractRenderState<br/>ou LevelExtractionEvents.END_EXTRACTION"]
    rstate["Render state imutavel<br/>EntityRenderState / dados do mod"]
    submit["Submit<br/>EntityRenderer.submit(S, PoseStack, SubmitNodeCollector, CameraRenderState)<br/>ou LevelRenderEvents.COLLECT_SUBMITS"]
    nodes["SubmitNodeStorage<br/>nos por RenderType / ordem"]
    feat["FeatureRenderDispatcher<br/>ModelFeatureRenderer, CustomFeatureRenderer, ..."]
    buffers["BufferBuilder / ByteBufferBuilder / MeshData<br/>UberGpuBuffer, StagingBuffer"]
    pipe["RenderPipeline (blaze3d)<br/>shaders GLSL, depth/cull/blend"]
    gpu["renderpearl GpuDevice<br/>backend OpenGL ou Vulkan"]
    state --> extract --> rstate --> submit --> nodes --> feat --> buffers --> pipe --> gpu
```

| Camada | Classes (VERIFIED existência/assinatura) | Observação |
|---|---|---|
| GPU | `com.mojang.renderpearl.api.device.{GpuDevice, GpuBackend}`, `backend.opengl.*` (64 classes), `backend.vulkan.*` (44), `util.dx.d3d12.*` | `PreferredGraphicsApi {DEFAULT, OPENGL, VULKAN}`; Vulkan rotulado "Experimental" nas opções; o `runClient` local usou **Vulkan** (NVIDIA RTX 3060) |
| Pipeline | `com.mojang.blaze3d.pipeline.RenderPipeline` + `Builder` (`withVertexShader`, `withFragmentShader`, `withShaderDefine`, `withBindGroupLayout`, `withCull`, `withPolygonMode`, `withColorTargetState`, `withDepthStencilState`, `withVertexBinding`, `withPrimitiveTopology`, `withPushConstantSize`, `withSnippet`) | Shaders identificados por `Identifier` (namespace do mod possível) |
| Estado de profundidade | `renderpearl.api.pipeline.DepthStencilState(CompareOp depthTest, boolean writeDepth, float depthBiasScaleFactor, float depthBiasConstant[, StencilTest])` | **Depth bias por pipeline disponível** |
| Topologia | `PrimitiveTopology {LINES, DEBUG_LINES, DEBUG_LINE_STRIP, POINTS, TRIANGLES, TRIANGLE_STRIP, TRIANGLE_FAN, QUADS}` | **Triângulos arbitrários disponíveis** |
| RenderType | `rendertype.RenderType` (`format()`, `primitiveTopology()`, `hasBlending()`, `prepare()`), `RenderSetup.builder(...)/nonOitBuilder(RenderPipeline)`, fábrica `RenderType.create(String, RenderSetup)` **package-private, tornada acessível pela Fabric API** (`fabric-transitive-access-wideners-v1.classtweaker`) | Mod pode criar RenderTypes próprios sem access widener próprio |
| RenderTypes vanilla úteis | `RenderTypes.entitySolid`, `entityCutout`, `entityCutoutCull`, `entityCutoutZOffset`, `entitySolidZOffsetForward`, `entityTranslucent`, `entityTranslucentCull`, `entityTranslucentEmissive`, `eyes`, `entityShadow` (todas recebem `Identifier` da textura) | Topologia exata de cada uma: **UNKNOWN** (provável `QUADS`, INFERRED pelo uso com `ModelPart`) |
| Vertex format | `DefaultVertexFormat.ENTITY` — atributos do shader `entity.vsh`: `Position vec3`, `Color vec4`, `UV0 vec2`, `UV1 ivec2` (overlay), `UV2 ivec2` (lightmap), `Normal vec3` | Sem tangentes. Sem atributos de morph |
| Emissão de vértices | `VertexConsumer.addVertex(Pose, x,y,z).setColor(...).setUv(u,v).setOverlay(o).setLight(l).setNormal(Pose, nx,ny,nz)`; atalho `addVertex(x,y,z,color,u,v,overlay,light,nx,ny,nz)` | Emissão **por frame**, CPU |
| Submissão de geometria livre | `OrderedSubmitNodeCollector.submitCustomGeometry(PoseStack, RenderType, SubmitNodeCollector.CustomGeometryRenderer)`, com `CustomGeometryRenderer.render(PoseStack.Pose, VertexConsumer)` | **Ponto de entrada natural para malhas glTF trianguladas** |
| Submissão de modelos vanilla | `submitModel(Model, state, PoseStack, RenderType, light, overlay, color, ...)`, `submitModelPart(...)` | Para `ModelPart` (cuboides). Não serve para malhas orgânicas |
| Entidades | `EntityRenderer<T,S>`: `createRenderState()`, `extractRenderState(T, S, partialTick)`, `submit(S, PoseStack, SubmitNodeCollector, CameraRenderState)`, `shouldRender(T, Frustum, x,y,z)`, `getPackedLightCoords(T, partialTick)`, `getRenderOffset(S)`; registro em `BuiltInClientRegistries.ENTITY_RENDERER` (`Registry<EntityRendererProvider<?>>`) | Exige `EntityType` registrado — ver §5 |
| Render de nível (Fabric) | `LevelRenderEvents.COLLECT_SUBMITS` → `LevelSubmitContext { submitNodeCollector(), poseStack(), gameRenderer(), levelRenderer(), levelState() }`; `LevelExtractionEvents.END_EXTRACTION` → `LevelExtractionContext { level(), camera(), deltaTracker() }`; também `AFTER_SOLID_FEATURES`, `AFTER_TRANSLUCENT_FEATURES`, `BEFORE_TRANSLUCENT_TERRAIN`, `END_MAIN` etc. | **Ponto de entrada para avatar virtual sem entidade** |
| Câmera | `CameraRenderState { pos, orientation, xRot, yRot, isFirstPerson, cullFrustum, projectionMatrix, viewRotationMatrix, depthFar, fogType, fogData, cameraEntityPartialTicks, ... }` | Usado para billboarding, culling e LOD |
| Luz | `LightCoordsUtil.pack/block/sky` (`FULL_BRIGHT = 15728880`, `FULL_SKY = 15728640`), `getLightCoords(level, pos)`; `OverlayTexture.NO_OVERLAY` | Lightmap = textura amostrada por `UV2` |
| Transparência | `client.renderer.oit.*`, snippets `OIT_*`; `RenderSetup.builder(Function<OitStage, RenderPipeline>)` | OIT para translúcidos (relevante a fur shells) |
| Anti-aliasing | **Nenhum** (sem classes/strings de MSAA/FXAA/SMAA/TAA) | Ver Q14 |
| glTF / morph / skin | **Nenhum** | Exige implementação |

### 2.2 Shader vanilla de entidades (VERIFIED — `assets/minecraft/shaders/core/entity.vsh|fsh`, `include/light.glsl`)

- Vértice: `gl_Position = ProjMat * ModelViewMat * vec4(Position, 1.0)`; iluminação direcional com **duas luzes fixas** (`Light0_Direction`, `Light1_Direction`): `min(1, (max(0,dot(L0,N)) + max(0,dot(L1,N))) * 0.6 + 0.4)`; `lightMapColor = sample_lightmap(Sampler2, UV2)`; `overlayColor = texelFetch(Sampler1, UV1)`.
- Fragmento: `color = texture(Sampler0, UV0) * vertexColor * ColorModulator`; mistura de overlay (flash de dano); `color *= lightMapColor`; `apply_fog(...)`; caminhos `ALPHA_CUTOUT`, `EMISSIVE`, `DISSOLVE`, `GLINT`, `OIT_*`, `PER_FACE_LIGHTING`, `NO_CARDINAL_LIGHTING` por `#define`.
- Implicação: **o lightmap é multiplicativo no fim**, e a "luz cardinal" é um sombreamento difuso barato. Um matcap pode substituir `vertexColor` (sem luz cardinal: `NO_CARDINAL_LIGHTING`) e manter `* lightMapColor` + fog para continuar coerente com cavernas, noite e água.

### 2.3 Sistema de coordenadas (INFERRED de convenções do Minecraft; confirmar em PoC)

- Mundo: **Y para cima**, 1 unidade = 1 bloco; norte = −Z, leste = +X (também usado pelo mod: `Surroundings.DIRS`, `docs/DOT_MINECRAFT.md:137`).
- No submit de entidade, o `PoseStack` já chega transladado para a posição interpolada da entidade relativa à câmera (origem = pés da entidade). Em `COLLECT_SUBMITS`, o `PoseStack` está em espaço de câmera e é preciso transladar por `(pos - camera.pos)` manualmente.
- glTF é Y-up, frente +Z, metros; Minecraft é Y-up. O yaw de entidades vanilla é aplicado como rotação em Y; a convenção usual é rotacionar `180 - yaw`. **A transformação glTF→mundo esperada é só escala + yaw** (sem troca de eixos), com possível rotação de 180° em Y dependendo de para onde o "frente" do avatar deve apontar. Ver `10_AVATAR...` §3.

### 2.4 Threads

| Operação | Thread |
|---|---|
| Extract e submit | Render thread (client) — VERIFIED pelo desenho da API (chamadas a partir do `LevelRenderer`/`GameRenderer`) |
| Ler estado do mod (`Session`, `EventLog`) no extract | Render thread lendo campos `volatile`/`synchronized` — seguro com o código atual |
| Upload de texturas/buffers persistentes | Render thread (INFERRED; renderpearl centraliza no device) |
| Carregar/parsear GLB | Pode ser off-thread (I/O + parsing em CPU), entregando dados imutáveis ao render thread — PROPOSED |

---

## 3. Fluxo completo proposto: do estado do companion à GPU (PROPOSED)

```mermaid
sequenceDiagram
    participant CT as Client tick
    participant AC as AvatarController (novo)
    participant EV as EventLog (existente)
    participant SE as Session (existente)
    participant EX as END_EXTRACTION (Fabric)
    participant CS as COLLECT_SUBMITS (Fabric)
    participant SN as SubmitNodeCollector
    participant GPU as GPU

    CT->>AC: tick()
    AC->>EV: poll(lastSeen, 0)
    EV-->>AC: player.message / action.result
    AC->>SE: ler session, snapshot, cursor
    AC->>AC: atualizar maquina de estados, alvo de olhar, follow
    EX->>AC: extract(partialTick, camera)
    AC->>AC: snapshot imutavel: transform, pesos de morph, node TRS
    CS->>AC: submit(ctx)
    AC->>SN: submitCustomGeometry(poseStack, renderType, renderer)
    SN->>GPU: vertices por frame via BufferBuilder e RenderPipeline
```

1. **Estado** (client tick, 20 Hz): `AvatarController` lê `DotopiaClient.session` e consome eventos novos do `EVENTS` com `poll(after, 0)` (não bloqueante). Calcula estado de animação e alvo de follow.
2. **Extract** (por frame): interpola por `partialTick` e congela um `AvatarRenderState` (transform mundial, TRS de nós, pesos de morph, luz amostrada com `LightCoordsUtil.getLightCoords(level, pos)`).
3. **Submit** (por frame): para cada primitiva/material, `submitCustomGeometry(poseStack, renderTypeDoMaterial, (pose, vc) -> emite triângulos)`.
4. **GPU**: o Minecraft agrupa por RenderType, preenche buffers e desenha com o `RenderPipeline` correspondente, no backend ativo (OpenGL ou Vulkan).

## 4. Arquivos e símbolos a criar/estender para substituir **somente** o visual

Nenhum arquivo existente precisa mudar para um PoC, exceto **uma linha de registro** no entrypoint (ou um segundo entrypoint client no `fabric.mod.json`).

| Ação | Arquivo | Símbolo | Classificação |
|---|---|---|---|
| Registrar o subsistema de avatar | `DotopiaClient.java:98-99` (após os registros de tick) **ou** novo entrypoint `client` adicional em `fabric.mod.json:10-12` | `onInitializeClient` | INTEGRATION — mudança mínima |
| Ler estado | `DotopiaClient.session`, `DotopiaClient.EVENTS` (package-private, `static`) | acesso só leitura | CORE — preservar |
| Novo pacote | `dev.dotopia.avatar.*` (sugestão) | `AvatarController`, `AvatarRenderState`, `AvatarRenderer`, `GlbLoader`, `AvatarAssets`, `AvatarPipelines` | RENDERING — novo |
| Shaders | `src/main/resources/assets/dotopia/shaders/core/avatar_matcap.vsh/.fsh` (caminho INFERRED pela convenção vanilla) | `RenderPipeline.builder(...).withVertexShader(Identifier.fromNamespaceAndPath("dotopia", "core/avatar_matcap"))` | RENDERING — novo |
| Assets | `src/main/resources/assets/dotopia/avatar/*.glb`, `*.json` (contratos), `textures/matcap/*.png` | — | RENDERING — novo |
| Pontos de evento opcionais (para animação fiel) | `Speech.speak` (fim da fala), `VoiceInput` (gravando/transcrevendo), `Actions.submit` (aceitação) | getters/eventos | INTEGRATION — mudanças pequenas e opcionais (ver `10_` §6) |

**Não tocar**: `Action`, `Actions` (exceto se for adicionar evento opcional), `ApiServer`, `Bridge`, `WorldOps`, `Surroundings`, `EventLog`, `Config` (exceto bloco opcional `avatar`).

## 5. Entidade registrada vs. avatar virtual (decisão de arquitetura)

| Critério | A. Avatar virtual client-side (`LevelRenderEvents`) | B. `EntityType` registrada + `EntityRenderer` |
|---|---|---|
| Compatível com visitantes LAN **sem mod** (README:114-115) | **Sim** (nada muda no servidor) | **Provavelmente não**: o servidor enviaria uma entidade desconhecida/registro sincronizado a clientes vanilla (INFERRED; confirmar em teste) |
| Visível para outros jogadores | Só para quem tem o mod **e** recebe o estado (hoje ninguém além do host) | Sim para clientes com o mod |
| Persistência / colisão / interação | Não (não é necessária hoje) | Sim, mas exige lógica server-side nova |
| Frustum culling, sombra, nametag, luz automáticos | Manuais | Automáticos (`shouldRender`, `extractShadow`, `getPackedLightCoords`) |
| Mudança no núcleo | Nenhuma | Spawn/despawn ligados à sessão, sync de posição, salvamento |
| Risco de regressão | Baixo | Médio/alto |
| Recomendação | **PoC e v1** | Reavaliar se o produto exigir companion físico visível a todos |

## 6. Trechos de referência

Ponto de registro atual (`DotopiaClient.java:89-99`) — onde um `AvatarSystem.register()` entraria sem alterar o resto:

```java
ClientPlayConnectionEvents.JOIN.register((handler, sender, mc) -> openSession(mc));
ClientPlayConnectionEvents.DISCONNECT.register((handler, mc) -> closeSession("disconnect"));
ClientLifecycleEvents.CLIENT_STOPPING.register(mc -> { ... });
ClientTickEvents.END_CLIENT_TICK.register(DotopiaClient::clientTick);
ServerTickEvents.END_SERVER_TICK.register(WorldOps::onServerTick);
```

Assinaturas verificadas que um renderer usaria (resumo de `evidence/`):

```java
// fabric-rendering-v1 30.0.3
LevelRenderEvents.COLLECT_SUBMITS : Event<CollectSubmits>
interface CollectSubmits { void collectSubmits(LevelSubmitContext ctx); }
interface LevelSubmitContext { SubmitNodeCollector submitNodeCollector(); PoseStack poseStack(); LevelRenderState levelState(); ... }
LevelExtractionEvents.END_EXTRACTION -> LevelExtractionContext { ClientLevel level(); Camera camera(); DeltaTracker deltaTracker(); }

// minecraft 26.4
void OrderedSubmitNodeCollector.submitCustomGeometry(PoseStack, RenderType, SubmitNodeCollector.CustomGeometryRenderer);
interface SubmitNodeCollector.CustomGeometryRenderer { void render(PoseStack.Pose, VertexConsumer); }
static RenderType RenderType.create(String, RenderSetup); // acessível via Fabric transitive AW
DepthStencilState(CompareOp depthTest, boolean writeDepth, float depthBiasScaleFactor, float depthBiasConstant)
```

## 7. O que não foi possível verificar (UNKNOWN)

| Item | Fonte que confirmaria |
|---|---|
| Topologia (QUADS/TRIANGLES) das `RenderTypes.entity*` | `javap -c` em `RenderTypes`/`RenderPipelines` ou PoC |
| Formato e precisão do depth buffer, reversed-Z | Código de `MainTarget`/backends ou captura RenderDoc |
| Caminho exato de recursos de shader de mods e compilação no Vulkan | PoC com shader mínimo nos dois backends |
| Custo por draw/RenderType no Vulkan vs OpenGL | Benchmark (ver `10_` §9) |
| Compatibilidade com Iris/Sodium para 26.4 | Existência/versões desses mods para 26.4 — não presentes no projeto |

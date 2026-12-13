# 10 — Compatibilidade com o Modular Avatar Engine (GLB, rig, morphs, shaders, animação)

Base factual: `09_RENDERER_DEEP_DIVE.md`. Resumo: o mod não renderiza nada; o Minecraft 26.4 oferece **geometria livre por frame**, **pipelines com shaders próprios**, **depth bias** e **dois backends (OpenGL/Vulkan)**; não oferece glTF, morphs nem animação esquelética. Os números do Modular Avatar Engine (orçamentos, catálogo) vêm do briefing e **não foram medidos no Minecraft**.

## 1. Formatos de modelo suportados hoje

| Formato | Mod | Minecraft 26.4 / Fabric API | Classificação |
|---|---|---|---|
| Modelos vanilla de entidade (`ModelPart`, cuboides em Java) | não usa | sim (`submitModel`, `submitModelPart`, `ModelLayerRegistry`) | Suportado pela plataforma; inadequado para malhas orgânicas |
| JSON de geometria de bloco/item | não usa | sim (`fabric-model-loading-api-v1`) | Suportado pela plataforma; voxel/quad, inadequado |
| GeckoLib / Blockbench `.bbmodel` / `.geo.json` | não | não (sem dependência) | Não suportado |
| OBJ | não | não | Não suportado |
| **GLB / glTF 2.0** | não | não | **Exige nova implementação** |

## 2. Matriz glTF/GLB (estado real e o que exige)

Classificação: **S-V** suportado e verificado · **S-P** parcial · **N** não suportado · **U** desconhecido · **NI** exige nova implementação.

| Recurso glTF | Hoje | O que exige |
|---|---|---|
| Malhas trianguladas arbitrárias | NI | Loader + emissão via `submitCustomGeometry` com RenderType `TRIANGLES` (`RenderType.create` acessível) ou triângulos degenerados em `QUADS` |
| Hierarquia de nós | NI | Árvore de nós no loader; cálculo de matrizes mundiais por frame |
| Transformações locais/globais, TRS, quaternions | NI | JOML (já no classpath do Minecraft: `org.joml.Quaternionf`, `Matrix4f`) — S-V como biblioteca |
| Múltiplas malhas / primitivas | NI | Uma `submitCustomGeometry` por primitiva/material |
| Múltiplos materiais | NI | Mapear material glTF → RenderType/pipeline do mod (smooth, fuzzy, eyes, accessory) |
| Morph targets (POSITION) | NI | Blending em CPU por frame (recomendado) |
| Morph target normals | NI | Blending + renormalização em CPU |
| Morph target tangents | NI / desnecessário | `DefaultVertexFormat.ENTITY` não tem tangentes; matcap não precisa |
| Pesos negativos | NI | Trivial em CPU (não fazer clamp) |
| Animações de nós | NI | Amostrador de canais `translation/rotation/scale` |
| Animações de morph (`weights`) | NI | Canal `weights` por target |
| Interpolação LINEAR | NI | lerp / slerp (quaternions) |
| Interpolação STEP | NI | trivial |
| Interpolação CUBICSPLINE | NI | Hermite com tangentes in/out; normalizar quaternions |
| Texturas externas | NI | Leitura relativa ao GLB + registro na `TextureManager` |
| Texturas incorporadas (bufferView) | NI | Decodificação PNG (o Minecraft tem `NativeImage` — U para a API exata) |
| `extras` | NI | Útil para anchors/keepouts/gaze tables se forem embutidos |
| `extensions` (ex.: `KHR_materials_*`, `KHR_mesh_quantization`, Draco/Meshopt) | N | Evitar no export; validar ausência |
| Accessors / bufferViews / componentType / normalized / sparse | NI | Implementar leitura de FLOAT, UNSIGNED_SHORT/INT (índices), normalizados se usados; sparse para morphs se o exportador gerar |
| Índices | NI | Expandir para emissão não indexada (VertexConsumer não usa índices) |
| Skinning (JOINTS/WEIGHTS) | N | O pipeline do briefing usa **rig rígido** (meshes filhas de nós) — não é necessário |

**Recomendação**: escrever um loader GLB mínimo e restrito ao subconjunto exportado pelo pipeline do Breno (validador no build dos assets que rejeite o resto). Uma biblioteca Java de glTF poderia ser avaliada, mas acrescentaria dependência ao jar (**PROPOSED**, decisão aberta).

## 3. Coordenadas e rig

| Aspecto | Pipeline de assets (briefing) | Minecraft (INFERRED/VERIFIED) | Transformação necessária |
|---|---|---|---|
| Eixo para cima | glTF Y-up (Blender Z-up convertido no export) | Y-up | Nenhuma troca de eixos |
| Unidade | 1 unidade normalizada = 1 bloco | 1 unidade = 1 bloco | Escala final `s` definida pelo mod |
| Frente | glTF +Z | yaw 0 de entidades vanilla olha para o sul (+Z) — INFERRED | Rotação em Y pelo yaw do avatar; validar com asset assimétrico de teste (seta) no PoC |
| Pivô / origem | Origem da entidade no chão; centro nominal do corpo a 0,75; raio 0,5 | Origem do `PoseStack` no submit de entidade = pés; no evento de nível = câmera | Transladar para `posição_avatar − câmera`; a origem do GLB é o ponto de chão |
| Altura do corpo | base do corpo a 0,25 acima da origem (0,75 − 0,5) | — | Hover adicional via nó `hover` |

**Separação entre orientação visual e estado lógico (PROPOSED)**: o estado lógico atual é só o cursor (inteiro, sem rotação). O avatar deve ter um **estado visual próprio** (posição suave, yaw, alvo do olhar) calculado no cliente — p.ex., seguir o host com atraso e olhar para o alvo da última ação (`action.result.result.x/y/z`) ou para quem falou. Nada disso precisa voltar para a API.

**Mapeamento dos nós do rig** (rig rígido, um por companion):

| Nó | Dirigido por | Fonte do sinal |
|---|---|---|
| `root` | posição/yaw do avatar (follow) | `LocalPlayer`, `Session.snapshot` |
| `hover` | senoide procedural (idle) | tempo do cliente |
| `body_motion` | inclinação por velocidade, reações (success/error) | máquina de estados |
| `body` | malha principal | estática |
| `face` | expressão (morphs `relax_*`) | estado emocional |
| `eyes_gaze` / `eye_left` / `eye_right` | olhar (tabela de gaze bilinear) + `blink`/`hide` | alvo do olhar, timer de piscar |
| `glasses_anchor`, `head_anchor`, `left_anchor`, `right_anchor`, `bottom_anchor` | acessórios rígidos | composição |
| `secondary_motion` | atraso/mola procedural | velocidade do root |

**Composição de múltiplos GLBs**: corpo GLB define os anchors; olhos/óculos/acessórios GLBs são instanciados como filhos do anchor correspondente (resolução por nome). **Compartilhamento entre instâncias**: dados de malha imutáveis (posições, normais, UV, deltas de morph) compartilhados; por instância só TRS de nós, pesos de morph, cor/material.

**Conflitos possíveis**: (1) se for usado `EntityRenderer`, o vanilla aplica `getRenderOffset` e o yaw da entidade antes do submit — evitar dupla rotação; (2) escala negativa/espelhamento usados por renderers vanilla não devem ser aplicados ao GLB; (3) em primeira pessoa o avatar pode ocupar a câmera se seguir muito perto — usar `CameraRenderState.isFirstPerson` e distância mínima.

## 4. Morph targets e expressões

| Pergunta | Avaliação |
|---|---|
| Vários morphs simultâneos | Sim em CPU: `p = p0 + Σ wᵢ·Δpᵢ` |
| Pesos negativos | Sim em CPU, desde que não haja clamp (glTF não restringe o intervalo) |
| Interpolação | Pesos interpolados no tempo pela máquina de estados (e por `partialTick`) |
| Atualização de vértices | Por frame, na emissão (`CustomGeometryRenderer.render`) — não há VBO persistente a atualizar |
| CPU vs GPU | **CPU recomendado**. GPU exigiria atributos/buffers extras num pipeline próprio (bind groups do renderpearl — API não explorada, U) |
| Normais em deformação | Blending dos deltas de normal + renormalização |
| Nós + morphs juntos | Sim: matriz do nó aplicada depois do blending, no `PoseStack.Pose` |
| Blending entre expressões | Crossfade de vetores de pesos (lerp entre poses) |
| Custo por instância | Proporcional a `vértices_afetados × targets_ativos` (deltas esparsos só na face). Estimativa não medida |
| Sem suporte a morphs (fallback) | Trocar malhas inteiras por estado (ex.: olho aberto/fechado), escalar nós (`blink` = escala Y do olho, como o Dot em three.js faz: `o.scale.y = 0.22*pisca` em `Dot_No_Android/arte/dot3d/index.html:170`) |

Gaze tables por corpo (bilinear): avaliadas em CPU → TRS de `eye_left/right` + pesos `gaze_corr_*` (inclusive negativos e variantes `_closed` ponderadas por `blink`).

## 5. Shaders e materiais

| Aspecto | Avaliação |
|---|---|
| Shaders customizados | **Possível** — `RenderPipeline.Builder.withVertexShader/withFragmentShader(Identifier)` + `RenderSetup` + `RenderType.create` (VERIFIED existência/acessibilidade). Precisam funcionar em GLSL 330 e no backend Vulkan |
| Normais em espaço de câmera | No vértice: `normalize(mat3(ModelViewMat) * Normal)` — INFERRED; validar no PoC com um shader que pinte a normal |
| Matcap | `uv = n_view.xy * 0.5 + 0.5`; amostrar sampler do matcap |
| Matcap split (fuzzy) | 2–3 samplers ou atlas: difuso × lightmap + detalhe + highlight neutro atenuado pela luz |
| sRGB/linear | O Minecraft trabalha com texturas e framebuffer sem conversão linear explícita (INFERRED). Matcaps autorados em sRGB devem ser amostrados como estão, sem dupla conversão |
| Uniforms / cor dinâmica | Cor via atributo `Color` do vértice (`setColor`) — zero uniforms novos; ou `ColorModulator` |
| Texturas compartilhadas | Uma textura por matcap, compartilhada entre instâncias |
| Lightmap (block/sky) | Manter `sample_lightmap(Sampler2, UV2)` e multiplicar no final, como `entity.fsh` faz; luz obtida por `LightCoordsUtil.getLightCoords(level, pos)` |
| Escuro / subaquático / fog | Reaproveitar `fog.glsl` (`apply_fog`) e o lightmap → coerente em cavernas, noite e água |
| Iris / OptiFine / Sodium | **UNKNOWN para 26.4** (nenhum no projeto). Risco: shaderpacks substituem shaders vanilla e podem ignorar/quebrar pipelines próprios |
| Fallback | Modo "básico": RenderType vanilla `entityCutout`/`entitySolid` com textura branca e cor por vértice (matcap "assado" por vértice ou cor sólida) |

## 6. Animação e estados: eventos que já existem e os que faltam

Hoje **nenhum** estado visual existe (NOT IMPLEMENTED). Sinais disponíveis:

| Estado alvo | Sinal existente? | Fonte | O que falta |
|---|---|---|---|
| **spawn / despawn** | Sim | eventos `world.opened` / `world.closed` | — |
| **idle / hover / follow / rotação** | — (procedural) | tempo + `LocalPlayer` | Implementar no cliente |
| **listening** | Parcial | `VoiceInput.recording` (campo `private volatile`, `VoiceInput.java:42`) | Getter ou evento (mudança pequena) |
| **transcribing** | Parcial | overlay "Transcrevendo..." (`VoiceInput.java:118`) | Getter/evento |
| **mensagem recebida (texto/voz)** | Sim | `player.message` (`source`, `player`, `host`) | — |
| **thinking** | Não explícito | Inferível: entre `player.message` e a primeira ação aceita/resultado | Evento de aceitação (`Actions.submit` não publica nada) ou heurística |
| **executing** | Parcial | `action.result` chega só no fim; aceitação não gera evento | Publicar `action.accepted` (opcional) |
| **speaking** (início) | Parcial | `action.result` com `type:"say"`, `ok:true`, `result.tts:"queued"` | — |
| **speaking** (fim) | **Não** | `Speech` não sinaliza término | Callback/evento no fim de `Speech.speak` (mudança pequena). Alternativa: estimar duração pelo texto (~7–9 s por 50–60 chars, README:335) |
| **success / error** | Sim | `action.result.ok` (+ `error` code) | — |
| **sleeping** | Não | — | Inferível por `surroundings.time_of_day`/inatividade |
| **olhar para alvo** | Sim | coordenadas em `action.result.result` (place/break/move), `surroundings.entities`, jogador que falou | — |
| **sincronização com áudio (lip-sync)** | **Não** | TTS é processo externo sem visemas | Fora de escopo; amplitude genérica por tempo estimado |
| **Dot específico** | Sim | `action.result.dot` (id do Dot) | `player.message` não tem Dot alvo (vai para todos) |

Prioridade de animação sugerida (PROPOSED): `error/success` (one-shot) > `speaking` > `executing` > `listening` > `thinking` > `idle`. Interpolação por `partialTick` no extract; durações e loops definidos nos clipes do GLB ou procedurais.

## 7. Requisitos do Modular Avatar Engine vs. código atual

| Requisito | Compatibilidade conceitual | Observação |
|---|---|---|
| Componentes independentes (Body, Eyes, Expression, Eyewear, Accessory, Color, Material) | Alta | Não há nada a substituir; um `AvatarAppearance` resolve componentes → assets |
| Catálogo 11×8×6×9×10×2 | Alta | Composição dinâmica evita pré-compor 95 040 combinações |
| Malhas runtime otimizadas | Alta | Emissão por frame com ~6 k tris é viável (estimativa) |
| Rig semântico + componentes rígidos | Alta | Sem skinning: simples de implementar |
| Morph targets faciais + corretivos | Média | Exige blending em CPU |
| Contratos JSON por corpo, anchors, keepouts, clearance, gaze tables | Alta | Dados lidos pelo loader; keepouts/clearance são validações de build de assets |
| Matcap / matcap split | Média | Pipeline próprio; risco com shaderpacks |
| Fur shells | Baixa/média | Muitos triângulos + translucidez (OIT) por frame; manter opcional/LOD |
| ~4 k tris/corpo, ~6 k/avatar, 5–8 draw calls | Plausível | Não medido; draw calls dependem de quantos RenderTypes distintos e do agrupamento do Minecraft |

## 8. Orçamento de tela e LOD (ver Q14)

Tamanho em pixels de um objeto de altura `h` blocos a `d` blocos, FOV vertical 70° (padrão), 1080p: `px ≈ 771 · h / d`. Para `h = 1` (diâmetro do corpo com escala 1): **128 px a 6 blocos, 64 px a 12, 32 px a 24**. (Cálculo, não medição.)

## 9. Procedimento seguro para medir o custo (PROPOSED)

1. Mundo descartável em `runClient`, seed fixa, posição/câmera fixas, render distance fixa, VSync off, mesma janela.
2. Baseline sem avatar: FPS médio/1% low por 60 s, `-Xmx` fixo; anotar backend (OpenGL e Vulkan separadamente).
3. Cenários: 1, 4, 16 avatares; com e sem morphs; com e sem fur; smooth vs fuzzy.
4. Medir: tempo de CPU de extract+submit (nanoTime em torno do código do avatar), alocações (JFR `jdk.ObjectAllocationSample`), GC, FPS. Opcional: RenderDoc para draw calls.
5. Critério: regressão aceitável definida pelo Felipe (ex.: < 5% de FPS com 1 avatar).

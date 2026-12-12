# Contrato de integração com o renderer do mod — RASCUNHO v0

Data: 2026-12-08 · Revisão: r1 · Status: **rascunho para discussão com o dev do mod** (nada aqui está acordado)

Objetivo: definir **o que o pipeline de assets entrega** e **o que o renderer precisa suportar** para exibir malhas orgânicas com a qualidade aprovada.

## 1. Perguntas que o dev precisa responder (bloqueantes)

| # | Pergunta | Por que importa |
|---|---|---|
| Q1 | Versão do Minecraft e loader (Fabric / NeoForge / ambos)? | APIs de render (`RenderType`, core shaders, VBO) mudam entre versões |
| Q2 | O renderer pode desenhar malhas trianguladas arbitrárias (não cuboides)? Via `VertexConsumer` por frame ou VBO cacheado? | Define budget de polígonos |
| Q3 | Aceita shader customizado (core shader / RenderType próprio)? | Matcap (Tier A) vs shading vanilla (Tier B) |
| Q4 | Compatibilidade exigida com Iris/OptiFine shaderpacks? | Shaders customizados costumam quebrar com shaderpacks |
| Q5 | Formato preferido: GLB, OBJ, ou JSON próprio? Usa alguma lib (ex.: loaders glTF da comunidade)? | Exportador |
| Q6 | Quantos companions simultâneos visíveis (alvo)? | Budget total |
| Q7 | Tamanho do companion no mundo (diâmetro em blocos)? | Escala de runtime, legibilidade dos olhos |
| Q8 | Animação: o mod aplica clipes por bone + camadas procedurais? | Formato dos clipes |

## 2. O que entregamos (proposta)

```
exports/
  models/
    body_sphere.glb            # 1 malha por componente, sem skinning, normais suaves, UV0
    eyes_oval.glb              # nós eye_left / eye_right (+ variantes de expressão)
    acc_headphones.glb
    acc_headphones@body_bunny.glb   # variante específica quando necessária
  attachment-profiles/
    body_sphere.json           # anchors (pos/rot/scale), overrides, restrições
  animations/
    common/idle.json, blink.json, ...   # TRS por bone semântico
  textures/
    matcap_smooth.png, matcap_fuzzy.png, fur_detail.png   # compartilhadas
  catalog.json                 # cópia do catalog/catalog.json
```

### Convenções de dados
- glTF 2.0 binário (GLB), Y-up, frente do personagem = **+Z**, 1 unidade = 1 bloco.
- Origem do arquivo de corpo = centro do corpo (pivot do bone `body`).
- Cores: **não** estão nas texturas. O mod aplica `tint` (sRGB do catálogo → linear se o shader for linear).
- Materiais no GLB servem apenas de metadado (`mat_smooth` / `mat_fuzzy`); o shading real é do renderer.
- Nenhuma malha usa skinning: só transformações rígidas por bone + escala (ver ADR-0002).

### Rig semântico (nomes estáveis, contrato público)
```
root                 (origem da entidade, chão)
└─ hover             (altura do centro do corpo; bob procedural)
   └─ body_motion    (inclinações, squash/stretch)
      └─ body        (malha do corpo)
         ├─ face
         │  ├─ eye_left / eye_right   (malhas dos olhos; gaze = rotação em torno do centro do corpo)
         │  └─ glasses_anchor
         ├─ head_anchor   (chapéus, coroa, antena, headphones)
         ├─ left_anchor / right_anchor   (side_tuft, detalhes laterais)
         ├─ bottom_anchor (bow_tie)
         └─ secondary_motion   (molas leves em acessórios)
```

## 3. Requisitos do renderer (proposta)

| Requisito | Tier A (recomendado) | Tier B (fallback vanilla) |
|---|---|---|
| Geometria | malha triangulada arbitrária, normais por vértice | igual |
| Shading | matcap em view-space × tint × lightmap (block/sky light) | `entity_solid`/`entity_cutout` com normais suaves + AO baked |
| Fuzzy | matcap fuzzy + detail map + fur shells (alpha cutout) | textura baked de pelo, sem borda felpuda |
| Olhos | malhas separadas, cor sólida | igual |
| Hierarquia | árvore de transformações por bone | igual |
| Translucidez | evitar (só cutout) | evitar |

## 4. Budgets iniciais (provisórios — medir no PoC)

| Item | LOD0 | LOD1 (distante) |
|---|---|---|
| Corpo | ≤ 3.000 tris | ≤ 800 tris |
| Olhos (par, por variante) | ≤ 300 tris | ≤ 100 tris |
| Óculos / acessório | ≤ 1.500 tris | ≤ 400 tris |
| Total por companion | ≤ 6.000 tris | ≤ 1.500 tris |
| Texturas | 3 compartilhadas, ≤ 512² cada | idem |

Medidas reais só após o PoC (Q2/Q6).

## 5. Prova de conceito mínima (proposta para o dev)

1. Carregar `body_sphere.glb` + `eyes_oval.glb` (entregues após Phase 1).
2. Renderizar como entidade flutuante com a hierarquia de bones e o idle procedural.
3. Comparar Tier A (matcap) vs Tier B (vanilla) sob: dia, noite, tocha, caverna; com e sem Iris.
4. 10 entidades simultâneas: medir frame time.
5. Capturas de tela no mesmo ângulo dos renders de comparação → voltam para o pipeline para validação.

Critério: a esfera dentro do Minecraft deve ser reconhecível como o mesmo personagem do render aprovado (silhueta, olhos, cor, maciez do shading).

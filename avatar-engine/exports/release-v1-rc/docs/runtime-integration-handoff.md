# DOTOPIA — Handoff de integração de runtime (para o Felipe)

Data: 2026-12-12 · Revisão: r7.1 (**V1 Release Candidate aprovado pelo Breno, §19 — comece por aqui**; r7.1 = coroa do sapo reposicionada); r6 (Fase 4 · Task 01 — estilos de olho Round, Dot e Vertical Pupil, §18; r5 = Fase 3 · Task 04 — Batch III + correção do rosto runtime do sapo + coleção de 11 corpos, §17; r4 = Fase 3 · T03, cópia selada no review package da T03; r3 = Fase 3 · T02, cópia selada no review package da T02; r2 = Fase 3 · T01; r1 = Fase 2 · T02) · Status: **EXPERIMENTAL — nada aqui está validado no Minecraft**

> **Leia primeiro.** Os GLBs descritos aqui foram exportados pelo Blender e **reimportados no Blender** com
> sucesso (geometria, morphs e clipes conferidos). Isso prova que os arquivos são glTF consistentes. **Não prova
> compatibilidade com o Minecraft**, com o renderer do mod, com loaders glTF da comunidade nem com shaderpacks
> (Iris/OptiFine). Essa validação só existe depois de uma prova de conceito no mod. O repositório do mod não
> foi tocado.

Este documento descreve o que o pipeline de assets entrega para o **sistema universal de companions**: um corpo,
um rosto, acessórios, um material e uma cor, compostos por contrato. Nenhuma composição é um personagem oficial;
`preset_pixie` é só uma composição de teste de integração (um preset do catálogo).

Legenda: **[fato]** verificado no pipeline · **[hipótese]** · **[proposta]** (precisa de acordo).

---

## 1. Estrutura dos GLBs

Pasta: `exports/experimental/phase-03/` (r2; índice em `exports.json`, gerado; nunca editar à mão). A pasta `phase-02/` fica como entregue na T02 (olhos anteriores ao lift adaptativo e ao olhar por deslizamento — **não usar** para integração nova). Arquivos dos corpos novos: §14.

| Arquivo | Conteúdo | Morph targets | Clipes |
|---|---|---|---|
| `body_bunny.experimental.glb` | `body_bunny_rt` | `ear_left_sway`, `ear_right_sway` | idle, showcase |
| `body_sphere.experimental.glb` | `body_sphere_rt` | — | idle, showcase |
| `face_oval_relaxed__bunny.experimental.glb` | `eyes_oval_{left,right}_rt`, `expr_relaxed_closed_{left,right}_rt` | olhos: `blink`, `hide` · traço: `relax_mid`, `relax_line`, `relax_vanish` | gaze, blink, relax_in, relax_out, showcase |
| `face_oval_relaxed__sphere.experimental.glb` | idem, ajustado à esfera | idem | idem |
| `acc_headphones__bunny.experimental.glb` | `acc_headphones_frame__bunny_rt`, `…cushion_{left,right}__bunny_rt` | — | — |
| `acc_headphones__sphere.experimental.glb` | idem para a esfera | — | — |
| `preset_pixie.experimental.glb` | composição completa (bunny + rosto + fones), sem shells | todos acima | todos |
| `avatar_bunny_purple_smooth_hp.experimental.glb` | composição completa (outra cor/material) | todos | todos |
| `avatar_sphere_coral_smooth.experimental.glb` | esfera + rosto | rosto | todos |
| `preset_pixie_shells.experimental.glb` | + 6 fur shells **opcionais** | shells herdam o sway | todos |

[fato] Cada arquivo carrega o **rig semântico completo (14 bones como nós)**, mesmo quando contém só uma peça,
para que a peça mantenha o bone pai. Não há skinning: cada malha é filha rígida de um nó (ADR-0002).

[proposta] O mod carrega **componentes** (corpo, rosto, acessório) e compõe em runtime pelos nomes de bones; os
GLBs de composição completa existem para teste visual e comparação.

## 2. Coordenadas, unidades e escala

- [fato] glTF: **Y para cima, frente do personagem = +Z**, 1 unidade = **1 m = 1 bloco**. Lado `_left`/`_right` =
  ponto de vista **do personagem** (esquerda do personagem = +X).
- [fato] Origem do nó `root` = origem da entidade (chão). Bone `hover` a **0,75** acima do chão (centro do corpo).
- [fato] Fonte normalizada: corpo com raio **R = 0,5** (diâmetro 1 bloco). Contratos e malhas usam esse R.
- [proposta] **Escala de runtime** (tamanho do companion no mundo) é decisão do mod: aplicar escala uniforme no
  nó `root`. Tudo (anchors, acessórios, clearances) escala junto. Pergunta aberta Q7.

## 3. Rig

```
root                 origem da entidade (chão)
└─ hover             centro do corpo; bob procedural
   └─ body_motion    inclinação / squash
      └─ body        malha do corpo
         ├─ face
         │  ├─ eyes_gaze          pivô do olhar (rotação yaw ±12°, pitch ±8°)
         │  │  ├─ eye_left        olho + traço esquerdos
         │  │  └─ eye_right       olho + traço direitos
         │  └─ glasses_anchor
         ├─ head_anchor          chapéus, coroa, antena, fones
         ├─ left_anchor / right_anchor
         ├─ bottom_anchor
         └─ secondary_motion
```

- [fato] Nomes estáveis (contrato público). Posições de todos os anchors vêm do **contrato do corpo** (§6).
- [fato, r2 — muda o contrato do olhar para TODOS os corpos] O olhar é aplicado nos nós **`eye_left` / `eye_right`**
  por uma **tabela de transformações rígidas** por olho (grade yaw × pitch, 7 × 5, no contrato:
  `slots.eyes.gaze_table`, eixos glTF, `transform_t_xyz_q_xyzw`); `eyes_gaze` fica em repouso (pivô legado, mantido
  por compatibilidade). Cada entrada leva o olho para a posição deslocada **sobre a superfície** daquele corpo
  (deslizamento), em vez de girar em torno de um pivô — rotação em pivô só acompanha uma esfera. Na esfera e no bunny
  o resultado coincide com a r1 (desvio 0 mm). O mod interpola a tabela de forma bilinear (rotação re-ortonormalizada
  ou slerp) **ou** simplesmente toca o clipe `gaze` / `showcase`, que já traz os nós amostrados.
- [fato] Folga facial (olhos e traço) ≥ 0,6 mm em todos os estados combinados verificados (caminhos de morph ×
  grade de olhar × pontos médios), por lift adaptativo controlado por vértice. A r1 tinha 0,05–0,10 mm (Q11).

## 4. Morphs e expressões (contrato `dotopia.expressions`)

Pesos por estado (iguais para todo corpo):

| Estado | blink | hide | relax_mid | relax_line | relax_vanish |
|---|---|---|---|---|---|
| `expr_neutral` | 0 | 0 | 0 | 1 | 1 |
| `expr_blink` | 1 | 0 | 0 | 1 | 1 |
| `expr_relaxed_closed` | 1 | 1 | 0 | 0 | 0 |

- **Olhos:** `blink` fecha o olho até uma linha (7 % da altura); `hide` leva o olho a **largura/altura zero no
  centro** (sem afundar). **Traço** (olho fechado relaxado): `relax_line` colapsa o traço sobre a linha do olho
  fechado; `relax_mid` é a forma intermediária; `relax_vanish` leva o traço a largura zero.
- [fato] **Todos os estados e caminhos lineares ficam sobre a superfície** do corpo de runtime (lift 1,8 mm olho /
  2,4 mm traço; nenhum vértice abaixo da superfície em nenhum frame do showcase, verificado em 360 frames).
- **Transição `relax_in`** (21 frames a 30 fps; `relax_out` = inversão temporal):

| frames | o que acontece |
|---|---|
| 0–5 | olho pisca e fecha (`blink` 0→1) |
| 5–7 | traço aparece **sobre a linha do olho fechado** (`relax_vanish` 1→0, mesma forma, cobertura 106 %) |
| 7–9 | olho fechado some por baixo do traço (`hide` 0→1), invisível porque o traço o cobre |
| 9–15 | traço sai da linha para a forma intermediária (`relax_line` 1→0 e `relax_mid` 0→1 juntos) |
| 15–21 | forma intermediária → curva relaxada final (`relax_mid` 1→0) |

- [fato] O traço é posicionado em relação ao olho de cada corpo e escalado pelo espaçamento dos olhos
  (bunny 1,0; esfera 0,58), para não se fundir entre os olhos. Isso já vem resolvido nos GLBs.
- **Regra:** o renderer deve aplicar morphs **lineares** (glTF padrão) e **não** reordenar o desenho entre olho e
  traço; o traço fica 0,6 mm acima do olho, então a ordem vem da geometria (sem z-fighting nos testes).
- Por que mudou (T01 → T02): o T01 escondia peças afundando-as no corpo; em transições isso fragmentava o traço em
  ângulos rasantes. O novo esquema nunca afunda; troca de visibilidade acontece em estados de forma idêntica.

## 5. Animação, blending e sincronia

- [fato] Clipes por **nós** (TRS do rig): `idle` (4 s, loop), `gaze`, `showcase` (12 s, loop exato: frame 361 =
  frame 1). Clipes por **morph** (pesos): `blink`, `relax_in`, `relax_out`, `showcase` (rosto e orelhas).
- [fato] Orelhas do bunny: `ear_*_sway` com peso ≤ 0,44 (≈ 3,5°), fora de fase; acessórios são verificados contra
  essas extremidades.
- [proposta] Camadas no mod: (1) bob/idle procedural em `hover`/`body_motion`; (2) olhar em `eyes_gaze`;
  (3) morphs do rosto; (4) sway secundário. Camadas são independentes (canais diferentes) e podem somar.
- [proposta] Um piscar durante `relaxed` deve ser ignorado (olho já fechado); `relax_in` deve começar de
  `expr_neutral`.

## 6. Contratos de attachment (por corpo)

Arquivos: `source/bodies/contracts/body_<shape>.contract.json` · schema:
`schemas/body-attachment-contract.schema.json` · versão `1.0.0-experimental` (validado: 2/2 contratos).

- **anchors** (posição, normal, tangente) em espaço do bone `body`, eixos glTF.
- **slots** por categoria: `eyes`, `expression`, `eyewear` (ponte + têmporas), `headwear` (coroa, silhuetas
  frontal/lateral, keepouts), `headphones` (ajuste por forma), `neck_front` (laço/gravata), `side_left/right`,
  `top`. Cada slot tem `fit_mode`: `transform` (só posiciona), `transform_plus_temple_fit`, ou `shape_fit`
  (o acessório é **gerado para aquele corpo**; ex.: `acc_headphones__bunny` ≠ `…__sphere`).
- **keepouts**: volumes proibidos (elipsoides das orelhas do bunny).
- **secondary_motion**: morphs e faixa de peso que os acessórios devem tolerar.
- **clearance_rules**: folga mínima padrão 2 mm; interseção proibida; checada em repouso e em toda combinação de
  extremos do movimento secundário, contra a **malha de runtime**.

[fato] O pipeline roda esse check a cada composição (`compose_dotopia.py` falha se houver colisão).
[proposta] O mod **não precisa** recalcular clearance: só composições aprovadas pelo pipeline são exportadas.

## 7. Materiais e shader (requisitos)

Cores não estão nas texturas: o mod passa a cor do catálogo (sRGB hex → linear). Todo cálculo em **linear**;
saída sem tone mapping (view transform Standard), como o Minecraft.

### 7.1 `mat_smooth` (aprovado na Fase 1, inalterado)
`cor = matcap_smooth_golden(n_view) × lin(swatch)`

### 7.2 `mat_fuzzy` — runtime padrão (T02: "matcap split")
```
uv_mc  = normalize(n_view).xy * 0.5 + 0.5          // normal em espaço de câmera
D      = srgb_to_linear(matcap_fuzzy_diffuse(uv_mc))
S      = srgb_to_linear(matcap_fuzzy_highlight(uv_mc))
detail = 1 + 0.12 * (2 * tex_fuzzy_detail(uv0) - 1) // textura cinza, Non-Color, tile 0,5 m (UV0)
albedo = 0.84 * lin(swatch)
cor    = D * albedo * detail + S * 0.12             // highlight NÃO multiplicado pela cor
```
- [fato] Grão de alta frequência −75 % vs T01; volume arredondado ↑; mesma função para as 6 cores testadas.
- O termo `S` é constante em relação à cor: em cores escuras o brilho relativo fica um pouco maior (efeito
  físico esperado; correlação de sombreamento entre cores ≥ 0,976).

### 7.3 Acessórios escuros (mesma técnica, sem detalhe)
`cor = D_acc * lin(cor_do_acessório) + S_acc * spec_level`, com `matcap_accessory_{diffuse,highlight}.png`,
`spec_level` 0,30 (acetinado: moldura) / 0,13 (fosco: almofadas). Cores próprias do acessório
(`#141418`, `#1E1E23`), independentes do corpo. Highlight dessaturado (cinza neutro) → preto lê como plástico.

### 7.4 Extras nos GLBs
Materiais exportados são substitutos PBR (baseColor/roughness/sheen). Cada material leva extras
`dotopia_runtime_material`, `dotopia_runtime_shader` (`matcap` | `matcap_split`), `dotopia_runtime_spec_level`,
`dotopia_runtime_textures`.

### 7.5 Iluminação do mundo
[proposta] multiplicar a cor final pelo lightmap do Minecraft (block/sky light) — **não testado**. Matcap não
reage a luzes locais; é a escolha para leitura consistente. Pergunta aberta Q3/Q4.

## 8. Texturas

| Arquivo | Uso | Tamanho | Espaço |
|---|---|---|---|
| `source/materials/matcap_smooth_golden.png` | mat_smooth | 512² | sRGB |
| `source/materials/matcap_fuzzy_diffuse.png` | mat_fuzzy D | 512² | sRGB |
| `source/materials/matcap_fuzzy_highlight.png` | mat_fuzzy S | 512² | sRGB |
| `source/materials/matcap_accessory_diffuse.png` | acessórios D | 512² | sRGB |
| `source/materials/matcap_accessory_highlight.png` | acessórios S | 512² | sRGB |
| `source/materials/textures/tex_fuzzy_detail.png` | detalhe fuzzy (UV0, tileável) | 512² | Non-Color |
| `source/materials/textures/tex_fur_shell.png` | só fur shells (opcional) | 512² | Non-Color |
| `source/materials/matcap_fuzzy.png` | legado (shells) | 512² | sRGB |

[proposta] Copiar para `exports/textures/` quando o formato for aprovado (ainda não feito, por regra do projeto).

## 9. Processo de composição

1. Escolher `body_<shape>` + rosto (`face_oval_relaxed__<shape>`) + acessórios compatíveis (`…__<shape>`) +
   material (`mat_smooth` | `mat_fuzzy`) + cor do catálogo.
2. Instanciar o rig do corpo; parentear cada malha ao bone indicado pelo contrato (rosto → `eye_left/right`,
   fones → `head_anchor`).
3. Aplicar estado de expressão (§4) e clipes (§5).
4. Shader conforme §7, com a cor do catálogo.

[fato] Todas as 7 composições de validação seguem exatamente esse processo no pipeline (mesmos componentes,
só mudam corpo/material/cor/acessório).

## 10. Budgets de triângulos (medidos, runtime)

| Peça | Tris | Budget proposto |
|---|---|---|
| `body_sphere_rt` | 2.700 | ≤ 4.000 |
| `body_bunny_rt` | 3.706 | ≤ 4.000 |
| olho (cada) | 96 | ≤ 128 |
| traço (cada) | 120 | ≤ 160 |
| fones: moldura / almofada (cada) | 900 / 260 | ≤ 1.000 / ≤ 300 |
| **Total** esfera + rosto | **3.132** | ≤ 6.000 |
| **Total** bunny + rosto + fones | **5.558** | ≤ 6.000 |
| fur shells (opcional) | +6 × 3.706 = +22.236 | fora do orçamento padrão |

Sem LOD ainda. [proposta] LOD1 ~25 % quando o PoC medir custo real (Q2/Q6).

## 11. Fur shells (OPCIONAL)

[fato] Experimento congelado: 6 cascas até 12 mm, alpha test com `tex_fur_shell.png`, máscara que remove pelo sobre
olhos/traço/almofadas. **Não é o padrão**: custa 6 draw calls e ~6× os triângulos do corpo, exige alpha test e
ordem de desenho estável. Suporte no renderer do Minecraft **não verificado**.

## 12. Perguntas abertas (bloqueiam a integração)

| # | Pergunta |
|---|---|
| Q1 | Versão do Minecraft e loader (Fabric / NeoForge)? |
| Q2 | Malha arbitrária por VBO cacheado ou `VertexConsumer` por frame? (define orçamento real) |
| Q3 | Shader customizado permitido (core shader / RenderType próprio) para o matcap split? |
| Q4 | Compatibilidade obrigatória com Iris/OptiFine? |
| Q5 | Loader glTF: biblioteca existente ou próprio? Suporta morph targets e clipes de morph? |
| Q6 | Quantos companions visíveis ao mesmo tempo (alvo)? |
| Q7 | Tamanho do companion no mundo (diâmetro em blocos)? |
| Q8 | Animação: clipes por nó + camadas procedurais no mod? Interpolação linear de morphs? |
| Q9 | Lightmap do Minecraft multiplicando o matcap: aceitável visualmente? (precisa de captura in-game) |
| Q10 | Composição em runtime (componentes) ou GLB pré-composto por jogador? |
| Q11 | O renderer pode aplicar polygon offset / depth bias nas malhas do rosto? (r2: folga mínima subiu para 0,6 mm — suficiente até ~14 blocos com buffer de 24 bits e near 0,05 [hipótese, estimativa]; bias continua recomendado para distâncias maiores) |
| Q12 | (r2) O loader consegue tocar animação de nó em `eye_left/right` (translação + rotação) junto com morphs dos mesmos olhos? |
| Q13 | (r3) O loader aceita **pesos de morph negativos** (−1 a 1)? Os corretivos de olhar usam pesos com sinal (§15). Se não aceitar, o pipeline exporta cada morph em par (+/−) — dobra o número de morphs corretivos |
| Q14 | (r3) Em que tamanho na tela o companion costuma aparecer, e o renderer usa anti-aliasing (MSAA/FXAA)? Sem AA, a linha do olho fechado some em alguns quadros abaixo de ~128 px (§15.4) |

## 13. Prova de conceito sugerida

1. Carregar `body_sphere` + `face_oval_relaxed__sphere`; aplicar `mat_smooth` com uma cor do catálogo.
2. Repetir com `body_bunny` + rosto + `acc_headphones__bunny`, `mat_fuzzy` (matcap split).
3. Tocar `showcase` (12 s): conferir olhar, piscar, `relax_in/out`, sway das orelhas.
4. Capturas de frente, 3/4 e rasante, de dia e de noite → voltam para o pipeline comparar com os renders B.

Critério: dentro do Minecraft, a composição deve ser reconhecível como a mesma do render (silhueta, olhos,
cor, maciez do sombreamento), sem fragmentação do rosto nas transições.

## 14. Fase 3 · Batch I — corpos novos (r2, EXPERIMENTAL, aguardando aprovação)

IDs (idênticos ao catálogo): `body_capsule` (família `sdf_body`), `body_rounded_triangle` e `body_flower`
(família `radial_body`). Nenhum exige lógica de renderer específica: o mod lê o contrato e a tabela de olhar,
iguais para todos os corpos.

| Corpo | Contrato | Tris runtime | Olhar (yaw / pitch, rolagem) | Copo dos fones | Restrições no contrato |
|---|---|---|---|---|---|
| cápsula | `source/bodies/contracts/body_capsule.contract.json` | 3.690 | ±4° / ±3°, 0 | 5° | `gaze_limits_reduced`, `gaze_residual_float`, `headphones_cup_tilt` |
| triângulo | `source/bodies/contracts/body_rounded_triangle.contract.json` | 2.786 (T01; **3.784 desde a T02**, ver §17.6) | ±4° / ±3°, 0 | 30° | `gaze_limits_reduced`, `gaze_residual_float`, `headphones_cup_tilt` |
| flor | `source/bodies/contracts/body_flower.contract.json` | 3.496 | ±6° / ±4°, 2,8 | 0° | `gaze_limits_reduced` |

GLBs em `exports/experimental/phase-03/`:
- `body_<k>.glb`, `face_oval_relaxed__<k>.glb`, `acc_headphones__<k>.glb`;
- composições completas: `avatar_capsule_teal_smooth_hp`, `avatar_triangle_coral_smooth_hp`,
  `avatar_flower_purple_smooth_hp`;
- composições com rosto relaxed: `avatar_capsule_magenta_fuzzy_relaxed`, `avatar_triangle_blue_fuzzy_relaxed`,
  `avatar_flower_pink_fuzzy_relaxed`.

Requisitos para o loader:
- **Olhar:** `gaze_mode: "surface_table"`. O contrato traz `gaze_table`, com transformação por olho em grade
  7 × 5 de (yaw, pitch). O mod interpola (bilinear) e aplica nos nós `eye_left` / `eye_right`, ou toca o clipe `gaze`
  já amostrado. O bone `eyes_gaze` fica em repouso. Clamp nos `limits_deg` do contrato (Q12).
- **Folga facial:** ≥ 0,6 mm em todos os estados; depende de buffer de profundidade de 24 bits e near plane ~0,05
  (Q11).
- **Fones:** a peça já vem posicionada por corpo (`acc_headphones__<k>`); `cup_tilt_deg` é informativo.
- **Orçamento:** avatar com fones ≤ 5.542 tris; 8 draw calls com fones, 5 sem.

## 15. Fase 3 · Task 02 — morphs corretivos de olhar (r3, EXPERIMENTAL, prova de conceito no triângulo)

**Por quê.** Num corpo não esférico, deslizar o olho como peça rígida (tabela do §14) deixa uma borda do olho
flutuando ou entrando no corpo. Na T01 isso obrigou a limitar o olhar do triângulo a ±4° / ±3°. A T02 acrescenta
**morphs corretivos**: pequenas deformações do olho que o encostam na superfície em cada direção do olhar.
Nada de projeção na superfície em tempo real: o renderer só mistura morphs (opção B aprovada).

**Quem tem.** Só `body_rounded_triangle` nesta revisão (`gaze_mode: "surface_slide+corrective_morphs"`).
Os outros corpos continuam `surface_table` sem corretivos: o mod trata os dois casos com o mesmo código
(corpo sem corretivos = lista vazia).

### 15.1 Morphs (por malha)
Cada malha de rosto do triângulo (`eyes_oval_<lado>`, `expr_relaxed_closed_<lado>`, fonte e `_rt`) tem 8 morphs
a mais:

| Morph | Usado quando |
|---|---|
| `gaze_corr_0` … `gaze_corr_3` | olho aberto / traço em arco |
| `gaze_corr_0_closed` … `gaze_corr_3_closed` | olho fechado (piscada) / traço na linha fechada |

São uma base comum (PCA) para os dois olhos do mesmo lado. O `_closed` é o mesmo corretivo ajustado à geometria
fechada (sem ele, piscar olhando para o lado penetrava o corpo: −0,63 mm medido na iteração 1).

### 15.2 Lógica de acionamento (o mod implementa)
O contrato traz, por olho, em `slots.eyes.gaze_correctives.eye_<lado>`:
- `yaw_deg` (9 valores) e `pitch_deg` (7 valores): a mesma grade da `gaze_table`;
- `weights[yaw][pitch][i]`: 4 pesos por nó, **com sinal**, em [−1, 1], zero no repouso.

A cada quadro, para o olhar (yaw, pitch) já limitado aos `limits_deg`:
1. `w_i` = interpolação **bilinear** de `weights` (igual à da `gaze_table`).
2. `c = clamp(blink + relax_line + relax_vanish + 0.5 · relax_mid, 0, 1)`, com os pesos atuais das expressões.
3. Peso de `gaze_corr_i` = `w_i · (1 − c)`; peso de `gaze_corr_i_closed` = `w_i · c`.
4. Aplicar os mesmos 8 pesos ao olho e ao traço do mesmo lado (`per_mesh`).

Tudo é linear: os morphs somam com `blink`, `hide` e `relax_*` sem ordem especial. Os GLBs também trazem o clipe
`gaze` e o `showcase` com os corretivos já amostrados, para quem tocar clipes prontos.

### 15.3 O que foi medido (fato, Blender; nada medido no Minecraft)
Validação densa: grade 25 × 17 de direções dentro dos limites (fora dos nós), piscada em 9 passos e transições do traço.

| Métrica (triângulo, ±8° / ±6°) | Sem corretivos | Com corretivos | Alvo |
|---|---|---|---|
| folga mínima (todas as peças e estados) | — | 0,620 mm | ≥ 0,6 mm ✅ |
| flutuação máx., olho fonte | 1,89 mm | 0,55 mm | ≤ 1 mm ✅ |
| flutuação máx., olho runtime | 2,75 mm | 1,46 mm | ≤ 1 mm ❌ |
| flutuação máx., traço fonte / runtime | 3,03 / 3,65 mm | 0,70 / 1,41 mm | (sem alvo) |
| distorção máx. de aresta | — | 2,2 % | — |

Na T01 o triângulo tinha olhar ±4° / ±3°; a T02 dobra a amplitude. O alvo de 1 mm **não** é atingido no olho
runtime: a malha runtime é low-poly, e no repouso o olho já flutua ~0,7 mm por causa do lift adaptativo sobre as
facetas. Isso também acontece na esfera aprovada (olho runtime 1,36 mm, sem corretivos).

**Outras mudanças do triângulo na T02:** corpo suavizado (contorno convexo; desvio ≤ 2,3 mm; IoU com a referência
0,958 → 0,958). Malha runtime do corpo passou de 2.786 para 3.784 tris. Avatar com fones: 5.636 tris
(orçamento provisório OK).

### 15.4 Tamanhos pequenos (renderer)
Teste a 32, 64 e 128 px de altura do corpo: com anti-aliasing o rosto se mantém visível, separado e estável.
Sem AA (1 amostra por pixel), a linha fechada da transição relaxed (≈ 1 mm de espessura) fica abaixo de um
pixel e some em alguns quadros. Nenhuma geometria fina resolve isso sem mudar a identidade do rosto.
[proposta] AA no renderer, ou um LOD de rosto para tamanhos pequenos (Q14).

### 15.5 Requisitos para o loader (resumo)
- morph targets com **peso negativo** (Q13). **Correção r4:** contagem real conferida no GLB do triângulo
  (`avatar_triangle_coral_smooth_hp`): malha do olho = **10** morphs (`blink`, `hide` + 8 corretivos), malha do traço
  relaxed = **11** (`relax_mid`, `relax_line`, `relax_vanish` + 8 corretivos). A r3 dizia "8 + 7", o que estava errado;
- interpolação bilinear da tabela de pesos (a mesma da tabela de transformações);
- folga ≥ 0,6 mm continua dependendo de buffer de profundidade de 24 bits (Q11).



## 16. Fase 3 · Task 03 — Batch II e consolidação facial (r4, EXPERIMENTAL, aguardando aprovação)

Nada aqui foi testado no Minecraft. Tudo abaixo foi medido no Blender (validação densa e GLB reimportado).

### 16.1 Corpos novos
IDs do catálogo: `body_frog` (família `sdf_body`, `kind: blob_union`), `body_heart` e `body_butterfly`
(família `radial_body`, `kind: radial_table`). Mesmo código de renderer que os outros corpos: contrato + tabelas.

| Corpo | Tris runtime | Olhar (yaw / pitch) | Morphs olho / traço | Restrições no contrato |
|---|---|---|---|---|
| sapo | 3.960 (malha espelhada) | ±6° / ±4° | 11 / 11 | `gaze_limits_reduced`, `headphones_cup_tilt`, `eyewear_bridge_spans_gap` |
| coração | 3.552 | ±10° / ±7° | 11 / 11 | `gaze_limits_reduced`, `headphones_cup_tilt` |
| borboleta | 3.778 | ±8° / ±6° | 11 / 11 | `gaze_limits_reduced`, `headphones_cup_tilt` |

- Sapo: não há superfície entre os olhos na altura dos olhos (entalhe entre as protuberâncias). O
  `glasses_anchor` fica no ponto mais à frente dos olhos e a ponte dos óculos atravessa o vão
  (`eyewear_bridge_spans_gap`). Os fones têm a banda 0,12 R mais alta, para passar por cima das protuberâncias.
  Isso é calculado pelo ajuste genérico (verificação na largura toda da banda), sem nada específico do sapo.
- GLBs em `exports/experimental/phase-03-task-03/`: `body_<k>`, `face_oval_relaxed__<k>`,
  `acc_headphones__<k>`, `avatar_frog_lime_smooth_hp`, `avatar_heart_pink_smooth_hp`,
  `avatar_butterfly_blue_smooth_hp` e as versões relaxed (`*_fuzzy_relaxed`).

### 16.2 Modos de olhar por corpo (r4)
| Corpo | `gaze_mode` | Limites | `blink_bulge` |
|---|---|---|---|
| esfera, bunny | `surface_slide` | ±12° / ±8°, rolagem 2,8°/° | não |
| cápsula | `surface_slide+corrective_morphs` | ±12° / ±8° (era ±4° / ±3°) | sim |
| flor | `surface_slide+corrective_morphs` | ±8° / ±6° (era ±6° / ±4°) | não |
| triângulo | `surface_slide+corrective_morphs` | ±8° / ±6° (T02, inalterado) | não |
| sapo, coração, borboleta | `surface_slide+corrective_morphs` | ver §16.1 | sim |

Morphs por malha de olho: 2 (`blink`, `hide`) sem corretivos; 10 com corretivos; **11** com corretivos +
`blink_bulge`. Traço: 3 sem corretivos, 11 com. Os pesos dos corretivos vão de **−1 a +1** em todos os corpos com
corretivos (Q13).

### 16.3 Novo morph `blink_bulge` (opcional por corpo)
- Peso = `4 · blink · (1 − blink)`, calculado pelo renderer a partir do peso atual de `blink` (1 na meia
  piscada, 0 com o olho aberto ou fechado). Os clipes do GLB (`blink`, `relax_in`, `relax_out`, `showcase`) já
  trazem os valores amostrados a cada quadro.
- Por quê: a piscada linear é uma corda. Num relevo muito curvo, a meia piscada afunda no corpo (sapo: ~2,6 mm).
- O contrato indica quem tem: `slots.eyes.blink_bulge`. Corpo sem esse campo = peso sempre 0.
- Soma com os corretivos sem ordem especial (tudo linear). O acoplamento `c` dos corretivos (§15.2) não muda.

### 16.4 O que foi medido (validação densa 25 × 17 direções; fato, Blender)
Objetivo estrito: olho ≤ 1 mm acima do lift nominal. Teto provisório de produção (revisão da T02): fonte ≤ 1 mm,
runtime ≤ 1,5 mm, com folga positiva. Os dois são reportados separadamente; ver relatório T03 §7.

| Corpo | Flutuação olho fonte / runtime (mm) | Folga mínima (mm) |
|---|---|---|
| esfera | 0,47 / 1,37 | 0,647 |
| bunny | 0,54 / 1,49 | 0,607 |
| cápsula | 0,07 / 0,42 | 0,659 |
| flor | 0,50 / 0,79 | 0,650 |
| triângulo | 0,55 / 1,37 | 0,620 |
| sapo | 0,31 / **2,53** | 0,582 |
| coração | 0,65 / 1,20 | 0,606 |
| borboleta | 0,75 / 1,42 | 0,648 |

- **Sapo, olho runtime: falha aberta.** Flutua 2,53 mm, acima do teto provisório de 1,5 mm. Não depende do
  olhar: com ±3°/±2° ainda dá 1,72 mm. Vem das facetas da malha runtime sobre a protuberância pequena. Com o lift
  medido só nos vértices, o centro de alguns triângulos penetrava 0,062 mm; o lift também nos centroides
  (`lift_centroids`, só no sapo) resolve isso (folga 0,582 mm na grade densa), mas aumenta a flutuação. A regressão
  facial acusa 1 quadro (269, vista rasante) com uma linha de 1 px na ponta do olho durante `relax_out`.
  [proposta] Malha runtime com densidade adaptativa nas protuberâncias, ou LOD facial.
- Tamanhos pequenos e AA: ver §15.4. A Q14 continua aberta. LOD facial = requisito de integração (Fases 5/6).

### 16.5 Orçamento (runtime, avatar com fones)
Sapo ≈ 5,8 mil tris, coração ≈ 5,4 mil, borboleta ≈ 5,6 mil (≤ 6.000). São 8 malhas / 8 draw calls com fones e
5 sem. Valores exatos por malha: relatório T03 §5.

### 16.6 Perguntas abertas
Q1–Q14 continuam abertas. Q13 (peso negativo) e Q14 (AA / tamanho na tela) ficam mais importantes: os 6 corpos
não esféricos usam corretivos com sinal, e 4 usam `blink_bulge`.

## 17. Fase 3 · Task 04 — Batch III, rosto runtime do sapo e coleção de 11 corpos (r5, EXPERIMENTAL, aguardando aprovação)

Nada aqui foi testado no Minecraft. Tudo foi medido no Blender (validação densa, GLB reimportado, contagem lida dos
GLBs exportados). Os 11 corpos usam o mesmo código de renderer: contrato + tabela de olhar + morphs.

### 17.1 Corpos novos
IDs do catálogo: `body_rosette`, `body_rounded_polygon`, `body_rounded_diamond` (família `radial_body`,
`kind: radial_table`; silhueta gerada por construção suave, ver ADR-0001 · T04).

| Corpo | Tris runtime | Olhar (yaw / pitch) | Morphs olho / traço | Restrições no contrato |
|---|---|---|---|---|
| roseta | 3.774 | ±12° / ±8° | 11 / 11 | `gaze_limits_reduced`, `headphones_cup_tilt` |
| polígono arredondado | 3.560 | ±12° / ±8° | 11 / 11 | `gaze_limits_reduced` |
| losango arredondado | 3.864 (malha espelhada) | ±12° / ±8° | 11 / 11 | `gaze_limits_reduced`, `headphones_cup_tilt` |

GLBs em `exports/experimental/phase-03-task-04/`: `body_<k>`, `face_oval_relaxed__<k>`, `acc_headphones__<k>`,
`avatar_rosette_teal_smooth_hp`, `avatar_polygon_yellow_smooth_hp`, `avatar_diamond_magenta_smooth_hp` e as versões
relaxed (`*_fuzzy_relaxed`). Todos com `gaze_mode: surface_slide+corrective_morphs` e `blink_bulge` (§16.3).

### 17.2 Sapo — rosto runtime (muda o GLB do corpo)
- `body_frog_rt`: **4.432 tris** (era 3.960). Refino local sob os olhos; a malha fonte é a mesma (hash).
- Olho runtime: flutuação 2,53 → **0,95 mm**; folga mínima 0,651 mm; sem penetração no interior dos triângulos.
  Olhar mantido em ±6° / ±4°. Regressão facial (quadro 269, 2 configurações) passa.
- Nada muda no contrato do loader. O mod só precisa trocar o GLB.

### 17.3 Orçamento (runtime, lido dos GLBs)
| Corpo | corpo | avatar sem fones | avatar com fones |
|---|---|---|---|
| esfera | 2.700 | 3.132 | 4.552 |
| bunny | 3.706 | 4.138 | 5.558 |
| cápsula | 3.690 | 4.122 | 5.542 |
| triângulo | 3.784 | 4.216 | 5.636 |
| flor | 3.496 | 3.928 | 5.348 |
| sapo | **4.432** | 4.864 | **6.282** (exceção) |
| coração | 3.552 | 3.984 | 5.404 |
| borboleta | 3.778 | 4.210 | 5.630 |
| roseta | 3.774 | 4.206 | 5.626 |
| polígono | 3.560 | 3.992 | 5.410 |
| losango | 3.864 | 4.296 | 5.716 |

Rosto = 2 olhos (96 cada) + 2 traços (120 cada) = 432. Fones = 900 + 2 × 260 = 1.420. **Exceção registrada:** o sapo
passa do orçamento nominal do corpo (4.000; concedido 4.500) e do avatar com fones (~6.000) por causa do refino
sob os olhos. São 8 malhas / 8 draw calls com fones, 5 sem.

### 17.4 O que foi medido (validação densa 25 × 17; fato, Blender)
| Corpo | Flutuação olho fonte / runtime (mm) | Folga mínima (mm) |
|---|---|---|
| roseta | 0,41 / 0,91 | 0,664 |
| polígono | 0,55 / 0,86 | 0,609 |
| losango | 0,35 / **1,04** | 0,611 |
| sapo | 0,37 / 0,95 | 0,651 |

Coleção inteira: fonte ≤ 1 mm em 11/11; runtime ≤ 1 mm (estrito) em 5/11; runtime ≤ 1,5 mm (provisório) em 11/11;
folga ≥ 0,6 mm em 11/11. Tabela completa: `previews/phase-03-task-04/validation/collection_inventory.md`.

### 17.5 Requisitos de integração (documentação; nada implementado no mod)
1. **Interpolação bilinear** da tabela de olhar (transformações e pesos dos corretivos) entre os 4 cantos da célula.
   A validação mostrou que outra interpolação (média de 2 cantos na diagonal) pode tirar até 0,05 mm de folga
   (losango: 0,563 mm contra 0,610 mm bilinear).
2. **Pesos negativos** nos morph targets (Q13) e o morph `blink_bulge` (§16.3) em todos os corpos novos.
3. Buffer de profundidade de 24 bits e near plane ~0,05 para a folga ≥ 0,6 mm (Q11).
4. **AA ou LOD facial** abaixo de ~64 px por corpo (Q14). Sem AA, o rosto falha em 32/64 px em todos os corpos
   testados, inclusive a esfera.
5. Tolerar um corpo acima do orçamento nominal (sapo, §17.3) ou pedir LOD.

### 17.6 Correção da r4 / r2
A §14 (r2) e o relatório T03 (§5, histórico, não editado) davam **2.786** tris para o runtime do triângulo. Esse era o
valor da T01. Desde a T02 (triângulo suavizado) o GLB tem **3.784** tris: conferido nos GLBs da T02, T03 e T04.

### 17.7 Perguntas abertas
Q1–Q14 continuam abertas. Q11, Q13 e Q14 são pré-requisito para os 9 corpos não esféricos.

## 18. Fase 4 · Task 01 — estilos de olho modulares, Batch I (r6, EXPERIMENTAL, aguardando aprovação)

Nada aqui foi testado no Minecraft. Tudo foi medido no Blender (validação densa, GLB exportado e reimportado).
Nenhum estilo tem aprovação artística.

### 18.1 O que muda para o loader
- **Estilos por metadados.** IDs do catálogo: `eyes_round`, `eyes_dot`, `eyes_vertical_pupil` (o `eyes_oval` continua).
  O mesmo código de renderer serve para todos: olho = malha que desliza na superfície pela tabela de olhar do corpo
  (`gaze_table_gltf`), com os morphs de expressão do contrato `dotopia.expressions`. Nenhum ramo por estilo ou por corpo.
- **Olhos de 2 tons (Round, Vertical Pupil):** uma malha por olho com 2 materiais (esclera, pupila) → no glTF,
  **2 primitivas** no mesmo mesh, mesmos morph targets. A pupila **não** se move dentro da esclera.
- **Dot:** 1 tom, 1 primitiva, igual ao oval em estrutura.
- **Limites de olhar por estilo:** cada combinação corpo × estilo tem os seus (o Round reduz para ±3° / ±2° em
  borboleta, coração e triângulo). Os limites e a tabela vêm no GLB/JSON de cada combinação; o mod não deve assumir os
  limites do corpo.
- **Corretivos half (novo morph):** em corpos com corretivos, os olhos de estilo ganham `gaze_corr_i_half` além de
  `gaze_corr_i` e `gaze_corr_i_closed`. Peso `w_i·4c(1−c)` (`docs/specifications/gaze-interpolation-contract.md`,
  item 7). Olhos sem essas chaves ignoram a regra.

GLBs em `exports/experimental/phase-04-task-01/` (66): `eyes_<estilo>__<corpo>_<cor>_smooth` (33 avatares) e
`face_<estilo>_relaxed__<corpo>` (33 rostos). Manifesto: `exports.json`.

### 18.2 Orçamento (runtime, lido dos GLBs)
| Peça | Tris | Primitivas |
|---|---|---|
| olho Round / VP (24×6) | 264 | 2 |
| olho Dot (32×2) | 96 | 1 |
| traço relaxado | 120 | 1 |
| rosto Round / VP (2 olhos + 2 traços) | **768** | 6 |
| rosto Dot | 432 | 4 |

| Corpo | avatar Round / VP | avatar Dot |
|---|---|---|
| esfera | 3.468 | 3.132 |
| bunny | 4.474 | 4.138 |
| cápsula | 4.458 | 4.122 |
| triângulo | 4.552 | 4.216 |
| flor | 4.264 | 3.928 |
| sapo | **5.200** | 4.864 |
| coração | 4.320 | 3.984 |
| borboleta | 4.546 | 4.210 |
| roseta | 4.542 | 4.206 |
| polígono | 4.328 | 3.992 |
| losango | 4.632 | 4.296 |

Com fones, somar 1.420. Morphs por olho: 3 sem corretivos (`blink`, `hide`, `blink_bulge`), 15 com corretivos
(+4 abertos, +4 fechados, +4 half). GLB de 131 KB a 558 KB.

### 18.3 O que foi medido (fato, Blender)
- `validate_avatar --eye-styles all --glb`: 1110 / 1146. **Nenhuma penetração** em nenhum estado das 33 combinações.
- Folga de centroide abaixo do alvo de 0,6 mm em 17 combinações (0,336–0,565 mm).
- Flutuação runtime ≤ 1 mm em 15/33; ≤ 1,5 mm em 26/33. Coração Round fonte 2,06 mm.
- GLB igual ao Blender (Hausdorff ≤ 3e-7 m) e reimportação OK nas 33.
- Tamanhos pequenos (amostra de 16 combinações): 12/16 sem falha AA; falhas só a 32 px.
- **Defeito aberto:** no estado fechado/relaxado, a esclera colapsada aparece em pontos claros dentro da linha escura
  (z-fighting coplanar). Correção proposta, não aplicada: recuar a esclera colapsada ~0,1 mm para trás da linha.

### 18.4 Requisitos de integração (documentação; nada implementado no mod)
1. Tudo da §17.5 continua valendo (interpolação bilinear, pesos negativos, profundidade de 24 bits, AA/LOD facial).
2. Suportar **2 primitivas** por mesh de olho com os mesmos morph targets.
3. Aplicar `gaze_corr_i_half` com o peso do item 7 do contrato, quando presente.
4. Ler os limites de olhar **por combinação**, não por corpo.

### 18.5 Perguntas abertas
Q1–Q14 continuam abertas. Nova: Q15 — o mod aceita 6 primitivas no rosto (2 tons) ou precisa de atlas/1 material?

---

## 19. V1 — Release Candidate (r7, 2026-12-12) · **comece por aqui**

Esta seção substitui, para o V1, a leitura das §14–§18 (que continuam como histórico técnico). Nada foi testado no
Minecraft. Tudo abaixo foi medido no Blender (GLB exportado **e reimportado**). O repositório do mod não foi tocado.

### 19.1 Escopo V1 (catálogo `release_v1`)
| Dimensão | IDs | Qtde |
|---|---|---|
| Corpo | `body_sphere`, `body_bunny`, `body_capsule`, `body_rounded_triangle`, `body_flower`, `body_frog`, `body_heart`, `body_butterfly`, `body_rosette`, `body_rounded_polygon`, `body_rounded_diamond` | 11 |
| Cor | `color_*` do catálogo (sRGB hex) | 10 |
| Olhos | `eyes_oval`, `eyes_dot` | 2 |
| Material | `mat_smooth` (padrão e fallback), `mat_fuzzy` | 2 |
| Acessório | `acc_none`, `acc_headphones`, `acc_crown`, `acc_bow_tie` | 4 |
| Expressão | `expr_neutral`, `expr_relaxed_closed` (+ piscar, olhar) | — |

11 × 10 × 2 × 2 × 4 = **1.760** combinações, todas montadas em runtime a partir de **22 + 33 + 11 componentes**.
Nada é pré-gerado por jogador. Fora do V1 (não carregar): Round, Vertical Pupil, Winged, Starry, Ringed,
Half-lidded, eyewear, outros acessórios.

### 19.2 Pasta de entrega: `exports/release-v1-rc/`
```
RELEASE_MANIFEST.json            todos os arquivos: id, sha256, origem (pacote selado de onde veio)
catalog/   catalog.json (completo, com release v1|post_v1) · catalog.v1.json (só V1)
           companion-config.v1.schema.json · default-companion-config.v1.json
models/bodies/body_<corpo>.glb
models/faces/eyes_oval/face_oval__<corpo>.glb      models/faces/eyes_dot/face_dot__<corpo>.glb
models/accessories/<acc>/<acc>__<corpo>.glb        acc_headphones | acc_crown | acc_bow_tie
samples/v1_mix__*.glb            8 avatares completos de teste (não são presets oficiais)
contracts/bodies/body_<corpo>.contract.json · expressions.v1.json · face_fitting.v1.json
contracts/accessories/acc_crown.attachment.json · acc_bow_tie.attachment.json
materials/materials.v1.json (+ params) · textures/*.png · docs/runtime-integration-handoff.md
```
`<corpo>` = sufixo do ID (`rounded_triangle`, não `triangle`). Os GLBs de corpo, rostos e fones são **cópias byte a
byte** dos pacotes selados da Fase 3 · T04 e Fase 4 · T01 (sha256 no manifesto).

### 19.3 Coordenadas, escala, rig (sem mudança)
- glTF **Y para cima, frente +Z**, 1 unidade = 1 m = 1 bloco; origem `root` = chão; `hover` a 0,75; corpo R = 0,5.
  Escala no mundo = escala uniforme no `root` (decisão do mod, Q7).
- Todo GLB traz o **rig completo (14 nós)**; cada malha é filha rígida de um nó (sem skinning):
  corpo → `body`; olhos/traços → `eye_left` / `eye_right`; fones e **coroa** → `head_anchor`; **gravata** → `body`.
- Os acessórios já vêm **posicionados para aquele corpo** (transformação aplicada na malha). Basta parentear ao nó
  indicado; não aplicar offset extra.

### 19.4 Composição em runtime (algoritmo)
```
cfg = validar(config, companion-config.v1.schema.json)          // IDs fora do V1 -> fallback (19.8)
k   = cfg.body[5:]                                               // "body_heart" -> "heart"
rig = carregar("models/bodies/body_"+k+".glb")                   // corpo + 14 nós + clipes idle/showcase
face= carregar("models/faces/"+cfg.eyes+"/face_"+cfg.eyes[5:]+"__"+k+".glb")   // eyes_oval -> face_oval__k
acc = cfg.accessory == "acc_none" ? nada : carregar("models/accessories/"+acc+"/"+acc+"__"+k+".glb")
para cada malha m de face/acc: anexar ao nó de mesmo nome do pai em `rig` (nós têm nomes estáveis)
material do corpo  = cfg.material com a cor cfg.color (19.6); rosto e acessórios = materiais próprios
expressão          = pesos de expressions.v1.json; olhar limitado por face_fitting.v1.json
```

### 19.5 Morphs, piscar, relaxado, olhar
- Olhos: `blink`, `hide` (+ `blink_bulge` e `gaze_corr_*` em alguns corpos; aplicar se existirem, ignorar se não).
  Traços: `relax_mid`, `relax_line`, `relax_vanish`. Pesos por estado em `contracts/expressions.v1.json` (= §4).
- `expr_neutral`: blink 0, hide 0, relax_line 1, relax_vanish 1. `expr_relaxed_closed`: blink 1, hide 1, traços 0.
  Piscar: `blink` 0→1→0 (clipe `blink`); ignorar piscar quando relaxado. Transições `relax_in`/`relax_out` (21 quadros a 30 fps).
- Olhar: tabela por olho no contrato do corpo (`slots.eyes.gaze_table`, §3) **ou** tocar o clipe `gaze`.
  Limites por corpo **e** estilo em `contracts/face_fitting.v1.json` (ex.: coração ±10°/±7°, sapo ±6°/±4°);
  o Dot pode ter limites diferentes do Oval no mesmo corpo. Corretivos: regra do §15 / §18.1.

### 19.6 Materiais, cores, texturas
- Cor do corpo = `colors[id].srgb` → linear no shader. Texturas não carregam cor.
- `mat_smooth`: matcap (`textures/matcap_smooth_golden.png`) × cor. **Fallback universal** (shader indisponível,
  Fuzzy desativado, erro de textura).
- `mat_fuzzy`: matcap split + `tex_fuzzy_detail` (UV0) (§7.2). Fur shells: opcionais, fora do escopo mínimo.
- Acessórios: matcap split de acessório (§7.3), **cor própria fixa** (sem customização no V1):
  fones `#2A2A30` acetinado / `#1E1E23` fosco; **coroa `#E8B33F` polido** (spec_level 0,45, roughness 0,3);
  **gravata `#141418` acetinado** (0,30). Tabela em `materials/materials.v1.json`; extras `dotopia_runtime_*` nos GLBs.

### 19.7 Coroa e gravata (novos)
- **Um desenho canônico** por acessório; por corpo muda só a transformação (posição, rotação, escala uniforme),
  já aplicada na malha do GLB `…__<corpo>` e registrada em `contracts/accessories/<acc>.attachment.json`
  (`transform_gltf_body_space`: translação, quatérnio xyzw, escala; espaço do nó `body`).
- Coroa: aro + 5 pontas com bolinhas; assento no topo do corpo (o aro pode afundar até 8 mm no topo, como um chapéu
  sobre superfície macia; pontas e parte alta nunca encostam); bunny: entre/à frente das orelhas, fora dos keepouts;
  **sapo (r7.1): sobre a protuberância do olho esquerdo do personagem, inclinada ~18° para fora (assimetria
  intencional), 7,8 mm acima do olho em todos os estados (Oval e Dot, aberto/piscar/relaxado)**.
  Tris runtime: 1.100. Gravata: 2 asas arredondadas + nó; frente-baixo do corpo (slot `neck_front`, 25 % mais
  baixo), folga ≥ 1,5 mm do corpo de referência. Tris runtime: 700.
- Escalas por corpo: coroa: esfera 1,0 · bunny 0,62 · cápsula 0,62 · triângulo 0,7 · flor 0,7 · sapo 0,55 (protuberância) · coração 0,78 · borboleta 0,85 · roseta 0,48 · polígono 0,85 · losango 0,7 (escala 1,0 = 0,38 m de largura); gravata: 1,0 em todos (0,34 m de largura); altura do slot 1,25 × `neck_front` em 10 corpos, 1,12 na borboleta (o ponto mais baixo cai no entalhe entre as asas).

### 19.8 Config, padrão e fallbacks
- Schema `catalog/companion-config.v1.schema.json`: `body`, `color`, `eyes`, `material`, `accessory` (obrigatórios),
  `expression` (opcional, padrão `expr_neutral`), `name` (opcional, ≤ 32).
- Padrão (`default-companion-config.v1.json`): esfera, branco, Oval, Smooth, sem acessório, neutro.
- Fallbacks: material desconhecido/indisponível → `mat_smooth`; olho fora do V1 → `eyes_oval`; acessório fora do V1
  ou arquivo ausente → `acc_none`; corpo desconhecido → `body_sphere`; cor desconhecida → `color_white`.

### 19.9 Orçamento (tris runtime, lidos dos GLBs reimportados)
| Corpo | corpo | rosto (Oval ou Dot) | fones | coroa | gravata | pior avatar |
|---|---|---|---|---|---|---|
| esfera | 2.700 | 432 | 1.420 | 1.100 | 700 | 4.552 |
| bunny | 3.706 | 432 | 1.420 | 1.100 | 700 | 5.558 |
| cápsula | 3.690 | 432 | 1.420 | 1.100 | 700 | 5.542 |
| triângulo | 3.784 | 432 | 1.420 | 1.100 | 700 | 5.636 |
| flor | 3.496 | 432 | 1.420 | 1.100 | 700 | 5.348 |
| sapo | 4.432 | 432 | 1.418 | 1.100 | 700 | **6.282** |
| coração | 3.552 | 432 | 1.420 | 1.100 | 700 | 5.404 |
| borboleta | 3.778 | 432 | 1.420 | 1.100 | 700 | 5.630 |
| roseta | 3.774 | 432 | 1.420 | 1.100 | 700 | 5.626 |
| polígono | 3.560 | 432 | 1.418 | 1.100 | 700 | 5.410 |
| losango | 3.864 | 432 | 1.420 | 1.100 | 700 | 5.716 |

Pior avatar = corpo + rosto + fones (o acessório mais pesado). Fur shells (opcionais) não incluídos.

### 19.10 QA do RC (fato, Blender) e limitações
`scripts/validate/qa_release_v1.py` (reimporta cada GLB da pasta de entrega, em pose de repouso):
- **74/74 GLBs** importam, com malhas finitas, rig de 14 nós, extras de material `dotopia_runtime_*`; rostos com
  `blink`/`hide` + `relax_*`; bunny com `ear_*_sway`.
- **33/33 composições** corpo × acessório (11 × fones/coroa/gravata), medidas contra a malha de runtime reimportada:
  fones folga 2,2–3,1 mm; gravata 1,5–2,5 mm; coroa: aro assentado 6,0–8,3 mm dentro do topo (regra de assento,
  pontas sem contato); distância acessório ↔ olhos (Oval e Dot) ≥ 69 mm.
- Catálogo: todos os IDs V1 têm arquivo; texturas referenciadas existem; config padrão válida no schema.
- Gerador (`acc_v1.py`, fonte SDF + malha de runtime): coroa 11/11, gravata 11/11; malhas canônicas fechadas
  (0 arestas não manifold).

**Limitações conhecidas (não bloqueiam o RC):** coroa pequena no bunny (0,62, à frente das
orelhas) e na roseta (0,48, topo ondulado); coroa fora do centro e inclinada no coração, borboleta e losango (assenta
num lóbulo/canto); o aro da coroa penetra até ~8 mm no topo (intencional, pode aparecer em vista rasante); a gravata
no Fuzzy fica parcialmente coberta pelo pelo em 3/4; sem verificação de clearance com o movimento secundário das
orelhas para a coroa (só pose de repouso + keepouts); falhas numéricas antigas dos rostos continuam (§17–§18:
folga de centroide, flutuação estrita 1 mm, AA 32 px, continuidade 13,8° do sapo).

**Não verificado:** nada no Minecraft (loader, morphs, clipes, shader matcap, lightmap, Iris/OptiFine, desempenho,
tamanho na tela). As perguntas Q1–Q15 (§12, §18.5) continuam abertas.

### 19.11 Prova de conceito mínima sugerida
1. `body_sphere` + `face_oval__sphere` + `mat_smooth` + `color_white` (config padrão).
2. `body_heart` + `face_dot__heart` + `acc_crown__heart` + `mat_fuzzy` + `color_coral`.
3. `body_frog` + `face_oval__frog` + `acc_bow_tie__frog`; trocar acessório em runtime (none → fones → coroa → gravata).
4. Tocar `showcase`/`blink`/`relax_in`; conferir com `samples/v1_mix__*.glb` e as folhas do RC.

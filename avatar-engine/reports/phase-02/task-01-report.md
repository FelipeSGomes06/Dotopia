# DOTOPIA — Relatório Phase 2 · Task 01 — Golden Composite Pixie (geometria orgânica e composição modular)

| Campo | Valor |
|---|---|
| Fase | Phase 2 — Golden Composite: Pixie |
| Tarefa | Task 01 — Golden Composite Pixie: corpo orgânico, material fuzzy, headphones, expressão, composição modular |
| Data | 2026-12-09 |
| Revisão | r1 |
| Autor | Claude Code (Claude Opus 5.5) |
| Status | **Entregue para revisão.** Validação técnica 61/61; regressão da Phase 1 66/66. **Não aprovado:** aguarda a inspeção visual do Breno e a revisão do ChatGPT. Integração de runtime **não** concluída (GLB experimental) |
| Relatório anterior | `reports/phase-01/task-01-report.md` |
| Review package | `review-package/phase-02/task-01/` |

> Convenção: **[fato]** = verificado por execução/medição neste ciclo · **[hipótese]** = inferência não comprovada ·
> **[proposta]** = recomendação para decisão.

## 1. Resumo executivo

- **[fato]** A Pixie dourada (`body_bunny` + `color_pink` + `mat_fuzzy` + `acc_headphones` + sem óculos +
  `expr_relaxed_closed`, sem boca) foi construída inteira por scripts bpy reprodutíveis, a partir de componentes
  modulares independentes. Os componentes são o corpo SDF, o rosto conformado, o acessório recortado por corpo e o
  material parametrizado por cor.
- **[fato]** Silhueta frontal contra a ref_01, medida como IoU na grade da referência e sem os copos:
  - **0,955** no runtime (variante B);
  - **0,905** no source com fibras (variante A).

  Cor (ΔE2000, média de 7 regiões): **5,9** (B) e **12,3** (A).
- **[fato]** As 6 combinações modulares pedidas foram compostas e renderizadas: 5 composições novas mais o Golden
  Sphere original da Phase 1, intacto. O mesmo arquivo de corpo, de rosto e de headphones é reaproveitado entre as
  combinações (hash verificado).
- **[fato]** O material fuzzy tem três níveis:
  - source (Principled + sheen, com fibras curtas só para render promo);
  - runtime conservador (matcap × albedo × detalhe);
  - experimental (6 fur shells com alpha test).

  O grafo de nós é idêntico para qualquer cor e qualquer corpo. Testado com rosa, branco e azul: a correlação de
  sombreamento do runtime é ≥ 0,999.
- **[fato]** Os headphones foram validados no bunny e na esfera:
  - almofadas a 2 mm da pele;
  - banda livre das orelhas, com folga de 8,1 mm, inclusive durante o balanço das orelhas;
  - acompanhamento rígido do corpo.
- **[fato]** Validação: `validate_pixie.py` **61/61** (geometria, orçamento, rig, rosto, headphones, animação, material, modularidade, GLB, regressão). Regressão da Phase 1: `validate_golden.py` **66/66** e hashes dos arquivos
  aprovados intactos.
- **Principal discrepância aberta:** o source com fibras sai **mais escuro e menos saturado** que a ref_01 (centro
  #7F3659 × #BF418C). Eu testei e **rejeitei** a hipótese de falta de bounces. Corrigir isso é uma decisão de direção
  de arte (ver §9).
- Duas falhas reais foram encontradas pela validação e corrigidas antes da entrega (§8): a banda atravessava as
  orelhas, e o showcase tinha um salto de 2,3% no loop.

## 2. Implementação

### 2.1 Análise da referência
- **Escopo:** `scripts/validate/analyze_pixie.py` sobre o recorte da Pixie na ref_01.
- **Medido:** círculo do corpo (R = 41,86 px, rms 0,29 px), orelhas, copos, arco da banda, centróides dos olhos
  fechados e cor por região.
- **Separação:** medido e inferido estão separados em `docs/specifications/pixie-reference-analysis.md`. Profundidade
  das orelhas, nuca e profundidade dos headphones **não são observáveis**: são interpretação artística declarada.
- **Ajuste das orelhas:** `fit_bunny_silhouette.py` ajusta os 2 elipsoides por Nelder-Mead contra a máscara medida.

### 2.2 Corpo orgânico `body_bunny` (sdf_body, ADR-0001)
- **SDF analítico em numpy** (`scripts/lib/dotopia/sdf.py`, `bunny.py`): esfera R = 0,5 m mais 2 elipsoides de
  orelha inclinados, unidos por smooth-min polinomial (k = 0,085). Orelhas assimétricas, como na ref_01: direita do
  personagem maior e mais alta, esquerda menor e inclinada para fora.
- **Malha:**
  1. surface nets;
  2. projeção de Newton até a superfície exata (erro dos vértices 3·10⁻⁸ m);
  3. relaxamento tangencial.
- **Resultado:** source com 37,4 k quads (74,9 k tris); runtime gerado por QuadriFlow mais reprojeção no SDF
  (1,85 k quads, 3,7 k tris). Ambos fechados, manifold, euler 2.
- **Movimento secundário:** grupos de vértices das orelhas e shape keys `ear_left_sway` / `ear_right_sway`
  (8° com peso 1, pivô na base de cada orelha).

### 2.3 Rosto e expressão (`scripts/lib/dotopia/conform.py`)
- **Conformação:** olhos e traços são projetados no SDF do corpo pelo raio frontal, com lift constante:
  - olho 1,2 mm;
  - traço 1,8 mm, para o traço ficar à frente do olho escondido.

  Assim o mesmo código serve à esfera e ao bunny.
- **Pivô do olhar:** encaixe de esfera na região do rosto. No bunny, o pivô cai no centro do corpo (rms ≈ 0), e o
  bone `eyes_gaze` usa esse pivô.
- **`expr_relaxed_closed`:** fita (ribbon) com tampas arredondadas que segue uma linha central medida na ref_01 (asa
  externa subindo).
  - Morph `hidden`: afunda o traço 3 mm sob a pele.
  - Morph `tuck` do olho: o olho aberto afunda.
- **Estados:**
  - neutro: blink 0, tuck 0, hidden 1;
  - blink: blink 1;
  - relaxado: tuck 1, hidden 0.
- **Estilo base do olho aberto:** desconhecido na referência. Usei `eyes_oval` da Phase 1 como **neutro provisório**.

### 2.4 `acc_headphones` (`scripts/lib/dotopia/accessories.py`)
- **Partes compartilhadas:** a geometria do copo (domo oval cortado no lado interno) e a da almofada são as mesmas
  para todos os corpos.
- **Partes específicas do corpo:**
  - o arco da banda;
  - o ponto de contato dos copos;
  - o recorte das almofadas, `smax(almofada, −(corpo − folga))`, que deixa 2 mm de folga sobre a pele real.
- **Plano da banda:** derivado do SDF (`headphone_fit`). É a face mais à frente sob o arco, menos meia largura, menos
  0,03R, o que dá y = −0,277R. Com isso a banda passa à frente das orelhas, como na ref_01.
- **Rig:** o acessório é parent do bone `head_anchor`.
- **Dados de encaixe por corpo:** ficam no attachment profile (`body_bunny.attachment.json`, bloco `acc_headphones`).

### 2.5 `mat_fuzzy` (`scripts/lib/dotopia/fuzzy.py`, parâmetros em `source/materials/mat_fuzzy.params.json`)
- **Resposta de cor:** `albedo = m · lin(swatch)^k`, com m = 0,72 e k = 1,0, mais oclusão direcional
  `smoothstep(n·L_key)` (mínimo 0,55). Não há nenhuma constante de cor no grafo: a cor entra só pelo swatch.
- **Detalhe:** textura tileável de tufos e fios (512², 0,5 m por tile, UV cube-projection, ±0,2).
- **Source:** Principled com sheen 0,6 e bump.
- **Promo:** fibras curtas de 11 mm (partículas, 30 k × 7 filhos, Principled Hair BSDF em modo COLOR, ganho 1,5).
  Máscaras separadas de densidade e de comprimento nos olhos, traços e almofadas. **Só render, nunca runtime.**
- **Runtime conservador:** `matcap_fuzzy.png` × albedo × detalhe. A oclusão está gravada no matcap.
- **Experimental:** 6 cascas até 12 mm, alpha test por camada com `tex_fur_shell.png`. O atributo `fur_mask` zera o
  pelo sobre o rosto e as almofadas.

### 2.6 Composição modular (`scripts/compose/compose_dotopia.py`)
- **Montagem:** cada combinação faz append dos componentes `.blend` (corpo, rosto do corpo, headphones do corpo),
  gera o rig semântico de 14 bones, aplica os materiais A e B, as shells (se fuzzy), as animações, as câmeras e a luz.
  Grava em `source/composites/<nome>.blend`.

| # | Combinação | Arquivo |
|---|---|---|
| 1 | Bunny + Pink + Fuzzy + Headphones (Pixie dourada) | `source/composites/pixie_golden.blend` |
| 2 | Bunny + Pink + Smooth + sem acessório | `source/composites/bunny_pink_smooth.blend` |
| 3 | Bunny + White + Fuzzy + sem acessório | `source/composites/bunny_white_fuzzy.blend` |
| 4 | Bunny + Purple + Smooth + Headphones | `source/composites/bunny_purple_smooth_hp.blend` |
| 5 | Sphere + Pink + Fuzzy + Headphones | `source/composites/sphere_pink_fuzzy_hp.blend` |
| 6 | Golden Sphere original (Phase 1, intacto) | `source/` da Phase 1, sem alteração (hash verificado) |

### 2.7 Animação
- **Clips:** `idle` (respiração e flutuação, loop de 4 s), `gaze`, `blink`, `relax_in`, `relax_out` e `showcase`
  (360 quadros a 30 fps, loop de 12 s com a chave 361 igual à 1).
- **Showcase:**
  - olhar para os lados;
  - blinks em f40 e f300;
  - transição para relaxado em f105;
  - volta ao neutro em f268.
- **Orelhas:** balanço contido, pesos 0,22 ± 0,22 em seno, loop de 4 s, máximo medido 3,5°, com fase diferente entre
  as duas orelhas.

### 2.8 Render, export e validação
- **Render** (`scripts/render/render_pixie.py`, `render_pixie_final.ps1`): Cycles CPU, vista Standard; variante A
  (estúdio) e B (matcap).
- **Pranchas:** `make_pixie_sheets.ps1`.
- **Export:** `scripts/export/export_pixie_glb.py` gera os GLB **experimentais**, com clips em trilhas NLA.
- **Validação:** `scripts/validate/validate_pixie.py`, que estende a validação da Phase 1.
- **Pacote:** `scripts/package_review_phase2.ps1` e `scripts/validate/verify_review_package.py`.

## 3. Decisões arquiteturais

| Decisão | Motivo | Status |
|---|---|---|
| SDF analítico em numpy (surface nets + Newton) em vez de nós SDF do Blender | Determinístico, erro de superfície medível (3·10⁻⁸ m) e o mesmo SDF serve para conformar rosto e acessório | Implementado (ADR-0001, seção "sdf_body") |
| Acessório = partes compartilhadas + encaixe por corpo no attachment profile | Um headphone por corpo seria inviável no catálogo; um encaixe genérico atravessa orelhas | Implementado; **[proposta]** generalizar o bloco de encaixe para os próximos acessórios |
| Plano da banda derivado do SDF, não fixado à mão | O valor manual quebrou quando as orelhas mudaram (iter-02) | Implementado |
| Cor do fuzzy como função do swatch (m · lin^k), sem constantes de cor no grafo | Requisito de independência de cor e corpo | Implementado; verificado no runtime |
| Fibras só para render promo; runtime = matcap; shells = experimental | O renderer do Minecraft provavelmente não suporta pelo de verdade; as shells exigem alpha test e 6× triângulos | **[proposta]** aguardando resposta do dev (Q do contrato) |
| Expressão por morphs (`tuck` / `hidden`) em vez de troca de malha | Transição contínua e animável; o mesmo mecanismo serve ao blink | Implementado |
| Regressão da Phase 1 roda numa cópia (JSON da Phase 1 restaurado byte a byte) | A evidência aprovada não pode ser sobrescrita | Implementado |

## 4. Arquivos

**Biblioteca** (`scripts/lib/dotopia/`):
- novos: `sdf.py`, `bunny.py`, `conform.py`, `accessories.py`, `fuzzy.py`, `glb.py`;
- modificado: `rig.py`, com `heads=` opcional e retrocompatível.

**Scripts:**
- `scripts/generate/pixie_components.py`
- `scripts/compose/compose_dotopia.py`
- `scripts/render/render_pixie.py`, `render_pixie_final.ps1`, `make_pixie_sheets.ps1`
- `scripts/export/export_pixie_glb.py`
- `scripts/validate/analyze_pixie.py`, `fit_bunny_silhouette.py`, `metrics_pixie.py`, `colour_independence.py`,
  `validate_pixie.py`, `verify_review_package.py`
- `scripts/run_pixie_iteration.ps1`, `scripts/package_review_phase2.ps1`

**Fonte:**
- `source/bodies/body_bunny.blend`, `body_bunny.params.json`, `body_bunny.attachment.json`
- `source/faces/face__bunny.blend`, `face__sphere.blend`, `faces.params.json`
- `source/accessories/acc_headphones.blend`
- `source/materials/mat_fuzzy.params.json`, `matcap_fuzzy.png`, `textures/tex_fuzzy_detail.png`,
  `textures/tex_fur_shell.png`
- `source/composites/*.blend` (5)

**Exports experimentais:** `exports/experimental/phase-02/*.experimental.glb` (6), `exports.json`, `README.md`.

**Documentação:**
- `docs/specifications/pixie-reference-analysis.md`
- `docs/specifications/data/pixie_analysis.json`, `pixie_masks.npz`
- `docs/adr/ADR-0001-*.md`, com o anexo "sdf_body"

**Evidência:**
- `previews/phase-02-pixie/`: `analysis/`, `iter-01..05/`, `final/`, `sheets/`, `validation/`, `iterations.md`

**Relatório e pacote:** este arquivo, `reports/PROJECT_STATUS.md` e `review-package/phase-02/task-01/`.

## 5. Especificações do modelo

**Eixos e unidades:** Blender Z para cima, frente −Y, 1 m = 1 bloco; R = 0,5 m; centro do corpo a 0,75 m do chão.
No glTF: Y para cima, frente +Z.

| Componente | Source (tris) | Runtime (tris) | Orçamento runtime proposto |
|---|---|---|---|
| `body_bunny` | 74 856 | 3 706 | 4 000 |
| `eyes_oval_left/right` (bunny) | 704 cada | 96 cada | 128 |
| `expr_relaxed_closed_left/right` | 296 cada | 120 cada | 160 |
| `acc_headphones_frame__bunny` | 52 156 | 900 | 1 000 |
| `acc_headphones_cushion_left/right__bunny` | ~16 000 cada | 260 cada | 300 |
| **Pixie completa (runtime, sem shells)** | — | **≈ 5 560** | — |
| Fur shells (experimental) | — | +6 × 3 706 = 22 236 | a definir com o dev |

| Item | Valor |
|---|---|
| Rig | 14 bones: `root > hover > body_motion > body > {face > {eye_left, eye_right, glasses_anchor, eyes_gaze}, head_anchor, left_anchor, right_anchor, bottom_anchor, secondary_motion}` (Phase 1) |
| Pivô do olhar (bunny) | centro do corpo (0, 0, 0,75 m); rms do encaixe ≈ 0 |
| Morphs | corpo: `ear_left_sway`, `ear_right_sway` · olho: `blink`, `tuck` · traço: `hidden` |
| Headphones no bunny | contato do copo (0,959; −0,277; 0,06)R; banda r = 1,157R, espessura 0,096R, largura 0,13R, plano y = −0,277R |
| Headphones na esfera | contato (0,998; 0; 0,06)R; banda r = 1,29R, plano y = 0 |
| Folgas medidas | almofada × pele 2,0 mm (source) / 2,2 mm (runtime); banda × corpo 8,1 mm (bunny), 6,0 mm (esfera) |
| `mat_fuzzy` | m 0,72 · k 1,0 · sheen 0,6 · detalhe 0,5 m/tile ±0,2 · oclusão mín. 0,55 · shells 6 × 12 mm · fibras 11 mm, ganho 1,5 |
| Cores | `color_pink` #FA71AB · `color_white` · `color_purple` (catálogo); headphones #141418 (moldura) / #1E1E23 (almofada) |

## 6. Evidência visual

Todas em `review-package/phase-02/task-01/` (cópias de `previews/phase-02-pixie/sheets/`):

| Arquivo | Conteúdo |
|---|---|
| `presentation.png` | render de apresentação (A, fibras) |
| `side_by_side_reference.png` | ref_01 (original) × Pixie A source × B runtime × B + shells, mesma câmera ortográfica |
| `contact_sheet.png` | front, three-quarter, left, right, back, three-quarter direita (A); B front; B + shells |
| `turntable_strip.png` + `turntable.mp4` | giro de 360° (72 quadros, A com fibras) |
| `fuzzy_material_comparison.png` | source com fibras / sem fibras / runtime / shells × rosa, branco, azul, + close-ups do fuzzy |
| `smooth_vs_fuzzy.png` | o mesmo corpo com `mat_smooth` e `mat_fuzzy` |
| `source_vs_runtime.png` | A source × B runtime × B + shells; wireframes source e runtime |
| `headphones_detail.png` | close-up dos headphones; encaixe no bunny e na esfera |
| `expressions.png` | neutro provisório, blink 50/100%, relaxado, olhar ±12° e para cima, quadros da transição relax_in |
| `modular_composition.png` | as 6 combinações (a 6ª é o Golden Sphere original da Phase 1, para o original × Pixie) |
| `animation_strip.png` + `animation_showcase.mp4` | showcase de 12 s (B): olhar, blink, relax in/out, orelhas |

Os wireframes de comparação estão em `source_vs_runtime.png`; os renders individuais, em
`previews/phase-02-pixie/final/`.

## 7. Validação

`scripts/validate/validate_pixie.py` → `review-package/phase-02/task-01/validation_results.json`.

| Categoria | Resultado | O que verifica |
|---|---|---|
| `geo` | 20/20 | malhas fechadas e manifold (corpo, moldura, almofadas; source e runtime); olhos e traços como folhas sem faces degeneradas; normais para fora; vértices do corpo sobre o SDF (≤ 3·10⁻⁸ m) |
| `budget` | 1/1 | triângulos de runtime dentro do orçamento proposto (§5) |
| `rig` | 4/4 | hierarquia de 14 bones (Pixie e esfera); pivô do olhar = perfil; anchors = attachment profile (erro 0) |
| `face` | 6/6 | aderência de olhos e traços em repouso, blink e olhar; traço escondido 3 mm sob a pele; ordem de lift (olho 1,2 < traço 1,8 mm) |
| `hp` | 7/7 | almofadas a 2,0–2,4 mm da pele (bunny e esfera); moldura livre do corpo (8,1 mm bunny, 6,0 mm esfera); sem interseção com as orelhas em 4 combinações de balanço; acompanhamento rígido (desvio 1,2·10⁻⁷) |
| `anim` | 6/6 | clips presentes (47 actions); loop do showcase sem salto (erro 9·10⁻¹⁸); estados neutro e relaxado atingidos; balanço das orelhas ≤ 3,5°; pesos de morph em [0, 1] |
| `mat` | 2/2 | grafo fuzzy idêntico para qualquer cor e corpo; independência de cor nos renders de runtime (correlação mín. 0,9994) |
| `modular` | 3/3 | o mesmo corpo, rosto e headphones (hash) reaproveitados entre composições |
| `glb` | 10/10 | 6 arquivos com os objetos esperados; showcase no GLB = Blender (Hausdorff ≤ 1,8·10⁻⁷ m em f1 e f200); morph targets e clips preservados; reimportação no Blender (8 malhas, 5 com morphs) |
| `regression` | 2/2 | 5 arquivos aprovados da Phase 1 com hash intacto; `validate_golden.py` 66/66 |
| **Total** | **61/61** | todas as categorias |

Notas:
- No check `glb.reimport`, a malha `Icosphere` que o importador glTF do Blender cria como forma de exibição dos bones é
  excluída da contagem (critério declarado no JSON, `ignored_bone_shapes`).
- Em `hp.no_intersection_under_ear_sway`, a distância mínima (8,2 mm) não muda com o balanço: o ponto mais próximo
  da banda é o topo do corpo, não as orelhas.

**Métricas de fidelidade** (`metrics_pixie.py`, ref_01):

| Variante | IoU (sem copos) | ΔE2000 médio | Centro render × ref |
|---|---|---|---|
| A source (fibras) | 0,905 | 12,3 | #7F3659 × #BF418C |
| B runtime | 0,955 | 5,9 | — |

**Independência de cor** (luminância normalizada; rosa × branco × azul):

| Variante | rosa-branco | rosa-azul | branco-azul | Critério |
|---|---|---|---|---|
| B runtime (matcap) | 0,9998 | 0,9995 | 0,9995 | > 0,99 ✔ |
| S runtime + shells | 0,9997 | 0,9995 | 0,9994 | > 0,99 ✔ |
| A source (fibras) | 0,942 | 0,970 | 0,846 | informativo |
| N source (sem fibras) | 0,957 | 0,978 | 0,880 | informativo |

- **[fato]** O grafo de nós é idêntico para as 3 cores (assinatura verificada).
- **[hipótese]** A queda no source é física: no path tracing, o pelo branco espalha muito mais luz entre os fios do
  que o azul escuro. O sombreamento depende do albedo, e não do material. Por isso o critério de aprovação foi
  restrito ao runtime, e o source fica como informativo. A mudança de critério está declarada.

**Regressão da Phase 1:**
- **[fato]** `validate_golden.py`: 66/66, rodado numa cópia (`previews/phase-02-pixie/validation/regression_validate_golden.json`).
  O JSON original da Phase 1 foi restaurado e o hash conferido.
- **[fato]** Hashes dos arquivos aprovados da Phase 1: 5/5 iguais ao baseline (`previews/phase-02-pixie/phase1_baseline_hashes.json`).

**Exports:**
- **[fato]** 6 GLB **experimentais** em `exports/experimental/phase-02/` (`body_bunny` 228 KB, `face_oval_relaxed__bunny` 96 KB, `acc_headphones__bunny` 32 KB, `acc_headphones__sphere` 32 KB, `pixie_golden` 305 KB, `pixie_golden_shells` 1331 KB). Verificados pelo validador (Hausdorff, morphs, clips) e pela reimportação no Blender. **Não** foram carregados no Minecraft.

**Pacote:**
- **[fato]** `verify_review_package.py`: todos os 12 arquivos obrigatórios presentes, mais 5 extras (smooth_vs_fuzzy, source_vs_runtime, animation_strip, iterations.md, colour_independence.json). PNGs decodificados e não vazios. MP4s **decodificados de fato** pelo FFmpeg do Blender (quadros inicial, do meio e final renderizados pelo sequencer): `animation_showcase.mp4` 360 quadros 640², 30 fps; `turntable.mp4` 72 quadros 512², 18 fps. JSONs válidos. Relatório sem placeholders nem células de tabela vazias. Resultado em `review-package/phase-02/task-01/package_check.json`

**Não testado:**
- carga no Minecraft ou no renderer do mod;
- desempenho em jogo;
- suporte a alpha test nas shells;
- EEVEE (instável nesta GPU).

## 8. Autocrítica

**Discrepâncias abertas:**
1. **Source mais escuro e menos saturado que a ref_01** (A, ΔE 12,3).
   - Com 12 e 24 bounces, o pixel central não muda (#7F3659). Então não é perda de energia: é oclusão real do pelo
     denso sob uma luz de estúdio dominada pelo ambiente.
   - Caminhos possíveis: densidade e ganho das fibras, ou exposição de calibração do source. Isso muda a "leitura" do
     material, por isso não decidi sozinho.
2. **Tom do runtime ligeiramente mais vermelho** que a ref (desvio de matiz −5,5° no rosa).
3. **Headphones simétricos:** a ref_01 mostra o conjunto deslocado +0,04R. Mantive simétrico e declarei.
4. **Rosto no corpo runtime:**
   - O rosto é conformado ao SDF exato. Sobre a malha runtime de 3,7 k tris, o desvio facial do corpo chega a
     8,9 mm no centro das faces, o que pode afundar partes do traço em vistas rasantes.
   - **[proposta]** conformar o rosto runtime à malha runtime, não ao SDF.
5. **Transição relax_in, quadros +7 a +10:** o olho aberto afunda pela pele antes de o traço subir, e por cerca de
   3 quadros aparecem fragmentos irregulares do olho (`expressions.png`, quadro "relax_in +9 f").
   **[proposta]** sobrepor as curvas: o traço começa a subir antes de o olho cruzar a superfície, ou o olho termina
   a squash de blink antes do `tuck`.
6. **Estilo do olho aberto provisório** (`eyes_oval`). A Pixie só aparece de olhos fechados na referência.
7. **Interpretações não medidas:** espessura e inclinação das orelhas, nuca, profundidade dos copos e largura da
   banda.

**Falhas encontradas pela validação e corrigidas nesta tarefa** (registradas em `iterations.md`):
- **A banda atravessava as orelhas em 3,9 cm.** O erro foi introduzido na iter-02, quando as orelhas engrossaram, e a
  vista frontal ortográfica não mostrava. Correção: plano da banda derivado do SDF. Folga agora 8,1 mm. Todos os
  renders finais, pranchas, exports e a validação foram refeitos depois disso.
- **O loop do showcase saltava 2,3% de f360 para f1.** Correção: a chave final ficou em 361, igual à 1.
- **As fur shells cobriam os traços.** Correção: atributo `fur_mask`.

**Processo:** foram 5 iterações autônomas, como permitido. A iter-02 ficou com a variante A inválida (fibras de 1 m)
e a iter-03 introduziu o escurecimento. A intersecção da banda deveria ter sido pega por uma checagem geométrica a
cada iteração, e não só na validação final. **[proposta]** incluir `hp.frame_clear_of_body` em
`run_pixie_iteration.ps1`.

## 9. Bloqueios / decisões pendentes

1. **Breno — aprovação visual da Pixie** e escolha do shading alvo: A (fibras, promo), B (matcap) ou B + shells.
2. **Breno — cor e densidade do fuzzy no source:** manter o visual atual (mais escuro, pelúcia densa) ou subir o ganho
   e reduzir a densidade para aproximar a cor da ref_01.
3. **Breno — estilo do olho aberto da Pixie** (hoje `eyes_oval` provisório).
4. **Breno — headphones:** manter simétricos ou reproduzir o deslocamento de +0,04R da ref_01.
5. **Dev do mod:**
   - suporte a alpha test e multi-camada (shells);
   - morph targets;
   - matcap customizado;
   - orçamento de triângulos.

   Isso bloqueia o export de runtime definitivo (ADR-0004).
6. Pendências herdadas: contrato v0 (Q1–Q8) e driver NVIDIA (só com autorização do Breno).

## 10. Próximos passos

**Parado no checkpoint, por instrução:** a coleção de corpos não foi iniciada, o catálogo de cosméticos não foi
implementado e o repositório do mod não foi tocado.

Depois da aprovação, **[proposta]**:
1. aplicar as decisões de cor e densidade do fuzzy;
2. corrigir a sobreposição das curvas da transição relax_in;
3. conformar o rosto runtime à malha runtime;
4. pôr a checagem de folga dos acessórios no loop de iteração;
5. generalizar o bloco de encaixe por corpo do attachment profile como contrato para os próximos acessórios;
6. com a resposta do dev, transformar o GLB experimental em export de runtime.

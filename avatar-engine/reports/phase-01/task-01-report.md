# DOTOPIA — Relatório Phase 1 · Task 01 — Golden Model Sphere (fidelidade visual premium)

| Campo | Valor |
|---|---|
| Fase | Phase 1 — Golden Model: Sphere |
| Tarefa | Task 01 — Golden Model Sphere, variantes de shading A (High-Key Studio) e B (Matcap) |
| Data | 2026-12-08 |
| Revisão | r1 |
| Autor | Claude Code (Claude Opus 5.5) |
| Status | **Entregue para revisão.** Todos os critérios mensuráveis atendidos. **Não aprovado:** aguarda a inspeção visual do Breno e a revisão do ChatGPT |
| Relatório anterior | `reports/phase-00/task-02-report.md` |

> Convenção: **[fato]** = verificado por execução/medição neste ciclo · **[hipótese]** = inferência não comprovada ·
> **[proposta]** = recomendação para decisão.

---

## 1. Resumo executivo

**Pedido:** produzir o Golden Model Sphere com os parâmetros abaixo, em duas variantes de shading comparáveis, com rig, animações, renders multi-ângulo, validação métrica e técnica e GLB experimental. Parar após apresentar.

| Parâmetro | Valor |
|---|---|
| `body_sphere` | — |
| `color_white` | — |
| `eyes_oval` | — |
| `mat_smooth` | — |
| Eyewear / acessório / boca | nenhum |

**Resultado:**
- **[fato] Os 4 critérios métricos foram atendidos nas duas variantes**, com folga (§7.1). Medição feita na própria referência `ref_02`, na pose de olhar que ela mostra.

  | Variante | IoU de silhueta | Erro de posição dos olhos | ΔE2000 médio nos 8 pontos |
  |---|---|---|---|
  | A | 0,994 | ≤ 0,004 R | 0,57 |
  | B | 0,994 | ≤ 0,004 R | 0,49 |
  | Critério | ≥ 0,98 | ≤ 0,03 R | ≤ 4 |

- **[fato] Validação técnica: 66 de 66 verificações aprovadas** (§7.2). Cobre:
  - topologia, normais e clearance olho/corpo;
  - aderência dos olhos ao corpo na grade gaze × blink e nos 360 quadros do showcase;
  - pivôs e hierarquia;
  - loop do idle;
  - GLB experimental conferido **vértice a vértice no espaço glTF**: em repouso, no morph `blink` e em quadros amostrados das 4 animações (erro ≤ 3×10⁻⁷ m), mais o round-trip pelo importador do Blender.
- **[fato] Shading.**
  - A iluminação da referência foi recuperada por *inverse rendering*: ambiente lavanda + key quente rasante + escurecimento de borda + reflexo alongado de softbox. O modelo ajustado reproduz a referência com ΔE médio de 0,50.
  - A brancura do albedo foi preservada: o lavanda vive na luz, não no material (§3.4).
- **[fato] Olhos.**
  - Patch de baixo relevo conformado à esfera (0,0012 m = 0,24% do raio), face única, fosco, sem espessura visível nem borda brilhante.
  - Piscar por morph target: a pálpebra nunca entra no corpo (folga mínima medida de +0,18 mm).
  - Tilt dos olhos acoplado ao olhar (2,8°/°): medido nas referências, não é inclinação fixa.
- **Variantes** (comparação em §6; **nenhuma é declarada vencedora**, e há recomendação técnica em §10):
  - **B (matcap)** fica mais perto da referência em toda a superfície e custa ~1 consulta de textura por pixel em runtime.
  - **A (Cycles)** tem resposta física de luz, mas depende de um renderer PBR que o Minecraft não tem.
- **Limite:** foram 5 iterações autônomas, e o histórico com hipóteses está em §8. Depois delas entraram 3 correções que **não são** refinamento de shading (§8.6).

---

## 2. Implementação

### 2.1 Pipeline (todo por script, CLI do Blender 5.2.5 LTS, `--factory-startup`)

```
analyze_reference.py ─► reference_sphere_analysis.json  (medidas + ajuste de luz)
golden_sphere.py     ─► body_sphere_golden.blend + body_sphere.attachment.json + matcap PNG
render_golden.py     ─► renders A/B (vistas, pose, paleta, turntable, animação, MP4)
metrics_golden.py    ─► métricas vs ref_02 (IoU, olhos, ΔE2000)
export_golden_glb.py ─► exports/experimental/*.glb
validate_golden.py   ─► validation_golden.json (geometria, rig, animação, GLB)
make_sheets.ps1      ─► folhas comparativas / contact sheet
```

Orquestração:
- `scripts/run_iteration.ps1`: uma iteração de refinamento.
- `scripts/render/render_final.ps1`: renders finais.
- `scripts/render/finish_phase1.ps1`: etapa final serial.

Nenhuma operação manual: o `.blend` é sempre regenerado do zero.

### 2.2 Geometria

- **Corpo fonte:** quad-sphere (cubo subdividido com *tan-warp*, sem polos) de 24 cortes + Subdivision Surface no render (nível 2) → 30.000 triângulos.
- **Corpo runtime:** quad-sphere de 14 cortes sem modificadores → 2.700 triângulos.
- **Olhos (`geometry.conformed_oval_patch`):**
  - Oval definido na projeção frontal com as medidas da referência, assentado sobre a esfera de raio R + 0,0012.
  - Anéis com espaçamento f = (r/anéis)^0,85, mais densos na borda: contorno liso sem custo no centro.
  - Face única, normais radiais.
  - Fonte: 64 segmentos × 6 anéis = 704 triângulos. Runtime: 32 × 2 = 96 triângulos.
- **Blink = morph target `blink`:**
  - O olho é escalado ao longo da tangente "para cima" local (fator 0,07) e cada vértice é **reprojetado na esfera**.
  - **[fato] Por que não escala rígida no bone:** escalar um patch curvo afunda os vértices em v²(1−s²)/2R, até 4,6 mm, mais que o relevo de 1,2 mm. O olho atravessaria o corpo.
  - **[fato] A interpolação linear do morph** desvia no máximo d²/8R ≈ 1,1 mm, abaixo do relevo. A folga mínima medida foi de +0,18 mm (§7.2).

### 2.3 Rig (semântico, rígido — ADR-0002)

`root > hover > body_motion > body > { face > { eyes_gaze > { eye_left, eye_right }, glasses_anchor }, head_anchor, left_anchor, right_anchor, bottom_anchor, secondary_motion }`: 14 bones.

- `eyes_gaze` (**pivô do olhar**) fica no centro do corpo. Girá-lo desliza os dois olhos sobre a esfera sem descolar.
- `eye_left` e `eye_right` (**pivôs do blink e do tilt**) ficam no centro de cada olho:
  - Y local = tangente "para cima";
  - Z local = normal da superfície.
  - O tilt é um roll em torno da normal: não move o centro e não tira o olho da superfície.
- Malhas: parentesco rígido a bone (corpos → `body`, olhos → `eye_*`). Pronto para pesos/skinning futuros sem trocar a hierarquia (ADR-0002, extensibilidade).

### 2.4 Animações (interpretação original, 30 fps)

As referências são estáticas. Tempo e amplitude são **interpretação artística**, não fidelidade medida.

| Ação | Duração | Conteúdo |
|---|---|---|
| `idle` | 120 quadros (4 s), loop | Flutuação de 12 mm (1,2% do diâmetro), roll 1,2°, pitch 0,6°, fases desencontradas; F-curves cíclicas |
| `blink` | 9 quadros (0,3 s) | Morph 0 → 1 em 100 ms, fechado 1 quadro, abre em 167 ms (Bézier sem overshoot) |
| `gaze` | 160 quadros | Olhar → (7°, 2°), ← (−7°, 1°), ↑ (0°, 5°), volta; tilt acoplado |
| `showcase` | 360 quadros (12 s) | Idle + gaze + 5 piscadas (inclui piscada dupla em 140/152). Usada nos vídeos |

### 2.5 Shading — ver §3.4 e §6.

---

## 3. Decisões arquiteturais

### 3.1 Revisão do ChatGPT incorporada aos ADRs [fato]

Os ADRs foram atualizados com seções "Revisão arquitetural (Phase 1)":

| ADR | Status | O que foi incorporado |
|---|---|---|
| 0001 | aprovado | Blender + Python, `radial_body`, `sdf_body`, Cycles CPU, EEVEE só isolado |
| 0002 | aprovado com ressalvas | Seção de extensibilidade: deformação localizada, movimento secundário, skinning e morphs futuros; não bloquear orelhas e pétalas |
| 0003 | aprovado com ajustes | Pivôs separados de olhar e blink; blink no eixo vertical local; antiadesivo |
| 0004 | aprovado provisoriamente | GLB modular + JSON é candidato; contrato depende do dev do mod |

### 3.2 Olhos conformados de baixo relevo em vez de "casca" [fato]

- O protótipo da Phase 0 (casca com espessura) produzia borda brilhante e aspecto de adesivo.
- O patch de face única com relevo de 0,24% do raio:
  - não tem espessura perceptível;
  - com material fosco (roughness 1, specular 0), não tem borda brilhante;
  - no runtime, a folga sobre o corpo facetado é positiva (+0,84 mm, §7.2).

### 3.3 Tilt dos olhos: estilo × olhar × perspectiva [fato + hipótese]

- **[fato]** Medido nas 5 capturas: o tilt varia de −9,8° a +16,0° e **correlaciona com o deslocamento horizontal do par de olhos**. Olhos centrados ≈ 0°; deslocados +0,105 R → +15°.
- **[hipótese]** O app de referência inclina os olhos quando olham para o lado.
- **Decisão:** **nenhum tilt fixo**. O tilt é um roll acoplado ao yaw do olhar (2,8°/°, calibrado na iter-02). Com isso, o render na pose de `ref_02` dá 15,97°/14,73° contra 16,02°/14,25° na referência.

### 3.4 Gestão de cor [fato]

| Camada | Espaço | Exemplo |
|---|---|---|
| Paleta (catálogo, UI) | sRGB hex | `color_white` = `#FFFFFF`, olhos `#282828` |
| Albedo do material | linear (`srgb_to_linear`) | branco = (1, 1, 1); olhos = 0,0212 |
| Cor da luz | linear, no world/lâmpadas ou na textura matcap | ambiente A = (0,798; 0,828; 0,940): é aqui que mora o lavanda |
| Render final | sRGB, view transform **Standard** (sem tone mapping, como o Minecraft) | métricas em sRGB → Lab → ΔE2000 |

- O tom azulado **não foi gravado no albedo**.
- A folha de paleta prova a independência material/cor: as 10 cores do catálogo com luz idêntica, só o albedo muda (`palette_A_B.png`).

### 3.5 Modo "estúdio relativo à câmera" para apresentação (A) [fato]

Vistas não-frontais da A com luz fixa no mundo e câmera orbitando:
- mostram o reflexo do softbox estourado no topo da lateral;
- mostram as costas azul-acinzentadas (o lado oposto ao key).

É coerente fisicamente, mas não é como uma UI de preview apresenta um personagem. Daí o modo `--studio camera`:
- o **objeto** gira na frente do estúdio e da câmera frontal;
- a geometria é a mesma, e o enquadramento é matematicamente equivalente (M = R_front · R_camᵀ).

As duas versões foram entregues, porque o comportamento com luz fixa no mundo é exatamente o que aconteceria in-game com a A (§6).

---

## 4. Arquivos produzidos

Raiz: `dotopia-assets/`.

**Fonte e dados**

| Arquivo | Descrição |
|---|---|
| `source/bodies/body_sphere_golden.blend` | Fonte Blender: coleções `source` e `runtime`, rig, 4 materiais (A/B × corpo/olho), câmeras, luzes, 11 actions |
| `source/bodies/body_sphere.attachment.json` | Attachment profile `0.1.0-experimental` (âncoras, frames, gaze, blink, olhos) em eixos glTF |
| `source/materials/golden_sphere_shading.json` | Parâmetros de shading (estado da iter-05) |
| `source/materials/matcap_smooth_golden.png` | Matcap 512² da variante B, gerado do modelo de luz ajustado |
| `docs/specifications/data/reference_sphere_analysis.json` | Medidas das 5 capturas + ajuste de luz v2 |
| `exports/experimental/body_sphere_golden.experimental.glb` (+ `README.md`) | **GLB EXPERIMENTAL** (§7.2) |

**Scripts**

| Arquivo | Função |
|---|---|
| `scripts/generate/golden_sphere.py` | Gerador da cena |
| `scripts/render/render_golden.py` | Renders A/B, poses, paleta, turntable, animação, `--studio`, MP4 |
| `scripts/export/export_golden_glb.py` | Export do GLB experimental |
| `scripts/validate/analyze_reference.py` | Medidas e ajuste de luz na referência |
| `scripts/validate/metrics_golden.py` | Métricas contra `ref_02` |
| `scripts/validate/validate_golden.py` | Validação técnica |
| `scripts/lib/dotopia/{geometry,rig,shading,color,imageops}.py` | Biblioteca comum |
| `scripts/run_iteration.ps1`, `scripts/render/{render_final,finish_phase1,make_sheets}.ps1` | Orquestração |

**Evidência**

| Arquivo | Descrição |
|---|---|
| `previews/phase-01-golden-sphere/iterations.md` + `iterations/iter-01..05/` | Histórico de refinamento com renders e métricas |
| `previews/phase-01-golden-sphere/final/{A,B}/` | Renders finais (§6) |
| `previews/phase-01-golden-sphere/sheets/` | Folhas comparativas (§6) |
| `previews/phase-01-golden-sphere/validation/validation_golden.json` | Resultado da validação técnica |

**Docs atualizados:** `docs/adr/ADR-0001..0004.md`, `reports/PROJECT_STATUS.md`.

---

## 5. Especificações do modelo

| Item | Valor | Origem |
|---|---|---|
| Raio R | 0,5 m (diâmetro 1,0 = 1 bloco, fonte normalizada) | Convenção |
| Centro do corpo | 0,75 m acima da origem da entidade (bone `hover`/`body`) | Convenção |
| Olho: tamanho projetado | 0,183 R × 0,271 R (largura × altura totais) | Média das 5 capturas |
| Olho: separação entre centros | 0,412 R (desvio-padrão 0,0005 R) | Medido |
| Olho: altura sobre o centro | 0,097 R | Medido |
| Olho: relevo | 0,0012 m (0,24% de R) | Projeto |
| Olho: cor | `#282828` (render ≈ `#242427`; ref `#242424`) | Ajustado na iter-02 |
| Olho: blink fechado | Altura × 0,07, largura × 1,0, centro fixo | Projeto |
| Olhar | Yaw ≤ 12°, pitch ≤ 8°, roll 2,8°/° de yaw | Profile |
| Triângulos fonte | Corpo 30.000 + olhos 2 × 704 | Medido |
| Triângulos runtime | Corpo 2.700 + olhos 2 × 96 = **2.892** | Medido |
| Âncoras (relativas ao centro, glTF) | `head` (0; 0,5; 0); `left` (0,5; 0; 0); `right` (−0,5; 0; 0); `bottom` (0; −0,5; 0); `glasses` (0; 0,0486; 0,4976); `eye_left` (0,1028; 0,0485; 0,4869); `eye_right` espelhado | Profile |

Lado: `_left`/`_right` do ponto de vista do personagem. `eye_left` está em +X no glTF, que é a esquerda da imagem frontal **do personagem** e a direita de quem olha.

---

## 6. Evidência visual e comparação das variantes

### 6.1 Folhas (abrir primeiro)

| Arquivo | O que mostra |
|---|---|
| `previews/phase-01-golden-sphere/sheets/contact_sheet.png` | Referência original, A e B na pose de `ref_02`; frente, lateral, costas e três-quartos das duas variantes; métricas |
| `.../sheets/side_by_side_reference.png` | Referência ampliada × A × B, mesma escala e pose, mais o detalhe do quadrante do reflexo |
| `.../sheets/compare_A_vs_B.png` | 6 vistas × {A estúdio-câmera, A luz-mundo, B} |
| `.../sheets/animation_filmstrip.png` | 7 quadros do showcase (neutro, blink, olhares) em A e B |
| `.../sheets/turntable_strip.png` | 12 de 36 quadros do turntable (A câmera, A mundo, B) |
| `.../sheets/palette_A_B.png` | 10 cores do catálogo nas duas variantes |

### 6.2 Renders individuais (`previews/phase-01-golden-sphere/final/`)

| Conteúdo | Arquivos |
|---|---|
| Vistas, luz fixa no mundo | `A/A_{front,left,right,back,three_quarter,presentation}.png` |
| Vistas, estúdio relativo à câmera | `A/A_{left,right,back,three_quarter}_camstudio.png` |
| Vistas matcap | `B/B_{front,left,right,back,three_quarter,presentation}.png` |
| Pose de `ref_02` | `A/A_front_gaze_ref02.png`, `B/B_front_gaze_ref02.png` |
| Turntables (PNG 512², 36 quadros cada) | `A/turntable/`, `A/turntable_camstudio/`, `B/turntable/` |
| Animação showcase (180 quadros, 15 fps efetivos) | `A/anim/`, `B/anim/` |
| Vídeos (MP4 H.264) | `A/A_showcase.mp4`, `B/B_showcase.mp4` (12 s, 15 fps); `A/A_turntable.mp4`, `A/A_turntable_camstudio.mp4`, `B/B_turntable.mp4` (3 s, 12 fps) |
| Paleta | `A/palette/`, `B/palette/` |

### 6.3 Comparação A × B (mesma geometria, mesmas câmeras, mesmos parâmetros de luz de origem)

| Critério | A — High-Key Studio (Cycles) | B — Matcap |
|---|---|---|
| **Aparência** | Volume físico real, sombra lavanda suave, borda escurecida pelo fundo do estúdio, reflexo de softbox suave e um pouco mais largo que o da referência | Praticamente idêntico à referência na frente: o reflexo alongado e o gradiente batem. Aparência "ilustrada", sempre iluminada de frente |
| **Fidelidade** (ΔE 8 pts / denso / ponto do reflexo) | 0,57 / 0,71 / 0,06 | **0,49 / 0,54 / 0,06** |
| **Vistas não-frontais** | Com luz no mundo, o lado oposto ao key fica azul-acinzentado e há reflexo rasante no topo. Com estúdio relativo à câmera, fica consistente | Idênticas por construção: a luz acompanha a câmera |
| **Comportamento in-game** [hipótese] | Reage à direção da luz do mundo (vira-se e escurece), coerente com ambientes. Exige renderer PBR (normais, ambiente, 2 luzes, especular) | Ignora a luz do mundo. Pode ser multiplicado pelo lightmap do Minecraft para escurecer à noite. Não reage à direção do sol |
| **Custo offline** | ~12 s por vista 768² (CPU, 128 spp + denoise) | ~0,5 s por vista 768² |
| **Custo runtime** [hipótese] | Shader PBR com ambiente: o mais caro dos dois, sem suporte no renderer de entidades vanilla | 1 normal em view-space + 1 consulta de textura por pixel: barato, viável num `RenderType`/shader próprio |
| **Integração** | Exporta em glTF padrão (baseColor/roughness), mas a aparência depende do renderer recriar a luz do estúdio | **Não é glTF padrão**: precisa de shader customizado + textura matcap + normais confiáveis no mod (contrato Q-shading) |
| **Independência de cor** | Sim: albedo × luz (`palette_A_B.png`) | Sim: matcap × albedo |

---

## 7. Validação (testes realmente executados)

### 7.1 Métricas contra a referência (`metrics_golden.py`)

**Método:**
- **Segmentação:** distância de cor ao fundo `#1E1E2E` > 0,25. Furos preenchidos. Cobertura anti-aliasing = clip(d / d_borda), com d_borda = mediana no anel 0,80–0,95 R.
- **Raio:** equivalente por área.
- **Silhueta:** reamostrada numa grade canônica de 256² cobrindo ±1,25 R, com IoU sobre essa grade.
- **Olhos:** blobs escuros dentro da máscara; centro, tamanho e inclinação por momentos de 2ª ordem.
- **Cor:** CIEDE2000 nos 8 pontos fixos da Phase 0, mais ΔE denso sobre toda a área do corpo fora dos olhos.

**Por que `ref_02`:** é a única captura com o corpo branco e o olhar conhecido. O render é comparado com a referência na **mesma pose de olhar** (yaw 6,19°, ajustado ao deslocamento medido).

**Resolução:** a referência tem raio de 56 px e o render, 272 px. O erro de 1 px na referência vale 0,018 R, perto do limite de 0,03 R. Os critérios ficaram com folga de ~8×.

Medido nos renders finais `final/{A,B}/*_front.png` e `*_front_gaze_ref02.png` (arquivos `final/{A,B}/metrics_*.json`):

| Métrica | Critério | A | B |
|---|---|---|---|
| IoU de silhueta | ≥ 0,98 | **0,9942** ✓ | **0,9943** ✓ |
| Erro de posição dos olhos, pose neutra (vs média das 5 capturas) | ≤ 0,03 R | **0,0044 R** ✓ | **0,0030 R** ✓ |
| Erro de posição dos olhos, pose de olhar (vs `ref_02`) | ≤ 0,03 R | **0,0037 R** ✓ | **0,0034 R** ✓ |
| ΔE2000 médio nos 8 pontos | ≤ 4 | **0,57** ✓ | **0,49** ✓ |
| ΔE2000 denso (corpo inteiro), média | — | 0,71 | 0,54 |
| Tilt na pose de olhar (ref 16,02° / 14,25°) | — | 15,97° / 14,73° | 15,83° / 14,75° |
| Tamanho dos olhos, erro de largura / altura | — | −1,2% / −0,7% | −1,9% / −1,3% |
| Cor dos olhos no render (ref `#242424`) | — | `#252528` | `#242527` |

Por ponto (A): `center` 0,33 · `hl_upper_left` 0,06 · `upper_left` 1,40 · `top` 0,58 · `left` 0,54 · `lower_right` 0,52 · `right` 0,63 · `bottom` 0,20. O maior desvio está na borda do reflexo, mais largo na A.

### 7.2 Validação técnica (`validate_golden.py` → `validation_golden.json`)

**Resultado: 66/66 verificações aprovadas** (execução final, depois da regeneração do `.blend`). Na 1ª execução foram 58/65: as 7 falhas levaram às correções da §8.6. Desde então, as falhas de critério foram corrigidas no código, não no limite.

**Geometria e budget: 21/21** [fato]

| Verificação | Resultado |
|---|---|
| Topologia | Corpos fechados (Euler = 2, 0 não-manifold, 0 degenerados); olhos como disco (Euler = 1) |
| Normais | Para fora (pior face: dot 0,99986) |
| Raio do corpo | Fonte com SubD: 0,4993–0,4995 |
| Sagitta runtime | 1,37 mm |
| Folga olho/corpo (inclui centróides e meios de aresta) | Fonte +1,64 mm; runtime +0,84 mm |
| Budget runtime | 2.700 / 96 / 96 tris (limites 3.000 / 128 / 128) |

**Rig: 15/15** [fato]

| Verificação | Resultado |
|---|---|
| Hierarquia | Igual à especificação (14 bones) |
| Bones no centro do corpo (0; 0; 0,75) | `hover`, `body_motion`, `body`, `face`, `eyes_gaze`, `secondary_motion` |
| Origem | `root` na origem |
| `eye_*` | Z local = normal (0,0°), Y ⟂ Z, Y para cima (0,995); pivô a 0,5 mm do centróide do olho |
| Âncoras | Erro 0 |
| Parentesco das malhas | Correto |

**Conformidade dos olhos: 12/12** [fato]

| Verificação | Resultado |
|---|---|
| Grade yaw ±12° × pitch ±8° × blink 0/0,5/1 | Altura sobre a esfera entre +0,18 mm e +1,20 mm: nunca entra no corpo, nunca descola mais que o relevo |
| Showcase inteiro (idle + gaze + blinks, 1..360 de 3 em 3) | Altura entre +0,27 mm e +1,20 mm |
| Blink | Vértice-pivô parado (deslocamento 0), altura fechada 0,071, largura 1,000 |

**Animação: 5/5** [fato]

| Verificação | Resultado |
|---|---|
| `idle`, loop | Valor contínuo (diferença 0) e velocidade contínua na emenda (6,28×10⁻⁴ m/quadro = analítico) |
| `idle`, amplitude | 12 mm |
| `blink` | 0 → 1 em 3 quadros, sem overshoot |
| `gaze` | Yaw máximo 7° (limite 12°) |

**GLB experimental + profile: 13/13** [fato, parser numpy independente do importador]

| Verificação | Resultado |
|---|---|
| Hierarquia de nós | Igual à do Blender, com malhas sob `body`/`eye_*` |
| Rótulo | `extras.dotopia_status` = EXPERIMENTAL |
| Centro do corpo | y = 0,75 |
| Âncoras do attachment profile vs nós | ≤ 5×10⁻⁷ |
| Normais do profile | Radiais |
| `bone_z` das âncoras com frame | Igual à normal |
| Posições em repouso vs Blender, com conversão (x, z, −y) | Hausdorff ≤ 2×10⁻⁷ m |
| Normais | Unitárias, radiais (dot ≥ 0,9995) |
| Morph `blink` (peso 1) vs Blender | ≤ 2×10⁻⁷ |
| Materiais | Albedo dos olhos = linear(`#282828`) = 0,0212; corpo branco, roughness 0,45; single-sided |
| Animações | `idle` 4,0 s, `gaze` 5,3 s, `blink` 0,3 s, `showcase` 11,97 s; idle fecha o loop |
| Vértices animados: **todas as malhas runtime, em quadros amostrados de cada animação, glTF amostrado em t vs Blender avaliado no mesmo quadro** | Hausdorff ≤ 3×10⁻⁷ m |
| Round-trip pelo importador do Blender | 14 bones, 3 malhas, 4 actions, posições ≤ 3×10⁻⁷ |

GLB: 126 KB, 18 nós; vértices 1.352 (corpo) + 65 + 65 (olhos).

### 7.3 O que NÃO foi testado

- Carregamento no Minecraft / renderer do mod: o contrato não está aprovado, e o GLB é **experimental**.
- EEVEE: não usado, por instabilidade do driver.
- Vídeos: só a criação dos arquivos foi verificada; a reprodução em player externo não foi conferida.
- Animação: só por amostragem de quadros e métricas. Ritmo e "naturalidade" exigem o olho do Breno.

---

## 8. Histórico de refinamento (detalhe em `previews/phase-01-golden-sphere/iterations.md`)

| Iter | Hipótese | Mudança | Resultado (A / B) |
|---|---|---|---|
| 01 | Baseline do ajuste de luz v1 | — | ΔE 8 pts 1,11 / 0,94. Faltava o reflexo alongado (ponto do reflexo ΔE 4,9 / 2,6); aspecto de feltro; olhos escuros; tilt 13,5° vs 16,0° |
| 02 | O lobo Blinn redondo não representa o reflexo de softbox, e pixels saturados foram ignorados | Ajuste v2 com blob elíptico (saturados = limite inferior); softbox só-glossy na A; olhos `#282828`; roll 2,8°/° | B: 0,49 e reflexo correto. Tilt 15,97° ✓. A: reflexo fino e aro claro na silhueta |
| 03 | O aro vem do reflexo Fresnel do ambiente claro | Raios glossy veem o fundo escuro; softbox maior e mais perto | A: aro some, mas o reflexo vira um arco no limbo e o corpo escurece 4% |
| 04 | Softbox mais curto e mirado para dentro; ambiente +5% | `softbox_target_scale` 0,9; 2,0 × 1,2 m; `env_scale` 1,05 | A: **0,46**, reflexo no lugar certo, borda um pouco dura |
| 05 | Suavizar a A; reforçar o núcleo do reflexo na B | A: roughness 0,45, softbox 1,7 × 1,0. B: `highlight_scale` 1,15 | Final: A 0,57 (mais suave, perceptualmente mais fiel); B 0,49 |

### 8.6 Correções pós-iteração (não são refinamento de shading)

1. **Modo estúdio-câmera** para as vistas da A (§3.5).
2. **Bug do attachment profile:** `surface_normal` lido de `Bone.z_axis`, que é relativo ao pai. Corrigido para a direção radial, e o novo campo `bone_z` sai de `matrix_local`. Detectado pela validação.
3. **Emenda do loop do idle:** velocidade caía a 68% no quadro 1/121. Agora usa F-curves cíclicas. Detectado pela validação.

Também foi corrigido o encode MP4 (`SequenceEditor.strips` vazio é *falsy*).

---

## 9. Autocrítica visual e limitações

**Discrepâncias que restam (inspeção dos renders):**
1. **A:** o reflexo é ~15–20% mais largo e um pouco menos intenso no núcleo que o da referência (`upper_left` ΔE 1,4). A forma retangular do softbox ainda se percebe levemente na borda superior do reflexo em zoom.
2. **B:** o núcleo do reflexo satura numa área um pouco menor que a da referência. Como o matcap é travado à câmera, a luz "gira junto" no turntable. É o comportamento esperado de um matcap, mas não é físico.
3. **Contorno da silhueta:**
   - na referência, borda com anti-aliasing de baixa resolução e leve halo escuro;
   - no render, borda nítida a 768².
   - Não foi imitado: é artefato da captura, não do personagem.
4. **Olhos:**
   - **[fato]** a cor e a forma batem; a borda tem anti-aliasing limpo, sem brilho.
   - **[hipótese]** na referência, os olhos têm um degradê muito sutil (borda levemente mais clara?), que a 56 px não dá para confirmar. Mantido chapado.
5. **Vistas laterais e costas:** não existem na referência. O que se vê ali é **extrapolação** (esfera + olhos frontais). Os olhos aparecem como uma fresta no limbo na vista lateral pura: correto para olhos a ±11,9° do eixo frontal.
6. **Paleta:** na A, as cores saturadas (ciano, teal, lima) ficam um pouco mais lavadas e frias que na B. O ambiente lavanda multiplica o albedo, e o reflexo branco do softbox se soma. Não há referência colorida medida para dizer qual está certo: as cores de corpo das referências ainda não foram amostradas em captura comparável (pendência da Pixie).
7. **Animação:** amplitude e tempo são interpretação minha. O ritmo do blink (100/167 ms) segue faixas humanas típicas [hipótese de adequação ao estilo].
8. **Densidade do runtime:**
   - 2.892 triângulos é conservador para uma esfera lisa.
   - O sagitta facetado de 1,37 mm (1,14× o relevo do olho) é invisível no shading suave, mas pode aparecer como silhueta poligonal em zoom extremo.
   - Validado: o olho nunca afunda, com folga mínima de +0,84 mm.

**Limitações de ambiente:** GPU indisponível (Cycles CPU). EEVEE não usado. Driver não alterado, conforme instrução.

---

## 10. Bloqueios, decisões pendentes e recomendação técnica

### 10.1 Decisões pendentes (Breno / ChatGPT / dev)

1. **Aprovação visual** do Golden Model Sphere: forma, olhos e as duas variantes. Nada foi declarado aprovado.
2. **Escolha do shading alvo** (A, B ou híbrido): depende da resposta do dev sobre shaders customizados no renderer de entidades (contrato Q-shading).
3. **Animações:** o ritmo e a amplitude da interpretação estão aceitos?
4. **Contrato de runtime** (Q1–Q8): formato, eixos, escala de runtime, morph targets vs bones para o blink, suporte a extras. Até lá o GLB continua experimental.
5. **Budget de runtime:** 2.700 tris no corpo é aceitável, ou o dev prefere ~1.000 e normais suaves?

### 10.2 Recomendação técnica [proposta — não é escolha de vencedor]

> Nomenclatura: a **Variante B** (matcap) corresponde ao **Tier A** do ADR-0004. O **Tier B** do ADR-0004 é o fallback de shading vanilla, que nenhuma das variantes representa.

- **B (matcap) como alvo de runtime,** se o renderer do mod aceitar um shader próprio:
  - fica mais perto da referência;
  - é ordens de grandeza mais barato;
  - é independente da cor;
  - é combinável com o lightmap do Minecraft para dia/noite.
- **A como pipeline offline:** apresentação, miniaturas da UI, materiais promocionais e **gerador dos matcaps**. A luz da A e o matcap da B vêm do mesmo modelo ajustado, então os dois ficam consistentes.
- **Se o renderer não aceitar shader customizado:** a recomendação muda. Será preciso testar a aparência no shading vanilla de entidades (Tier B do ADR-0004), que nenhuma das duas variantes representa.

### 10.3 Próximos passos (após aprovação)

- Aplicar o feedback do Breno no Golden Sphere.
- Responder às perguntas do contrato com o dev e fixar o formato.
- Só então: Phase 2 (Pixie). **Não iniciada**, conforme instrução.

# DOTOPIA — Relatório Fase 3 · Task 01 — Coleção de corpos, Batch I (cápsula, triângulo arredondado, flor)

| Campo | Valor |
|---|---|
| Fase | Fase 3 — coleção de corpos |
| Tarefa | Task 01 — Body Shape Collection, Batch I |
| Data | 2026-12-09 |
| Revisão | r1 |
| Autor | Claude Code (Claude Opus 5.5) |
| Status | **Entregue para revisão.** 5 de 11 corpos. Validação técnica 565/567. **Não aprovado visualmente:** aguarda o Breno e a revisão do ChatGPT. Integração no Minecraft **não** validada (GLBs experimentais) |
| Relatório anterior | `reports/phase-02/task-02-report.md` (preservado) |
| Review package | `review-package/phase-03/task-01/` |

> Convenção: **[fato]** = verificado por execução/medição neste ciclo · **[hipótese]** = inferência não comprovada ·
> **[proposta]** = recomendação para decisão.

## 1. Resumo executivo

- **[fato] Três corpos novos, volumétricos e fechados**, com IDs confirmados no catálogo (`body_capsule`,
  `body_rounded_triangle`, `body_flower`; nenhum duplicado ou renomeado):
  - malhas fonte fechadas (χ = 2, 0 arestas não-manifold);
  - runtime: 3.690 / 2.786 / 3.496 triângulos (meta ≤ 4.000);
  - silhueta frontal contra a referência (IoU): **0,984** (cápsula), **0,958** (triângulo), **0,994** (flor);
  - fonte × runtime (IoU): 0,996–0,999 nas vistas frontal, lateral e superior.
- **[fato] Aprovação da Fase 2 registrada** em `PROJECT_STATUS.md`, ADR-0002/0003/0004 e no catálogo (esfera e bunny
  `approved`). O fuzzy de runtime fica registrado como **provisório** (refino na Fase 5).
- **[fato] Correções de pré-produção:**
  - **Lock de execução do Blender:** um job por vez, atômico, detecção de lock obsoleto; 9/9 testes. Funcionou de
    verdade quando processos de render meus ficaram órfãos neste ciclo.
  - **Folga facial:** subiu de 0,05–0,10 mm (T02) para **≥ 0,6 mm** em todos os estados combinados verificados
    (caminhos de morph × grade de olhar × pontos médios), por lift adaptativo por vértice. Não engrossa os olhos.
  - **Reconciliação de contagens da T02:** 3 divergências documentadas (§7.4).
- **[fato] Olhar refeito para corpos não esféricos.** A rotação rígida em torno de um pivô (Fase 2) só acompanha uma
  esfera: a 6° os olhos saíam da superfície 2,6 mm (flor), 4 mm (triângulo) e 13 mm (cápsula). O novo olhar
  **desliza sobre a superfície**: uma tabela de transformações rígidas por olho, nos bones `eye_left/right`.
  - Na esfera e no bunny o resultado é idêntico ao anterior (0 mm de desvio).
  - Limites por corpo (restrição de forma registrada no contrato):

    | Corpo | Limites (yaw / pitch) | Flutuação residual (fonte) |
    |---|---|---|
    | esfera, bunny | ±12° / ±8° | 0 mm |
    | flor | ±6° / ±4° | 0,64 mm |
    | cápsula | ±4° / ±3° | 0,66 mm |
    | triângulo | ±4° / ±3° | **1,75 mm** |

  - No triângulo a flutuação fica **acima** da meta de 1 mm. É o principal risco aberto (§9).
- **[fato] Contratos de attachment para os 5 corpos** (schema inalterado, campos novos opcionais). Os fones ganharam
  duas correções genéricas:
  - copo que gira no garfo para acompanhar laterais inclinadas (triângulo: 30°);
  - ajuste pelo envelope simétrico do corpo (a flor é girada 15°).

  Almofadas a 2,0 mm do corpo nos 5 corpos. Gate de clearance aprovado nas 19 composições.
- **[fato] 12 composições novas**, 4 por corpo, com 9 cores diferentes do catálogo:
  - branca smooth neutra;
  - colorida smooth + fones;
  - colorida fuzzy neutra;
  - colorida fuzzy relaxed.

  Mais 11 folhas de revisão, 3 turntables e 3 vídeos de animação.
- **[fato] Validação:** `validate_avatar` **565/567**; as 2 falhas são a regressão facial por render da flor (1 quadro de 61, em 512 px) (lista de falhas no §7). Regressões:
  - Golden Sphere: hashes intactos e `validate_golden` aprovado (rodada nova; JSON da Fase 1 restaurado, hash `cf03aa30…`);
  - corpos esfera/bunny: hash de vértices idêntico;
  - regressão facial por render: aprovada em 7 de 9 composições; a flor reprova 1 quadro (3/4, quadro 113, fragmento de 4 px) nas 2 composições testadas e passa no mesmo trecho em 768 e 1024 px (diagnóstico, não substitui o teste).
- **Não feito, por instrução:** Batch II, outros corpos, olhos, óculos e acessórios novos; expansão do fuzzy;
  baselines históricas; repositório do mod.

## 2. Implementação

### 2.1 Medição das referências (`scripts/validate/analyze_body_shapes.py`)
- Ícones da aba Forma (`ref_02`) e presets da galeria (`ref_01`). Cobertura alfa suave contra o fundo, contorno polar,
  série de Fourier r(θ) (k = 0…48), simetria por espelho, ajuste de superelipse, raios dos cantos, sagita dos lados,
  tampas da cápsula e olhos nos renders.
- Escala: diâmetro do ícone da esfera = 1 m. Saída em `docs/specifications/data/body_batch1_analysis.json`.

### 2.2 Construção dos corpos (`scripts/lib/dotopia/bodies.py`)
- **Cápsula (`sdf_body`)** — estádio varrido: `sqrt(g(|x|−L)² + z² + (y·b/c)²) − b`.
  - `g` = clamp suave `½(u + √(u² + k²))`, k = 0,07 m: elimina o salto de curvatura entre a parte reta e as tampas
    (não é cilindro com hemisférios).
  - Seção elíptica (meia-profundidade 0,335 m), barriga de +3 %.
- **Triângulo e flor (`radial_body`)** — estrela de Fourier medida, inflada como domo: (r/ρ(θ))² + (y/T)² = 1.
  - Triângulo: harmônicos k = 3, 6, 9… simetrizados.
  - Flor: k = 6, 12, …, na fase medida nas duas referências (lóbulos a 45° + 60°·n, ou seja, girada 15°).
  - `fade` (proporção do raio onde a modulação começa): triângulo 0, flor 0,5. Na flor isso deixa a região do rosto
    lisa e os lóbulos como relevo da borda.
- Campos normalizados (f / |∇f|).
- Fonte: surface nets com célula de 12 mm. Runtime: quadriflow com ~1.850 faces, reprojetado no campo.

### 2.3 Lock de execução (`scripts/lib/dotopia/joblock.py`, `scripts/blender_job.py`)
- Arquivo `.locks/blender.lock` criado com `O_CREAT|O_EXCL`. Registro: pid, instante de criação do processo (contra
  reuso de PID), host, comando e token.
- Recuperação de lock obsoleto sob mutex; liberação conferida por token. Nunca mata processos alheios.
- Guarda automática em todo script que importa `dotopia` dentro do Blender: sem lock, sai com código 75.
  O wrapper `blender_job.py [--wait S]` adquire o lock e o repassa ao filho.

### 2.4 Folga facial e olhar (`scripts/lib/dotopia/facefit.py`, `gazepose.py`)
- **Olhar por deslizamento:**
  1. o centro do olho se desloca no plano frontal como numa esfera de raio 0,5;
  2. é reprojetado no corpo;
  3. o referencial do olho gira pela rotação mínima n₀→n₁, mais uma rolagem acoplada ao yaw (2,8°/° medida na esfera;
     0 na cápsula e no triângulo).

  Resultado: tabela 7 × 5 por olho. O mod interpola a tabela ou toca o clipe `gaze` já amostrado.
- **Escolha dos limites:** o maior candidato da lista (12/8, 10/7, 8/6, 6/4, com rolagem 2,8 / 1,4 / 0, e 4/3) cuja
  flutuação máxima fique ≤ 1 mm. Se nenhum passar, fica o último (triângulo).
- **Lift adaptativo:** para cada vértice do olho e do traço, o mínimo da distância ao corpo sobre todos os estados
  (caminhos de `blink`/`hide` e `relax_*` × grade de olhar e pontos médios). O déficit até 0,6 mm é dilatado,
  suavizado e somado à base e a todas as shape keys, ao longo da normal.
- **Meta proposta de 0,6 mm (0,12 % do diâmetro):** com near plane 0,05 e buffer de 24 bits, Δz ≈ d²/(n·2²⁴), o que dá
  0,5 mm ≥ 2Δz até ~14,5 blocos **[hipótese: estimativa, não medida no Minecraft]**.

### 2.5 Fones (`scripts/lib/dotopia/accessories.py`, `avatar_components.headphone_fit_generic`)
- Banda em arco **elíptico**, com tangente vertical nos garfos, elevada até ≥ 4 mm de folga.
- **Novo:** `cup_tilt_deg`, o copo gira no engate do garfo.
  - Para cada inclinação candidata (−35° a 35°), o contato é resolvido por bissecção na face interna da almofada.
  - Fica a inclinação que minimiza a maior distância almofada↔corpo, com a casca a ≥ 4 mm.
  - Resultado: triângulo 30°, cápsula 5°, flor 0°.
- **Novo:** o ajuste usa o envelope simétrico min(f(p), f(espelho(p))). Os fones são simétricos e o corpo pode não ser.
  O entalhe das almofadas continua usando o corpo real de cada lado.

### 2.6 Composição, renders, validação
- `compose_dotopia.py`: 12 combinações novas e enquadramentos por corpo; olhar por `gazepose`.
- `render_bodies_final.sh`: renders finais, turntables e showcases. `run_body_iteration.sh`: iterações artísticas.
- `body_silhouette_metrics.py`: IoU de silhueta. `crop_references.py`: recortes das referências.
- `validate_avatar.py` estendido para os 5 corpos: continuidade, silhueta, contratos, modularidade, GLB e diagnóstico
  facial.
- `run_phase3_t01.sh`: cadeia completa. `make_body_sheets.ps1`: folhas. `package_review_phase3_task01.ps1`: pacote.

## 3. Decisões arquiteturais

| # | Decisão | Tipo | Motivo |
|---|---|---|---|
| D1 | Olhar = tabela de transformações rígidas por olho (`eye_left/right`); `eyes_gaze` fica em repouso | [fato] implementado · contrato aditivo | rotação em pivô não acompanha superfícies não esféricas |
| D2 | Limites de olhar e rolagem por corpo, registrados como restrição de forma | [fato] | os olhos são rígidos e a curvatura muda sob eles; limite menor = menos flutuação |
| D3 | Meta de folga facial 0,6 mm, garantida por lift adaptativo | [proposta] meta · [fato] implementação | z-fighting à distância; não engrossa os olhos |
| D4 | Cápsula na família `sdf_body` (catálogo dizia `radial_body`) | [fato] catálogo atualizado | é um segmento varrido, não um perfil radial |
| D5 | Flor = estrela de Fourier (iter-01); 3 alternativas testadas e rejeitadas | [fato] | as alternativas criavam gomos, vales em V ou um cacho de esferas |
| D6 | Copo do fone inclinável + envelope simétrico | [fato] genérico | laterais inclinadas e corpos assimétricos; esfera e bunny inalterados |
| D7 | Contrato `1.0.0-experimental` mantido; campos novos opcionais: `gaze_mode`, `gaze_table`, `surface_adherence`, `face_clearance`, `restrictions`, `cup_tilt_deg` | [fato] | compatível com contratos antigos; o schema aceita propriedades adicionais |
| D8 | Saídas da T03 em `previews/phase-03-bodies/` e `exports/experimental/phase-03/` | [fato] | preservar a evidência da T02 (ver §7.4, dois arquivos sobrescritos antes disso) |

Nenhuma lógica de renderer específica de corpo: o mod lê o contrato e a tabela, iguais para todos os corpos.

## 4. Arquivos

**Novos:**
- `scripts/lib/dotopia/`: `bodies.py`, `facefit.py`, `gazepose.py`, `joblock.py`.
- `scripts/`: `blender_job.py`, `run_phase3_t01.sh`, `package_review_phase3_task01.ps1`.
- `scripts/validate/`: `analyze_body_shapes.py`, `body_silhouette_metrics.py`, `hash_components.py`,
  `test_blender_lock.py`.
- `scripts/render/`: `render_bodies_final.sh`, `run_body_iteration.sh`, `make_body_sheets.ps1`, `crop_references.py`.
- `source/bodies/`: `body_{capsule,rounded_triangle,flower}.params.json` e `.blend`.
- `source/bodies/contracts/`: `body_{capsule,rounded_triangle,flower}.contract.json`.
- `docs/specifications/bodies/body_*-spec.md` (3) e `docs/specifications/data/body_batch1_analysis.json`.
- `previews/phase-03-bodies/**`: iterações, renders finais, folhas, validação, diagnósticos, logs.
- `exports/experimental/phase-03/*.glb` (25 arquivos).

**Alterados:**
- Geração e composição: `avatar_components.py`, `compose_dotopia.py`, `render_avatar.py`, `export_avatar_glb.py`.
- Biblioteca: `accessories.py`, `contract.py`, `clearance.py`, `dotopia/__init__.py`.
- Validação: `validate_avatar.py`, `validate_contracts.py`, `collect_regression.py`, `run_face_regression.sh`,
  `run_phase1_regression.sh`, `verify_review_package.py`; guarda do lock em 5 scripts.
- Dados e docs: `catalog/catalog.json`, `source/faces/faces.params.json`, ADR-0002/0003/0004,
  `runtime-integration-handoff.md` (r2), `PROJECT_STATUS.md`, `CLAUDE.md`.
- Componentes regenerados: rostos de esfera e bunny (olhos via lift adaptativo), contratos de esfera e bunny (campos
  novos), `acc_headphones.blend` (5 variantes).

**Intocados (verificado por hash):** malhas de corpo da esfera e do bunny, Golden Sphere, arquivos da Fase 1, traços
faciais de esfera e bunny.

## 5. Especificações do modelo

Specs por corpo: `docs/specifications/bodies/` (referência, silhueta, proporção, simetria, curvatura, regiões, perfil
de profundidade, rosto, encaixes, algoritmo, suposições).

| Item | Cápsula | Triângulo | Flor |
|---|---|---|---|
| Referência | ícone ref_02 (sem render 3D) | ícone ref_02 + preset amarelo ref_01 | ícone ref_02 + preset branco ref_01 |
| Largura × altura × profundidade (m) | 1,024 × 0,701 × 0,686 | 1,031 × 0,949 × 0,739 | 1,001 × 1,001 × 0,836 |
| IoU frontal vs referência | 0,984 | 0,958 | 0,994 |
| Família / algoritmo | sdf_body / estádio varrido | radial_body / estrela de Fourier (k = 3n) | radial_body / estrela de Fourier (k = 6n, fase 45°) |
| Fonte: vértices / tris | 21.988 / 43.972 | 25.252 / 50.500 | 28.500 / 56.996 |
| Runtime: vértices / tris | 1.847 / 3.690 | 1.395 / 2.786 | 1.750 / 3.496 |
| Erro de superfície runtime (centro das faces) | 1,15 mm | 3,35 mm | 3,58 mm |
| Olhos (centro, R) | ±0,206; +0,10 (interpretação) | ±0,206; +0,385 (altura medida) | ±0,201; +0,187 (medido) |
| Olhar (yaw / pitch, rolagem) | ±4° / ±3°, 0 | ±4° / ±3°, 0 | ±6° / ±4°, 2,8 |
| Fones: inclinação do copo / folga da moldura | 5° / 8,0 mm | 30° / 11,7 mm | 0° / 5,65 mm |

**Orçamento por avatar (runtime, tris):** olho 96 × 2, traço 120 × 2; fones = moldura 900 + almofadas 260 × 2.

| Composição | Tris | Meta |
|---|---|---|
| cápsula + rosto | 4.122 | ≤ 6.000 |
| cápsula + rosto + fones | 5.542 | ≤ 6.000 |
| triângulo + rosto | 3.218 | ≤ 6.000 |
| triângulo + rosto + fones | 4.638 | ≤ 6.000 |
| flor + rosto | 3.928 | ≤ 6.000 |
| flor + rosto + fones | 5.348 | ≤ 6.000 |

- Morphs: olhos `blink`/`hide`, traço `relax_mid`/`relax_line`/`relax_vanish`; corpos novos sem morphs.
- Draw calls por avatar: 5 (sem fones) ou 8 (com fones), um material por peça.
- Texturas: as compartilhadas da Fase 2 (detalhe do fuzzy e matcaps); nenhuma textura nova.
- Tamanho dos GLBs: §7.3.

## 6. Evidência visual

Pasta: `previews/phase-03-bodies/` (renders inspecionados um a um neste ciclo).

| Folha | Conteúdo |
|---|---|
| `sheets/00_body_collection_contact_sheet.png` | 5 corpos, branco smooth, frente e 3/4 |
| `sheets/01_capsule_reference_comparison.png` | ícone, sobreposição de silhuetas, frente/3/4/lateral |
| `sheets/02_triangle_reference_comparison.png` | ícone + preset da galeria, sobreposição, vistas |
| `sheets/03_flower_reference_comparison.png` | ícone + preset da galeria, sobreposição, vistas |
| `sheets/04_body_multiview.png` | frente, lateral, traseira e 3/4 dos 3 corpos |
| `sheets/05_source_runtime_comparison.png` | fonte A × runtime B |
| `sheets/06_topology_comparison.png` | wireframes fonte × runtime |
| `sheets/07_material_variations.png` | 4 composições × A/B por corpo |
| `sheets/08_modular_composition.png` | 5 cores por corpo, mesmas malhas |
| `sheets/09_attachment_validation.png` | fones em 4 vistas por corpo |
| `sheets/10_facial_animation_comparison.png` | relax_in quadro a quadro (3/4 e rasante) e olhar nos limites |
| `final/turntable/<corpo>/turntable_<corpo>_A.mp4` | 36 quadros, 12 fps, estúdio |
| `final/anim/<composição>/showcase_*_B.mp4` | 12 s, runtime, composições com fones |

**Inspeção (o que vi):**
- **Cápsula:** proporção e tampas iguais ao ícone, sem quina na junção. Lateral quase circular (suposição). Fones nas
  pontas, simétricos.
- **Triângulo:** cantos e lados iguais ao ícone, volume inflado. O amarelo fuzzy lembra bem o preset da galeria (sem os
  óculos e a gravata, que não fazem parte deste batch). Os copos inclinados assentam nas laterais.
- **Flor:** 6 lóbulos no mesmo giro da referência; rosto liso. Discrepância remanescente: na lateral, os vales aparecem
  como dois vincos horizontais suaves.
- **Fuzzy A:** as pontas das fibras clareiam a borda (franja clara em ciano e magenta), como na Fase 2. Material
  inalterado, por instrução.

## 7. Validação

### 7.1 `validate_avatar.py` — 565/567
Arquivo: `previews/phase-03-bodies/validation/validation_avatar.json`. Dos checks dos corpos novos, 348/350 passam.

| Categoria | Aprovados | O que cobre |
|---|---|---|
| geo | 313/313 | malhas fechadas, χ, não-manifold, faces degeneradas, erro SDF, continuidade, silhueta |
| budget | 19/19 | runtime ≤ 4.000 (corpo) e ≤ 6.000 (avatar) |
| rig | 38/38 | hierarquia semântica, anchors, bones `eye_left/right` |
| face | **109/111** | folga ≥ 0,6 mm em todos os estados e quadros do showcase; regressão por render |
| acc | 20/20 | almofadas a 2,0 mm; moldura ≥ 4 mm via contrato |
| contract | 1/1 | schema dos 5 contratos |
| anim | 7/7 | clipes compartilhados, sem clipes por corpo |
| mat | 10/10 | grafo de material independente de cor e corpo |
| modular | 5/5 | componentes compartilhados por hash |
| glb | 41/41 | exportação, reimportação, showcase × Blender |
| regression | 2/2 | Fase 1 e hashes |

**Falhas (2):**
- `face.render_regression.avatar_flower_white_smooth.B` e `...avatar_flower_pink_fuzzy_relaxed.B`: falha `three_quarter:113:left:frag`. No quadro 113 (meio do `relax_in`, olho com 5 px de altura) uma ponta de 4 px fica separada do olho por 1 px. Reexecutei os quadros 110–116 em 768 e 1024 px: **0 falhas** (check diagnóstico `face.render_regression_flower_f113_highres_diagnostic`). [hipótese] amostragem da ponta fina em 512 px; a geometria tem folga ≥ 0,68 mm em todos os quadros. Não alterei o teste nem o limiar.

**Mudanças de critério feitas neste ciclo (declaradas):**
- `geo.surface_continuity`: o diedro bruto (limites fonte 4°, runtime 12°, que eu tinha escolhido sem base) reprovava a flor (runtime 31,5°) e o triângulo (17,6°). Isso acontece porque o próprio campo analítico gira 36,5° entre centros vizinhos nos vales da flor. O critério novo mede o **excesso** do diedro sobre a rotação da normal analítica (detector de costura/vinco independente da tesselação), com limites de 3° (fonte) e 8° (runtime).

  | Malha | Excesso máx. | Diedro bruto máx. | Rotação analítica máx. |
  |---|---|---|---|
  | flor runtime | 3,0° | 31,5° | 36,5° |
  | flor fonte | 1,9° | 12,8° | 13,0° |
  | triângulo runtime | 2,8° | 17,6° | 18,5° |
  | cápsula runtime | 0,96° | 6,9° | 6,9° |

  Os valores brutos continuam no JSON.
- Bug no meu código encontrado pela validação na rodada anterior: o lift adaptativo do traço não incluía o estado de repouso (`stroke_state_weights`). Com isso, a folga do traço ficava em 0,55 mm sob o olhar no triângulo. Corrigido. Na rodada final todos os checks de folga do traço passam.

**Folga mínima medida nos 360 quadros do showcase** (todas ≥ 0,6 mm):

| Composição | Folga mínima |
|---|---|
| preset_pixie | 0,600 mm |
| esfera | 0,736 mm |
| cápsula | 0,773 mm |
| triângulo | 0,849 mm |
| flor | 0,680 mm |

### 7.2 Regressões
Arquivo: `previews/phase-03-bodies/validation/regression_results.json` (`all_pass: false`, ver as 2 linhas reprovadas abaixo).

| Teste | Resultado |
|---|---|
| Arquivos da Fase 1 (5) com hash idêntico | ✅ |
| `validate_golden` em rodada nova | ✅ (JSON restaurado, hash `cf03aa30…`) |
| Malhas de corpo esfera/bunny + Golden Sphere (10 malhas) | ✅ idênticas (`hashes_before_t03.json` × `hashes_after_t03.json`) |
| Traços faciais esfera/bunny | ✅ idênticos |
| Olhos esfera/bunny | **mudaram por design** (lift adaptativo, pedido 4.2) |
| Contratos (5) | ✅ |
| Regressão facial: o teste detecta o artefato da T01 (`pixie_golden`) | ✅ (20 falhas esperadas) |
| Regressão facial: preset_pixie B/A, esfera, cápsula ×2, triângulo ×2 | ✅ 0 falhas (61 quadros × 3 vistas; A: 48) |
| Regressão facial: flor branca e flor rosa relaxed | ❌ 1 quadro cada (ver §7.1) |

### 7.3 Contratos e GLB
- `validate_contracts.py`: **5/5** contratos válidos contra o schema e as regras cruzadas.
- GLBs experimentais: **25** arquivos em `exports/experimental/phase-03/` (os da esfera, do bunny e do preset_pixie regenerados, mais 15 do Batch I). Tamanhos do Batch I:

  | Corpo | corpo | rosto | fones | comp. com fones | comp. relaxed |
  |---|---|---|---|---|---|
  | cápsula | 139 KB | 125 KB | 32 KB | 242 KB | 238 KB |
  | triângulo | 119 KB | 125 KB | 33 KB | 222 KB | 213 KB |
  | flor | 137 KB | 125 KB | 33 KB | 240 KB | 236 KB |

  Os showcases exportados conferem com o Blender nos quadros 1/75/115/160/200 (Hausdorff máx. ≤ 3,2·10⁻⁷ m), com reimportação de 8 malhas. Experimental: **não** testado no Minecraft.

### 7.4 Reconciliação de contagens da T02 (pedido 4.3)

| Item | Relatório T02 | JSON / artefato | Situação |
|---|---|---|---|
| Arquivos da Fase 1 com hash idêntico | "7 arquivos" | `phase1_baseline_hashes.json` lista **5** | **divergente**: o correto é 5 |
| Quadros da regressão facial (B) | "59 frames × 3" | `face_regression.json`: **61** (40–52, 105–128, 268–291, inclusivos) | **divergente**: o correto é 61 |
| Quadros da regressão facial (A) | "46 × 3" | **48** (105–128, 268–291) | **divergente**: o correto é 48 |
| Validação | 213/213 e categorias | `validation_avatar.json`: 213/213 | confere |
| "Corpos com hash de vértices idêntico (4 malhas)" | sem artefato JSON | — | não verificável a partir dos arquivos da T02; na T03 a verificação virou artefato (`hashes_before_t03.json` / `hashes_after_t03.json`, 26 malhas) |

Também registro dois artefatos de trabalho da T02 sobrescritos no início da T03, antes de eu separar as saídas por fase:
- `previews/phase-02-avatar-system/components.json`
- `previews/phase-02-avatar-system/compositions.json`

Não há cópia deles no pacote da T02. Os relatórios, o pacote e os JSONs de validação e regressão da T02 estão
intactos. A partir daí todas as saídas da T03 vão para `phase-03`.

### 7.5 Lock
`test_blender_lock.py`: **9/9**. Casos: atomicidade, espera limitada, corrida de 8 processos, PID morto, reuso de PID,
dono vivo vence, falha libera, execução direta recusada, wrapper OK. Em uso real neste ciclo: renders órfãos
(processos meus, encerrados por mim) deixaram o lock e o build seguinte o recuperou.

## 8. Autocrítica

- **Olhar no triângulo:** 1,75 mm de flutuação no limite de 4°, acima da meta de 1 mm. O olho é uma peça rígida e a
  curvatura do triângulo muda sob ele. Testei limites menores, rolagem 0 e ajuste de mínimos quadrados (Kabsch); este
  último só troca flutuação por penetração. Não resolvi no nível do asset.
- **Amplitude do olhar reduzida** em 3 corpos (±4–6° contra ±12° na esfera): o olhar fica menos expressivo nesses
  corpos.
- **Lateral da flor:** os vincos dos vales persistem. As três alternativas foram piores; nenhuma correção definitiva.
- **Critério de continuidade trocado durante o ciclo.** O diedro bruto reprovou (flor runtime 31,5°) porque depende da
  tesselação. Troquei por "excesso do diedro sobre a curvatura analítica", definido antes de rodar. Os valores brutos
  continuam no JSON. Revisem se o critério novo é aceitável.
- **Regressão facial da flor:** reprova em 512 px (fragmento de 4 px na ponta do olho achatado, quadro 113, 3/4).
  Passa em 768 e 1024 px. Mantive a falha registrada; não ajustei o teste.
- **Bug encontrado e corrigido no meu código:** os pesos de estado do traço não incluíam o repouso. A validação pegou
  (0,55 mm no triângulo) e a rodada final já usa a correção.
- **Olhos da cápsula:** posição é interpretação (não há render 3D da cápsula nas referências).
- **Dois artefatos de trabalho da T02 sobrescritos** (§7.4): falha minha de isolamento, corrigida no meio do ciclo.

## 9. Bloqueios / decisões pendentes

1. **Aprovação visual** dos três corpos e das 12 composições: Breno.
2. **Olhar em corpos não esféricos.** Opções:
   - (a) aceitar os limites reduzidos e a flutuação residual (triângulo 1,75 mm);
   - (b) morphs corretivos de olhar (4 por olho, conduzidos pelo mod a partir do olhar; lógica genérica);
   - (c) olhos que se conformam em runtime (mais custo no mod).

   [proposta] (a) agora, (b) se a revisão visual reprovar o triângulo.
3. **Meta de folga 0,6 mm:** confirmar com o Felipe a profundidade do buffer e o near plane do renderer (Q11).
4. **Novo requisito do loader:** animação de nó em `eye_left/right` (translação + rotação) junto com morphs (Q12 do
   handoff).
5. Lateral da flor: decisão artística (aceitar os vincos suaves ou pedir outra abordagem).

## 10. Próximos passos (após aprovação)

- Ajustes visuais pedidos na revisão (máx. 3 iterações por corpo).
- Batch II (Frog, Heart, Butterfly, Rosette, Polygon, Diamond) **somente** após aprovação deste batch.
- Se escolhida a opção 2(b), morphs corretivos de olhar como componente genérico para todos os corpos.
- Prova de conceito no mod com uma composição de cada família (radial e sdf), usando o handoff r2.

*DOTOPIA — Every companion is unique.*

# DOTOPIA — Relatório Fase 2 · Task 02 — Sistema modular de avatares: refinamento e prontidão de produção

| Campo | Valor |
|---|---|
| Fase | Fase 2 — sistema modular de avatares (antes chamada "Golden Composite: Pixie") |
| Tarefa | Task 02 — Modular Avatar System: Refinement & Production Readiness |
| Data | 2026-12-09 |
| Revisão | r1 |
| Autor | Claude Code (Claude Opus 5.5) |
| Status | **Entregue para revisão.** Validação técnica 213/213; regressão da Fase 1 66/66 + hashes intactos; regressão facial por render aprovada nas 3 composições do T02 e **falhando na composição do T01** (o teste detecta o artefato original). **Não aprovado visualmente:** aguarda o Breno e a revisão do ChatGPT. Renderer do Minecraft **não** validado (GLB experimental) |
| Relatório anterior | `reports/phase-02/task-01-report.md` (preservado) |
| Review package | `review-package/phase-02/task-02/` |

> Convenção: **[fato]** = verificado por execução/medição neste ciclo · **[hipótese]** = inferência não comprovada ·
> **[proposta]** = recomendação para decisão.

## 1. Resumo executivo

- **[fato] Direção de produto registrada como permanente.** DOTOPIA é um sistema universal de companions de
  Breno e Felipe. Pixie (do Breno) e Red (do Felipe) são exemplos, não mascotes. Registro em `CLAUDE.md` e
  `docs/architecture/product-direction.md`. Scripts, composições e exports novos usam nomes genéricos
  (`avatar_*`, `preset_pixie`). Relatórios históricos foram preservados.
- **[fato] `mat_fuzzy` compartilhado refinado** em 2 iterações (de 3 permitidas), medido em 6 cores × esfera e
  bunny, com câmera e luz idênticas:
  - **Fonte:** brilho relativo ao `mat_smooth` passou de 0,25 para **0,61**, e saturação de 0,27 para **0,69**
    (2,4× o T01). As fibras ficaram mais curtas e menos densas. Volume ↑ em relação ao T01.
  - **Runtime:** novo shader *matcap split* (difuso × cor × detalhe + highlight neutro). Granulação de alta
    frequência **−75 %** (0,13 → 0,032) e volume ↑ (1,03 → 1,075). Mesmo grafo para todas as cores, sem ajuste
    por cor.
  - Fidelidade de cor contra referência: **não confirmada** (referências de cor indisponíveis).
- **[fato] Acessórios escuros:** a mesma técnica, com acabamentos acetinado e fosco, dá volume legível com
  contraste p95−p05 **9,3×** o T01. O preto não foi clareado globalmente: luminância média de 0,0066 para 0,0167.
  Highlight cinza neutro; fones simétricos; nenhum detalhe novo.
- **[fato] Rosto refeito sem afundamento**:
  - morphs `blink`/`hide` nos olhos e `relax_mid`/`relax_line`/`relax_vanish` no traço;
  - a troca de visibilidade acontece em estados de forma idêntica;
  - as peças de runtime são ajustadas à **malha de runtime**.

  Novos testes de regressão:
  1. geométrico: os 360 frames da animação combinada;
  2. cobertura contínua;
  3. por render: 3 ângulos e frames intermediários. Este teste **passa** no T02 e **falha** na composição
     arquivada do T01, com 20 ocorrências de fragmentação ou sumiço.
- **[fato] Achado e corrigido no sistema compartilhado:** na esfera, o traço relaxado (medido no bunny) se
  fundia num "w" entre os olhos. Nova regra genérica: o traço é posicionado em relação ao olho e escalado pelo
  espaçamento de olhos de cada corpo. Bunny inalterado (fator 1); esfera 0,58.
- **[fato] Contrato genérico de attachment por corpo** (`1.0.0-experimental`):
  - schema JSON próprio; os 2 contratos validam;
  - slots: olhos, expressão, óculos, chapéus, fones, laço/gravata, laterais e topo;
  - keepouts e movimento secundário.

  O **check de clearance agora roda dentro do loop de composição**: `compose_dotopia.py` falha se houver
  colisão. Os 7/7 passam.
- **[fato] 6 presets de validação genéricos + 1 de teste** compostos com os mesmos componentes. A folha principal
  mostra diversidade (2 corpos, 2 materiais, 6 cores, fones opcionais). Nenhuma composição é apresentada como
  Red.
- **[fato] Handoff de runtime para o Felipe:** `docs/architecture/runtime-integration-handoff.md`. Cobre GLB,
  eixos, escala, rig, morphs, contratos, shader, texturas, animação, budgets, shells e 11 perguntas abertas.
  O documento afirma que export/reimport no Blender ≠ compatibilidade com o Minecraft. O repositório do mod não
  foi tocado.
- **[fato] Risco medido e não resolvido:** na animação combinada (olhar + piscar), a folga mínima entre o olho de
  runtime e o corpo cai para **0,05 mm** na esfera e **0,10 mm** no bunny. Continua positiva, sem penetração, mas
  pode gerar z-fighting à distância (§8).

## 2. Implementação

### 2.1 Direção de produto
- `CLAUDE.md`: seção permanente "Direção de produto". `docs/architecture/product-direction.md`: identidades
  tratadas com igualdade, Pixie = preset de teste, Red sem referência confirmada e não modelada.
- Renomeações sem git (regra: não alterar o repositório da pasta pessoal):
  - `pixie_components` → `avatar_components`;
  - `render_pixie` → `render_avatar`;
  - `validate_pixie` → `validate_avatar`;
  - `export_pixie_glb` → `export_avatar_glb`;
  - composição `pixie_golden` → `preset_pixie`.

  Tabela completa em `docs/architecture/pipeline-overview.md`.

### 2.2 Material fuzzy (`dotopia/fuzzy.py`, `dotopia/shading.py`)
- **Fonte (Cycles):**
  - oclusão das fibras 0,55 → 0,82;
  - albedo 0,72 → 0,84 × cor linear;
  - detalhe ±0,2 → ±0,15;
  - fibras promo 30k×7, 11 mm, r 0,6 mm → 24k×5, 7 mm, r 0,4 mm;
  - ganho de cor das fibras 1,5 → 1,2.
- **Runtime (padrão):** `cor = D(n)·(0,84·lin(cor))·(1 ± 0,12·detalhe) + S(n)·0,12`, com dois matcaps
  gerados do modelo de luz medido na Fase 1:
  - D: wrap 0,06, oclusão 0,62;
  - S: lobo + faixa medida + rim.

  O grão fino de 60–200 ciclos foi removido.
- **Fur shells:** congeladas (`material_shell`), opcionais e não expandidas.
- **Fonte da verdade:** os parâmetros vivem no código. `source/materials/mat_fuzzy.params.json` virou registro
  gerado; nenhum script lê mais esse JSON como override.
- Ferramentas: `run_material_iteration.ps1` (renders A/B de 6 cores × 2 corpos + referência smooth) e
  `material_metrics.py`.

### 2.3 Acessórios (`dotopia/materials.py`)
- `ACCESSORY`: highlight compartilhado (`chroma` 0,2 dessatura a cor quente da luz no termo especular) e
  acabamentos `satin` (spec 0,30) e `matte` (0,13).
- `ACCESSORY_PARTS` define a cor própria de cada peça (`#141418`, `#1E1E23`), independente do corpo.
- Métrica por máscara de objeto: nova opção `--mask` em `render_avatar.py` e `accessory_metrics.py`.

### 2.4 Rosto (`dotopia/expressions.py`, `avatar_components.py`, `dotopia/meshsdf.py`)
- Morphs sem afundamento e curva `relax_in` em 21 frames (`relax_out` = inversão temporal):
  1. piscar (0–5);
  2. traço surge sobre a linha do olho fechado, cobertura 106 % (5–7);
  3. olho some por baixo (7–9);
  4. traço vai da linha à forma intermediária (9–15);
  5. forma relaxada final (15–21).
- `MeshSDF` (distância assinada por BVH) ajusta as peças `_rt` à malha de runtime, com lift próprio: olho
  1,8 mm, traço 2,4 mm.
- Nova regra de layout do traço por espaçamento de olhos (`faces.params.json`: `template_eye_centre_R`,
  `scale_with_eye_spacing`).

### 2.5 Contrato e clearance (`dotopia/contract.py`, `dotopia/clearance.py`)
- `source/bodies/contracts/body_{bunny,sphere}.contract.json`, com schema em
  `schemas/body-attachment-contract.schema.json` e validação em `validate_contracts.py` (stdlib).
- `clearance.check_composition` testa cada peça contra:
  - o SDF analítico (fonte) ou a malha de runtime (runtime);
  - os keepouts;
  - todas as combinações de extremos do movimento secundário.

  É chamado pelo `compose_dotopia.py`, que termina com código 1 se falhar, e pelo `validate_avatar.py`.

### 2.6 Testes, export, folhas
- `face_regression.py`:
  - render frente/3⁄4/rasante, com fundo transparente e acessórios ocultos;
  - componentes conexos de pixels escuros por olho;
  - critérios: ≤ 1 componente e área ≥ 60 % do olho fechado fora de piscadas.
- `validate_avatar.py`: validação geral, 213 checks.
- `run_phase1_regression.sh`: roda o `validate_golden.py` inalterado e restaura o JSON da Fase 1 byte a byte.
- `collect_regression.py`: agrega os resultados de regressão.
- `export_avatar_glb.py`: 10 GLBs experimentais, com o contrato do shader nos extras dos materiais.
- `make_avatar_sheets.ps1`: 8 folhas de revisão.

## 3. Decisões arquiteturais

| Decisão | Registro | Status |
|---|---|---|
| Contrato genérico de attachment por corpo + gate de clearance no loop de composição | ADR-0002 (seção T02) | proposta, aguarda revisão |
| Expressões sem afundamento; troca de visibilidade em estados de forma idêntica; runtime ajustado à malha de runtime; regra de layout por espaçamento de olhos | ADR-0003 (seção T02) | proposta, aguarda aprovação visual |
| Shader de runtime *matcap split* para fuzzy e acessórios; parâmetros no código | ADR-0004 (seção T02) | proposta; renderer não validado |
| Direção de produto: sistema universal, identidades com igualdade, nomes genéricos | `CLAUDE.md`, `product-direction.md` | permanente (instrução do Breno/ChatGPT) |

- **[fato]** `mat_smooth` e a baseline Golden Sphere não foram tocados. Os 7 arquivos da Fase 1 têm hash
  idêntico.
- **[proposta]** O mod consome componentes (corpo, rosto, acessório) e compõe por nomes de bones; os GLBs
  completos servem para teste visual.

## 4. Arquivos

**Novos**
- Biblioteca: `scripts/lib/dotopia/{materials,meshsdf,clearance,contract,expressions}.py`.
- Geração e composição: `scripts/generate/build_materials.py`.
- Validação:
  - `scripts/validate/{material_metrics,accessory_metrics,face_regression,validate_contracts,collect_regression}.py`;
  - `scripts/validate/{run_face_regression,run_phase1_regression}.sh`.
- Render: `scripts/render/{run_accessory_shading,render_avatar_final}.sh`, `scripts/render/make_avatar_sheets.ps1`.
- Orquestração: `scripts/run_material_iteration.ps1`, `scripts/package_review_phase2_task02.ps1`.
- Dados e schema: `schemas/body-attachment-contract.schema.json`, `source/bodies/contracts/*.contract.json`,
  `source/bodies/body_sphere.blend`.
- Matcaps: `source/materials/matcap_{fuzzy,accessory}_{diffuse,highlight}.png`, `accessory_finishes.json`.
- Docs: `docs/architecture/{product-direction,runtime-integration-handoff}.md`.

**Modificados**
- Biblioteca: `scripts/lib/dotopia/{fuzzy,shading}.py`.
- Scripts renomeados e generalizados:
  - `scripts/generate/avatar_components.py`;
  - `scripts/compose/compose_dotopia.py`;
  - `scripts/render/render_avatar.py`;
  - `scripts/validate/validate_avatar.py`;
  - `scripts/export/export_avatar_glb.py`;
  - `scripts/validate/verify_review_package.py` (agora aceita pacote e lista por argumento).
- Dados: `source/faces/faces.params.json`.
- Docs e status: `docs/adr/ADR-000{2,3,4}*.md`, `docs/architecture/pipeline-overview.md`,
  `exports/experimental/phase-02/README.md`, `CLAUDE.md`, `reports/PROJECT_STATUS.md`.

**Gerados (fonte → runtime)**
- `source/composites/{avatar_sphere_white_smooth, preset_pixie, avatar_sphere_coral_smooth, avatar_sphere_blue_fuzzy, avatar_bunny_purple_smooth_hp, avatar_bunny_lime_smooth, test_sphere_pink_fuzzy_hp}.blend`.
- `exports/experimental/phase-02/*.experimental.glb` (10) + `exports.json`.

**Evidência:** `previews/phase-02-avatar-system/`
- `material/{before,iter-01,iter-02,final,smooth_ref}`;
- `accessory_shading/`;
- `face_regression/`;
- `final/{diversity,anim}`;
- `sheets/`;
- `validation/`;
- `iterations.md`.

**Arquivado (sem apagar):** exports do T01 em `exports/experimental/phase-02/_task01/`; evidência "antes" do
material em `previews/phase-02-avatar-system/before/`. As composições do T01 (`pixie_golden.blend`,
`bunny_*`, `sphere_pink_fuzzy_hp.blend`) seguem em `source/composites/`; `pixie_golden.blend` é usada como "antes"
no teste facial.

## 5. Especificações do modelo

| Item | Valor |
|---|---|
| Eixos / unidades | Blender Z-up, frente −Y; glTF Y-up, frente +Z; 1 m = 1 bloco; R = 0,5; centro do corpo a 0,75 |
| Rig | 14 bones (root > hover > body_motion > body > face > eyes_gaze > eye_left/right; anchors) — rígido, sem skinning |
| Corpos runtime | `body_sphere_rt` 2.700 tris · `body_bunny_rt` 3.706 tris (inalterados; hash verificado) |
| Rosto runtime | olho 96 tris (morphs `blink`, `hide`) · traço 120 tris (`relax_mid`, `relax_line`, `relax_vanish`) |
| Lifts | fonte olho 1,2 mm / traço 1,8 mm · runtime olho 1,8 mm / traço 2,4 mm |
| Traço relaxado | escala por espaçamento de olhos: bunny 1,0 · esfera 0,58 (espessura × √s) |
| Fones | moldura 900 + 2 × 260 tris por corpo (`shape_fit`), folga mínima 2,0 mm (7/7 composições, 4 estados de orelha no bunny) |
| Totais runtime | esfera + rosto 3.132 · bunny + rosto + fones 5.558 (orçamento proposto ≤ 6.000) |
| Material fuzzy runtime | `D·(0,84·lin(cor))·(1±0,12·det) + S·0,12`; texturas 512² |
| Acessórios runtime | `D_acc·lin(cor_peça) + S_acc·{0,30 satin, 0,13 matte}`, `chroma` 0,2 |
| Animação | idle 4 s; showcase 12 s em loop exato; relax_in/out 21 frames a 30 fps; sway das orelhas ≤ 0,44 (≈ 3,5°) |
| GLBs | 10 arquivos, 33 KB a 1,36 MB (com shells) |

## 6. Evidência visual

Todas as imagens foram renderizadas e **inspecionadas** neste ciclo. Ficam em
`previews/phase-02-avatar-system/sheets/` e cópias no pacote:

| Folha | Conteúdo | O que mostra |
|---|---|---|
| `00_avatar_diversity_contact_sheet.png` | 6 presets, A frente, A 3⁄4, B frente | diversidade do sistema; nenhum personagem em destaque |
| `01_material_shared_comparison.png` | smooth A / fuzzy A / fuzzy B / smooth B × 6 cores (bunny) | fuzzy e smooth sob a mesma câmera e luz |
| `02/03_fuzzy_before_after_{bunny,sphere}.png` | T01 vs T02, A e B × 6 cores | runtime sem granulação; fonte mais clara e saturada |
| `04_multicolour_validation.png` | final, A/B × esfera/bunny × 6 cores | mesma resposta em todas as cores |
| `05_accessory_shading_comparison.png` | antes/depois (frente ampliada, 3⁄4), fonte, máscara | volume e highlight neutro sem clarear o preto |
| `06_facial_transition_comparison.png` | relax_in f105–126, T01 vs T02, frente/3⁄4/rasante | T01: o rosto some (f113) e fragmenta (f115); T02: contínuo |
| `07_facial_transition_source_and_sphere.png` | relax_in T02: fonte A (bunny) e runtime B (esfera) | mesmo contrato em ambas as variantes e corpos |

**Vídeos** (showcase de 12 s, runtime B, 15 fps):
- `animation_showcase_preset_pixie_B.mp4`;
- `animation_showcase_sphere_coral_B.mp4`;
- `animation_showcase_bunny_purple_hp_B_3q.mp4`, em 3⁄4, mostrando corpo + rosto + orelhas + fones juntos.

**Inspeção:**
- **[fato]** Diversidade: os 6 presets são legíveis em A e B. Olhos abertos neutros em 5 presets e relaxado no
  `preset_pixie`.
- **[fato]** Material: o runtime perdeu o "ruído de lixa" do T01. O volume fica claro na esfera e no bunny. O
  branco continua branco e o azul continua azul.
- **[fato]** Rosto: no T02 nenhum quadro intermediário mostra rosto vazio nem traço quebrado. A linha do olho
  fechado permanece visível por cerca de 0,2 s (f109–f115) antes de curvar; é uma característica do esquema, a
  ser julgada pelo Breno.
- **[hipótese]** A borda de fibras do `avatar_sphere_blue_fuzzy` na fonte A parece um halo mais grosso que no
  bunny; não foi medido.

## 7. Validação

Todos os itens abaixo foram executados neste ciclo:

| Validação | Resultado |
|---|---|
| `validate_avatar.py` | **213/213**: geo 112, face 35, rig 14, glb 14, acessórios 11, material 9, budget 7, animação 7, modular 2, regressão 2 |
| Rosto sem penetração (360 frames do showcase combinado, fonte e runtime) | passa; folga mínima 0,10 mm (bunny) / 0,05 mm (esfera), olho de runtime em frames de olhar + piscar |
| Cobertura facial contínua nas transições | passa; área mínima / olho fechado ≥ 0,95 (bunny) e ≥ 1,00 (esfera) |
| Regressão facial por render | `preset_pixie` B (59 frames × 3 vistas) **passa** · `preset_pixie` A (46 × 3) **passa** · `avatar_sphere_white_smooth` B (59 × 3) **passa** · `pixie_golden` T01 B **falha (20)**, como esperado |
| Gate de clearance no compose | 7/7 composições passam; folga mínima 2,0 mm; bunny em 4 combinações de sway |
| Contratos vs schema | 2/2 (`validate_contracts.py`, stdlib, mais regras cruzadas) |
| Material | grão do runtime −75 % (esfera e bunny); volume ↑; correlação de sombreamento entre cores ≥ 0,976; fonte com L/croma ↑ |
| Acessórios | mesmo shader e cor própria em 3 composições; contraste ×9,3; luminância média 0,017 |
| GLB | 10 exportados; showcase GLB vs Blender Hausdorff ≤ 1,8e-7 m (f1, 115, 200); morphs e clipes preservados; reimportação no Blender: 8 malhas, 5 com shape keys |
| Modularidade | componentes do bunny e da esfera com hash idêntico entre composições |
| Regressão Fase 1 | 7 arquivos com hash idêntico; `validate_golden.py` (inalterado) **66/66**; JSON da Fase 1 restaurado byte a byte |
| Corpos após reconstruir os componentes | hash de vértices idêntico antes/depois (4 malhas) |
| Pacote | `package_check.json`: **all_ok**, 20 arquivos; PNGs decodificam e não estão em branco; 3 MP4 decodificados de verdade (primeiro, meio e último frame); JSONs válidos; markdowns sem placeholders nem células vazias |

**Não validado:**
- renderer do Minecraft;
- lightmap × matcap;
- shaderpacks;
- loaders glTF do mod;
- fidelidade de cor contra referência.

Exportar e reimportar no Blender **não** estabelece compatibilidade com o Minecraft.

## 8. Autocrítica

- **Folga fina do olho em frames combinados (0,05–0,10 mm).** O pior caso ocorre quando o olhar desloca o olho
  sobre facetas da malha de runtime durante o piscar. Não resolvi nesta tarefa por limite de iterações e para não
  mexer no lift aprovado sem decisão. Opções: lift sensível ao olhar; mais segmentos no olho; depth bias no
  renderer (Q11 do handoff).
- **O teste facial precisou de 4 ajustes** (enquadramento, fundo, janela vizinha, janela em vista rasante) antes
  de medir só o rosto. Os critérios nunca mudaram; cada correção está em `iterations.md`. Mesmo assim, é um teste
  novo, e um teste por pixels tem limites: não vê z-fighting nem artefatos menores que 3 px.
- **Incidente de processo.** Por alguns minutos rodaram dois Blenders ao mesmo tempo, porque uma execução antiga
  ainda estava em segundo plano, e uma execução quebrou por bug meu. Não houve falta de memória; os resultados
  foram descartados e refeitos sozinhos.
- **Correlação entre cores no runtime caiu de 0,998 para 0,976.** É efeito esperado do highlight neutro (termo
  constante); não é ajuste por cor. Ainda assim, cores escuras ganham brilho relativo um pouco maior.
- **Volume medido da fonte** ficou menor que na iter-01 (0,29 vs 0,40), embora acima do T01. Priorizei
  brilho/saturação, que era a queixa.
- **O fuzzy da fonte ainda é mais escuro que o smooth** (L 0,61). Pode ser desejável (material macio absorve
  mais), mas sem referência de cor não há como confirmar.
- A regra de layout do traço (escala por espaçamento) é uma interpretação artística para corpos sem referência
  de olho relaxado. A esfera nunca teve referência de expressão relaxada.

## 9. Bloqueios / decisões pendentes

1. **Aprovação visual do Breno:**
   - material fuzzy (fonte e runtime);
   - acessórios;
   - novo esquema de transição facial (incluindo a linha de olho fechado por cerca de 0,2 s);
   - traço relaxado da esfera escalado.
2. **Revisão do ChatGPT:** ADR-0002/0003/0004 (seções T02) e contrato `1.0.0-experimental`.
3. **Felipe / dev do mod:** perguntas Q1–Q11 do handoff, sobretudo:
   - shader customizado (Q3);
   - Iris/OptiFine (Q4);
   - morphs no loader (Q5);
   - lightmap (Q9);
   - depth bias (Q11).
4. **Decisão sobre a folga do olho** em frames combinados: lift sensível ao olhar ou depth bias no renderer.
5. **Limpeza das composições do T01** em `source/composites/` (arquivar ou apagar), só com autorização.
6. Referências de cor dos presets para medir a fidelidade de cor.

## 10. Próximos passos

- **[proposta]** Após a aprovação: adotar o contrato como pré-requisito dos 9 corpos restantes da Fase 3, que
  **não** foram iniciados. Cada novo corpo gera contrato e passa no gate de clearance e no teste facial antes de
  qualquer render de apresentação.
- **[proposta]** PoC no mod (seção 13 do handoff): esfera + rosto em `mat_smooth`, depois bunny + fones em
  `mat_fuzzy`; capturas em frente/3⁄4/rasante voltam para o pipeline.
- **[proposta]** Resolver a folga do olho conforme a decisão do item 9.4 e reexecutar o mesmo teste.
- Pacote: `review-package/phase-02/task-02/` (verificado: `package_check.json` all_ok).

**Parei aqui:** sem Fase 3, sem novos corpos, sem personagens customizados.

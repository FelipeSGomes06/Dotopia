# DOTOPIA — V1 Release Candidate · Relatório

Fase: V1 Release Sprint · Tarefa: release candidate de assets · Data: 2026-12-12 · Revisão: r1
Status: **entregue, aguardando aprovação do Breno** · Nada validado no Minecraft · Sem aprovação artística.

## 1. Resumo executivo
- **Pronto para integração (RC):**
  - 11 corpos, rostos Oval e Dot, fones, coroa e gravata;
  - 10 cores e os materiais Smooth/Fuzzy;
  - catálogo V1, schema de configuração, contratos e handoff r7 (§19).
- **Combinações:** 1.760 teóricas, montadas em runtime a partir de 66 GLBs de componente.
- **Fase 4 · T02 suspensa em checkpoint** e adiada para depois do V1. Nada foi apagado.
- **Novos acessórios:** coroa e gravata, cada uma com 1 desenho canônico encaixado por corpo.
  - 1 iteração de refino cada;
  - 11/11 corpos aprovados nos checks automáticos.
- **QA de release:** GLBs 74/74, composições 33/33, catálogo OK.
- **Limitações principais:**
  - a coroa fica pequena ou quase escondida no sapo, e pequena no bunny e na roseta;
  - a coroa fica inclinada em coração, borboleta e losango;
  - nada foi testado no Minecraft.

## 2. Implementação
1. **Checkpoint da T02.** A cadeia foi parada às 09:50 sem nenhum Blender ativo.
   - Estado gravado em `reports/phase-04/task-02-progress.md` e `-state.json`, com o comando de retomada em `-progress-notes.json`.
   - Oval e Dot não foram tocados pela T02: os .blend são anteriores aos selos.
2. **Baseline.** Cópia byte a byte (sha256 no manifesto) dos pacotes selados:
   - Fase 3 · T04: corpos, rostos Oval e fones;
   - Fase 4 · T01: rostos Dot.
3. **Coroa e gravata.** Gerador novo `scripts/generate/acc_v1.py`, com SDF analítico e surface nets.
   - Coroa: aro e 5 pontas com bolinhas.
   - Gravata: 2 asas arredondadas e um nó central.
   - Encaixe por corpo:
     - coroa: busca do assento no topo, eixo entre a normal e o "para cima", aro assentado até 8 mm;
     - gravata: slot `neck_front`, mais baixo, com normal da superfície e folga de 1,5 mm.
   - Os dois são verificados contra a malha de runtime, os rostos Oval/Dot e os keepouts do bunny.
   - Saídas: `source/accessories/acc_{crown,bow_tie}.blend` e `.attachment.json` (transformação por corpo nos eixos glTF).
4. **Integração no pipeline:**
   - materiais `polished` e as cores próprias dos acessórios (`dotopia.materials`);
   - `compose_dotopia.py`: coroa no bone `head_anchor`, gravata no `body`, gravata na máscara de pelo, combos `v1_*`;
   - `export_avatar_glb.py -- --v1`;
   - cadeia `scripts/run_release_v1.sh`.
5. **Catálogo:**
   - `release: v1 | post_v1` em todos os itens, mais o bloco `release_v1` (escopo, padrão, fallbacks);
   - `schemas/companion-config.v1.schema.json`;
   - `catalog/default-companion-config.v1.json`.
6. **Release:** `scripts/package/assemble_release_v1.py` → `exports/release-v1-rc/` (108 arquivos, `RELEASE_MANIFEST.json`).
7. **QA:** `scripts/validate/qa_release_v1.py`.
8. **Documentação:**
   - handoff r7 §19;
   - roadmap r2;
   - PROJECT_STATUS;
   - CLAUDE.md (escopo final do V1).

## 3. Decisões arquiteturais
- **Um desenho por acessório, com transformação por corpo** (posição, rotação, escala uniforme) já aplicada no GLB `__<corpo>`.
  Nenhum acessório foi redesenhado por corpo. O runtime só parenteia ao nó.
- **Assento da coroa.** O aro pode afundar até 8 mm no topo, como um chapéu sobre superfície macia. As pontas e a parte alta nunca tocam o corpo.
  - Motivo: topos curvos ou ondulados não aceitam um aro rígido sem flutuar.
  - É uma interpretação artística, aberta à revisão.
- **Altura da gravata.** 1,25 × `neck_front`, porque as referências mostram a gravata na base do corpo.
  - A borboleta usa 1,12, porque o entalhe entre as asas inferiores é côncavo.
  - Cor fixa `#141418` acetinada, sem customização no V1.
- **Coroa dourada** `#E8B33F` com acabamento "polished" (spec 0,45, roughness 0,3), pela mesma técnica de matcap dos acessórios.
- **Fallbacks [proposta]:** material → Smooth; olho → Oval; acessório → nenhum; corpo → esfera; cor → branco.

## 4. Arquivos
- **Novos:**
  - `scripts/generate/acc_v1.py`, `scripts/run_release_v1.sh`;
  - `scripts/render/render_v1.sh`, `scripts/render/make_v1_sheets.ps1`;
  - `scripts/package/assemble_release_v1.py`, `scripts/package/stage_release_review.py`;
  - `scripts/validate/qa_release_v1.py`;
  - `schemas/companion-config.v1.schema.json`, `catalog/default-companion-config.v1.json`;
  - `source/accessories/acc_crown.*`, `source/accessories/acc_bow_tie.*`;
  - `exports/experimental/release-v1-rc/` (30 GLBs), `exports/release-v1-rc/`;
  - `previews/release-v1-rc/`.
- **Alterados:**
  - `scripts/lib/dotopia/materials.py`, `scripts/compose/compose_dotopia.py`, `scripts/export/export_avatar_glb.py`;
  - `scripts/package/make_review_zip.py` e `scripts/package/split_review_zip.py` (opção `--name`);
  - `catalog/catalog.json`;
  - `docs/architecture/runtime-integration-handoff.md` (r7), `docs/architecture/roadmap-v1.md` (r2);
  - `reports/PROJECT_STATUS.md`, `CLAUDE.md`.
- **Preservados (somente leitura):** pacotes selados da Fase 3 · T01–T04 e da Fase 4 · T01, e todo o estado da T02.

## 5. Especificações do modelo

| Acessório | Malha runtime | Largura (escala 1) | Escalas por corpo |
|---|---|---|---|
| coroa | 1.100 tris, fechada | 0,38 m | esfera 1,0 · bunny 0,62 · cápsula 0,62 · triângulo 0,7 · flor 0,7 · sapo 0,55 · coração 0,78 · borboleta 0,85 · roseta 0,48 · polígono 0,85 · losango 0,7 |
| gravata | 700 tris, fechada | 0,34 m | 1,0 em todos |

Pior avatar (corpo + rosto + acessório mais pesado = fones): 4.552 (esfera) a **6.282 (sapo)**, igual à Fase 3.
Coroa e gravata são mais leves que os fones.

## 6. Evidência visual
Quatro folhas, com Cycles CPU, 24 spp e 384 px (`previews/release-v1-rc/sheets/`):
1. `v1_01_crown_11_bodies.jpg`;
2. `v1_02_bow_tie_11_bodies.jpg`;
3. `v1_03_catalog_overview.jpg`: as fileiras Oval e Dot reaproveitam renders selados da P4·T01;
4. `v1_04_modular_combinations.jpg`: 8 combinações cobrindo Oval/Dot × Smooth/Fuzzy × os 4 acessórios.

As folhas da iteração 1 foram inspecionadas e substituídas:
- a coroa estava pequena;
- a gravata pequena e alta parecia uma boca.

Não foram feitos vídeos, turntables nem renders de alta resolução (fora do orçamento do sprint).

## 7. Validação (testes executados)
- **Gerador `acc_v1.py`:**
  - coroa 11/11;
  - gravata 11/11;
  - distância aos olhos ≥ 69 mm;
  - keepouts do bunny respeitados;
  - 0 arestas não manifold.
- **QA de release** (`qa_release_v1.py`, GLB reimportado em pose de repouso):
  - **GLB 74/74**: import, malhas finitas, rig de 14 nós, extras de material, morphs do rosto e do bunny;
  - **composição 33/33**:
    - fones com folga de 2,2–3,1 mm;
    - gravata com 1,5–2,5 mm;
    - coroa com aro assentado 6,0–8,3 mm (regra de assento);
    - distância acessório ↔ rostos ≥ 69 mm;
  - catálogo: nenhum asset faltando; texturas presentes.
- **Composição:** `compose_dotopia` 30/30, com o gate de clearance dos fones PASS nas 2 composições com fones.
- **Export:** 30/30 GLBs.
- **Catálogo:** `validate_catalog.py` OK. A config padrão é válida no schema.
- **ZIP:** CRC e sha256 de cada membro conferidos pelo `make_review_zip.py` (resultado no chat da entrega).

**Não executado (por decisão do sprint):**
- regressão facial;
- suíte `validate_avatar` completa;
- tamanhos pequenos;
- clearance da coroa com o sway das orelhas do bunny (só repouso e keepouts).

Os assets herdados não mudaram, então os resultados anteriores continuam valendo.
**Nenhum teste no Minecraft.**

## 8. Autocrítica
**Checks essenciais aprovados:** integridade dos GLBs, rig, morphs, materiais, transformações dos acessórios, IDs, texturas e completude.

**Limitações conhecidas:**
- coroa quase escondida entre os olhos do sapo;
- coroa pequena no bunny e na roseta;
- coroa inclinada e fora do centro em coração, borboleta e losango;
- aro da coroa assentado até ~8 mm (pode aparecer em vista rasante);
- gravata parcialmente coberta pelo pelo do Fuzzy em 3/4;
- a coroa é dourada e lisa, mais simples que a referência.

**Refinamento adiado:**
- folga de centroide e flutuação estrita (Oval/Dot);
- AA 32 px;
- continuidade 13,8° do sapo;
- sway × coroa.

**Comportamento não verificado:** loader, shader, lightmap, desempenho e tamanho na tela no Minecraft (Q1–Q15).

O cronômetro do sprint subestima o total: não registrou leitura e escrita de código.

## 9. Bloqueios / decisões pendentes
1. Aprovação artística da coroa e da gravata, aceitando ou não as limitações acima.
2. Aceitar a regra de assento da coroa (até 8 mm).
3. Fallbacks propostos (§19.8 do handoff).
4. Perguntas Q1–Q15 ao dev do mod.
5. Quando retomar a T02 (pós-V1).

## 10. Próximos passos
- Prova de conceito no mod com os 3 casos do handoff §19.11.
- Com a aprovação: selar `release-v1-rc` e promover ao formato aprovado.
- Corrigir a coroa do sapo, se o Breno pedir (exige outra regra de assento: sobre os olhos ou atrás deles).

**Tempos medidos** (`previews/release-v1-rc/logs/stage_times.csv`):

| Etapa | Tempo |
|---|---|
| Checkpoint da T02 | ~5 min |
| Gerador, iteração 1 | 35 min |
| Composição, render e folhas da iteração 1 | 2 min |
| Coroa e gravata, iteração 2 (incl. roseta e borboleta) | 53 min |
| Composição, export, render e QA finais | ~3 min |
| Documentação e pacote | ~25 min |

Total ≈ 2 h de relógio, das 09:50 às ~11:50.

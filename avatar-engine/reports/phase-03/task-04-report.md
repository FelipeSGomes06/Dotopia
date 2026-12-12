# DOTOPIA — Fase 3 · Task 04 — Coleção de corpos, Batch III e consolidação da coleção

| Campo | Valor |
|---|---|
| Fase | 3 — Coleção de corpos |
| Tarefa | 04 — Body Shape Collection, Final Batch & Collection Consolidation |
| Data | 2026-12-10 |
| Revisão | r1 |
| Status | **Entregue para revisão.** Nada aprovado visualmente. GLBs experimentais. **Fase 3 NÃO aprovada.** 3 falhas abertas (§7.4). |
| Review package | `review-package/phase-03/task-04/` · ZIP `review-package/zips/DOTOPIA-Phase03-Task04-Review.zip` (+ partes ≤ 25 MiB em `review-package/zips/mobile/`) |

Legenda: **[fato]** medido no pipeline · **[hipótese]** · **[proposta]** (precisa de decisão).

---

## 1. Resumo executivo

**Batch III: a coleção chega a 11 de 11 corpos**
- [fato] `body_rosette`, `body_rounded_polygon` e `body_rounded_diamond` foram implementados.
  - Malhas volumétricas fechadas (manifold, Euler 2), fonte e runtime.
  - Contratos genéricos (schema PASS) e 4 composições cada: branco smooth, colorido smooth + fones, colorido fuzzy,
    colorido fuzzy relaxed.
  - Silhueta frontal × referência (IoU): roseta **0,9935**, polígono **0,9954**, losango **0,9768**.
    Fonte × runtime ≥ 0,9958.
  - Continuidade (excesso sobre a curvatura analítica): fonte ≤ 1,28° (limite 3°), runtime ≤ 3,66° (limite 8°).
- Formas geradas por construção suave ajustada à referência:
  - roseta: união suave de 12 lóbulos;
  - polígono: hexágono com cantos arredondados (soma de Minkowski);
  - losango: quadrado a 45° com cantos arredondados.
  - Nenhum detalhe inventado (sem boca nem membros).

**Rosto runtime do sapo (falha aberta da T03)**
- [fato] Olho runtime: flutuação **2,53 → 0,95 mm** (≤ 1 mm estrito); folga mínima densa **0,651 mm**; sem penetração
  no interior dos triângulos; quadro 269 e as 2 configurações da regressão facial **PASS**; olhar ±6°/±4° mantido.
- Como: refino local da malha runtime sob os olhos (1 iteração aceita de 3).
- Custo:
  - exceção de orçamento (corpo 4.432 tris; avatar com fones 6.282);
  - nova falha de continuidade no runtime: **13,8° > 8°**, sem artefato visível no zebra nem na luz rasante.

**Consolidação**
- [fato] Inventário da coleção gerado dos artefatos (GLB, validação densa, diagnóstico runtime, contratos) para os 11
  corpos, inclusive esfera e bunny. Reconciliação GLB × build: **0 divergências**.
  - Fonte ≤ 1 mm: **11/11**.
  - Runtime ≤ 1 mm (estrito): **5/11**.
  - Runtime ≤ 1,5 mm (provisório): **11/11**.
  - Folga ≥ 0,6 mm: **11/11**.
  - Folga interior positiva: **11/11**.
- [fato] Erro corrigido de documentação: o triângulo tem **3.784** tris no runtime (lido do GLB da T02, T03 e T04), não
  2.786 (valor da T01). Relatório T03 preservado; errata aqui (§5.4) e no handoff r5.

**Validação**
- `validate_avatar` **1406/1427**:
  - alvo estrito 1 mm: 20/36;
  - gate de produção provisório: **1386/1391**.
- Corpos aprovados e malhas de rosto inalterados (hashes PASS). Golden Sphere **66/66**. Selos **13/13**.

## 2. Implementação

**2.1 Batch III — forma**
- Medição das referências (`analyze_body_shapes.py --batch 3`), com recortes de `ref_02` (ícones da aba Forma) e de
  `ref_01` (presets):
  - roseta: 12 lóbulos a 30,0° ± 1,8°, lóbulo no topo, profundidade pico–vale 0,069 do raio;
  - polígono: 6 cantos (hexágono girado 15°), raio de canto ≈ 0,44 hw;
  - losango: lados exatamente a 45/135/225/315°, raio de canto 0,337 hw, aspecto 1,0.
- Ajuste (`scripts/generate/fit_batch3_bodies.py`, numpy, Nelder–Mead), escrito em `smooth_construction` do
  `body_*.params.json`. O resultado alimenta a tabela r(θ) da família `radial_body`, mesma família dos outros corpos.
- Iterações:
  - roseta 2: na 1ª, a suavidade livre deixou o vale com raio ≈ 2,4 cm e o runtime em 11,6°; na 2ª, o piso de 0,045 hw
    levou a 1,28° / 2,99°;
  - polígono: alvo do runtime 1.900 → 2.000 faces (com 1.900, um grupo de quads dobrava: diedro 179°);
  - losango 2: na 1ª, runtime sem espelho; na 2ª, runtime espelhado (§2.3).
- Specs: `docs/specifications/bodies/body_{rosette,rounded_polygon,rounded_diamond}-spec.md`, com resultados do build.

**2.2 Rosto do sapo**
- Diagnóstico genérico (`scripts/validate/diagnose_runtime_face.py`) decompõe a flutuação runtime em:
  - flecha das facetas do corpo;
  - flecha do olho;
  - lift;
  - olhar;
  - curvatura.
- [fato] No sapo da T03 dominava a flecha das facetas do corpo sob o olho (2,32 mm).
- Iteração 1 (aceita): `mesh.runtime_refine` (raio 0,11 m, 1 corte; `refine_runtime_region`). Flecha 0,58 mm, olho
  0,94–0,95 mm, folga 0,648–0,651 mm.
- Tentativas descartadas (todas medidas):

  | Variante | Continuidade | Observação |
  |---|---|---|
  | raio 0,15–0,16 m com base mais grossa | 24° | — |
  | decimação QEM adaptativa (`runtime_adaptive`, 4.022 tris) | 9,8° | olho a 1,85 mm |
  | relaxamento de faixa | 13,9° | — |
  | regiões elípticas | 25° | — |
  | ponte entre os olhos | 20,3° | — |

  A iteração 1 foi restaurada (hash da malha runtime idêntico ao da sonda).

**2.3 Correções feitas durante a validação (2 rodadas completas da cadeia)**
- Rodada 1 encontrou 2 falhas inesperadas, corrigidas antes da rodada 2:
  - almofada esquerda dos fones da roseta com 2 arestas non-manifold. O fallback de malha espelhada (T02) passou a
    valer para as duas almofadas, ainda condicional. Almofadas já manifold continuam byte a byte iguais (hashes);
  - olho runtime direito do losango com folga de centróide 0,445 mm. Malha runtime espelhada (`mesh.runtime_mirror_x`,
    como o sapo na T03): folga 0,68 mm, flutuação 1,44 → 1,04 mm.
- A rodada 2 regerou tudo (composição, renders, regressões, GLB, validações) a partir dos mesmos artefatos.

**2.4 Consolidação e ferramentas**
- `scripts/validate/collection_inventory.py`: inventário dos 11 corpos a partir dos artefatos, com reconciliação.
- `scripts/validate/quick_body_check.py`: topologia + continuidade por corpo.
- `scripts/validate/probe_table_states.py`: sonda de folga por tipo de estado da tabela (§7.4).
- `scripts/run_phase3_t04.sh` (14 passos), `scripts/render/render_t04.sh`, `scripts/render/make_t04_sheets.ps1`.
- `split_review_zip.py` v2: nomes `PartNNofMM`, Part01 com folhas/relatórios/resumos, `MASTER_INVENTORY.json`.

## 3. Decisões arquiteturais
- **Construção suave por corpo** (ADR-0001 · T04): a silhueta continua sendo tabela r(θ); muda a origem da tabela.
  Evita ondulação de Fourier nos lados retos e vincos nos cantos.
- **Refino local do runtime** e **espelho do runtime** como opções por corpo (ADR-0003 · T04). Nada específico de um
  personagem: as opções valem para qualquer corpo.
- **Exceções de orçamento explícitas** (ADR-0004 · T04): `BUDGET_EXCEPTIONS` no validador, com valor concedido e
  motivo; a exceção aparece no JSON de validação.
- Nenhum critério ou tolerância foi redefinido. A falha do losango (§7.4) ficou registrada, com diagnóstico, em vez
  de ajustar o validador.

## 4. Arquivos
- Gerados/alterados (fonte):
  - `source/bodies/body_{rosette,rounded_polygon,rounded_diamond}.{blend,params.json}`;
  - `source/bodies/body_frog.{blend,params.json}` (runtime);
  - `source/faces/face__{rosette,rounded_polygon,rounded_diamond,frog}.blend`;
  - `source/bodies/contracts/body_{rosette,rounded_polygon,rounded_diamond,frog}.contract.json`;
  - `source/accessories/acc_headphones.blend`;
  - 12 composições novas em `source/composites/`.
- Código:
  - `scripts/generate/avatar_components.py` (refine/adaptive runtime, faces T04);
  - `scripts/generate/fit_batch3_bodies.py`;
  - `scripts/lib/dotopia/{bodies,accessories}.py`;
  - `scripts/compose/compose_dotopia.py`;
  - `scripts/export/export_avatar_glb.py`;
  - `scripts/validate/{validate_avatar,collect_regression,analyze_body_shapes,body_silhouette_metrics,collection_inventory,quick_body_check,diagnose_runtime_face,probe_table_states}.py`;
  - `scripts/validate/run_face_regression.sh`;
  - `scripts/render/{render_t04.sh,make_t04_sheets.ps1,crop_references.py}`;
  - `scripts/run_phase3_t04.sh`;
  - `scripts/package/{assemble_phase3_task04,split_review_zip}.py`.
- Saídas:
  - `previews/phase-03-task-04/` (renders, folhas, validação, diag, gaze, small_size, surface_inspection);
  - `exports/experimental/phase-03-task-04/` (55 GLBs).
- Docs:
  - specs dos 3 corpos + sapo;
  - `docs/specifications/data/body_batch3_analysis.json`;
  - ADR-0001/0003/0004;
  - handoff r5;
  - `catalog/catalog.json` (6 corpos → `review`; `validate_catalog` PASS);
  - `reports/phase-03/phase-03-consolidation.md`;
  - `reports/PROJECT_STATUS.md`;
  - `CLAUDE.md`.

## 5. Especificações do modelo

### 5.1 Corpos novos
| Corpo | Tris fonte / runtime | IoU ref | Continuidade fonte / runtime | Olhar | Flut. olho fonte / runtime | Folga mín. |
|---|---|---|---|---|---|---|
| roseta | 80.232 / 3.774 | 0,9935 | 1,28° / 2,99° | ±12°/±8° | 0,41 / 0,91 mm | 0,664 mm |
| polígono | 76.932 / 3.560 | 0,9954 | 0,88° / 1,73° | ±12°/±8° | 0,55 / 0,86 mm | 0,609 mm |
| losango | 70.060 / 3.864 | 0,9768 | 0,77° / 3,66° | ±12°/±8° | 0,35 / **1,04** mm | 0,611 mm |

Morphs por malha (GLB): olho 11, traço 11 (blink, hide, 8 corretivos, `blink_bulge`; traço com 3 relax + 8).

### 5.2 Sapo
| Medida | T03 | T04 |
|---|---|---|
| Malha fonte | 71.896 tris | idêntica (hash) |
| Malha runtime | 3.960 tris | **4.432** (exceção) |
| Olho runtime, flutuação densa | 2,53 mm | **0,95 mm** |
| Folga mínima densa | 0,582 mm | **0,651 mm** |
| Folga interior (repouso, runtime) | — | 0,82 mm |
| Traço relaxed runtime, flutuação | — | 1,75 mm (registrado; o critério é do olho aberto) |
| Continuidade runtime | 6,9° | **13,8°** (falha aberta) |

### 5.3 Coleção (11 corpos, `previews/phase-03-task-04/validation/collection_inventory.md`)
| Corpo | Runtime | Avatar c/ fones | Olhar | Flut. fonte / runtime (mm) | Folga mín. / interior (mm) | IoU ref |
|---|---|---|---|---|---|---|
| esfera | 2.700 | 4.552 | ±12°/±8° | 0,47 / 1,37 | 0,65 / 1,33 | 0,994 (F1) |
| bunny | 3.706 | 5.558 | ±12°/±8° | 0,54 / 1,49 | 0,61 / 1,28 | 0,985 (F2) |
| cápsula | 3.690 | 5.542 | ±12°/±8° | 0,07 / 0,43 | 0,66 / 0,78 | 0,9842 |
| triângulo | 3.784 | 5.636 | ±8°/±6° | 0,55 / 1,46 | 0,62 / 0,87 | 0,9581 |
| flor | 3.496 | 5.348 | ±8°/±6° | 0,64 / 0,79 | 0,65 / 1,27 | 0,9939 |
| sapo | 4.432 | **6.282** | ±6°/±4° | 0,37 / 0,95 | 0,65 / 0,82 | 0,9844 |
| coração | 3.552 | 5.404 | ±10°/±7° | 0,66 / 1,21 | 0,61 / 0,89 | 0,9684 |
| borboleta | 3.778 | 5.630 | ±8°/±6° | 0,75 / 1,42 | 0,65 / 1,23 | 0,9808 |
| roseta | 3.774 | 5.626 | ±12°/±8° | 0,41 / 0,91 | 0,66 / 1,19 | 0,9935 |
| polígono | 3.560 | 5.410 | ±12°/±8° | 0,55 / 0,86 | 0,61 / 1,29 | 0,9954 |
| losango | 3.864 | 5.716 | ±12°/±8° | 0,35 / 1,04 | 0,61 / 1,01 | 0,9768 |

### 5.4 Errata (relatório T03, histórico, não editado)
- `reports/phase-03/task-03-report.md` linha 188 traz **2.786** tris para o runtime do triângulo.
- Valor real desde a T02: **3.784**, lido dos GLBs `body_rounded_triangle.experimental.glb` da T02, T03 e T04.
- O relatório T02 (linhas 173/257) estava certo.
- Handoff corrigido na r5 (§14 e §17.6).

## 6. Evidência visual (inspecionada)
Folhas em `previews/phase-03-task-04/sheets/`, todas abertas e inspecionadas:
- **00** (11 corpos, frente e 3/4): roseta com contorno de biscoito ondulado (12 lóbulos rasos); polígono com 6
  lados retos e cantos macios; losango com cantos macios. Silhuetas coerentes em 3/4.
- **01–03** referências × modelo: contorno sobreposto com erro pequeno. Losango: o preset da galeria tem chapéu e
  óculos, e só o ícone foi usado na silhueta.
- **06** zebra / luz rasante:
  - fonte sem vincos;
  - runtime com as ondulações esperadas de malha low-poly;
  - o losango mostra a costura do espelho no centro (continuidade 3,66°, dentro do limite);
  - sapo T03 × T04 sem diferença visível;
  - a mancha com ruído entre as protuberâncias do sapo (luz rasante frontal) aparece **igual na fonte e no runtime**.
    É sombra com ruído de amostragem, não defeito da malha.
- **11** sapo antes × depois:
  - mapa de flutuação do olho runtime passa de laranja (máx. 2,52 mm) a verde-azulado (máx. 0,95 mm);
  - quadro 269 rasante sem fragmentos nas 2 configurações.
- **13** folha compacta para celular (JPG).
- Turntables e showcases: 3 corpos novos + sapo em `previews/phase-03-task-04/final/{turntable,anim}/`.

## 7. Validação (executada; resultados reais, rodada 2)

### 7.1 Metas estritas
- Flutuação do olho ≤ 1 mm (fonte e runtime): checks 20/36. Falham os runtimes de triângulo, coração, borboleta e
  losango (4 composições cada).
  - Na coleção: fonte 11/11, runtime 5/11 (falham esfera, bunny, triângulo, coração, borboleta, losango).
  - Esfera e bunny ficam fora da contagem de checks (tolerância provisória desde a T02) e entram no inventário.
- Tamanhos pequenos, modo hard (sem AA): falha em 32/64 px em todos os corpos testados, inclusive a esfera de
  controle. Informativo (o gate é AA).

### 7.2 Gate de produção provisório (runtime ≤ 1,5 mm, folga ≥ 0,6 mm)
- `validate_avatar`: **1386/1391**. Falhas:
  - `face.eyes_clearance_target_all_morphs_and_gaze`, 4 composições do losango (§7.4);
  - `geo.surface_continuity.frog.body_frog_rt` (13,8°).
- Validação densa: folga ≥ 0,6 mm 11/11; runtime ≤ 1,5 mm 11/11; interior positivo 11/11.
- Regressão facial por render 512 px: **21/21 composições PASS**, incluindo:
  - as 6 novas;
  - sapo branco e sapo relaxed (quadro 269).
- Tamanhos pequenos AA 32/64/128 px: roseta, losango, sapo e esfera PASS; **polígono FAIL** em 3/4 · 32 px (§7.4).
- Composição: gate de clearance 43/43 PASS. Contratos: 11/11 PASS. GLB: 55 exportados.
- Fase 1: golden 66/66; reimportação GLB PASS.

### 7.3 Falhas históricas de controle
- `pixie_golden` B (artefato da Task 01): FAIL 20, **esperado**. A regressão continua detectando o artefato
  (`face_render_regression_detects_task01_artifact` PASS).

### 7.4 Falhas inesperadas
| Falha | Situação |
|---|---|
| Almofada esquerda dos fones da roseta non-manifold (rodada 1) | **Corrigida** (§2.3); rodada 2 PASS |
| Olho runtime direito do losango, folga de centróide 0,445 mm (rodada 1) | **Corrigida** (runtime espelhado); rodada 2: 0,68 mm |
| Losango: `eyes_clearance_target_all_morphs_and_gaze` = 0,563 mm, olho **fonte** direito (rodada 2) | **Aberta.** Sonda (`validation/diamond_clearance_probe.json`): o mínimo ocorre só num ponto médio diagonal da tabela calculado como média de 2 cantos. Com interpolação bilinear (a que o contrato especifica), 0,610 mm (825 e 3.185 estados). O build mede 0,611 mm. Critério não alterado. |
| Polígono: AA 3/4 · 32 px, olho direito "some" no relaxado | **Aberta.** [hipótese, com evidência] A janela do olho direito pega o brilho especular: a referência da piscada fica em 8,7 px (o esquerdo, 1,9 px), e o limite vira 4,3 px. No relaxado, o olho direito tem 3,6 px de cobertura absoluta, mais que o esquerdo (1,3 px, que passa). Tira 32 px inspecionada: traço fino nos 2 olhos. |
| Sapo: continuidade runtime 13,8° | **Aberta** (consequência do refino; §2.2). |

### 7.5 Exceções
- Orçamento: `body_frog_rt` 4.432 tris (nominal 4.000, concedido 4.500); avatar do sapo com fones **6.282** (> ~6.000).
- Tolerância provisória do runtime (1,5 mm) usada por esfera, bunny, triângulo, coração, borboleta e losango.

### 7.6 Integridade
- Hashes (`approved_assets_unchanged_p3t04`): **PASS**. Todas as malhas não-sapo idênticas às da T03.
- `frog_source_mesh_unchanged`: **PASS**. Arquivos da Fase 1 inalterados.
- Selos `verify-all`: **13/13**. Pastas da T01–T03 intactas.
- Lock do Blender (`validation/blender_lock_integrity.json`):
  - nenhum lock ativo e nenhum processo do Blender ao final;
  - 0 recuperações de lock nos logs da T04;
  - 5 arquivos stale antigos preservados.
- ZIP: ver §7.7.

### 7.7 Pacote (verificado)
- `review-package/phase-03/task-04/`: 536 arquivos + `package_manifest.sha256.json`.
- ZIP canônico `DOTOPIA-Phase03-Task04-Review.zip` (deflate, ≈ 76 MiB): reaberto; teste de CRC **OK**; 537 arquivos
  conferidos por sha256 contra `MANIFEST.sha256.json`, **0 divergências**. Guardado no computador.
- Partes para celular (≤ 25 MiB, `review-package/zips/mobile/`): **6 partes**, `DOTOPIA-Phase03-Task04-Part01of06` …
  `Part06of06`.
  - Cada parte foi verificada: tamanho, CRC e sha256 do manifesto próprio.
  - União das partes: 537/537 arquivos, 0 faltando, 0 extras, 0 duplicados.
  - Part01 traz relatórios, folhas e resumos de validação.
  - `DOTOPIA-Phase03-Task04-MASTER_INVENTORY.json` lista tudo.
- Os números de bytes exatos e o sha256 do ZIP final ficam em `review-package/zips/*.verify.json` (o ZIP foi
  refeito depois de preencher esta seção).

## 8. Autocrítica
- A correção do sapo trocou uma falha (olho flutuando 2,53 mm, visível) por outra (continuidade 13,8°, só medida).
  Nenhuma das 5 variantes resolveu as duas ao mesmo tempo. Uma malha runtime com densidade adaptativa feita à mão,
  ou um LOD, talvez resolva; não tentei além do limite de 3 iterações.
- O losango ainda passa de 1 mm no runtime (1,04 mm). Fica no provisório, não no estrito.
- A falha do losango mostra que o validador e o build verificam conjuntos de estados diferentes. O certo é alinhar
  os dois, mas isso muda hashes de corpos já entregues; preferi registrar.
- A métrica de tamanhos pequenos é sensível ao brilho especular. Não alterei a métrica nesta tarefa.
- O orçamento do avatar do sapo passou de 6.000 por 282 tris.
- A altura dos olhos do losango e do polígono foi estimada (acessórios do preset cobrem o corpo).
- A cadeia rodou 2 vezes (~85 min cada) por causa das correções; o primeiro log foi preservado como
  `logs/chain_t04_run1.log`.

## 9. Bloqueios / decisões pendentes
1. Aprovação artística dos 3 corpos novos (e dos 6 anteriores).
2. Sapo: aceitar a continuidade runtime 13,8° + exceção de orçamento (6.282 com fones), ou pedir outra abordagem
   (LOD / malha adaptativa).
3. Losango: aceitar o diagnóstico (0,610 mm na interpolação bilinear) ou exigir alinhar validador e build (muda
   hashes).
4. Polígono: aceitar o diagnóstico do AA 32 px ou revisar a métrica de tamanhos pequenos.
5. Runtime estrito 1 mm: 6 corpos acima, todos ≤ 1,5 mm. Manter o teto provisório?
6. Integração (Q11, Q13, Q14): AA, pesos negativos, buffer 24 bits, interpolação bilinear.
7. Aprovação da Fase 3 (não declarada aqui).

## 10. Próximos passos (após aprovação)
- Correções que a revisão pedir nos corpos.
- Se aprovado: alinhar o validador com os estados do build (interpolação bilinear) numa tarefa própria.
- Fase 4 (cosméticos) **só** com aprovação explícita da Fase 3.

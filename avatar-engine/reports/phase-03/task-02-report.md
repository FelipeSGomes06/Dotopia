# DOTOPIA — Fase 3 · Task 02 — Sistema facial compartilhado e refinamento do Batch I

| Campo | Valor |
|---|---|
| Fase | 3 — Coleção de corpos |
| Tarefa | 02 — Shared Facial System & Batch I Refinement |
| Data | 2026-12-10 |
| Revisão | r1 |
| Status | **Entregue para revisão** — nada aprovado visualmente; GLBs experimentais |
| Review package | `review-package/phase-03/task-02/` · ZIP `review-package/zips/DOTOPIA-Phase03-Task02-Review.zip` |

Legenda: **[fato]** medido no pipeline · **[hipótese]** · **[proposta]** (precisa de decisão).

---

## 1. Resumo executivo

- **Morphs corretivos de olhar (opção B)** — prova de conceito no triângulo.
  - [fato] O olhar dobrou de ±4° / ±3° (T01) para **±8° / ±6°**.
  - [fato] Olho fonte: flutuação de **1,89 → 0,55 mm** (alvo ≤ 1 mm ✅). Folga mínima densa **0,620 mm** (alvo ≥ 0,6 ✅).
  - [fato] Sem corretivos, nesses ângulos os olhos ficam visivelmente "mordidos" pelo corpo; com corretivos ficam inteiros (folha 02).
  - [fato] Olho runtime: 2,75 → **1,46 mm** — **não** atinge 1 mm. O resíduo vem da malha runtime low-poly, não do olhar. Por isso `validate_avatar` tem 4 falhas (o mesmo item nas 4 composições do triângulo).
  - Quatro morphs direcionais simples foram testados e **não bastam** (o erro não é separável por eixo). A solução usa uma base PCA de 4 morphs com pesos tabelados.
- **Flor, quadro 113** — [fato] corrigida na geometria, sem mexer no teste:
  - a ponta da linha fechada (estado transitório do relaxed) ficou arredondada, com espessura mínima de 0,8 mm;
  - a regressão a 512 px passa nas 3 vistas × 61 quadros; a vista 3/4 nos quadros 105–128 passa em 6 seeds de ruído (antes falhava na seed 0).
- **Tamanhos pequenos (32/64/128 px)** — [fato]:
  - com anti-aliasing, os 4 corpos testados passam em tudo (visível, sem cintilação, olhos separados);
  - **sem AA**, todos falham em algum quadro a 32 ou 64 px, **inclusive a esfera aprovada**. É limite de amostragem, não defeito de um corpo (pergunta Q14 ao Felipe).
- **Continuidade de superfície** — inspeção nova com zebra e luz rasante:
  - [fato] mostrou **ondulações reais no triângulo**: a série de Fourier da T01 tinha trechos côncavos;
  - corpo refeito com contorno **convexo por construção** (desvio ≤ 2,3 mm; IoU com a referência 0,958 → 0,958);
  - flor e cápsula: nenhum vinco demonstrado, então **não** foram alteradas.
- **Proteção de artefatos** — [fato] cada tarefa escreve só nas suas pastas. As 7 pastas de tarefas concluídas estão **seladas** (sha256 + somente leitura) e verificadas; o pipeline recusa escrever nelas.
- **Regressões** — [fato]:
  - esfera, bunny e Golden Sphere **idênticos** por hash;
  - Fase 1: 66/66; contratos 5/5;
  - regressão facial 9/9, e o detector ainda acusa o artefato arquivado da Fase 2;
  - `validate_avatar` **566/570** (só as 4 falhas esperadas).

## 2. Implementação

### 2.1 Morphs corretivos de olhar
- Investigação (`scripts/validate/gaze_corrective_experiment.py`, resultados em `gaze_corrective/experiment_triangle.json`):

  | Abordagem (olho fonte) | ±4°/±3° | ±6°/±4° | ±8°/±6° | ±12°/±8° |
  |---|---|---|---|---|
  | 4 morphs direcionais (esq./dir./cima/baixo) | 0,77 mm | 1,09 | 1,82 | 3,2 |
  | idem + 4 morphs de canto | pior | pior | pior | pior |
  | base PCA, 4 morphs, pesos por nó da grade | 0,31 | 0,40 | 0,68 | 1,59 |

  [fato] O desvio do deslizamento rígido não é separável por eixo; os deltas ideais por estado são exatos (resíduo 0), e a PCA comprime bem.
- Desenho final (`dotopia.facefit`, `avatar_components.py`), por lado:
  - **pesos comuns** (PCA conjunta sobre olho fonte, olho runtime, traço fonte e traço runtime);
  - cada malha recebe seus 4 alvos por mínimos quadrados: `gaze_corr_0..3` (aberto) e `gaze_corr_0..3_closed` (gêmeos ajustados à geometria fechada);
  - acoplamento linear `c = clamp(blink + relax_line + relax_vanish + 0,5·relax_mid, 0, 1)`: peso aberto `w·(1−c)`, fechado `w·c`;
  - grade 9 × 7 (±8° / ±6°, rolagem 0), pesos com sinal em [−1, 1], interpolação bilinear igual à da tabela de transformações;
  - o lift adaptativo é verificado em grade subdividida 4× (`verify_sub 4`).
- Iterações (máx. 3 por problema):

  | Iteração | Mudança | Problema encontrado |
  |---|---|---|
  | 1 | corretivos sem acoplamento | piscar olhando para o lado penetrava −0,63 mm; lift adaptativo 1,46 mm |
  | 2 | acoplamento (1 − blink) | lift ainda 1,08 mm (flutuação 1,69 fonte / 2,29 rt) |
  | 3 | gêmeos `_closed` + grade 9 × 7 + pesos conjuntos com traços + `verify_sub 4` | **final**; folga densa entre nós subiu de 0,517 para 0,620 mm |

- Pipeline:
  - compose (corretivos chaveados em todos os quadros do `showcase`, com o acoplamento);
  - render estático (`gazepose.apply_correctives`);
  - export GLB (8 morphs extras por malha de rosto do triângulo, conferidos na reimportação);
  - contrato (`gaze_mode: "surface_slide+corrective_morphs"`, `slots.eyes.gaze_correctives`).

### 2.2 Flor — fragmentação no quadro 113
- [fato] Reprodução: 8 amostras / seed 0 falha; seeds 1–3 passam; 32 e 128 amostras passam. **Sensível a ruído**, ou seja, geometria no limite.
- Perfil por coluna (128 amostras): a ponta da linha fechada tinha 1–2 px de altura ao longo de ~7 px, com luminância mínima 0,025–0,032 contra o limiar 0,035.
- Correção genérica (`faces.params`, `expr_relaxed_closed`): perfil de espessura `(1−(2s−1)²)^0,3 + 0,8 mm` (era `^0,5 + 0,2 mm`). Só o estado transitório `relax_line` muda; arco e olho neutro ficam idênticos.
- Teste mantido como estava (mesma resolução de 512 px, mesmos critérios). Ponta depois da correção: 4–5 px escuros até o fim, luminância 0,018.
- Escopo: aplicado aos corpos novos (flor, triângulo, cápsula). Esfera e bunny mantêm os assets da T01 (regra "não mudar sem necessidade"); a propagação fica para decisão.

### 2.3 Tamanhos pequenos
- `scripts/validate/face_small_size.py`: câmera ortográfica, corpo com **32 / 64 / 128 px** de altura, vistas frente e 3/4, quadros 38–54, 103–130 e 266–293 (piscar e as duas transições relaxed). Dois modos de raster:
  - `aa` — 16 amostras, filtro 1,5 px;
  - `hard` — 1 amostra, sem filtro: renderer sem anti-aliasing.
- Métrica: **cobertura** do traço por olho, em pixels com parte fracionária (sem regra de conectividade abaixo de 128 px). Critérios:
  - visível: ≥ 50 % da cobertura da linha da piscada, fora da piscada;
  - sem cintilação: nenhuma queda isolada < 70 % dos vizinhos;
  - olhos separados;
  - a 128 px, ≤ 1 componente por olho.

### 2.4 Continuidade de superfície
- `scripts/render/render_surface_inspection.py`, nos corpos fonte e runtime:
  - **zebra**: espelho refletindo faixas, onde vincos quebram as faixas;
  - **luz rasante**: a 80° da vista.
  - Vistas: frente, 3/4, lateral, topo e rasante.
- [fato] Triângulo: faixas onduladas e "costelas" na luz rasante dos dois lados inclinados. Causa medida: a série de Fourier da T01 tinha 60 extremos de curvatura e curvatura mínima −1,75 (lados côncavos), contra a spec ("convexa em todo o contorno").
  - Regularizar os coeficientes não remove a concavidade (oscilação de baixa ordem).
- Correção (`scripts/generate/fit_smooth_triangle.py`):
  - interseção de 3 discos (lados levemente curvos) somada a um disco de raio r (cantos circulares) — convexo por construção;
  - ajustada à silhueta da T01 e suavizada (gaussiana periódica, σ 2,5°);
  - guardada como tabela radial de 1.440 amostras (`kind: radial_table`; `dotopia.bodies` ganhou Catmull-Rom periódica);
  - resultado: 5 extremos de curvatura, mínimo +0,02.
- Métricas de continuidade da T01 (diedro bruto e excesso sobre a curvatura) mantidas, sem mudar limiares.

### 2.5 Proteção de artefatos
- `scripts/lib/dotopia/outputs.py`:
  - pastas da tarefa ativa (`DOTOPIA_TASK`, padrão `phase-03/task-02`): `previews/phase-03-task-02`, `exports/experimental/phase-03-task-02`, `review-package/phase-03/task-02`;
  - `seal()` grava `SEALED.json` (sha256 + bytes) e marca os arquivos como somente leitura;
  - `guard()` recusa escrita em pasta selada;
  - CLI `verify-all`.
- Selado e verificado (7 pastas): review packages P2T1, P2T2 e P3T1; previews da Fase 2 e da T01; exports da Fase 2 e da T01.
  - A nota de selagem da Fase 2 registra os dois artefatos perdidos (`components.json`, `compositions.json`). Nada foi recriado.
- Testado: `guard` bloqueia, e o sistema operacional também recusa a escrita (somente leitura).
- Hash de componentes agora inclui os morphs (`keys_sha256`), separado do hash da malha base, que segue comparável com o "antes".

### 2.6 Correção acessória: almofada do fone
- [fato] Com o corpo novo do triângulo, a almofada direita saiu com 2 arestas não-manifold (coincidência de amostragem da grade).
- Correção genérica em `accessories.build`: **só quando** a malha sai não-manifold, refaz em coordenadas espelhadas sobre a grade da almofada esquerda. Todas as almofadas que já estavam corretas ficam byte-idênticas (conferido por hash).

## 3. Decisões arquiteturais

| # | Decisão | Tipo |
|---|---|---|
| D1 | Corretivos = base PCA de 4 morphs + gêmeos `_closed` + tabela de pesos bilinear; nada de projeção no renderer | [fato] implementado; aguarda revisão |
| D2 | Acoplamento linear com as expressões (fórmula de `c`) — o mod só mistura morphs | [fato] |
| D3 | Pesos com sinal [−1, 1] no glTF; se o loader não aceitar, exportar pares +/− (Q13) | [proposta] |
| D4 | Esfera e bunny **não** recebem corretivos nem a ponta nova (aprovados; hashes iguais) | [fato] seguindo a regra da T02 |
| D5 | Critério de tamanho pequeno = modo AA; o modo sem AA é caracterização do renderer, não reprovação do asset | [proposta] — decisão do Breno/ChatGPT |
| D6 | Triângulo: corpo suavizado (defeito demonstrado por zebra/rasante) | [fato] implementado; aguarda aprovação visual |
| D7 | Saídas isoladas por tarefa + selagem das tarefas concluídas | [fato] |
| D8 | Contrato: só campos opcionais e aditivos (`gaze_correctives`); versão `1.0.0-experimental` mantida | [fato] |

ADRs atualizadas: ADR-0002 e ADR-0003 (seções "Fase 3 · T02").

## 4. Arquivos

**Novos**
- `scripts/lib/dotopia/outputs.py` — isolamento e selagem
- `scripts/validate/validate_gaze_correctives.py` — validação densa do olhar
- `scripts/validate/gaze_corrective_experiment.py` — experimento direcional × PCA
- `scripts/validate/face_small_size.py`, `scripts/validate/summarise_small_size.py`
- `scripts/render/render_surface_inspection.py` — zebra + rasante
- `scripts/generate/fit_smooth_triangle.py` — silhueta convexa do triângulo
- `scripts/render/render_t02.sh`, `scripts/run_phase3_t02.sh` — renders e cadeia da T02
- `scripts/render/make_t02_sheets.ps1` — folhas
- `scripts/package/make_review_zip.py` — ZIP de revisão + verificação

**Alterados**
- `scripts/lib/dotopia/facefit.py`, `gazepose.py`, `bodies.py`, `accessories.py`
- `scripts/generate/avatar_components.py`, `scripts/compose/compose_dotopia.py`, `scripts/render/render_avatar.py` (`--no-correctives`), `scripts/export/export_avatar_glb.py`
- `scripts/validate/validate_avatar.py`, `collect_regression.py`, `hash_components.py`, `face_regression.py` (`--samples/--seed` diagnósticos; padrão igual), `validate_contracts.py`, `body_silhouette_metrics.py`, `run_face_regression.sh`, `run_phase1_regression.sh`, `test_blender_lock.py`
- `source/faces/faces.params.json` (corretivos do triângulo; ponta da linha fechada)
- `source/bodies/body_rounded_triangle.params.json` (tabela radial; série da T01 preservada)

**Regenerados**
- `body_rounded_triangle.blend`, `face__rounded_triangle.blend`, `face__flower.blend`, `face__capsule.blend`, `acc_headphones.blend`
- 19 composições; contratos dos 5 corpos

**Documentação**
- `docs/architecture/runtime-integration-handoff.md` r3 (§15, Q13, Q14)
- ADR-0002/0003; spec do triângulo; `CLAUDE.md` (protocolos remoto e ZIP; estado); `reports/PROJECT_STATUS.md`

**Saídas** (`previews/phase-03-task-02/`)
- `final/`: renders do triângulo, olhar com/sem corretivos, turntable, showcase
- `gaze_corrective/`, `flower_diag/`, `small_size/`, `surface_inspection(_after)/`, `validation/`, `sheets/`
- GLBs: `exports/experimental/phase-03-task-02/` (25)

## 5. Especificações do modelo

| Item | T01 | T02 |
|---|---|---|
| Triângulo — silhueta | Fourier 12 harmônicos (60 extremos de curvatura, mín. −1,75) | tabela radial convexa (5 extremos, mín. +0,02) |
| Triângulo — IoU frontal × referência (fonte / runtime) | 0,9579 / 0,9583 | 0,9581 / 0,9585 |
| Triângulo — tris do corpo (fonte / runtime) | 50.500 / 2.786 | 50.440 / 3.784 |
| Triângulo — olhar | ±4° / ±3°, `surface_table` | ±8° / ±6°, `surface_slide+corrective_morphs` |
| Triângulo — morphs por malha de rosto | blink, hide / relax_* | + 8 corretivos (`gaze_corr_0..3`, `_closed`) |
| Avatar triângulo com fones (runtime) | ≤ 5.542 tris | 5.636 tris (orçamento provisório OK) |
| Linha fechada (transição relaxed) | `^0,5 + 0,2 mm` | `^0,3 + 0,8 mm` (corpos novos) |
| Flor, cápsula — corpo | — | inalterado (hash) |
| Esfera, bunny, Golden Sphere | aprovados | inalterados (hash) |

## 6. Evidência visual (inspecionada)

Folhas em `previews/phase-03-task-02/sheets/`:

| Folha | Conteúdo | Observação [fato, inspecionado] |
|---|---|---|
| 00 | coleção, 5 corpos (frente, 3/4) | só o triângulo foi re-renderizado; os demais reutilizam a T01 (vista neutra inalterada) |
| 01 | triângulo: referência + zebra/rasante T01 × T02 | T01 com ondas nos lados inclinados; T02 lisa; silhueta igual à referência |
| 02 | olhar ±8°/±6° sem × com corretivos + mapas de flutuação | sem corretivos o olho interno fica cortado pelo corpo (cima-esq., esquerda, baixo-dir.); com corretivos, ovais inteiros. Mapas: fonte de laranja a azul; runtime de laranja/vermelho a amarelo/verde |
| 03 | flor, quadros 109–117, T01 × T02 + zoom do q113 | T01: pixel solto na ponta direita; T02: ponta contínua; forma geral igual |
| 04 | tiras de tamanho pequeno | com AA: rosto legível a 32 px em todos; sem AA: linhas somem ou viram pontos em alguns quadros (também na esfera aprovada) |
| 05 | inspeção de superfície dos 4 corpos | flor: vales das pétalas suaves na fonte; runtime mostra facetas no espelho (esperado, low-poly); cápsula e esfera limpas |
| 10 | folha compacta para celular (JPEG) | coleção, referências, superfície, olhar, flor, 32 px |

Vídeos: `turntable_rounded_triangle_A.mp4` (corpo novo) e `showcase_avatar_triangle_coral_smooth_hp_B.mp4` (olhar com corretivos em movimento).

## 7. Validação (executada; resultados reais)

**Olhar denso** (25 × 17 direções fora dos nós, piscada 9 passos, transições do traço). Flutuação máx. acima do lift / folga mínima, em mm:

| Corpo | Olho fonte | Olho runtime | Traço fonte | Traço runtime | Folga mín. |
|---|---|---|---|---|---|
| triângulo T01 (±4°/±3°, rígido) | 2,03 | 2,35 | 2,98 | 2,50 | 0,541 |
| **triângulo T02 (±8°/±6°, corretivos)** | **0,55** | **1,46** | 0,70 | 1,41 | **0,620** |
| triângulo T02, mesmos limites, sem corretivos | 1,89 | 2,75 | 3,03 | 3,65 | — |
| cápsula (±4°/±3°) | 0,96 | 1,21 | 2,70 | 2,85 | 0,604 |
| flor (±6°/±4°) | 1,06 | 1,16 | 0,25 | 0,83 | 0,614 |
| esfera (aprovada) | 0,47 | 1,36 | 0,00 | 1,32 | **0,507** |
| bunny (aprovado) | 0,54 | 1,45 | 0,00 | 1,22 | **0,596** |

- [fato] Alvo do olho (≤ 1 mm, com o lift) atingido na fonte do triângulo; não atingido no runtime de nenhum corpo, inclusive os aprovados.
- [fato] Nos corpos aprovados, a folga densa (fora dos nós) fica abaixo de 0,6 mm: esfera 0,507 e bunny 0,596, positivas, sem penetração. A verificação da T01 (nós e pontos médios) não pegava esses mínimos. Esfera e bunny não foram alterados (pendência).
- Distorção máx. de aresta com corretivos: 2,2 % (traço runtime), 0,9 % (olhos).

**Regressões e suítes**

| Teste | Resultado |
|---|---|
| compose + gate de clearance | 19/19 PASS |
| hashes antes × depois (86 malhas) | esfera, bunny, Golden Sphere, rostos e fones de esfera/bunny **idênticos**; mudaram só triângulo (corpo, rosto, fone) e 1 traço runtime da cápsula (lift adaptativo, pela ponta nova) |
| regressão facial por render, 512 px, 3 vistas × 61 quadros (48 no A) | 9/9 PASS; `task01_pixie_golden_B` FAIL (esperado: prova que o detector funciona) |
| flor 3/4, quadros 105–128, 6 seeds | 6/6 PASS (T01: seed 0 FAIL) |
| tamanhos pequenos, modo AA (4 corpos × 2 vistas × 3 tamanhos) | 24/24 PASS |
| tamanhos pequenos, modo sem AA | falhas a 32/64 px em todos: flor 4, esfera 3, triângulo 2, cápsula 2 (de 6 cada); 128 px passa |
| Fase 1 (`validate_golden`) + arquivos da Fase 1 | 66/66 + 5/5 inalterados |
| contratos (schema) | 5/5 PASS |
| GLB export (25) + reimportação | morphs preservados; triângulo com os 8 corretivos por malha de rosto |
| `validate_avatar` | **566/570** — falhas: `face.gaze_float_within_target_with_correctives` (olho runtime 1,43 mm > 1 mm) nas 4 composições do triângulo |
| selos (`outputs.py verify-all`) | 7/7 íntegros |
| pacote (`verify_review_package`: PNGs/JPEG decodificam, MP4 decodificam quadros, JSON válido, sem placeholders) | `all_ok: true` |
| ZIP de revisão (montagem de verificação) | 172 membros (171 arquivos + manifesto), CRC OK em todos, 0 divergências de sha256, só deflate, 23,6 MB |

`regression_results.json` → `all_pass: false`, só porque a meta de 1 mm do olho runtime não é atingida (todos os corpos).

## 8. Autocrítica

- O alvo de 1 mm no olho **runtime** não foi atingido; o melhor obtido é 1,46 mm. Mais morphs não resolvem: o resíduo está no repouso (~0,7 mm de lift adaptativo sobre as facetas da malha runtime). Caminhos possíveis: malha runtime mais densa na região do rosto, ou meta separada para runtime. Ambos precisam de decisão.
- Mudei a geometria do triângulo, que não estava pedida. Justificativa: o defeito foi demonstrado pela inspeção pedida no item 6. Mesmo assim muda um corpo ainda não aprovado, e o runtime ganhou ~1.000 tris.
- O critério "aprovado com AA" é proposta minha; sem AA o rosto falha em todos os corpos. Não declaro estabilidade em renderer sem AA.
- A verificação densa revelou que a garantia "≥ 0,6 mm em todos os estados" da T01 valia só na grade. Corrigi nos corpos novos; nos aprovados fica registrada, não corrigida.
- Renders reutilizados da T01 (esfera, bunny, cápsula, flor em vista neutra) são válidos porque as malhas visíveis nessas vistas têm hash igual. A transição da cápsula mudou e não tem folha própria (só a regressão).
- O heat map do olhar mostra o olho esquerdo; o direito tem números parecidos (tabela §7).

## 9. Bloqueios / decisões pendentes

```
PENDÊNCIAS — DOTOPIA Fase 3 · T02 (para o ChatGPT)
1. Aprovação visual: triângulo suavizado (folha 01) e os 3 corpos novos (ainda não aprovados).
2. Morphs corretivos: aprovar a abordagem (PCA 4 morphs + gêmeos _closed + tabela bilinear) para os outros corpos?
3. Olho runtime: meta de 1 mm não atingida (triângulo 1,46; esfera aprovada 1,36). Opções: (a) malha runtime mais
   densa no rosto, (b) meta própria para runtime, (c) aceitar.
4. Folga densa < 0,6 mm na esfera (0,507) e no bunny (0,596) aprovados: corrigir (rebuild dos rostos) ou aceitar?
5. Ponta nova da linha fechada (0,8 mm): propagar para esfera e bunny?
6. Tamanhos pequenos: aceitar "com AA" como critério? Sem AA, o rosto some em alguns quadros a 32/64 px em todos os
   corpos — pedir AA ou LOD de rosto ao renderer (Q14).
7. Felipe: Q13 (pesos de morph negativos) e Q14 (tamanho na tela / AA); Q1–Q12 seguem abertas.
8. Orçamento: triângulo runtime 3.784 tris (era 2.786); avatar com fones 5.636.
```

ZIP de revisão: `review-package/zips/DOTOPIA-Phase03-Task02-Review.zip` (deflate convencional). Procedimento:
reabrir o ZIP, `testzip()` (CRC de cada membro) e sha256 de cada membro contra `MANIFEST.sha256.json`. A montagem
de verificação passou (§7). O ZIP final é refeito depois desta edição do relatório, com a mesma verificação;
o resultado fica em `review-package/zips/DOTOPIA-Phase03-Task02-Review.verify.json` e na mensagem de entrega.
Depois do ZIP final, a pasta do pacote é selada (`SEALED.json`, somente leitura).

## 10. Próximos passos (após aprovação)

1. Decidir as pendências 2–6.
2. Se aprovados, estender os corretivos à cápsula e à flor (mesmo código; só parâmetros em `faces.params`).
3. Batch II de corpos — **não iniciado**, por instrução.
4. Prova de conceito no mod (Felipe), com capturas in-game para comparar com os renders B.

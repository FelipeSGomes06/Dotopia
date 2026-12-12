# DOTOPIA — Fase 4 · Task 01 — Coleção de cosméticos: estilos de olho modulares, Batch I

| Campo | Valor |
|---|---|
| Fase | 4 — Cosméticos |
| Tarefa | 01 — Modular Eye Styles, Batch I (`eyes_round`, `eyes_dot`, `eyes_vertical_pupil`) |
| Data | 2026-12-11 |
| Revisão | r1 |
| Status | **Entregue para revisão.** Nada aprovado visualmente. GLBs experimentais. Compatibilidade com o Minecraft **não** validada. Problemas abertos na §7.6 e na §9. |
| Review package | `review-package/phase-04/task-01/` · ZIP `review-package/zips/DOTOPIA-Phase04-Task01-Review.zip` (+ partes ≤ 25 MiB em `review-package/zips/mobile/`) |

Legenda: **[fato]** medido no pipeline · **[interpretação]** escolha artística declarada · **[hipótese]** ·
**[exceção aceita]** · **[problema aberto]** · **[proposta]** (precisa de decisão).

---

## 1. Resumo executivo

**Fase 3 encerrada e pendências tratadas**
- [fato] Fase 3 registrada como encerrada, com exceções documentadas, em `reports/phase-04/phase-03-closure-decisions.md`.
  Relatórios e pacotes da Fase 3 continuam selados e intactos.
- [fato] **Validador do losango** alinhado ao contrato de interpolação (`facefit.lookup`, nlerp bilinear):
  - folga dos olhos do losango 0,611 / 0,612 mm → **PASS**;
  - o estado diagonal da T04 é **inalcançável** pelo contrato nos 22 olhos dos 11 corpos;
  - diferença entre a interpolação antiga e a do contrato ≤ 0,026 mm.
- [fato] **Métrica de tamanhos pequenos v2** (máscara de superfície visível + controles), sem baixar limites:
  - controles validados: o positivo passa, os 3 negativos falham;
  - **a falha do polígono a 32 px em 3/4 se confirma como real.** O olho do lado distante encolhe para
    0,25 px de cobertura em 2 quadros, abaixo de 0,5× a linha fechada. Não era vazamento do sombreamento do corpo.
  - **Bug encontrado e corrigido nesta entrega:** o dither do PNG fazia o controle negativo `missing` passar
    (§7.5). Os testes já renderizados foram remedidos, sem re-render.
- [problema aberto] Novo achado no oval do triângulo: folga runtime no centroide dos triângulos de **0,476 mm**
  (abaixo de 0,6 mm; **sem penetração**).

**Estilos de olho (33 combinações = 11 corpos × 3 estilos)**
- [fato] Os 3 estilos foram implementados por **metadados** num gerador genérico (`conform.eye_patch`):
  - nenhum ramo por corpo ou por estilo no renderer;
  - nenhum corpo duplicado;
  - oval, corpos aprovados, materiais, fones e Golden Sphere preservados.
- [fato] Round e Vertical Pupil são de **2 tons**: uma malha com 2 slots de material, esclera e pupila sem sobreposição.
  Dot é de 1 tom, pequeno, sem aumento.
- [fato] Validação `validate_avatar --eye-styles all --glb`: **1110 / 1146**.
  - **Nenhuma penetração** em nenhum estado (`triangle_centroid_clearance_all_states` 33/33).
  - **36 falhas:**
    - 17 folgas de centroide entre 0,34 e 0,60 mm (alvo 0,6 mm);
    - 12 flutuações acima da meta estrita de 1 mm;
    - 7 acima do teto provisório de 1,5 mm (1,52–2,06 mm).
- [fato] O Round reduz a amplitude do olhar em corpos curvos: 3°/2° na borboleta, no coração e no triângulo.
  O Dot mantém os limites do corpo em 10 de 11 corpos (todos menos o coração).
- [fato] GLB experimental exportado e reimportado nas 33 combinações (66 GLBs no total, incluindo os do rosto).
- Tamanhos pequenos (decisão do Breno, opção B): 11 corpos com oval + 16 combinações de estilo → gate AA sem falha em **21 de 27** composições (ovais 9/11; estilos 12/16). As 6 falhas são todas a 32 px, no olho do lado distante, em 1–2 quadros de transição do piscar/relaxar (§7.5). **17 combinações não testadas** (§7.1).
- Regressão final: `validate_avatar` dos 11 ovais e presets **1406 / 1427**, a mesma contagem da T04. Saíram as 4 falhas de folga do losango (agora PASS pelo contrato de interpolação) e entraram 4 do check novo de centroide no triângulo (0,476 mm, as 4 variantes do avatar; sem penetração). As outras 13 são as antigas: 12 flutuações estritas de runtime (triângulo, coração, borboleta, losango) e a continuidade do sapo (13,8°). Golden Sphere 66/66, JSON da Fase 1 restaurado byte a byte; contratos 11/11 PASS; regressão facial dos ovais 22/22 + `preset_pixie` A/B PASS (`pixie_golden` B FAIL 20, esperado); selos `verify-all` 16/16 intactos.

- [problema aberto] **Regressão facial dos estilos:** Dot 4/4 PASS; Round/VP 0/7. Pontos claros dentro da linha fechada
  (z-fighting da esclera colapsada) e olho distante que some na vista rasante (§7.6). Correção proposta, não aplicada.

**O que precisa do Breno** (§9): esclera branca em corpos brancos/claros; visual do meio-piscar de 2 tons; exceções de
flutuação (lista por combinação); coração Round (fonte 2,06 mm); redução do olhar do Round; escala 0,7 do sapo; LOD do
Dot; orçamento do olho de 2 tons (264 tris).

---

## 2. Implementação

### 2.1 Seguimento da Fase 3
| Item | O que foi feito | Resultado |
|---|---|---|
| Validador do losango | `facefit.lookup` = contrato (nlerp bilinear de quaternions + translação bilinear + pesos bilineares com sinal, limitados). O gate usa `contract_states(sub=4)`; os estados diagonais viraram diagnóstico. `interp_equivalence.py` compara a implementação antiga com a do contrato. | losango 0,611 / 0,612 mm PASS; diferença ≤ 0,0261 mm; diagonal inalcançável nos 22 olhos |
| Métrica de tamanhos pequenos | `face_small_size_mask.py` (v2): uma segunda passada de render com cores de ID emissivas (R = rosto do lado esquerdo, G = direito, B = pupila; corpo preto, ainda oclui por profundidade). Os critérios da T02 são aplicados à máscara. Controles: `none` (positivo), `missing`, `flicker`, `fragmented`. | controles OK (após a correção do dither); polígono 3/4 32 px FAIL real; demais corpos §7.5 |
| Conformidade direcionada (11 ovais) | gate de clearance + centroides | 81/86; novo: triângulo runtime 0,476 mm (§7.6) |

### 2.2 Sistema de estilos
- **Definição:** `source/faces/faces.params.json → eye_styles.<id>`:
  - camadas, tamanhos em R, pupila, linha fechada, cores;
  - deslocamento relativo ao oval;
  - `runtime_mesh` (novo).
- **Gerador:** `conform.eye_patch` projeta o olho sobre a superfície f = lift e gera os alvos fechado/zero.
  O oval mantém `oval_patch` e os arquivos `face__<corpo>.blend`. Os estilos vão para
  `source/faces/styles/<estilo>__<corpo>.blend`.
- **Posição:** centro do oval do corpo + (dx, dz) do estilo × `style_offset_scale`. O sapo usa 0 (olhos nas
  protuberâncias) e tamanho × 0,7.
- **Expressões:** contrato `dotopia.expressions` inalterado: `blink`, `hide`, `blink_bulge` e o traço relaxado
  compartilhado (`relax_*`).
- **Material:** `compose_dotopia` + `matvariant.set_slots`, variantes A/B por slot.
  Nunca se usa `materials.clear()`, que zera os índices por face.
- **Export:** `export_avatar_glb --eye-styles` gera 1 material glTF por slot (2 primitivas no olho de 2 tons).

### 2.3 Regras genéricas novas (registradas em `docs/specifications/eyes/eye-style-system.md`)
1. **`blink_bulge` automático** quando a flecha do meio-piscar linear passa de 0,3 mm.
2. **Limite de olhar por estilo** (`choose_style_limits`): maior candidato em que o olho fonte cabe
   (flutuação ≤ 1 mm e `TARGET − clearance mínima` ≤ 1 mm). Depois vem a redução da T03: fonte ≤ 1 mm, runtime ≤ 1,5 mm.
3. **Parada por resíduo estático**: quando a fonte passa e reduzir o limite não melhora o runtime (< 0,05 mm), o
   resíduo é da faceta runtime. O build mantém o maior limite e registra `runtime_float_exception`.
4. **Corretivos half `gaze_corr_i_half`**: gêmeo do meio-piscar com peso w·4c(1−c). Resolveu a penetração de −4,4 mm
   do VP na borboleta em estados de meio-piscar sob olhar.
5. **Malha runtime por estilo**: 24×6 no Round e no VP.
6. **Lift adaptativo amostra centroides** em todos os estilos não-oval.

### 2.4 Iterações técnicas (máx. 3 por estilo, §15)
| Versão | Mudança | Por quê (medido) | Resultado |
|---|---|---|---|
| v1–v3 | 32×2 runtime; limites por estilo; corretivos half | borboleta Round/VP: penetração −4,4 mm | 31/33 OK; sapo Round/VP runtime 6,6 / 8,7 mm |
| v4 | runtime 24×4 | o 32×2 tinha **uma** faixa de esclera: centroides afundavam 5–6 mm na protuberância do sapo | sapo 2,1 mm; mas a validação achou penetração de centroides até −1,48 mm em 18 combinações |
| v5 | runtime 24×6 + lift por centroide | centroide em repouso: 24×4 −0,28 a +0,22 mm → 24×6 +0,08 a +0,76 mm | **0 penetrações**; custo: flutuação runtime 1,5–1,8 mm em alguns corpos (exceções) |

A v5 é a entregue. Não houve 4ª iteração; o que sobrou está nas §7.6 e §9.

### 2.5 Reprodução
```
blender_job.py -- -b --factory-startup --python scripts/generate/avatar_components.py -- --eye-styles round,dot,vertical_pupil [--reuse-limits]
bash scripts/run_phase4_t01.sh 1          # compor · GLB · validar · renders · regressão facial (passos 1–5)
bash scripts/run_phase4_t01_sample.sh 1   # tamanhos pequenos (amostra) + regressão final + selos
powershell -File scripts/render/make_t01_sheets.ps1
python scripts/package/make_review_zip.py 04 01 ; python scripts/package/split_review_zip.py 04 01
```

---

## 3. Decisões arquiteturais
- **ADR-0005** (proposta): estilos por metadados + contrato de interpolação do olhar. O gate testa só estados
  alcançáveis pelo contrato.
- Dois tons = **uma malha** com `material_index` por face, sem malha sobreposta (evita z-fighting e uma draw call de
  objeto extra; o glTF ainda gera 2 primitivas).
- A pupila **não** se move dentro da esclera: o olho inteiro desliza na superfície, como o oval.
  Movimento da pupila fica como evolução possível, não implementada.
- **Sem penetração é inegociável.** Onde levantar o olho custou flutuação, a flutuação virou exceção documentada.
  Exemplo: coração Round fonte 2,06 mm; na v4 esse olho penetrava 0,41 mm.
- Tamanhos pequenos por **amostra representativa** (decisão do Breno). A cobertura restante volta na consolidação dos
  cosméticos e na Fase 6.

---

## 4. Arquivos

**Código (novo ou alterado nesta tarefa)**
- `scripts/lib/dotopia/facefit.py`: contrato de interpolação, `contract_states`, corretivos half.
- `scripts/lib/dotopia/conform.py` (`eye_patch`), `matvariant.py`, `gazepose.py`.
- `scripts/generate/avatar_components.py`: estilos, limites por estilo, `runtime_mesh`, lift por centroide,
  `--reuse-limits`.
- `scripts/compose/compose_dotopia.py`: `--combo styles`, corretivos half no showcase.
- `scripts/export/export_avatar_glb.py`: `--eye-styles`.
- `scripts/validate/validate_avatar.py`: `--eye-styles`, centroides, half, orçamento 128 / 288.
- `scripts/validate/face_small_size_mask.py`: métrica v2, controles, correção do dither, `--remeasure`.
- `scripts/validate/interp_equivalence.py`.
- `scripts/render/render_t01.sh`, `make_t01_sheets.ps1`, `style_comps.txt`, `style_matrix.txt` (agora em LF).
- `scripts/run_phase4_t01.sh`, `scripts/run_phase4_t01_sample.sh`.

**Docs**
- `docs/specifications/eyes/{eye-style-system,eyes_round,eyes_dot,eyes_vertical_pupil}.md`
- `docs/specifications/gaze-interpolation-contract.md`
- `docs/adr/ADR-0005-eye-styles-and-gaze-interpolation-contract.md`
- `docs/architecture/runtime-integration-handoff.md` (r6, §18)
- `reports/phase-04/phase-03-closure-decisions.md`

**Dados e fontes**
- `source/faces/faces.params.json` (`eye_styles`), `source/faces/styles/*.blend` (33),
  `source/composites/eyes_*.blend` (33) e `div_*.blend` (6).

**Saídas** (isoladas em `phase-04-task-01`)
- `previews/phase-04-task-01/`:
  - `final/`, `runtime/`, `expr/`, `gaze/`, `diversity/`, `videos/`, `reference/`;
  - `small_size_mask/`, `validation/`, `sheets/`;
  - `eye_styles.json` (+ cópias v3/v4/v5).
- `exports/experimental/phase-04-task-01/*.glb` (66).

---

## 5. Especificações do modelo

### 5.1 Estilos (medidos nos ícones da `ref_03_editor_eyes_tab.png`, em R)
| Estilo | Silhueta | Pupila | Posição vs oval | Fechado |
|---|---|---|---|---|
| Round | esclera 0,41 × 0,38 R | 0,11 R, cima/esquerda da tela nos 2 olhos (não espelhada) | dx +0,083, dz +0,057 | linha 0,23 × 0,019 R |
| Dot | ponto 0,16 R (1 tom) | — | dx +0,053 | linha 0,16 × 0,019 R |
| Vertical Pupil | esclera oval vertical 0,32 × 0,51 R | 0,10 R, terço superior, centrada | dx +0,031, dz −0,169 | linha 0,24 × 0,019 R |

[interpretação] Os estados fechado, meio-fechado e relaxado não aparecem na referência; segui a família do oval
(fecha numa linha escura). VP = esclera vertical com pupila redonda, como no ícone, sem fenda.

### 5.2 Orçamento por olho (fato, lido dos `.blend`/GLB)
| Peça | Fonte | Runtime |
|---|---|---|
| Round / VP (2 tons) | 385 v / 704 tris | 145 v / **264 tris** (24×6), 2 slots |
| Dot (1 tom) | 385 v / 704 tris | 65 v / 96 tris (32×2), 1 slot |
| Traço relaxado | 226 v / 296 tris | 94 v / 120 tris |

- Limite de validação: 128 tris para 1 tom, 288 para 2 tons.
- Avatares runtime: 3.468 tris (esfera Round) a 5.200 (sapo Round).
  O sapo mantém a exceção de corpo da Fase 3 (`BUDGET_EXCEPTIONS`).
- Morphs por olho:
  - corpos sem corretivos: 3 (`blink`, `hide`, `blink_bulge`);
  - corpos com corretivos: 15 (+4 abertos, +4 fechados, +4 half).
  - traço relaxado: 11.
- Materiais por avatar: corpo 1, olho de 2 tons 2 (esclera, pupila), traço 1.
- GLB: 131 KB (rosto dot relaxado) a 558 KB (sapo Round).

### 5.3 Limites de olhar e flutuação por combinação (build v5; mm; limites yaw/pitch/roll em graus)
| Corpo | Estilo | Limites (yaw/pitch/roll °) | Limites do corpo | Fonte mm | Runtime mm | Exceção | Half twins |
|---|---|---|---|---|---|---|---|
| sphere | round | 12/8/2.8 | 12/8/2.8 | 0.000 | 1.619 | runtime |  |
| sphere | dot | 12/8/2.8 | 12/8/2.8 | 0.000 | 1.329 |  |  |
| sphere | vertical_pupil | 12/8/2.8 | 12/8/2.8 | 0.190 | 1.699 | runtime |  |
| bunny | round | 12/8/2.8 | 12/8/2.8 | 0.066 | 1.518 | runtime |  |
| bunny | dot | 12/8/2.8 | 12/8/2.8 | 0.000 | 1.160 |  |  |
| bunny | vertical_pupil | 12/8/2.8 | 12/8/2.8 | 0.157 | 1.549 | runtime |  |
| capsule | round | 12/8/0 | 12/8/0 | 0.643 | 1.124 |  | sim |
| capsule | dot | 12/8/0 | 12/8/0 | 0.050 | 0.442 |  | sim |
| capsule | vertical_pupil | 12/8/0 | 12/8/0 | 0.921 | 1.358 |  | sim |
| rounded_triangle | round | 3/2/0 | 8/6/0 | 0.916 | 1.821 | runtime | sim |
| rounded_triangle | dot | 8/6/0 | 8/6/0 | 0.329 | 1.304 |  | sim |
| rounded_triangle | vertical_pupil | 6/4/0 | 8/6/0 | 0.859 | 1.166 |  | sim |
| flower | round | 4/3/0 | 8/6/0 | 0.689 | 1.147 |  | sim |
| flower | dot | 8/6/0 | 8/6/0 | 0.061 | 0.442 |  | sim |
| flower | vertical_pupil | 8/6/0 | 8/6/0 | 0.500 | 0.842 |  | sim |
| frog | round | 6/4/0 | 6/4/0 | 0.727 | 1.423 |  | sim |
| frog | dot | 6/4/0 | 6/4/0 | 0.257 | 0.457 |  | sim |
| frog | vertical_pupil | 4/3/0 | 6/4/0 | 0.878 | 1.100 |  | sim |
| heart | round | 3/2/0 | 10/7/0 | 2.055 | 1.691 | runtime fonte | sim |
| heart | dot | 10/7/0 | 10/7/0 | 0.460 | 1.104 |  | sim |
| heart | vertical_pupil | 4/3/0 | 10/7/0 | 0.948 | 1.843 | runtime | sim |
| butterfly | round | 3/2/0 | 8/6/0 | 0.546 | 0.536 |  | sim |
| butterfly | dot | 8/6/0 | 8/6/0 | 0.175 | 0.601 |  | sim |
| butterfly | vertical_pupil | 3/2/0 | 8/6/0 | 0.555 | 0.772 |  | sim |
| rosette | round | 4/3/0 | 12/8/0 | 0.812 | 0.992 |  | sim |
| rosette | dot | 12/8/0 | 12/8/0 | 0.424 | 0.704 |  | sim |
| rosette | vertical_pupil | 10/7/0 | 12/8/0 | 0.797 | 0.769 |  | sim |
| rounded_polygon | round | 4/3/0 | 12/8/0 | 0.358 | 0.461 |  | sim |
| rounded_polygon | dot | 12/8/0 | 12/8/0 | 0.296 | 0.573 |  | sim |
| rounded_polygon | vertical_pupil | 6/4/0 | 12/8/0 | 0.672 | 0.713 |  | sim |
| rounded_diamond | round | 6/4/0 | 12/8/0 | 0.758 | 0.947 |  | sim |
| rounded_diamond | dot | 12/8/0 | 12/8/0 | 0.256 | 0.796 |  | sim |
| rounded_diamond | vertical_pupil | 6/4/0 | 12/8/0 | 0.826 | 1.039 |  | sim |

Fonte = olho de alta resolução; runtime = olho do GLB. Valores do build; o validador (§7.2) mede um conjunto de
estados ligeiramente diferente, e por isso alguns números diferem na 3ª casa.

---

## 6. Evidência visual (inspecionada)
| Folha | Conteúdo | Observação da inspeção |
|---|---|---|
| 00 | coleção: oval + 3 estilos na esfera, frente e 3/4, com a linha de referência | estilos distintos entre si e do oval |
| 01–03 | cada estilo × recorte da referência (×8) | proporções conferem com as medidas da §5.1 |
| 04 | 11 corpos × 4 estilos (frente) | sem cortes nem flutuação visível; esclera branca some em corpos brancos (esfera, losango) |
| 05 | expressões (meio, fechado, linha, transição, relaxado) | o meio-piscar de 2 tons achata a pupila dentro da esclera; na transição para o relaxado aparecem 2 linhas finas por um instante (§8) |
| 06 | olhar no limite + canto + meio-piscar + relaxado | sem penetração visível; o enquadramento da esfera e do bunny corta um pouco a borda |
| 07 | tamanhos pequenos (11 ovais + 16 estilos), com veredito por linha | §7.5 |
| evidência | `face_regression/evidence/*_x4.png` (recortes ×4) | pontos claros da esclera dentro da linha fechada (§7.6 item 5) |
| 08 | fonte × runtime | runtime 24×6 fiel à fonte em silhueta |
| 09 | diversidade modular (6 avatares fuzzy/fones/relaxado) | fones e fuzzy sem colisão |
| 10 | seguimento da Fase 3 | controles, polígono, contrato |
| 11 | compacta para celular (JPEG) | — |

Vídeos: `videos/eyes_{round,dot,vertical_pupil}_showcase.mp4`, com frames-chave em `videos/*_anim/`.

---

## 7. Validação (executada; resultados reais)

### 7.1 Cobertura por método (quais combinações cada método testou)
| Método | Combinações |
|---|---|
| Build: superfície, flutuação, limites | 33/33 |
| `validate_avatar --eye-styles all --glb` (1146 checks: geometria, rig, morphs, olhar, transições, separação E/D, centroides, GLB + reimportação, orçamento) | 33/33 |
| Renders frente + 3/4 (fonte e runtime) | 33/33 |
| Expressões e olhar renderizados | 11 (matriz de estilos, 1 por corpo) |
| Regressão facial por render | 11 combinações da matriz de estilos (1 por corpo, variante B): **Dot 4/4 PASS; Round e VP 0/7** (§7.6). Ovais e presets (regressão final): 22/22 PASS + `preset_pixie` A/B PASS; `pixie_golden` B FAIL 20 **esperado** (controle do detector, artefato da Task 01) |
| Tamanhos pequenos (máscara v2) | 11 ovais + 16 estilos (§7.5); **17 combinações não testadas** |
| Equivalência de interpolação | 22 olhos ovais (11 corpos) |

### 7.2 `validate_avatar` dos estilos: 1110 / 1146 (fato)
| Falha | Qtd | Gravidade | Combinações |
|---|---|---|---|
| `triangle_centroid_clearance_target` (< 0,6 mm; sem penetração) | 17 | média | Round: esfera 0,551, bunny 0,549, triângulo 0,461, coração 0,430, roseta 0,536, losango 0,483 · VP: esfera 0,546, bunny 0,423, cápsula 0,546, triângulo 0,428, flor 0,549, sapo 0,492, coração 0,388, borboleta 0,558, roseta 0,565, polígono 0,507, losango 0,336 |
| `gaze_float_within_target_with_correctives` (meta estrita 1 mm) | 12 | baixa–média | Round: cápsula 1,12, triângulo 1,82, flor 1,15, sapo 1,42, coração 2,06 · Dot: triângulo 1,30, coração 1,10 · VP: cápsula 1,36, triângulo 1,17, sapo 1,10, coração 1,84, losango 1,04 |
| `gaze_float_provisional_production` (> 1,5 mm runtime ou > 1 mm fonte) | 7 | **alta** | Round: esfera 1,62, bunny 1,52, triângulo 1,82, coração 2,06 (fonte) · VP: esfera 1,70, bunny 1,55, coração 1,84 |

- Todos os outros checks passam nas 33 combinações:
  - sem penetração;
  - estados de showcase;
  - transições contínuas;
  - separação E/D, morphs e camadas;
  - GLB igual ao Blender (Hausdorff ≤ 3e-7 m) e reimportação;
  - rig.
- Exceção de orçamento aceita só no sapo (corpo da Fase 3).

### 7.3 Flutuação estrita × provisória (separadas)
- Fonte ≤ 1 mm: 32/33. Falha: coração Round, 2,06 mm.
- Runtime ≤ 1 mm (estrita): 15/33.
- Runtime ≤ 1,5 mm (provisória): 26/33.
  Falhas: esfera R 1,62 / VP 1,70, bunny R 1,52 / VP 1,55, triângulo R 1,82, coração R 1,69 / VP 1,84.

### 7.4 Seguimento da Fase 3
- Losango: 0,611 / 0,612 mm PASS. A diagonal da T04 é provadamente inalcançável (`interp_equivalence.json`).
- Conformidade direcionada dos 11 ovais: 81/86.
  - Falhas estritas antigas de flutuação: triângulo, coração, borboleta, losango.
  - Nova: centroide runtime do triângulo 0,476 mm.

### 7.5 Tamanhos pequenos (máscara v2; gate = AA)
- **Correção do dither:**
  - [fato] O PNG de 8 bits sai com dither, ~1 LSB de ruído por pixel.
  - Somado na imagem, o ruído dava uma cobertura falsa de 0,07 / 0,27 / 1,08 px a 32 / 64 / 128 px, e o controle
    `missing` **passava**.
  - Corrigido com `dither_intensity = 0` e piso de 2/255. Os limites não mudaram.
  - Os 7 testes já renderizados foram **remedidos** dos PNGs salvos (`--remeasure`).
  - Depois da correção, `missing` falha em todos os tamanhos.
- **Controles** (esfera, 3/4):

  | Controle | Esperado | Resultado AA |
  |---|---|---|
  | `none` | passa | passa em 6/6 tamanhos×vistas |
  | `missing` | falha `visible` | falha 6/6 |
  | `flicker` | falha `no_flicker` | falha |
  | `fragmented` | falha `connected` a 128 px | falha |

**Resultados** (gate AA: 2 vistas × 3 tamanhos = 6 por composição; modo *hard* é só informativo e falha em todos,
inclusive no controle positivo, como na T02):

| Composição | AA | Falha AA (quadros, lado) | Cobertura mín. / linha fechada de ref. (px) |
|---|---|---|---|
| esfera oval (controle `none`) | 6/6 | — | — |
| bunny oval | 6/6 | — | — |
| cápsula oval | 6/6 | — | — |
| triângulo oval | 6/6 | — | — |
| flor oval | 6/6 | — | — |
| sapo oval | 6/6 | — | — |
| coração oval | 6/6 | — | — |
| **borboleta oval** | 5/6 | 3/4 32 px: 283–284, direito | 0,313 / 0,627 |
| roseta oval | 6/6 | — | — |
| **polígono oval** | 5/6 | 3/4 32 px: 110–111, direito | 0,248 / 0,562 |
| losango oval | 6/6 | — | — |
| **Round esfera** | 5/6 | 3/4 32 px: 283–284, direito | 0,251 / 0,816 |
| Dot esfera | 6/6 | — | — |
| VP esfera | 6/6 | — | — |
| Round coração | 6/6 | — | — |
| Dot coração | 6/6 | — | — |
| VP coração | 6/6 | — | — |
| Round triângulo | 6/6 | — | — |
| Dot triângulo | 6/6 | — | — |
| VP triângulo | 6/6 | — | — |
| **Round sapo** | 5/6 | frente 32 px: 111, direito | 0,313 / 0,628 |
| **Dot sapo** | 5/6 | 3/4 32 px: 283, direito | 0,126 / 0,314 |
| VP sapo | 6/6 | — | — |
| **Round bunny** (extra, falhas de geometria) | 5/6 | 3/4 32 px: 110 e 283, direito | 0,377 / 0,815 |
| VP bunny (extra) | 6/6 | — | — |
| Round losango (extra) | 6/6 | — | — |
| VP losango (extra) | 6/6 | — | — |

- Quadro 110–111 = fechando o piscar; 283–284 = entrando no traço relaxado. Nesses quadros a linha é mais curta e mais
  fina do que a linha fechada de referência (quadro 43), e o olho distante está em escorço. Abaixo de 0,5× a referência
  conta como "o rosto some". **[fato]** É sub-pixel (0,13–0,38 px) e só a 32 px; 64 e 128 px passam em todas.
- As 4 combinações extras cobrem as falhas de geometria mais graves (flutuação provisória do bunny Round/VP; folga mínima
  do losango VP 0,336 mm) que não estavam na amostra de 12.
- Borboleta oval e Dot sapo são achados novos desta tarefa (a T04 não media a borboleta com a máscara).

**Combinações não testadas em tamanhos pequenos (17):** bunny Dot; losango Dot; cápsula Round/Dot/VP; flor Round/Dot/VP;
borboleta Round/Dot/VP; roseta Round/Dot/VP; polígono Round/Dot/VP. Ficam para a consolidação dos cosméticos / Fase 6.

### 7.6a Pacote de revisão e ZIP (verificado)
- `review-package/phase-04/task-01/`: 714 arquivos + `package_manifest.sha256.json` = 715 no ZIP (~156 MiB).
- ZIP canônico `DOTOPIA-Phase04-Task01-Review.zip` (~110 MiB, deflate): reaberto, **CRC OK**, **0 divergências de sha256**
  contra o `MANIFEST.sha256.json`.
- **7 partes ≤ 25 MiB** (`review-package/zips/mobile/DOTOPIA-Phase04-Task01-PartNNof07.zip`):
  - Part01 = relatório, decisões de encerramento da Fase 3, status, handoff, folhas 00–11 (com a compacta) e resumos de validação;
  - cada parte: CRC e sha256 OK contra o próprio manifesto; união = 715/715 arquivos, sem faltas, extras nem duplicatas;
  - registro: `DOTOPIA-Phase04-Task01-Review-split.verify.json` e `DOTOPIA-Phase04-Task01-MASTER_INVENTORY.json`.
- Fora do ZIP, só no computador: `.blend`, logs brutos, PNGs por quadro da regressão facial e da máscara (~1,1 GB).

### 7.6 Problemas abertos (não resolvidos)
1. Folga de centroide abaixo do alvo de 0,6 mm em 17 combinações de estilo e no oval do triângulo (0,336–0,565 mm).
   Não há penetração.
2. Flutuação acima do teto provisório em 7 combinações; coração Round fonte 2,06 mm.
3. Polígono oval a 32 px em 3/4: o olho distante some em 2 quadros (escorço real).
4. Sapo: continuidade runtime 13,8° (exceção provisória da Fase 3, inalterada).
5. **Pontos claros na linha fechada (olhos de 2 tons) — gravidade alta.** A regressão facial falha em 7/7
   combinações Round/VP (Dot 4/4 PASS):

   | Combinação | Falhas | Tipo |
   |---|---|---|
   | Round esfera | 36 | vista rasante: some 23, fragmenta 13 |
   | VP cápsula | 24 | frag. frente 2, 3/4 2; some (rasante) 20 |
   | Round triângulo | 40 | frag. frente 1, rasante 1; some (rasante) 38 |
   | VP sapo | 6 | frag. frente 3, 3/4 1, rasante 2 |
   | Round coração | 31 | frag. 3/4 2, rasante 13; some (rasante) 16 |
   | VP roseta | 22 | frag. frente 1, rasante 1; some (rasante) 20 |
   | Round polígono | 23 | some (rasante) 4; frag. rasante 19 |

   - **Causa 1 [fato, inspecionado]:** no fechado/relaxado, a esclera colapsa no mesmo plano da linha escura e aparece em
     pontos brancos/cinza dentro da linha (z-fighting coplanar). É isso que quebra a linha em fragmentos.
     Evidência: `previews/phase-04-task-01/face_regression/evidence/two_tone_closed_specks_round_heart_3q_f113_x4.png`
     e `..._vp_capsule_front_f281_x4.png`.
   - **Correção proposta (não aplicada, decisão do Breno):** recuar os alvos colapsados da esclera ~0,1 mm para trás da
     linha nos estados fechado/`hide`. Exige rebuild dos 22 olhos de 2 tons e nova validação.
6. **Olho distante some na vista rasante (Round/VP) — gravidade média.** Os estilos ficam mais para fora que o oval
   (Round dx +0,083 R), então o olho do lado distante chega perto do limbo do corpo e a linha fechada some na vista
   rasante. O critério não foi mudado; fica registrado como falha. Opções: aproximar os estilos do centro no estado
   fechado, ou aceitar como característica de vista rasante.
7. **Tamanhos pequenos a 32 px (6 composições, §7.5) — gravidade média.** Olho distante abaixo de 0,5× a linha de
   referência em 1–2 quadros de transição. Afeta também 2 ovais (polígono, borboleta). Depende do LOD/AA facial (Q14).
8. **17 combinações sem teste de tamanhos pequenos** (decisão do Breno, opção B).

---

## 8. Autocrítica
- **Gastei tempo demais** em rebuilds completos (3 vezes) porque a validação densa veio depois do build. Testar os
  centroides já no build teria evitado a v4.
- Dois erros de pipeline meus custaram re-trabalho:
  - **listas com CRLF** fizeram os renders dos estilos não serem gravados sem erro visível. Corrigido: listas em LF,
    `tr -d '\r'` e checagem de composição ausente.
  - **dither na métrica v2**: o controle negativo deveria ter sido conferido na primeira rodada.
- A estimativa de tempo que passei ao Breno estava errada: falei em 33 combinações nos tamanhos pequenos quando o
  roteiro tinha 11.
- O lift por centroide resolveu a penetração ao custo de flutuação. Uma malha runtime mais densa (32×6 ou 24×8)
  reduziria os dois, mas aumentaria o orçamento. Não testei além de 24×6 para respeitar o limite de iterações.
- Não testei a pupila móvel nem o contraste em corpos claros; são decisões artísticas.
- **Ordem errada na regressão final:** o `validate_avatar` rodava antes da regressão facial e dos contratos, e as
  métricas de silhueta não estavam na pasta da tarefa. A 1ª rodada deu 1373/1426 com 32 falhas "output missing".
  Corrigido: métricas geradas e `validate_avatar` por último (script atualizado); resultado na §1.
- **Bug no `split_review_zip.py`:** o layout v2 (Part01 = relatórios + folhas) só ligava com `task >= 4`, sem olhar
  a fase; a 1ª divisão da T01 saiu sem o relatório na Part01. Corrigido para comparar (fase, tarefa) ≥ (3, 4); as
  divisões da Fase 3 não mudam.
- **Não conferi os renders de expressão de 2 tons em zoom antes da regressão facial.** Os pontos claros só apareceram
  na regressão. Deveria ter recortado o estado fechado logo na 1ª iteração.
- Na transição para o relaxado aparecem por um instante duas linhas finas (linha fechada + traço). Vem do contrato
  de expressões compartilhado; não isolei se acontece igual no oval.

## 9. Bloqueios / decisões pendentes
Ver o bloco "Pendências" no fim deste relatório (copiável).

## 10. Próximos passos (após aprovação)
- Aprovação artística dos 3 estilos (ou ajustes de no máximo 3 iterações).
- Decidir as exceções de flutuação e de folga (§9).
- Cobertura restante dos tamanhos pequenos (17 combinações) na consolidação dos cosméticos / Fase 6.
- Fase 4 · T02 só com aprovação (winged, starry, ringed e half-lidded seguem fora do escopo).

---

## Pendências (copiar para o ChatGPT)
```
DOTOPIA — Fase 4 · T01 (estilos de olho Round, Dot, Vertical Pupil) — pendências para decisão

Entregue: 33 combinações (11 corpos × 3 estilos), GLBs experimentais, validação 1110/1146, sem penetração.
Nada aprovado visualmente. Compatibilidade com o Minecraft não validada.

Decisões artísticas (Breno):
1. Esclera branca em corpos brancos/claros quase some (esfera, losango). Manter, escurecer a borda ou cor própria?
2. Meio-piscar de 2 tons achata a pupila dentro da esclera. Aceitar ou propor outro meio-estado?
3. Pupila do Round não espelhada (cima/esquerda da tela nos 2 olhos, como no ícone). Manter ou espelhar?
4. Round reduz o olhar para ±3°/±2° em borboleta, coração e triângulo. Aceitar ou reduzir o tamanho do Round nesses corpos?
5. Escala 0,7 dos estilos no sapo (olhos nas protuberâncias). Aprovar?

Problemas técnicos abertos:
6. Pontos claros na linha fechada dos olhos de 2 tons (z-fighting da esclera colapsada). Regressão facial Round/VP 0/7.
   Correção proposta: recuar a esclera colapsada ~0,1 mm. Aplicar na próxima iteração?
7. Olho distante some na vista rasante (Round/VP, posição mais externa que o oval). Ajustar posição no fechado ou aceitar?
8. Folga de centroide < 0,6 mm (sem penetração) em 17 combinações (0,336–0,565 mm) + triângulo oval 0,476 mm.
   Aceitar como exceção ou malha runtime mais densa (32×6 / 24×8, +orçamento)?
9. Flutuação: 7 combinações acima do teto provisório 1,5 mm (esfera R 1,62 / VP 1,70; bunny R 1,52 / VP 1,55;
   triângulo R 1,82; coração R 1,69 / VP 1,84) e coração Round fonte 2,06 mm. 12 acima da meta estrita 1 mm.
10. Tamanhos pequenos 32 px: falha AA em borboleta oval, polígono oval, Round esfera, Round sapo, Dot sapo, Round bunny
    (olho distante em transição do piscar/relaxar). Depende de LOD/AA facial (Q14).
11. LOD do Dot (96 tris, igual ao oval) e orçamento do olho de 2 tons (264 tris; rosto 768; avatar até 5.200 no sapo).
12. 17 combinações sem teste de tamanhos pequenos → consolidação dos cosméticos / Fase 6.

Exceções mantidas da Fase 3: sapo (orçamento, continuidade runtime 13,8°).
Próximo passo: aguardando aprovação. Não iniciar a T02 sem aprovação.
```

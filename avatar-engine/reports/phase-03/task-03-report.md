# DOTOPIA — Fase 3 · Task 03 — Coleção de corpos, Batch II

| Campo | Valor |
|---|---|
| Fase | 3 — Coleção de corpos |
| Tarefa | 03 — Body Shape Collection, Batch II (+ consolidação facial) |
| Data | 2026-12-10 |
| Revisão | r1 |
| Status | **Entregue para revisão.** Nada aprovado visualmente. GLBs experimentais. **1 falha aberta: o olho runtime do sapo.** |
| Review package | `review-package/phase-03/task-03/` · ZIP `review-package/zips/DOTOPIA-Phase03-Task03-Review.zip` |

Legenda: **[fato]** medido no pipeline · **[hipótese]** · **[proposta]** (precisa de decisão).

---

## 1. Resumo executivo

**Corpos novos (8 de 11)**
- [fato] `body_frog`, `body_heart` e `body_butterfly` foram implementados.
  - Malhas volumétricas e contínuas, fonte e runtime.
  - Contratos genéricos (schema PASS) e 4 composições por corpo.
  - Silhueta frontal × referência (IoU): sapo **0,984**, coração **0,968**, borboleta **0,981**. Fonte × runtime ≥ 0,997.
- Sapo sem pernas nem boca. Coração com entalhe macio e ponta macia. Borboleta com 4 lobos fundidos e sem antenas.

**Consolidação facial**
- [fato] Esfera e bunny chegam à meta de folga ≥ 0,6 mm (densa: **0,647 / 0,607 mm**; antes 0,507 / 0,596).
  - Corpos aprovados e olho fonte: hashes idênticos. Golden Sphere intacta (66/66).
- [fato] Corretivos de olhar viram opção por corpo. Avaliados na cápsula e na flor e aplicados nas duas:
  - cápsula: ±4°/±3° → **±12°/±8°**;
  - flor: ±6°/±4° → **±8°/±6°**.
- [fato] Novo morph opcional `blink_bulge` (peso `4·b·(1−b)`).
  - Corrige o afundamento da piscada linear em relevo curvo.
  - Usado no sapo, coração, borboleta e cápsula.
- [fato] Regra nova de limites de olhar, medida **depois** do lift: fonte ≤ 1 mm, runtime ≤ 1,5 mm (teto provisório).

**Validação** (strict e provisório separados)
- `validate_avatar`: **1009 / 1031**. As 22 falhas:
  - 16 são do alvo **estrito** de 1 mm no olho runtime (triângulo, sapo, coração, borboleta; 4 composições cada);
  - 6 são do **gate provisório**, todas no sapo.
- Gate de produção com tolerância provisória: **1001 / 1007**.
- Clearance de composição 31/31. Regressão da Fase 1 PASS. Contratos 8/8. GLB reimport 7/7.
- Regressão facial por render: 15/17 combinações (+ o controle `pixie_golden`, que falha como esperado).

**Falha aberta: sapo, olho runtime**
- Flutua **2,53 mm** acima do lift nominal (teto provisório 1,5).
- 1 quadro com fragmento de 1 px na regressão por render (quadro 269, vista rasante, `relax_out`).
- Não vem do olhar: com ±3°/±2° ainda fica em 1,72 mm. Vem das facetas da malha runtime na protuberância pequena.
- O limite de 3 iterações do rosto foi atingido; a falha fica registrada, não escondida.

**Orçamento**
- Avatar com fones: sapo 5.810, coração 5.404, borboleta 5.630 tris (≤ 6.000).
- Corpos runtime 3.960 / 3.552 / 3.778 (≤ ~4.000).

---

## 2. Implementação

### 2.1 Corpos (§6–8 da tarefa)
| Corpo | Família | Fonte | Runtime | Iterações de forma |
|---|---|---|---|---|
| sapo | `sdf_body` (`blob_union`: corpo + 2 protuberâncias, fillet SDF) | 71.896 tris | 3.960 (QuadriFlow + espelhamento) | 2 |
| coração | `radial_body` (`radial_table` com entalhe e ponta arredondados) | 56.748 | 3.552 | 3 |
| borboleta | `radial_body` (`radial_table`, 4 lobos, domo frontal) | 60.704 | 3.778 | 2 |

- **Sapo.**
  - Protuberâncias dos olhos fundidas ao corpo, sem vinco.
  - Avanço das protuberâncias 0,03 → 0,14 m na iteração 2: os olhos ficam na frente delas, como na referência.
  - Runtime espelhado (`mesh.runtime_mirror_x`). QuadriFlow não é simétrico: o olho direito precisava de 3,8 mm de lift e o esquerdo de 1,05.
- **Coração.**
  - Iteração 1 reprovava na continuidade da superfície (excesso de diedro 4,8° na fonte, 8,4° no runtime).
  - Iteração 3 (filete do entalhe 0,11 hw, suavização 4°): fonte 1,7°, runtime 2,0°. Passa.
  - Custo: IoU 0,972 → 0,968 (entalhe um pouco mais raso que o da referência).
- **Borboleta.** Iteração 2 (`fade` [0,35; 1]): o rosto fica num domo liso, sem a dobra entre os lobos atrás dos olhos.
- Fit determinístico: `scripts/generate/fit_batch2_bodies.py` (`--only heart` para refazer um só corpo).

### 2.2 Sistema facial (§4)
- **4.1 Teto provisório.** O alvo estrito de 1 mm continua e é reportado à parte. Gate provisório de produção:
  - fonte ≤ 1 mm, runtime ≤ 1,5 mm;
  - folga positiva, regressão visual passando, animação estável.
- **4.2 Corretivos opcionais.** Avaliação rígido × PCA-4 no olho fonte (`gaze/evaluate_correctives.json`). Maior limite dentro de 1 mm:

| Corpo | Rígido | PCA-4 |
|---|---|---|
| cápsula | 4/3 | 12/8 |
| flor | 6/4 | 12/8 |
| sapo | nenhum | 4/3 |
| coração | 4/3 | 10/7 |
| borboleta | 3/2 | 6/4 |

  - Aplicados onde ampliam o olhar: cápsula, flor e os 3 corpos novos.
  - Esfera e bunny continuam sem corretivos (não precisam).
- **Limites por corpo, automáticos.**
  - O build começa no maior candidato e desce (`GAZE_STEP_DOWN`) até a flutuação medida **após** o lift adaptativo caber no teto.
  - Se nenhum candidato satisfaz o runtime, mantém o maior em que a fonte passa (`GAZE_RESTORE`).
  - Sapo: ±6°/±4° fixos nos parâmetros, com os números de cada candidato documentados.
- **4.3 Esfera e bunny ≥ 0,6 mm.** Verificação do lift numa grade 4× mais densa (`verify_sub: 4`).
  - Muda só o olho runtime e o traço.
  - Sem lift global; corpos e olho fonte com hashes idênticos.
- **4.4 Traço transitório arredondado (0,8 mm)** propagado para esfera e bunny.
- **4.5 AA × sem AA.** AA é o gate offline. Sem AA fica caracterizado à parte (§7). LOD facial = requisito das Fases 5/6.
- **`blink_bulge`.**
  - [fato] A piscada linear é uma corda. No sapo (relevo de raio ~15 cm, olho de ~13 cm), a meia piscada afundava ~2,6 mm.
  - O morph novo soma a correção na meia piscada.
  - O lift adaptativo, o validador denso e o `validate_avatar` passam a checar a meia piscada.
- **`lift_centroids` (só o sapo).** O lift também amostra os centroides dos triângulos (ver §8).

### 2.3 Encaixes (§10)
- **Fones**, ajuste genérico.
  - A checagem de folga da banda passou a cobrir a **largura toda** dela, não só o plano central.
  - No sapo, a banda sobe 0,12 R e passa por cima das protuberâncias (folga 14,7 mm).
  - Outros corpos: sem mudança.
- **Óculos** (`glasses_anchor`).
  - Quando não há superfície entre os olhos (sapo), a ponte fica no ponto mais à frente dos olhos.
  - Restrição `eyewear_bridge_spans_gap` no contrato. Nenhum corpo foi deformado por acessório.

### 2.4 Composições (§11)
Cada corpo tem 4 composições:
- branco smooth;
- colorido smooth + fones;
- colorido fuzzy;
- colorido fuzzy relaxed.

| Corpo | smooth + fones | fuzzy | fuzzy relaxed |
|---|---|---|---|
| sapo | lime | teal | yellow |
| coração | pink | magenta | coral |
| borboleta | blue | purple | cyan |

Total: 31 composições no gate de clearance.

---

## 3. Decisões arquiteturais

| Decisão | Tipo | Onde |
|---|---|---|
| Corretivos de olhar = capacidade opcional por corpo | aplicada | ADR-0003 (seção T03), `faces.params.json` |
| Limites de olhar escolhidos pelo build com a flutuação **após** o lift | aplicada | `avatar_components.py` |
| Morph `blink_bulge` (peso derivado de `blink`) | **proposta para o dev** (o renderer precisa calcular o peso) | handoff §16.3 |
| `runtime_mirror_x` (malha runtime simétrica) | aplicada (opção por corpo) | `body_frog.params.json` |
| `lift_centroids` (lift amostra centroides) | aplicada só no sapo | `faces.params.json` |
| Ajuste dos fones com folga na largura toda da banda | aplicada (genérico) | `headphone_fit_generic` |
| Ponte dos óculos sobre vão | aplicada (genérico) + restrição | `contract.py` |

Discutido e **descartado**:
- limitar o olhar do sapo a ±4°/±3° (a causa não era o olhar);
- amostrar centroides no lift de **todos** os corpos (não resolvia a fragmentação e erguia rostos que já passavam).

---

## 4. Arquivos

**Código**
- `scripts/generate/avatar_components.py`: Batch II; `blink_bulge`; espelhamento; regra de limites; banda dos fones; correção do merge parcial do `components.json`.
- `scripts/generate/fit_batch2_bodies.py`
- `scripts/lib/dotopia/facefit.py`: `bulge_weight`; centroides opcionais.
- `scripts/lib/dotopia/contract.py`: ponte sobre vão.
- `scripts/compose/compose_dotopia.py`: clipes com `blink_bulge` amostrado.
- `scripts/validate/validate_avatar.py`: meia piscada; folga nos centroides; regressão por render cobrindo o Batch II.
- `scripts/validate/validate_gaze_correctives.py`
- `scripts/validate/collect_regression.py`: `failed_sections`.
- `scripts/run_phase3_t03.sh`, `scripts/render/render_t03.sh`, `scripts/render/make_t03_sheets.ps1`
- `scripts/package/assemble_phase3_task03.py`

**Parâmetros e contratos**
- `source/bodies/body_{frog,heart,butterfly}.params.json`
- `source/bodies/contracts/body_*.contract.json` (8)
- `source/faces/faces.params.json`

**Docs**
- `docs/specifications/bodies/body_{frog,heart,butterfly}-spec.md` (fato × interpretação + resultados)
- `docs/adr/ADR-0003-eyes-as-separate-meshes.md` (seção T03)
- `docs/architecture/runtime-integration-handoff.md` (**r4**, §16; corrige a contagem da T02)

**Saídas**
- `previews/phase-03-task-03/`: renders, folhas, validação, logs.
- `exports/experimental/phase-03-task-03/`: 40 GLBs + `exports.json`.

---

## 5. Especificações do modelo

| Corpo | Runtime corpo | Avatar s/ fones | Avatar c/ fones | Olhar | Morphs olho / traço |
|---|---|---|---|---|---|
| esfera | 2.700 | — | 4.552 | ±12°/±8° | 2 / 3 |
| bunny | — | — | 5.558 | ±12°/±8° | 2 / 3 |
| cápsula | 3.690 | — | 5.542 | ±12°/±8° | 11 / 11 |
| triângulo | 2.786 | — | 5.636 | ±8°/±6° | 10 / 11 |
| flor | 3.496 | — | 5.348 | ±8°/±6° | 10 / 11 |
| **sapo** | 3.960 | 4.392 | **5.810** | ±6°/±4° | 11 / 11 |
| **coração** | 3.552 | 3.984 | **5.404** | ±10°/±7° | 11 / 11 |
| **borboleta** | 3.778 | 4.210 | **5.630** | ±8°/±6° | 11 / 11 |

- **Draw calls:** 8 malhas com fones (corpo, 2 olhos, 2 traços, aro, 2 almofadas) e 5 sem. 4 materiais com fones, 2 sem.
- **Morph targets por avatar** (corpo com corretivos + bulge): 44.
- Pesos dos corretivos: **−1 a +1** em todos os corpos com corretivos (precisa de peso negativo, Q13).
- **Texturas** (compartilhadas, nenhuma nova): 6 matcaps + 2 texturas, todas 512 × 512 PNG (84–330 KB).
- **GLB:**
  - avatar completo 416–432 KB;
  - corpo 140–152 KB;
  - rosto 303 KB;
  - fones 33 KB;
  - 40 arquivos, 11 MB no total.
- **Tempo de build:**
  - fonte do corpo 0,7–2,0 s;
  - fones por corpo 5,7–11,1 s;
  - rosto do sapo (8 olhos × 14.025 estados) 505 s.
- Escala: diâmetro normalizado 1,0 (corpo `sphere`). Escala de runtime continua no contrato com o dev.

---

## 6. Evidência visual (inspecionada)

**Folhas** (`previews/phase-03-task-03/sheets/`)
- 00 coleção (8 corpos, frente + 3/4)
- 01–03 comparação com a referência (sapo, coração, borboleta)
- 04 multivista
- 05 fonte × runtime
- 06 topologia, zebra e luz rasante
- 07 materiais
- 08 composição modular
- 09 encaixes
- 10 animação facial
- 11 compacta para celular (JPG)

**Vídeos**
- turntables do sapo, coração e borboleta;
- showcase das 3 composições com fones.

**O que vi nas imagens**
- O sapo lê como a referência: corpo largo e baixo, protuberâncias redondas, olhos na frente delas. Sem pernas nem boca.
- O coração tem entalhe macio e ponta arredondada.
  - O "entalhe estreito" que parecia haver na 3/4 é sombreamento: o contorno bate com a referência.
- A borboleta tem 4 lobos fundidos e rosto num domo liso.
- Folha 10:
  - sem corretivos, nos ângulos extremos o olho do coração e o da borboleta ficam "mordidos" pelo corpo; com corretivos, ficam inteiros;
  - o mapa de flutuação do sapo fica quase todo laranja ou vermelho (2,5 mm).
- Fones: a banda passa por cima das protuberâncias do sapo sem tocá-las.
- Regressão do sapo, quadro 269, vista rasante: uma linha de 1 px na ponta do olho esquerdo durante `relax_out` (enviada como imagem).

**Referências:** as imagens de referência do sapo e do coração têm gravata e óculos. São acessórios, não fazem parte do corpo e foram ignorados.

---

## 7. Validação (executada; resultados reais)

| Suite | Resultado |
|---|---|
| Composição + gate de clearance | **31/31** |
| Hashes: aprovados inalterados | **PASS** (esfera, bunny, Golden Sphere, fones de esfera e bunny) |
| Hashes: mudanças | 16 malhas, todas previstas (rostos esfera/bunny/cápsula/flor); **0 inesperadas** |
| Fase 1 (`validate_golden` fresco) | **PASS**; arquivos inalterados |
| Contratos (schema) | **8/8** |
| GLB: reimport, morphs preservados, clipes, showcase = Blender | **68/68** checks (40 GLBs) |
| Silhueta | IoU fonte × ref: sapo 0,984 · coração 0,968 · borboleta 0,981 · cápsula 0,984 · triângulo 0,958 · flor 0,994 |
| Continuidade (excesso de diedro, fonte/runtime) | sapo 2,8°/6,9° · coração 1,7°/2,0° · borboleta 1,7°/2,1° (limites 3°/8°); diedro bruto registrado |
| `validate_avatar` | **1009 / 1031** |
| ↳ alvo estrito 1 mm (olho runtime) | **8 / 24** (falham triângulo, sapo, coração, borboleta) |
| ↳ gate provisório de produção | **1001 / 1007** (falham só os 6 checks do sapo) |
| Regressão facial por render (512 px, 3 vistas, 61 quadros) | **15/17** + controle; falham `avatar_frog_white_smooth` e `avatar_frog_yellow_fuzzy_relaxed` (1 quadro cada) |
| Tamanhos pequenos **com AA** (gate) | **4/4 PASS** (sapo, coração, borboleta, esfera) |
| Tamanhos pequenos **sem AA** (caracterização) | sapo limpo; coração 2 falhas (frente 64 px, 3/4 32 px); borboleta 2 (frente e 3/4, 64 px); esfera 3 (frente 32 px, 3/4 32 e 64 px) |

**Validação densa do olhar** (25 × 17 direções × estados, inclusive meia piscada; mm)

| Corpo | Olho fonte | Olho runtime | Folga mín. | Estrito 1 mm | Provisório |
|---|---|---|---|---|---|
| esfera | 0,47 | 1,37 | 0,647 | ❌ runtime | ✅ |
| bunny | 0,54 | 1,49 | 0,607 | ❌ runtime | ✅ |
| cápsula | 0,07 | 0,42 | 0,659 | ✅ | ✅ |
| flor | 0,50 | 0,79 | 0,650 | ✅ | ✅ |
| triângulo | 0,55 | 1,37 | 0,620 | ❌ runtime | ✅ |
| sapo | 0,31 | **2,53** | 0,582 | ❌ | **❌** |
| coração | 0,65 | 1,20 | 0,606 | ❌ runtime | ✅ |
| borboleta | 0,75 | 1,42 | 0,648 | ❌ runtime | ✅ |

- Flutuação só com o rígido (sem corretivos): sapo 3,56, coração 4,11, borboleta 4,79 mm.
- Folga nos centroides dos triângulos (todos os estados × olhar): > 0 em todos; ≥ 0,6 mm em todos.
- A folga densa do sapo (0,582 mm) passa com a tolerância de 0,02 mm da grade.
- Esfera e bunny ficam acima do alvo estrito de 1 mm no runtime, mas não entram nos 16 itens do `validate_avatar`: esse check só se aplica a corpos com corretivos.

**ZIP de revisão** (`review-package/zips/DOTOPIA-Phase03-Task03-Review.zip`)
- Deflate. 454 membros: 453 arquivos do pacote + `MANIFEST.sha256.json`. ≈ 64,5 MiB (payload 76,6 MiB).
- Reaberto: teste de CRC **OK**; sha256 de cada arquivo conferido com o manifesto, **0 divergências**.
- Presentes: 12 folhas, 6 vídeos, 40 GLBs.
- Verificação feita de novo depois de incluir esta seção; mesmo resultado.

**Exceções registradas**
- Sapo, olho runtime acima do teto provisório. Fonte do sapo ✅.
- Os resultados da T02 não foram reescritos: pastas seladas, verificadas na selagem.

---

## 8. Autocrítica

- **O rosto do sapo não ficou pronto.** Três tentativas: `blink_bulge`, malha espelhada e lift com centroides. Cada uma resolveu uma parte:

| Tentativa | Resultado |
|---|---|
| sem `lift_centroids` | flutuação 1,94 mm; centro de triângulos penetrando 0,062 mm; regressão por render limpa |
| com `lift_centroids` (entregue) | folga positiva; flutuação 2,53 mm; 1 quadro com linha de 1 px |

  - Escolhi a folga positiva (penetração gera z-fighting em qualquer ângulo). A troca é discutível e fica para a revisão.
  - [hipótese] A solução real está na malha runtime: mais densidade nas protuberâncias, ou erguer o traço junto com o olho.
- **Dois erros de processo, achados e corrigidos.**
  - `--faces-only` sem `--bodies` apagava o `components.json`.
  - `validate_avatar` tinha uma lista fixa de composições para a regressão por render, sem o Batch II. A falha do sapo só apareceu no `validate_avatar` depois da correção.
- **Métrica enganosa.** A chave `gaze_max_float_above_lift_m` do build é medida **antes** do lift adaptativo.
  - Os limites da primeira passada foram escolhidos com ela.
  - Agora o build usa `gaze_max_float_after_adaptive_lift_m`. A chave antiga ficou por compatibilidade.
- **Coração.** A iteração 3 ganhou continuidade e perdeu um pouco de IoU (0,972 → 0,968). Entalhe levemente mais raso que o da referência.
- A flor perdeu amplitude (±12°/±8° na avaliação rígida → ±8°/±6° na regra com lift). Ainda é mais que na T01 (±6°/±4°).

---

## 9. Bloqueios / decisões pendentes

1. **Aprovação artística** dos 3 corpos novos (e dos 3 do Batch I, que seguem sem aprovação).
2. **Sapo, olho runtime:** qual opção?
   - (a) aceitar como exceção;
   - (b) manter a opção sem `lift_centroids` (penetração 0,06 mm no centro de triângulos, sem fragmento);
   - (c) malha runtime mais densa nas protuberâncias (fora do orçamento de ~4.000? medir);
   - (d) LOD facial no renderer.
3. **Teto provisório de 1,5 mm:** confirmar como regra de produção ou voltar ao estrito de 1 mm. No estrito falham 4 corpos.
4. **`blink_bulge`:** o renderer precisa calcular `4·b·(1−b)` a partir do peso de `blink`. Perguntar ao dev (vai junto com Q13).
5. **Q1–Q14** continuam abertas, em especial:
   - Q11: buffer de profundidade e near plane;
   - Q13: peso negativo e número de morphs (44 por avatar);
   - Q14: AA / tamanho na tela.

---

## 10. Próximos passos (após aprovação)

- Corrigir o rosto do sapo conforme a decisão do item 9.2.
- Batch III (rosette, polygon, diamond): **não iniciar sem aprovação.**
- Medir no mod (dev): peso negativo, `blink_bulge`, tabela de olhar e AA em tamanho real.
- Fase 4 (cosméticos): usar os contratos (`eyewear_bridge_spans_gap`, banda dos fones na largura toda).

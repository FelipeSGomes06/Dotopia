# DOTOPIA — Fase 3 — Consolidação da coleção de corpos

| Campo | Valor |
|---|---|
| Fase | 3 — Coleção de corpos |
| Documento | Consolidação (T01–T04) |
| Data | 2026-12-10 |
| Revisão | r1 |
| Status | **Coleção completa (11/11) entregue para revisão. Fase 3 NÃO aprovada.** |

Legenda: **[fato]** · **[hipótese]** · **[proposta]**. Fonte dos números: `previews/phase-03-task-04/validation/`
(`collection_inventory.json`, `validation_avatar.json`, `regression_results.json`), gerados dos artefatos na T04.

## 1. O que a Fase 3 entregou
DOTOPIA é um sistema universal para cada jogador montar o próprio companion. *Every companion is unique.*
A Fase 3 construiu o catálogo de formas de corpo, que combina com qualquer rosto, cor, material e acessório por
contrato. Nenhum corpo é um personagem. Pixie e Red são exemplos de composições, sem papel especial.

| Tarefa | Entrega | Situação |
|---|---|---|
| T01 | Arquitetura de corpos + Batch I (cápsula, triângulo, flor) | arquitetura **aprovada**; corpos sem aprovação artística |
| T02 | Sistema facial (corretivos de olhar, tamanhos pequenos, superfície, selagem) | entregue, aguardando aprovação |
| T03 | Batch II (sapo, coração, borboleta) + consolidação facial | entregue, aguardando aprovação |
| T04 | Batch III (roseta, polígono, losango) + rosto runtime do sapo + inventário | entregue, aguardando aprovação |

## 2. A coleção (11 corpos)
| Corpo | Família | Runtime | Avatar c/ fones | Olhar | Flut. fonte / runtime (mm) | Folga mín. (mm) | IoU ref |
|---|---|---|---|---|---|---|---|
| esfera | radial_body | 2.700 | 4.552 | ±12°/±8° | 0,47 / 1,37 | 0,65 | 0,994 (F1) |
| bunny | sdf_body | 3.706 | 5.558 | ±12°/±8° | 0,54 / 1,49 | 0,61 | 0,985 (F2) |
| cápsula | sdf_body | 3.690 | 5.542 | ±12°/±8° | 0,07 / 0,43 | 0,66 | 0,984 |
| triângulo | radial_body | 3.784 | 5.636 | ±8°/±6° | 0,55 / 1,46 | 0,62 | 0,958 |
| flor | radial_body | 3.496 | 5.348 | ±8°/±6° | 0,64 / 0,79 | 0,65 | 0,994 |
| sapo | sdf_body | 4.432 | 6.282 | ±6°/±4° | 0,37 / 0,95 | 0,65 | 0,984 |
| coração | radial_body | 3.552 | 5.404 | ±10°/±7° | 0,66 / 1,21 | 0,61 | 0,968 |
| borboleta | radial_body | 3.778 | 5.630 | ±8°/±6° | 0,75 / 1,42 | 0,65 | 0,981 |
| roseta | radial_body | 3.774 | 5.626 | ±12°/±8° | 0,41 / 0,91 | 0,66 | 0,994 |
| polígono | radial_body | 3.560 | 5.410 | ±12°/±8° | 0,55 / 0,86 | 0,61 | 0,995 |
| losango | radial_body | 3.864 | 5.716 | ±12°/±8° | 0,35 / 1,04 | 0,61 | 0,977 |

Totais [fato]:
- Fonte ≤ 1 mm: 11/11.
- Runtime ≤ 1 mm (estrito): 5/11.
- Runtime ≤ 1,5 mm (provisório): 11/11.
- Folga ≥ 0,6 mm: 11/11.
- Interior positivo: 11/11.
- Avatar ≤ 6.000 tris: 10/11 (sapo é exceção).

Reconciliação GLB × build: 0 divergências.

## 3. Arquitetura consolidada
- **Duas famílias geométricas**:
  - `radial_body`: tabela r(θ) + perfil de profundidade. Desde a T04 a tabela pode vir de uma construção suave
    ajustada.
  - `sdf_body`: SDF analítico por união suave.
- Nenhuma lógica de renderer por corpo.
- **Contrato genérico por corpo** (schema `body-attachment-contract`), com: âncoras, slots, tabela de olhar, limites,
  restrições declaradas, perfil dos fones e `blink_bulge`.
- **Rosto conformado** à superfície:
  - olhar por deslizamento na superfície;
  - corretivos PCA-4 opcionais por corpo (9 corpos);
  - `blink_bulge` (corpos muito curvos);
  - lift adaptativo após o olhar;
  - folga ≥ 0,6 mm verificada em todos os estados.
- **Runtime**: QuadriFlow + reprojeção no SDF; opções por corpo: espelho em X (sapo, losango) e refino local sob o
  rosto (sapo).
- **Gates**: clearance na composição, regressão facial por render 512 px, validação densa 25 × 17, tamanhos pequenos
  (AA), continuidade relativa à curvatura, zebra / luz rasante, hashes de assets aprovados, selos por tarefa e lock
  de execução do Blender.

## 4. Riscos abertos (para a revisão)
1. **Sapo**: continuidade runtime 13,8° (> 8°) e orçamento do avatar 6.282 tris (exceção).
2. **Losango**: o validador encontra 0,563 mm num estado diagonal da tabela que a interpolação bilinear não produz
   (bilinear: 0,610 mm).
3. **Polígono**: AA 3/4 · 32 px reprova pela métrica; diagnóstico aponta o brilho especular na janela de medição.
4. **Runtime estrito 1 mm**: 6 corpos acima (todos ≤ 1,5 mm). O teto provisório precisa de decisão definitiva.
5. **Integração**: nada validado no Minecraft. Pré-requisitos do lado do mod:
   - AA ou LOD facial (Q14);
   - pesos negativos (Q13);
   - buffer 24 bits (Q11);
   - interpolação bilinear.
6. **Aparência**: o fuzzy de runtime continua provisório (Fase 5). Nenhum corpo da Fase 3 tem aprovação artística.

## 5. Recomendação [proposta]
- Revisar e aprovar (ou pedir ajustes) os 9 corpos da Fase 3 em conjunto, usando a folha 00 e a folha 12.
- Decidir os riscos 1–4 antes da Fase 4: cosméticos dependem dos contratos e das âncoras.
- Fase 4 só com aprovação explícita da Fase 3.

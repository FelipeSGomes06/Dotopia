# ADR-0002 — Hierarquia rígida de peças, sem skinning

Status: **Aprovado com ressalvas** (revisão do ChatGPT, 2026-12-08) · Data: 2026-12-08

## Contexto
Os companions clássicos não têm membros. Movimento = flutuar, inclinar, squash/stretch leve, olhos, acessórios. Skinning exigiria implementação de linear blend skinning no renderer do mod.

## Decisão
Cada componente (corpo, cada olho, óculos, acessório) é uma **malha estática presa a um bone** do rig semântico. Deformações globais (squash/stretch) = escala do bone `body_motion`. Sem pesos de vértice.

## Alternativas
- Skinning completo (glTF skins): mais expressivo, porém maior custo/complexidade no mod e risco de artefatos.
- Shape keys/morph targets: úteis para expressões; adiados — expressões usam troca de variante de malha + transforms.

## Consequências
+ Runtime trivial: árvore de matrizes + malhas estáticas (cacheáveis em VBO).
+ Mesma estrutura serve a todos os corpos.
− Deformações locais (ex.: orelhas do bunny balançando) exigem que a orelha seja peça separada **ou** que se aceite rigidez. Para o bunny, as orelhas fazem parte do corpo (spec) → sem balanço próprio, a menos que se aprove dividir a malha em segmentos rígidos invisíveis na junção. Decisão adiada para Phase 2.

## Revisão arquitetural (ChatGPT, 2026-12-08)
- A hierarquia rígida sem skinning é adequada para a **primeira versão**.
- **Ressalva:** preservar extensibilidade para deformações localizadas, movimento secundário e uso futuro de **skinning ou morph targets**. Não bloquear animações futuras de orelhas, pétalas ou outros detalhes orgânicos.

## Como a extensibilidade é preservada
- Os nomes de bones do contrato são estáveis. Bones extras (ex.: `ear_left_01`) podem ser adicionados sem quebrar os existentes.
- As malhas são exportadas com normais/UV limpos e sem transformações "assadas" → podem receber pesos de skinning depois, sem refazer a geometria.
- **Primeiro uso de morph target:** o blink dos olhos (ver ADR-0003). Isso estabelece no pipeline e no contrato o caminho de morph targets em glTF.
- Orelhas do bunny (Phase 2): decidir entre segmentos rígidos e skinning leve, com base no resultado visual.

## Revisão pós-Phase 1 (ChatGPT, 2026-12-08)
- **Rig semântico de 14 bones aprovado.**
- **Phase 2:** movimento secundário de orelhas só se melhorar o resultado; sem skinning complexo sem requisito real de animação.
## Fase 2 · Task 02 — contrato genérico de attachment por corpo (2026-12-09) · proposta, aguarda revisão
- [fato] A hierarquia rígida continua: nenhuma malha usa skinning. O movimento secundário do bunny (orelhas) é
  morph (`ear_*_sway`), não bone deformante.
- [fato] Cada corpo publica `source/bodies/contracts/body_<shape>.contract.json` (versão `1.0.0-experimental`,
  schema `schemas/body-attachment-contract.schema.json`): anchors, slots por categoria (olhos, expressão, óculos,
  chapéus, fones, laço/gravata, laterais, topo) com `fit_mode` (`transform`, `transform_plus_temple_fit`,
  `shape_fit`), keepouts (elipsoides das orelhas), faixa do movimento secundário e regras de clearance.
- [fato] O rig das composições é construído **a partir do contrato**; o perfil legado
  `body_bunny.attachment.json` aponta para ele. O perfil Phase 1 da esfera (`body_sphere.attachment.json`) é
  baseline imutável e não foi alterado.
- [fato] O check de clearance (`dotopia.clearance.check_composition`) roda **dentro do loop de composição**:
  `compose_dotopia.py` falha se qualquer acessório colidir com o corpo, invadir um keepout ou perder a folga em
  alguma combinação de extremos do movimento secundário (fonte → SDF analítico; runtime → malha de runtime).
- Consequência: novos corpos precisam só gerar o contrato; novos acessórios declaram slot + `fit_mode`. Os
  acessórios restantes **não** foram implementados nesta tarefa.

## Atualização — Fase 3 · T01 (2026-12-09)
- **Aprovado** (revisão do ChatGPT da Fase 2 · T02): rig semântico compartilhado, contrato genérico de attachment
  `1.0.0-experimental` e gate automático de clearance na composição.
- T03: contrato ganha campos **opcionais e aditivos** (versão mantida): `slots.eyes.gaze_mode`, `slots.eyes.gaze_table`,
  `slots.eyes.surface_adherence`, `clearance_rules.face_features`, `restrictions`; `head_anchor` passa a ser o topo real da
  superfície para corpos novos (esfera e bunny inalterados). Contratos antigos continuam válidos.

## Atualização — Fase 3 · T02 (2026-12-10)
- Hierarquia rígida mantida. Os morphs corretivos de olhar (ADR-0003) são **aditivos** às transformações rígidas dos
  bones `eye_left/right`; nenhum skinning foi introduzido.
- Contrato: `slots.eyes.gaze_correctives` (opcional, aditivo; versão `1.0.0-experimental` mantida). Corpos sem o campo
  continuam válidos.
- Isolamento de saídas por tarefa (`dotopia.outputs`): cada tarefa escreve só nas suas pastas (`previews/phase-03-task-02`,
  `exports/experimental/phase-03-task-02`, `review-package/phase-03/task-02`); pastas de tarefas concluídas são **seladas**
  (`SEALED.json` com sha256, arquivos somente leitura) e o pipeline recusa escrever nelas (`outputs.guard`).

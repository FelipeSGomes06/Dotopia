# ADR-0004 — Formato de runtime e tiers de shading

Status: **Aprovado provisoriamente** (revisão do ChatGPT, 2026-12-08) · Data: 2026-12-08

> Revisão: GLB modular + JSON continua como formato **candidato**. O contrato definitivo depende da confirmação do dev do mod. **O renderer do Minecraft não está validado** só porque o Blender exporta e reimporta GLB. Todo GLB produzido antes do acordo é rotulado como **experimental**.

## Contexto
O renderer de entidades vanilla e o GeckoLib são orientados a cuboides; não preservam superfícies arredondadas. Existem libs da comunidade para glTF/OBJ, mas nenhuma cobre de forma clara loader + versão atuais (pesquisa web em 2026-12-08). Shaders customizados podem conflitar com Iris/OptiFine.

## Decisão proposta
- **Formato:** GLB por componente (malha, normais, UV, hierarquia de nós) + JSON próprio para attachment profiles e clipes. Alternativa para o dev, se preferir: OBJ (só geometria) + nossos JSONs.
- **Shading Tier A:** matcap em view-space × tint × lightmap, com variante fuzzy + fur shells. Reproduz o look "estúdio" das referências independente da luz do mundo.
- **Shading Tier B (fallback):** RenderType vanilla com normais suaves e AO baked.
- Decidir A vs B **pelo PoC** com a esfera (contrato §5), não por suposição.

## Consequências
+ Cores não ficam baked → 10 cores sem texturas extras.
+ Texturas compartilhadas (3 no total, previstas).
− Tier A exige shader customizado no mod e plano para shaderpacks.
− Sem GeckoLib: o mod precisa de um renderer de malhas próprio ou lib.

## Resultado da Phase 1 (Golden Sphere) — 2026-12-08

> ⚠️ Nomenclatura: o **Tier A** deste ADR (matcap, renderer customizado) corresponde à **Variante B** do Phase 1.
> A **Variante A** do Phase 1 (High-Key Studio, Cycles) é um look offline/PBR e não está entre os tiers de runtime.

- **[fato] GLB experimental:** `exports/experimental/body_sphere_golden.experimental.glb`.
  - **Conteúdo:** rig com 14 nós, 3 malhas runtime (2.892 tris), morph target `blink` e 4 animações mescladas por nome (`idle`, `gaze`, `blink`, `showcase`).
  - **Verificação** por parser numpy independente, no espaço glTF: posições em repouso, morph e quadros animados contra o Blender, com erro ≤ 3×10⁻⁷ m; hierarquia, normais, materiais e attachment profile conferidos.
  - Também passou pelo round-trip do importador do Blender.
  - Isso **não valida o renderer do Minecraft**.
- **[fato] O matcap** (Tier A aqui, Variante B no Phase 1) não é representável em glTF padrão. Exige shader próprio, textura matcap e normais em view-space no mod.
- **[proposta]** Matcap como alvo de runtime, se o dev aceitar shader customizado. A Variante A fica como pipeline offline e gerador de matcaps. A decisão é do Breno, depois das respostas do dev.

## Revisão pós-Phase 1 (ChatGPT, 2026-12-08)
- **High-Key Studio (Variante A)** aprovado para produção offline.
- **Matcap (Variante B)** aprovado como alvo **provisório** de runtime e de previews de customização.
- **Continuam não validados:** renderer do Minecraft, performance de runtime e contrato final de export.
- **Futuro, não nesta tarefa:** matcap híbrido, separando os realces neutros do tint do corpo e integrando o lightmap do Minecraft. O shader aprovado da esfera não deve ser alterado sem necessidade.
## Fase 2 · Task 02 — shading de runtime "matcap split" (2026-12-09) · proposta, renderer ainda NÃO validado
- [fato] `mat_fuzzy` runtime padrão: `cor = D(n)·albedo·detalhe + S(n)·spec_level`, com dois matcaps (difuso e
  highlight). O highlight não é multiplicado pela cor → volume legível em qualquer cor sem clarear tudo; resposta
  à cor continua uma multiplicação (sem ajuste por cor). Detalhe ±12 % (T01: ±58 % efetivo), sem grão fino.
- [fato] Acessórios escuros usam a mesma técnica, sem detalhe, com acabamentos `satin`/`matte` e highlight
  dessaturado (`chroma` 0,2): o preto continua preto (luminância média 0,017) e ganha leitura de volume
  (contraste p95−p05 ~9× o T01).
- [fato] `mat_smooth` (Fase 1, aprovado) inalterado. Fur shells: opcionais, congeladas, fora do padrão.
- [fato] Parâmetros vivem no código (`dotopia.fuzzy.PARAMS`, `dotopia.materials.ACCESSORY`); os JSONs em
  `source/materials/` são registros gerados.
- Ainda pendente: validar no mod (Q3/Q4: shader customizado, shaderpacks; Q9: lightmap × matcap). Ver
  `docs/architecture/runtime-integration-handoff.md`.

## Atualização — Fase 3 · T01 (2026-12-09)
- **Aprovado**: arquitetura Matcap Split, `mat_smooth`, fuzzy de estúdio, shading de acessórios.
- **Provisório**: aparência do fuzzy de **runtime** (lê mais como fosco do que como tecido felpudo). Implementação
  preservada; refino artístico adiado para a Fase 5. Fur shells continuam opcionais e experimentais.
- Não validado: integração no Minecraft, desempenho real e compatibilidade de shaders.

## Atualização — Fase 3 · T04 (2026-12-10) · proposta, aguarda revisão
- **Exceções de orçamento explícitas** (`BUDGET_EXCEPTIONS` em `validate_avatar.py`): uma peça pode passar do
  orçamento nominal só com um valor concedido e um motivo registrados no código e no JSON de validação
  (`exceptions`). Hoje há uma: `body_frog_rt` 4.432 tris (nominal 4.000, concedido 4.500) pelo refino local sob os
  olhos. O avatar com fones continua ≤ 6.000 tris.
- Os GLBs continuam EXPERIMENTAIS: nada foi testado no Minecraft.

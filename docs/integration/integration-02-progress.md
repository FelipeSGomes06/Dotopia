# Integration 02 — progresso (retomada)

- **Branch:** `feature/avatar-runtime-integration` (local; sem push). Base: `cde9581` (fim da Integration 01).
- **Atualizado:** 2026-12-12

## Preflight (feito)
- Git limpo; 3 commits da Integration 01; build e testes 23/23 verdes; disco C: 56 GB livres.
- Release r2 íntegra (108/108 sha256 na Integration 01; nada mudou desde então).
- Fontes do MC 26.4 geradas com `gradlew genSources` (Loom, só leitura) para conferir a API de render.

## Fatos verificados da API (MC 26.4, fontes)
- `RenderPipeline.builder(...)` + `BindGroupLayout` com nomes de sampler livres; `RenderSetup.nonOitBuilder(p).withTexture(nome, id, sampler)`.
- Shaders do mod: `assets/dotopia/shaders/core/*.vsh|fsh`, carregados de todos os namespaces no reload.
- Profundidade reversa (`GREATER_THAN_OR_EQUAL`); `ModelViewMat` = rotação da câmera; `Position` relativo à câmera.
- Pipeline que não compila lança `IllegalStateException` no draw: validar com `RenderSystem.getCompiledPipelineNullable` antes de usar.

## Fatos dos assets (release r2)
- Corpo: `TEXCOORD_0` (detalhe Fuzzy), clipe `idle` (hover + body_motion; bunny: `ear_*_sway`).
- Rosto: clipes `blink` (0,3 s), `relax_in`/`relax_out` (0,7 s), morphs com pesos neutros gravados.
- Extras `dotopia_runtime_shader/spec_level/textures` por material. Fones: GLB e `dotopia.materials` = `#141418`;
  `materials.v1.json` diz `#2A2A30` (discrepância documentada; vale o GLB/código).

## Tarefas
| # | Tarefa | Estado |
|---|---|---|
| 1 | Preflight | feito |
| 2 | API de render do 26.4 | feito |
| 3 | Rig local + pose + morphs + clipes | feito, testado (JUnit + jogo) |
| 4 | Materiais Smooth/Fuzzy/acessório + fallback vanilla | feito, validado no jogo (Vulkan e OpenGL; fallback forçado) |
| 5 | Posição e animação (idle, flutuação, piscar, relaxar) | feito, validado no jogo |
| 6 | Testes e build | feito: `gradlew build` OK, 43/43 |
| 7 | Validação in-game (4 combinações, Vulkan/OpenGL, Core smoke) | feito |
| 8 | Defeitos achados no jogo | corrigidos: olhos Dot (pose do componente), `idle` do corpo devolvendo olhos Oval, morph denso |
| 9 | Relatório e commits | feito: `integration-02-report.md`, evidências `docs/integration/evidence/int02-*` |

## Combinações de teste (IDs reais do catálogo)
1. body_sphere + eyes_oval + mat_smooth + color_white + acc_none
2. body_bunny + eyes_dot + mat_fuzzy + color_pink + acc_headphones
3. body_frog + eyes_dot + mat_smooth + color_lime + acc_crown
4. body_heart + eyes_oval + mat_fuzzy + **color_coral** + acc_bow_tie (não existe `color_red` na V1)

## Estado final
- Integration 02 entregue; aguardando revisão do Breno. Sem push.
- `run/config/dotopia-avatar.json` de volta à esfera branca; `run/options.txt` de volta a `preferredGraphicsBackend:"default"`.

## Próxima ação exata
Nenhuma. Integration 03 só com aprovação; push/PR só com autorização.

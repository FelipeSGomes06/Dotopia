# DOTOPIA Assets — instruções permanentes para Claude Code

> **No repositório compartilhado (desde 2026-12-12, Integration 01):** este arquivo vale dentro de `avatar-engine/`;
> a visão do projeto inteiro está no `CLAUDE.md` da raiz. Caminhos deste texto são relativos a `avatar-engine/`.
> Reconciliações: (1) "renderer não implementar" vale para o **módulo de geração**, que continua independente do
> Minecraft; o renderer do jogo existe em `src/main/java/dev/dotopia/avatar/` (Avatar Runtime). (2) "Dev externo"
> = o Companion Core, mantido em conjunto por Breno e Felipe. (3) Caminhos absolutos (`C:\Tools\...`,
> `C:\Python314`) são exemplos da máquina do Breno; use as variáveis `BLENDER` e o Python do sistema da sua máquina.
> (4) `.blend`, `previews/`, `review-package/`, `exports/experimental/` e `references/` ficam fora do Git; o
> workspace local original (com a Fase 4 · T02 suspensa) continua sendo o arquivo de trabalho dessas saídas.

DOTOPIA é um mod de Minecraft Java com companions inteligentes inspirados nos Dots.
Este diretório contém **somente o pipeline de assets visuais** (modelagem, materiais, rig, animação, export, validação). O repositório integrado inclui Core, Avatar Runtime, UI, LAN e Dotium em `../src/`. Não implemente esses subsistemas dentro do Engine. Para mudanças no mod, siga as instruções da raiz e a arquitetura compartilhada.

## Direção de produto (permanente)
- DOTOPIA é um projeto colaborativo de **Breno e Felipe**: um **sistema universal** para que cada jogador de Minecraft
  crie e customize o próprio companion inteligente. Slogan: *Every companion is unique.*
- **Pixie** (do Breno) e **Red** (do Felipe) são **exemplos** do que o sistema produz. Nenhum dos dois é mascote oficial,
  identidade padrão ou foco do projeto. Tratar identidades de companion com **igualdade**.
- Prioridades: criatividade do jogador, customização, diversidade de personagens, assets modulares, qualidade visual
  compartilhada. Toda melhoria deve beneficiar o **catálogo inteiro**, não um personagem.
- Pixie = **composição de referência / preset de teste de integração** (`preset_pixie`), não entidade arquitetural.
  Não centrar branding, documentação, material promocional ou arquitetura em nenhum personagem.
- Tarefas e especificações futuras usam **nomes genéricos orientados ao sistema** (ex.: `avatar_*`, `compose_avatar`,
  `validate_avatar`). Relatórios históricos são preservados como estão.
- Não afirmar que uma composição representa Red (ou qualquer personagem) sem referência confirmada.

## Papéis
- **Breno** — direção de arte e aprovação visual final. Ponte com o ChatGPT.
- **ChatGPT** — arquiteto / diretor técnico; revisa os relatórios.
- **Claude Code** — implementação: geometria procedural, materiais, rig, animação, automação, export, documentação.
- **Breno e Felipe** — desenvolvedores com liberdade para contribuir em todos os módulos. O código do mod e o renderer seguem a arquitetura compartilhada. Preserve experimentos locais e não migre ou edite outro workspace sem solicitação.

## Idioma
- Conversa, documentação e relatórios em **português brasileiro**; identificadores, termos técnicos e código em inglês.
- Diferenciar sempre: **fato verificado**, **hipótese**, **proposta**.

## Regras de qualidade (inegociáveis)
- Malhas 3D volumétricas reais, superfícies orgânicas, silhueta correta em 360°. Nada de sprites/billboards, voxels, "cubos com olhos".
- Fidelidade às referências em `references/original/` (ver `MANIFEST.md` e `docs/specifications/reference-analysis.md`).
- Sem boca, membros ou detalhes ausentes das referências. Detalhe inventado = declarar como interpretação artística.
- Minecraft é o ambiente, não o estilo. Não forçar estética de mob vanilla.
- Assets originais criados a partir de referências visuais; nunca extrair/redistribuir modelos ou texturas proprietários.
- Nunca declarar um asset visualmente pronto sem render real inspecionado **e** aprovação do Breno.
- Nunca relatar testes que não foram executados.

## Ciclo de produção por asset
Referência → análise de silhueta/proporção → spec técnica → mesh procedural (bpy) → refino → material → rig/anchors →
render multi-ângulo → **inspecionar as imagens renderizadas** → comparar com referência → listar discrepâncias → refinar →
(máx. ~5 iterações autônomas) → apresentar melhor resultado + discrepâncias restantes → aguardar aprovação.

## Toolchain
- Fonte da verdade: **Blender + bpy via CLI** (`blender -b -P script.py -- args`). Scripts reprodutíveis; zero operações manuais não documentadas.
- Blender **5.2.5 LTS portátil**: `C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe` (não está no PATH).
  Rodar sempre com `-b --factory-startup`. Python embutido 3.13 + numpy (use-o para métricas de imagem).
- ⚠️ GPU (RTX 4060, driver 610.88): **Cycles GPU falha** (OptiX e CUDA, "out of GPU memory" até em cena vazia) e o
  **EEVEE pode travar o processo** ("Cg compiler ... out of memory"). Padrão: `DOTOPIA_CYCLES_DEVICE=CPU`; EEVEE só em
  processo separado, depois de salvar tudo. Revalidar se o driver mudar.
- Nós SDF nativos confirmados (5.2): `Mesh to SDF Grid`, `SDF Grid Boolean` (padrão DIFFERENCE → setar UNION),
  `SDF Grid Fillet`, `Grid to Mesh` (usar `Threshold = 0.0`).
- Biblioteca comum: `scripts/lib/dotopia/` (`geometry.py`, `rig.py`). Smoke test: `scripts/validate/env_smoke_test.py`.
- Python do sistema: 3.14 em `C:\Python314` — usar só para validadores stdlib (catálogo/schemas). Sem pacotes extras instalados.
- MCP: Blender Lab MCP oficial (requer Blender ≥ 5.1) é opcional para inspeção interativa; o pipeline **não** depende dele.
  Blockbench MCP / skill `minecraft-model` são cuboid-oriented → não usar para corpos orgânicos.
- Não instalar dependências sem aprovação explícita do responsável pela máquina.

## Convenções técnicas
- Unidades: 1 Blender unit = 1 m = 1 bloco Minecraft. Fonte normalizada: **corpo `sphere` com diâmetro 1.0**; escala de runtime definida no contrato com o dev.
- Eixos (Blender): Z-up, personagem olha para **−Y** (vista Front do Blender). No glTF exportado: Y-up, frente = **+Z**.
- Origem do `root` = origem da entidade (chão). Bone `hover` na altura do centro do corpo.
- Rig semântico: `root > hover > body_motion > body > {face > {eye_left, eye_right, glasses_anchor}, head_anchor, left_anchor, right_anchor, bottom_anchor, secondary_motion}`.
- Identificadores: `snake_case`, idênticos ao `catalog/catalog.json` (ex.: `body_sphere`, `eyes_oval`, `eyewear_monocle`, `acc_headphones`, `mat_smooth`, `color_white`).
- Lado: sufixos `_left` / `_right` do ponto de vista **do personagem**.
- Cores do catálogo em **sRGB hex** (swatches da UI). Materiais convertem para linear. Renders de comparação usam view transform **Standard** (Minecraft não faz tone mapping); renders de apresentação podem usar AgX.
- Fonte (`source/**/*.blend`) separada de runtime (`exports/`). Nunca editar export à mão.

## Estrutura
```
references/  original/ (imutável) approved/ (renders aprovados)
docs/        architecture/ specifications/ adr/
catalog/     catalog.json (fonte única de IDs e compatibilidades)
schemas/     JSON Schemas do catálogo e attachment profiles
source/      .blend editáveis por categoria
scripts/     generate/ compose/ render/ validate/ export/ lib/
exports/     models/ textures/ animations/ attachment-profiles/  (somente após formato aprovado)
previews/    renders por asset e iteração
reports/     phase-XX/task-XX-report.md + PROJECT_STATUS.md
```

## Relatórios (obrigatórios)
- Ao fim de cada tarefa/fase/ciclo relevante: `reports/phase-XX/task-XX-report.md` (PT-BR, autocontido, 10 seções:
  Resumo executivo, Implementação, Decisões arquiteturais, Arquivos, Especificações do modelo, Evidência visual,
  Validação, Autocrítica, Bloqueios/decisões pendentes, Próximos passos).
- Cabeçalho com fase, tarefa, data, revisão. Nunca sobrescrever relatórios antigos (nova revisão = novo arquivo `-rN`).
- Atualizar `reports/PROJECT_STATUS.md` cumulativamente.
- Gerar o relatório mesmo se a tarefa falhar. Depois, mostrar o caminho do relatório e das imagens.
- Parar nos checkpoints de aprovação.

## Remote Development Protocol (OBRIGATÓRIO, desde 2026-12-10)
O Breno trabalha **somente pelo celular**. Toda execução e geração de arquivos acontece no computador dele.
Ele **não** abre Explorer, Blender nem arquivos locais. Regras:
- **Evidência visual no chat:** enviar as imagens reais com `SendUserFile` (display `render`), não só caminhos.
  Vídeos também vão; quando o formato não abrir no celular, enviar junto um frame-chave ou uma tira em PNG/JPEG.
- **Relatório completo no chat:** ao concluir, salvar o `.md` localmente **e** colar o relatório inteiro no chat
  num bloco copiável. Também enviar o `.md` como anexo.
- **Contact sheet compacta para celular:** um JPEG com rótulos legíveis cobrindo o que a tarefa pede revisar
  (ex.: todos os corpos, comparações com referência, correções), enviada como anexo. As evidências em alta
  resolução continuam preservadas localmente.
- **Se a interface não permitir anexos:** dizer isso explicitamente. Nunca apresentar um caminho local como se fosse
  um anexo acessível.
- **Pendências** sempre num bloco copiável, pronto para colar no ChatGPT.
- **Mensagens legíveis no celular:** listas curtas, tabelas pequenas; caminhos locais só como referência secundária.
- **Arquivos de transferência mobile: no máximo 25 MiB cada** (desde 2026-12-10). Todo arquivo enviado ao celular
  (ZIP, vídeo, imagem, relatório) tem até 25 MiB. Pacote maior é **dividido automaticamente**, sem pedir, em ZIPs
  independentes (deflate), com `scripts/package/split_review_zip.py PHASE TASK`:
  - as partes saem do ZIP completo já verificado (mesmos bytes; nada é regenerado nem recomprimido com perda);
  - agrupadas por ordem: reports/referências/renders/folhas → modelos/contratos/recursos → vídeos/evidências
    (mais partes quando um grupo passa do limite);
  - cada parte traz `MANIFEST.sha256.json` (só os arquivos dela) e `SPLIT_INDEX.json` (todas as partes);
  - verificar cada parte (tamanho, CRC, sha256) **e** a união (todos os arquivos do original, uma vez só);
  - enviar todas as partes com `SendUserFile` (display `attach`) e registrar o resultado.
- **Pedidos de "mostrar" não regeneram nada:** enviar os artefatos existentes. Re-render ou rebuild só com pedido
  explícito, ou se o artefato não existir (avisar antes).
- O resto não muda: checkpoints de aprovação, não avançar de fase/batch sem aprovação, relatórios em PT-BR.

## Remote Review ZIP (OBRIGATÓRIO em toda tarefa, desde 2026-12-10)
Ao fim de cada tarefa, além de `review-package/phase-XX/task-YY/`:
- Gerar **um único ZIP convencional** (deflate; nunca 7z/RAR) chamado `DOTOPIA-PhaseXX-TaskYY-Review.zip`
  (ex.: `DOTOPIA-Phase03-Task02-Review.zip`), salvo em `review-package/zips/`.
- Conteúdo:
  - relatório completo (.md);
  - todos os renders, comparativos e folhas da tarefa, incluindo a contact sheet da coleção e a compacta;
  - vídeos (animações, turntables);
  - modelos 3D experimentais (.glb) da tarefa;
  - JSONs de validação e regressão;
  - specs técnicas;
  - contrato e handoff de integração atualizados;
  - `MANIFEST.sha256.json`, com caminho, tamanho e sha256 de cada arquivo.
- Não incluir: `.blend` de trabalho, caches, logs brutos, temporários, scripts de diagnóstico, dependências.
- **Verificar a integridade:** reabrir o ZIP, rodar o teste de CRC e conferir cada sha256 contra o manifesto.
  Registrar o resultado no relatório.
- Enviar o ZIP ao Breno com `SendUserFile` (display `attach`). **Acima de 25 MiB:** gerar e enviar as partes
  (`split_review_zip.py`, ver Remote Development Protocol). O ZIP completo continua sendo gerado e guardado no
  computador. Se a interface ainda impedir, dizer isso explicitamente e enviar pelo menos o relatório e a contact
  sheet compacta.
- Os arquivos originais ficam preservados no computador. O ZIP é uma cópia.
- Scripts: `scripts/package/make_review_zip.py` e `scripts/package/split_review_zip.py` (Python do sistema, só stdlib).
  Partes em `review-package/zips/mobile/`.

## Escopo V1 final (desde 2026-12-12, V1 Release Sprint; substitui o escopo de 2026-12-11)
- V1 = 11 corpos, 10 cores, olhos **Oval e Dot**, Smooth e Fuzzy, acessórios **nenhum, fones, coroa, gravata**;
  sem eyewear, sem avatares especiais. 1.760 combinações teóricas, composição modular (nada pré-gerado).
  Ver `docs/architecture/roadmap-v1.md` (r2). Catálogo: `release: v1 | post_v1` + bloco `release_v1`.
- **Pós-V1 (adiado, não apagado):** Round, VP, Winged, Starry, Ringed, Half-lidded, eyewear, demais acessórios,
  avatares especiais, refinos avançados. **Fase 4 · T02 suspensa** em checkpoint (2026-12-12 09:50); retomada só
  com aprovação (`reports/phase-04/task-02-progress.md`).
- **V1 RC aprovado pelo Breno (2026-12-12); produção de assets da V1 encerrada** (saídas `release-v1-rc` seladas).
  Não produzir novos assets sem novo pedido; T02 e o backlog pós-V1 só com aprovação.
- Release candidate: `exports/release-v1-rc/` (`scripts/package/assemble_release_v1.py`; manifesto
  `RELEASE_MANIFEST.json`). Fluxo: `acc_v1.py` (coroa/gravata, encaixe por corpo) → `compose_dotopia.py --combo
  prefix:v1_` → `export_avatar_glb.py -- --v1` → `render_v1.sh` → `make_v1_sheets.ps1` → `assemble_release_v1.py`
  → `qa_release_v1.py` (Blender) → ZIP. `DOTOPIA_TASK=release/v1-rc`.

## Escopo V1 (histórico, 2026-12-11)
- V1 = 11 corpos, 8 estilos de olho, 6 eyewear (com "nenhum"), 9 acessórios (com "nenhum"), 10 cores, Smooth e Fuzzy,
  expressões/animações, customização modular, integração Minecraft e UI polida (dev externo). Ver `docs/architecture/roadmap-v1.md`.
- **Fase 7 (avatares customizados especiais) removida do V1**: não gerar os 9 avatares especiais. Mantidas a consolidação
  dos cosméticos e a Fase 6 (Customização e QA).

## Estado atual
Ver `reports/PROJECT_STATUS.md`. Não avançar de fase sem aprovação.
- Fase 3 · T01: arquitetura aprovada; corpos do Batch I **sem** aprovação artística. Fase 3 · T02 (sistema facial:
  corretivos de olhar, flor q113, tamanhos pequenos, superfície, selagem) entregue (2026-12-10), aguardando aprovação.
  Fase 3 · T03 (Batch II: `body_frog`, `body_heart`, `body_butterfly` + consolidação facial) entregue (2026-12-10),
  aguardando aprovação. Fase 3 · T04 (Batch III: `body_rosette`, `body_rounded_polygon`, `body_rounded_diamond`;
  correção do rosto runtime do sapo; consolidação da coleção de 11 corpos) entregue (2026-12-10), aguardando
  aprovação; falhas abertas: continuidade do runtime do sapo (13,8° > 8°), folga do losango num estado diagonal da
  tabela, AA 32 px do polígono em 3/4. **Fase 3 encerrada (2026-12-10)**: 11 corpos aprovados artisticamente, aceita com
  exceções técnicas documentadas (sapo: orçamento e continuidade 13,8°). Fase 4 · T01 (estilos de olho round, dot,
  vertical pupil) **entregue (2026-12-11), aguardando aprovação**; falhas abertas: pontos claros da esclera na linha
  fechada dos olhos de 2 tons (regressão facial Round/VP 0/7, correção proposta), folga de centroide < 0,6 mm em 17
  combinações, flutuação > 1,5 mm em 7, AA 32 px em 6 composições, 17 combinações sem teste de tamanhos pequenos.
  Não implementar winged/starry/ringed/half-lidded, óculos nem acessórios sem aprovação.
- Fluxo P4·T01: `avatar_components.py -- --eye-styles round,dot,vertical_pupil [--reuse-limits]` →
  `scripts/run_phase4_t01.sh [passo]` (validate_avatar roda por último no passo 7) → `run_phase4_t01_sample.sh` (máscara de
  tamanhos pequenos v2, `--remeasure`) → `make_t01_sheets.ps1` → `assemble_phase4_task01.py` → `make_review_zip.py 04 01`
  → `split_review_zip.py 04 01`. Listas de composições em LF (`tr -d "\r"`).
- **Saídas isoladas por tarefa** (`scripts/lib/dotopia/outputs.py`, env `DOTOPIA_TASK`, padrão `phase-04/task-01`):
  scripts escrevem em `outputs.PREVIEWS` / `outputs.EXPORTS` / `outputs.REVIEW`. Pastas de tarefas concluídas são
  **seladas** (`SEALED.json`, somente leitura; `outputs.guard` recusa escrita). Nova tarefa = novo `DOTOPIA_TASK`;
  selar a anterior depois da entrega (`outputs.py seal DIR TASK NOTE`; `verify-all`).
- Fluxo T02: `blender_job.py -- ... avatar_components.py -- --bodies k` → `scripts/run_phase3_t02.sh [passo]`
  (`SKIP=10` pula tamanhos pequenos) → `make_t02_sheets.ps1` → pacote → `make_review_zip.py 03 02`.
- Olhar: tabela por olho; corpos com `gaze_correctives` em `faces.params` ganham morphs `gaze_corr_i(_closed)`
  (PCA + acoplamento `c` com blink/relax; `dotopia.facefit`). Validação densa: `validate_gaze_correctives.py`.
- Fluxo T03: `avatar_components.py -- --bodies frog,heart,butterfly` (ou `--faces-only k`) → `scripts/run_phase3_t03.sh [passo]`
  → `scripts/render/render_t03.sh` → `make_t03_sheets.ps1` → `assemble_phase3_task03.py` → `make_review_zip.py 03 03`.
  Limites de olhar escolhidos pelo build com a flutuação **após** o lift (fonte ≤ 1 mm, runtime ≤ 1,5 mm provisório).
  Opções por corpo em `faces.params`: `blink_bulge`, `lift_centroids`, `limits`; em `body_*.params`: `mesh.runtime_mirror_x`.
- Fluxo T04: `avatar_components.py -- --bodies rosette,rounded_polygon,rounded_diamond` (formas suaves:
  `fit_batch3_bodies.py`, numpy) → `scripts/run_phase3_t04.sh [passo]` (14 passos) → `diagnose_runtime_face.py`
  (11 corpos, `previews/.../diag/`) → `collection_inventory.py` → `make_t04_sheets.ps1` → `assemble_phase3_task04.py`
  → `make_review_zip.py 03 04` → `split_review_zip.py 03 04` (v2: `PartNNofMM`, Part01 = folhas/relatórios/resumos,
  `MASTER_INVENTORY.json`). Opções novas por corpo: `mesh.runtime_refine` (refino local sob o rosto, sapo),
  `mesh.runtime_mirror_x` (sapo, losango). Exceções de orçamento só via `BUDGET_EXCEPTIONS` (`validate_avatar.py`).
- Triângulo usa `kind: radial_table` (silhueta convexa, `fit_smooth_triangle.py`); esfera e bunny inalterados desde a Fase 2.
- (histórico) Fase 2 · Task 02 entregue e aprovada. Fluxo de produção da Fase 2:
  `build_materials` → `avatar_components` → `compose_dotopia` (gate de clearance; falha = colisão) → renders/métricas →
  `export_avatar_glb` (EXPERIMENTAL) → `validate_avatar` + `run_face_regression.sh` + `run_phase1_regression.sh`.
- Parâmetros de material vivem no código (`dotopia.fuzzy.PARAMS`, `dotopia.materials.ACCESSORY`); JSONs em
  `source/materials/` são registros gerados. Expressões: contrato `dotopia.expressions` (nada afunda).
- Todo corpo novo precisa de contrato (`schemas/body-attachment-contract.schema.json`) e passar no gate de
  clearance e no teste facial antes de render de apresentação.

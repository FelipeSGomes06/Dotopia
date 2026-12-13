# DOTOPIA — Integration 01 · Relatório

- **Tarefa:** unificação do repositório e prova de renderização no Minecraft
- **Data:** 2026-12-12 · **Revisão:** r1
- **Branch:** `feature/avatar-runtime-integration`, a partir de `f0c7447` (main). Commits apenas locais: nada foi enviado.
- **Status:** **concluída.** Um avatar 3D real do DOTOPIA renderiza no Minecraft 26.4, em Vulkan e em OpenGL, e há
  evidência in-game abaixo.

## 1. Organização do repositório
- O projeto Gradle continua na raiz. Pacotes e classes do Core não foram renomeados.
- **Novos:**
  - `avatar-engine/` — Avatar Engine;
  - `src/main/java/dev/dotopia/avatar/` — Avatar Runtime;
  - `src/test/java/dev/dotopia/avatar/` — testes do Runtime;
  - `docs/companion-core/technical-handoff/` — handoff do Felipe, sem alterações;
  - `docs/integration/` — este relatório, o progresso e as evidências;
  - `CLAUDE.md` na raiz.
- **Fonte única dos assets de runtime:** `avatar-engine/exports/release-v1-rc/`.
  - O `processResources` copia o subconjunto de runtime para `assets/dotopia/avatar/` dentro do jar.
  - Não existe uma segunda cópia editável em `src/`.
  - Escolhi uma tarefa Gradle determinística em vez de um script de sincronização: o mod compila sem Blender e sem
    Python, e não há duas cópias para manter em dia.

## 2. Inventário da migração
| Importado para `avatar-engine/` | Arquivos | MiB |
|---|---|---|
| `exports/release-v1-rc` (release r2 canônica; sha256 108/108 bate com `RELEASE_MANIFEST.json`) | 109 | 13,6 |
| `scripts/` (geração, composição, export, render, validação, pacote) | 133 | 1,1 |
| `source/` (só parâmetros, contratos e JSON de encaixe; matcaps) | 37 | 2,0 |
| `docs/`, `reports/` (histórico), `catalog/`, `schemas/`, `tests/`, `CLAUDE.md` | 65 | 0,7 |

| Fora do Git | Onde ficou |
|---|---|
| 204 arquivos `.blend`/`.blend1` (~460 MB; fontes editáveis e backups) | workspace local original; decisão sobre Git LFS pendente |
| `previews/` (5,2 GB), `review-package/` (978 MB), `exports/experimental/`, `_scratch/` | workspace local (saídas seladas) |
| `references/original/` | workspace local; sem autorização de redistribuição e o repositório é público |
| Fase 4 · T02 suspensa e assets pós-V1 | workspace local, intactos |
| `__pycache__`, `.gitkeep`, `SEALED.json`, o `.git` do workspace | descartados (não fazem parte do projeto) |

- **Ajustes na cópia:**
  - um script com caminho absoluto (`probe_table_states.py`) passou a usar caminho relativo;
  - a release e o handoff foram marcados `-text`, para manter os bytes exatos e os sha256 válidos;
  - os `.sh` ficam com LF.
- Os scripts do Engine encontram a raiz por caminho relativo (`Path(__file__)`) e continuam funcionando em `avatar-engine/`.

## 3. Decisões do CLAUDE.md compartilhado
- **Raiz — `CLAUDE.md`** (13 seções): identidade colaborativa, organização, responsabilidades de Core, Engine e
  Runtime, comandos Java e Blender, testes, contrato de assets, escopo V1 congelado, segurança, Git, preservação do
  Core, qualidade de código, documentação.
- **Não inventei** um CLAUDE.md histórico do Felipe. A parte do Core veio do código, do README e do handoff dele.
- **`avatar-engine/CLAUDE.md`** foi preservado na íntegra, com um bloco de reconciliação no topo:
  - "não implementar renderer" vale só para o **módulo de geração**;
  - "dev externo" = o Core mantido em conjunto;
  - caminhos absolutos são exemplos locais;
  - o que fica fora do Git.
- O escopo V1 de 2026-12-11 aparece como histórico. O escopo atual é o de 2026-12-12.

## 4. Preservação do Core
- **Nenhum arquivo Java do Core foi alterado.** O avatar entra por um **segundo entrypoint client** em
  `fabric.mod.json` (`dev.dotopia.avatar.AvatarClient`).
- **Arquivos existentes alterados:**
  - `fabric.mod.json`: +1 entrypoint;
  - `build.gradle`: cópia dos recursos;
  - `.gitignore` e `.gitattributes`;
  - `README.md`: a frase "o modelo 3D é a próxima etapa" ficou incorreta e foi corrigida, e entrou uma linha na
    tabela de código.
- **O avatar não toca no Core:**
  - não lê nem escreve sessão, cursor, eventos ou ações;
  - a regra de mundo é a mesma do Core (só mundo single-player do próprio jogador), mas implementada pelos eventos
    do Fabric.
- **Falhas:** um erro na inicialização, no carregamento ou na renderização é registrado e desliga só o avatar.
  - Config própria: `config/dotopia-avatar.json`.
  - Nenhuma exigência server-side.

## 5. Arquitetura de renderização
- **Assets — `asset/`** (sem Minecraft, testáveis com JUnit):
  - `GlbFile`: contêiner GLB, validação, recusa extensões obrigatórias e buffers externos;
  - `AccessorReader`: accessors float/índices, stride, sparse, checagem de limites;
  - `GlbScene`: hierarquia, TRS e matriz, morph targets com nomes e pesos; recusa skinning e topologias que não sejam triângulos;
  - `AvatarCatalog`: IDs da V1, fallbacks, cores sRGB;
  - `AvatarAssetPaths`: §19.4 do handoff;
  - `AvatarModelLoader`: corpo, rosto e acessório **carregados separadamente**, com malhas presas ao nó homônimo do **rig do corpo**;
  - acessório sem offset extra.
- **Modelo:**
  - `AvatarModel`: partes imutáveis já em espaço de modelo;
  - `MorphMesh`: aplica pesos de morph.
- **Render — `AvatarRenderer`:**
  - `LevelRenderEvents.COLLECT_SUBMITS` → `submitCustomGeometry` com `RenderTypes.entitySolid` + textura branca 1×1;
  - cor por vértice, luz direcional de entidade, lightmap e névoa do Minecraft;
  - adapta-se à topologia do RenderType: QUADS (triângulo como quad degenerado) ou TRIANGLES.
  - Fato verificado: funciona em Vulkan e OpenGL.
- **Ciclo de vida:**
  - `AvatarLifecycle`: aparece ao entrar num mundo single-player e some ao sair; uma nova entrada reinicia o follow;
  - `AvatarFollower`: paira ao lado do jogador e o segue com suavização;
  - o avatar olha para a câmera a cada frame.
- **Threads e desempenho:**
  - o carregamento roda numa worker thread (`CompletableFuture`); o render lê só dados imutáveis;
  - nada de I/O ou parsing por frame; o custo por frame é transformar cerca de 3–6 mil triângulos na CPU.

## 6. Funcionalidade implementada
- Combinação canônica `body_sphere` + `eyes_oval` + `mat_smooth` + `color_white` + `acc_none`, a partir dos GLBs separados.
- Qualquer uma das 1.760 combinações V1 por config (testado: sapo lime + Dot + coroa).
  - IDs fora da V1 → fallback do catálogo.
  - Se a combinação pedida não carregar, o avatar tenta a configuração padrão.
- Morphs com os pesos gravados nos assets, que correspondem à expressão neutra: traço relaxado escondido, olhos abertos.
- Config: `enabled`, `scale` (padrão 0,5 = corpo de meio bloco; Q7 em aberto), `appearance`.

## 7. Testes e evidências (executados)
| Teste | Resultado |
|---|---|
| Baseline antes de mudar (`test`, `build`) | OK; CoreLogicTest 7/7 |
| `gradlew build` depois da integração | OK; 23/23 (Core 7 + avatar 16) |
| Conteúdo do jar | 5,0 MiB; 66 GLB, contratos, catálogo V1, materiais, texturas; **sem** amostras, `.blend`, docs ou relatórios |
| `runClient` #1 — Vulkan (NVIDIA RTX 4060, driver 610.88) | jogo abre; Core inicia (API :8765, TTS); mundo novo; avatar carregado (5 partes, 3.132 triângulos) e visível |
| `tools\dot-test.ps1 smoke` com o avatar ativo | todos os 16 checks OK ("Todos os testes passaram") |
| `/dotopia <mensagem>` no chat | OK (eco no chat) |
| Câmera 1ª pessoa / 3ª pessoa (F5 ×2) | utilizáveis; o avatar não atrapalha a visão |
| Sair do mundo e voltar ao título; fechar o jogo | sem erros; salvamento e "Stopping!" normais |
| `runClient` #2 — Vulkan, avatar virado para a câmera | rosto visível (evidências 1 e 2) |
| `runClient` #3 — **OpenGL** 3.3, sapo + Dot + coroa | 6 partes, 5.964 triângulos; coroa na protuberância do olho (r2) (evidências 3 e 4) |
| `runClient` #4 — GLBs do corpo removidos do build | aviso + fallback + aviso no chat; avatar desligado; **API 200 e smoke OK** |
| `runClient` #5 — `enabled: false` | "Avatar desligado"; API responde com sessão ativa |

**Evidências** (`docs/integration/evidence/`):
1. `int01-avatar-vulkan-third-person-back.jpg`
2. `int01-avatar-vulkan-third-person-front.jpg`
3. `int01-avatar-opengl-frog-crown.jpg`
4. `int01-avatar-opengl-frog-crown-closeup.jpg`

**Não testado:**
- shaderpacks e Iris/Sodium;
- multiplayer e LAN com visitante;
- voz real (whisper-cli ausente no `run/`; o aviso do Core apareceu normalmente);
- `stale` do `dot-test`;
- desempenho com muitos avatares.

## 8. Limitações conhecidas
- **Sombreamento básico:** cor chapada + luz de entidade do Minecraft. Ainda não há matcap Smooth nem Fuzzy; o
  `mat_fuzzy` aparece igual ao Smooth.
- **Sem animação:** sem idle, piscar ou olhar; expressão fixa (neutra). O balanço vertical é procedural e simples.
- **Fora da vista em 1ª pessoa:** o avatar fica à direita e um pouco à frente, cerca de 70° do centro, por isso fica
  fora do campo de visão em primeira pessoa. Ajuste de posição em aberto.
- **Tamanho:** a escala 0,5 é provisória (Q7). Na escala atual, a coroa do sapo fica pequena.
- **Um avatar só, só para o host:** não há suporte a vários Dots renderizados de forma independente, nem
  sincronização com visitantes.
- **Iluminação:** a luz é amostrada no bloco do centro do avatar. Não há sombra projetada, nem culling por frustum
  além do próprio Minecraft.
- **Emissão na CPU por frame:** adequada para 1 avatar; buffers persistentes ficam para depois, se necessário.
- **Arquivos `.blend` fora do Git:** a proposta é Git LFS só para `avatar-engine/source/**/*.blend` (~60 MB para a
  V1), mas falta decisão, porque o LFS do GitHub tem cota.

## 9. Commits locais
1. `d7ee290` Importa o Avatar Engine em avatar-engine/
2. `4d9806f` Adiciona o Avatar Runtime: GLB, composição e render no cliente
3. Último commit da branch: documentação (este relatório, progresso, handoff do Core, reconciliação do CLAUDE.md, README).

Nada foi enviado, mesclado ou aberto como PR.

## 10. Prontidão para a Integration 02
- **Pronto:**
  - o loader já lê morph targets com nomes e pesos (`MorphMesh.morphed`);
  - as malhas guardam o osso de origem (`Part.bone`), base para os clipes `idle`/`blink`/`gaze` e para os pesos de
    `expressions.v1.json`;
  - matcaps e parâmetros já estão no jar.
- **Próximos passos propostos:**
  1. `RenderPipeline` próprio com matcap Smooth, depois Fuzzy;
  2. expressões, piscar e olhar a partir dos contratos;
  3. vínculo explícito entre estado do Core (fala, ação, voz) e estado visual, sem confundir com o cursor lógico;
  4. posição e escala definitivas (Q7);
  5. decisão sobre Git LFS;
  6. push e PR, com autorização.

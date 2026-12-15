# DOTOPIA — Registro de mudanças estruturais e migração

Registra as mudanças reais na organização do repositório desde o projeto original do Felipe (`main`,
`f0c7447`). Também explica como atualizar um workspace antigo e como trazer trabalho feito na estrutura antiga.
Só entram mudanças que aconteceram, com o commit correspondente. A arquitetura vigente está em
[ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Árvore definitiva da V1 (`main`, após o PR #1)

```
.
├── AGENTS.md, CLAUDE.md          instruções para agentes (ver CONTRIBUTING.md)
├── CHANGELOG.md                  notas da primeira versão
├── README.md                     visão geral e links
├── build.gradle, settings.gradle, gradle.properties, gradlew(.bat), gradle/
├── src/main/java/dev/dotopia/
│   ├── Dotopia.java              entrypoint main (comum): chama DotiumContent.register() e DotSync.register()
│   ├── core/                     Companion Core: API local, sessão, ações, voz, TTS, ponte, percepção, config
│   │     DotopiaClient (entrypoint client), ApiServer, Bridge, Session, EventLog, Action, Actions,
│   │     WorldOps, DotCommands, Surroundings, VoiceInput, Speech, Config, CompanionActivity
│   ├── client/                   DotiumRenderTypes, render aditivo compartilhado pelo avatar e pelo Dotium
│   ├── network/                  sincronização multiplayer (LAN)
│   │     DotSync, DotVitals, DotLevel, DotChest, DefenseCast
│   ├── gameplay/dotium/          conteúdo de jogo do Dotium (lógica comum)
│   │   │ DotiumContent, DotOreBlock, DotiumSword, DotiumLantern, DotHunger, DotUpgrade, DotDefense
│   │   └── client/               render e efeitos do Dotium (só cliente)
│   │         DotiumClient (entrypoint client), DotiumInHand, DotiumGrip, DotiumParticles,
│   │         SwordModel, LanternModel, TotemModel, LanternLight, RevivalCircle
│   ├── avatar/                   Avatar Runtime + customização + Dots remotos
│   │   │ AvatarClient (entrypoint client), AvatarSettings, AvatarLifecycle, AvatarFollower,
│   │   │ PlayerStillness, RemoteDots, AppearanceScreen, AppearanceEditor, AvatarPreview,
│   │   │ EditorLayout, PreviewMotion, RevivalPose, DefensePose, DefenseEffect
│   │   ├── activity/             ActivityTracker, ActivityState
│   │   ├── animation/            AvatarAnimator, AvatarPose, BoundClip, CompanionBehavior, GazeRig, Spring
│   │   ├── asset/                AvatarCatalog, AvatarModelLoader, AvatarResources, GLB, materiais, olhar
│   │   ├── model/                AvatarModel, AvatarRig, AvatarAppearance, MorphMesh, tabelas de olhar, ...
│   │   └── render/               AvatarRenderer, AvatarRenderTypes
│   └── mixin/                    LanternArmMixin, LanternGripMixin, SwordPickupMixin,
│                                 TerrainDataMixin, TerrainShaderMixin, TerrainSizeMixin
├── src/main/resources/           (convenções Fabric, sem mudança)
│   ├── fabric.mod.json, dotopia.client.mixins.json, dotopia/speak.ps1
│   ├── assets/dotopia/           lang, models, items, blockstates, textures, sounds, particles, shaders
│   └── data/dotopia/             recipe, advancement, loot_table, tags, worldgen, block_sound_set
├── src/test/java/dev/dotopia/    JUnit no mesmo pacote da classe testada
│   ├── core/                     CoreLogicTest, CompanionActivityTest (inclui o teste de isolamento do Core)
│   ├── network/                  DotSyncTest
│   └── avatar/ (+ activity/, animation/, asset/)
├── avatar-engine/                Avatar Engine (Blender/bpy) + exports/release-v1-rc/ (assets canônicos)
├── docs/
│   ├── ARCHITECTURE.md, CONTRIBUTING.md, REPOSITORY_MIGRATION.md
│   ├── DOT_MINECRAFT.md          guia da API para agentes externos
│   ├── CORE_REFERENCE.md         referência técnica da API e ponte
│   ├── guides/                   guias de jogador (instalação, configuração, uso, Whisper, LAN, Dotium, ...)
│   ├── dotium/                   DOT_ORE.md, LAMPIAO.md, TESTES_ITENS.md
│   │   └── media/                imagens, vídeos e áudios de referência do Dotium
│   ├── companion-core/           handoff técnico do Core (histórico)
│   └── integration/              relatórios das Integrations 01–05, WORK_HANDOFF.md, evidence/
└── tools/
    ├── dot-test.ps1              smoke da API local
    ├── dot-ore-test/             teste de cliente do Dotium (init script Gradle + java/dev/dotopia/gameplay/dotium/)
    ├── two-dots-test/            teste de cliente de LAN (init script Gradle + java/dev/dotopia/network/)
    ├── dotium/                   geradores de assets do Dotium (rodar da raiz do repositório)
    └── lab/                      Iniciar Dotopia Lab.bat e sync-minecraft.ps1 (atalhos locais, opcionais)
```

Fora do Git (`.gitignore`): `build/`, `run/` (mundos e configs locais), `logs/`, `.blend`, renders de trabalho e
referências originais do Avatar Engine.

## 2. Responsabilidades por pacote

A evolução de fome e reanimação mantém a árvore da V1. `DotHunger` fica em `gameplay.dotium`, `RevivalCircle` em `gameplay.dotium.client`, `RevivalPose` em `avatar` e `DotVitals` em `network`. O primeiro acesso num mundo antigo considera o Dot alimentado. O estado fica nos dados de cada jogador, sem migração manual.

A defesa usa o nível existente. Sem recarga salva, o Dot com ao menos uma melhoria pode reagir ao primeiro golpe. A carga em andamento não é salva.

Os mundos sem nível salvo começam no nível 1 com baú vazio. `network` mantém o estado nos dados do jogador, `DotUpgrade` valida pagamentos e `core/DotCommands` aplica a lista cumulativa. O campo legado `max_radius` permanece em arquivos existentes sem limitar o alcance. Antes de usar a ponte, cadastre [os UUIDs das contas](CORE_REFERENCE.md#jogando-com-amigos) em `ponte.players`. Esvazie o baú e a reserva antes de remover o mod ou voltar a uma versão sem esses attachments.

| Pacote | Responsabilidade | Pode depender de | Não pode depender de |
|---|---|---|---|
| `dev.dotopia` | Só o entrypoint `main`, que orquestra os registros comuns. | `gameplay.dotium`, `network` | — |
| `dev.dotopia.core` | Companion Core: API HTTP local, sessão, fila de ações, mundo, percepção, voz (Whisper), TTS, ponte com o agente, configuração, `CompanionActivity` (sinais de atividade e identificação inicial). | Minecraft/Fabric, `network` (vida, nível e operações no baú do dono) | `avatar`, `gameplay` (verificado por teste) |
| `dev.dotopia.network` | Pacotes de rede, aparência, vida, nível e baú persistente entre jogadores (LAN). | Minecraft/Fabric | `core`, `avatar` |
| `dev.dotopia.gameplay.dotium` | Bloco, itens, sons, geração e mecânicas do Dotium. Código comum. | Minecraft/Fabric, `network` | `client`, `core`, `avatar` |
| `dev.dotopia.gameplay.dotium.client` | Modelos na mão, luz do lampião, partículas e efeitos. Só cliente. | `gameplay.dotium`, `network` | `core`, `avatar` |
| `dev.dotopia.avatar` (+ subpacotes) | Avatar Runtime, customização (editor de aparência) e Dots remotos. | `core` (`CompanionActivity`, `Actions`), `network` | `gameplay` |
| `dev.dotopia.mixin` | Mixins de cliente (pose e iluminação do lampião, coleta da espada). | `gameplay.dotium`, `gameplay.dotium.client` | — |

Entrypoints em `fabric.mod.json`:
- `main`: `dev.dotopia.Dotopia`;
- `client`, nesta ordem: `dev.dotopia.gameplay.dotium.client.DotiumClient`, `dev.dotopia.core.DotopiaClient`,
  `dev.dotopia.avatar.AvatarClient`. A ordem reproduz a inicialização anterior (Dotium antes do Core).

## 3. Mudanças registradas

### 3.1 Avatar Engine importado em `avatar-engine/` (`395c508`)
- **Antes:** o pipeline de assets vivia num workspace separado do Breno (`dotopia-assets`), fora do repositório
  do mod.
- **Agora:** `avatar-engine/` dentro do repositório. Inclui scripts, catálogo, schemas, docs e a release canônica
  `exports/release-v1-rc/`. Arquivos `.blend`, renders de trabalho e referências originais continuam fora do Git.
- **Motivo:** fonte única dos assets do avatar junto do código que os consome.
- **Impacto:** o runtime lê só `exports/release-v1-rc/`, copiada para o JAR pelo `processResources`. O Engine não
  depende do Minecraft.

### 3.2 Avatar Runtime em `dev.dotopia.avatar` (`e7cd606`, `6a4d3e6`, `ee8806a`, `ed2bbd7`, `330dcab`)
- **Antes:** só o Core em `dev.dotopia`, com um entrypoint de cliente.
- **Agora:** pacote `dev.dotopia.avatar` (subpacotes `activity`, `animation`, `asset`, `model`, `render`), com
  segundo entrypoint de cliente `AvatarClient`.
- **Arquivos novos:**
  - `CLAUDE.md` na raiz;
  - `docs/companion-core/` (handoff técnico do Core);
  - `docs/integration/`.
- **Nova responsabilidade do Core:** `CompanionActivity` (`4e60f0d`), fronteira somente leitura para o avatar.
  O Core ganhou só uma linha de publicação em `DotopiaClient`, `Actions`, `VoiceInput` e `Speech`.

### 3.3 Customização (Integration 04, `9faf5c3`, `ee74dd1`)
- **Novas classes:** `AppearanceScreen`, `AppearanceEditor`, `EditorLayout`, `AvatarPreview`, `PreviewMotion`.
  Configuração em `config/dotopia-avatar.json`.
- **Impacto:** opções sempre vindas do catálogo V1 (`AvatarCatalog`).

### 3.4 Conteúdo do Dotopia-Lab integrado (`ab91dd7` merge, `438d566`)
- **Antes:** o Dotium era desenvolvido num clone separado (Dotopia-Lab, branch `codex/dot-ore`), com o próprio
  `AGENTS.md`, que apontava para uma pasta irmã `../Dotopia`.
- **Na época:**
  - Entrypoint `main` `dev.dotopia.Dotopia`, que registrava minério, materiais, espada, lampião e totem.
  - Mixins de cliente (`dotopia.client.mixins.json`).
  - Recursos em `assets/dotopia/` e `data/dotopia/`.
  - Testes de cliente em `tools/dot-ore-test/` e geradores em `tools/`.
  - `docs/DOT_ORE.md`, `docs/LAMPIAO.md` e `docs/TESTES_ITENS.md`.
  - Os caminhos de código e docs mudaram depois, na reorganização (§3.7).
- **`fabric.mod.json`:** ganhou `main` e `mixins`; continua `"environment": "client"`.
- **Impacto:**
  - o mod registra bloco e itens, então mundos passam a guardar IDs `dotopia:*`;
  - participantes de LAN precisam do mod.

### 3.5 Sincronização em LAN (`c623fee`, ajuste `17cc01f`)
- **Antes:** o avatar só aparecia no single-player do próprio jogador.
- **Agora:** `DotSync` (comum) repassa aparência e escala pelo servidor do mundo, e `avatar/RemoteDots` desenha os
  Dots dos outros jogadores. `17cc01f` limitou o cache de modelos remotos.

### 3.6 Documentação consolidada (Integration 05, `77f7ddc`)
- **Novos:**
  - `docs/ARCHITECTURE.md`, `docs/CONTRIBUTING.md`, este arquivo;
  - `docs/guides/` (guias de jogador);
  - `CHANGELOG.md`.
- **`AGENTS.md`:** deixou de ser o guia do laboratório separado. Agora é o guia compartilhado de agentes do
  repositório; o conteúdo útil do Lab (animação de itens, geradores, cenas de teste) foi preservado nele.
- **`CLAUDE.md`:** atualizado para o produto consolidado; aponta para os documentos canônicos em vez de repetir
  regras.
- **README:** passa a ser a visão geral com links; os detalhes de instalação, voz e LAN ficam em `docs/guides/`.
- Nenhum arquivo de código foi movido ou renomeado nessa etapa.

### 3.7 Reorganização final do repositório (encerramento estrutural da V1, `89cd75c`, `fe409ca`)
- **Antes:** Core, gameplay, efeitos do Dotium e rede ficavam todos no pacote raiz `dev.dotopia`, misturados.
  Docs e mídias do Dotium ficavam soltos na raiz de `docs/`, e os geradores e o atalho do Lab na raiz de `tools/`
  e do repositório.
- **Agora:** a árvore da §1. Todos os arquivos foram movidos com `git mv`, então o histórico acompanha
  (`git log --follow`).
- **Motivo:** cada pacote ter uma responsabilidade técnica só, e as fronteiras ficarem visíveis no próprio
  `import`.
- **O que não mudou:**
  - comportamento;
  - IDs `dotopia:*`;
  - recursos em `assets/` e `data/`;
  - assets canônicos do Avatar Engine;
  - pacote dos mixins;
  - versão e licença.
- **Mudanças de código, além de `package` e `import`:**
  - O corpo de `Dotopia.onInitialize()` passou para `DotiumContent.register()`, e `Dotopia` ficou com duas
    chamadas.
  - As quatro inicializações de render do Dotium saíram do início de `DotopiaClient.onInitializeClient()` para o
    novo entrypoint `DotiumClient`. Ele roda antes do Core, na mesma ordem de antes.
  - `CompanionActivityTest.theCoreNeverDependsOnTheAvatar` passou a varrer `core/`. Também barra imports de
    `dev.dotopia.gameplay`.
- **Visibilidade:** só o que o código do cliente e a raiz realmente leem passou a ser `public`:

  | Membro | Quem usa |
  |---|---|
  | `DotiumContent.ORE`, `RAW`, `INGOT` e `TOTEM` | `DotiumInHand` e cenas de teste |
  | Classes `DotiumSword` e `DotiumLantern` | `instanceof` no cliente |
  | `DotiumSword.WAVE`, `SHARD`, `GLINT` e `charge(stack)` | partículas e modelo da espada |
  | `DotiumLantern.ID` e `lit(stack)` | luz e modelo do lampião |
  | `DotSync.register()` e `DotiumContent.register()` | entrypoint `main` |

  Nada no Core nem no Avatar mudou de visibilidade.
- **Decisões:**
  - **Core num pacote só.** API, sessão, voz e ponte compartilham estado package-private de `DotopiaClient`
    (`CONFIG`, `EVENTS`, `ACTIONS`, `session`, `pending`, `LOG`...). Dividir "Comunicação/API" num pacote próprio
    exigiria tornar esse estado público. A separação lógica está descrita em ARCHITECTURE.md.
  - **Customização dentro de `avatar/`.** O editor e o `AvatarClient` se chamam nos dois sentidos por membros
    package-private (`openEditor`, `saveEditor`, `AvatarSettings.saveAppearance`). Um pacote `customization/`
    exigiria uma API pública nova no runtime só para isso.
  - **`RemoteDots` em `avatar/`.** Usa membros internos de `AvatarClient` e `AvatarFollower`. A rede
    (`DotSync`) fica em `network/`.
  - **Render do Dotium em `gameplay/dotium/client/`, e não num `rendering/` genérico.** Todos os efeitos são do
    Dotium, e o render do avatar já tem `avatar/render/`. Um pacote só de render misturaria donos diferentes.
  - **Avatar e mixins sem pacote novo.** Já estavam organizados.
- **Impactos:**
  - classes do mod de fora (agentes, scripts) não referenciam nomes Java, então a API HTTP, os comandos e a
    configuração não mudam;
  - mundos e configs existentes continuam compatíveis;
  - quem tiver código na estrutura antiga precisa ajustar `package` e `import` (§5).

## 4. Caminhos antigos → atuais

### 4.1 Classes

| Antigo (`dev.dotopia.*`) | Atual |
|---|---|
| `Action`, `Actions`, `ApiServer`, `Bridge`, `CompanionActivity`, `Config`, `DotopiaClient`, `EventLog`, `Session`, `Speech`, `Surroundings`, `VoiceInput`, `WorldOps` | `dev.dotopia.core.*` (mesmo nome) |
| `DotSync` | `dev.dotopia.network.DotSync` |
| `Dotopia` (registro de conteúdo) | `dev.dotopia.gameplay.dotium.DotiumContent` (`register()`) |
| `Dotopia` (entrypoint `main`) | `dev.dotopia.Dotopia` (mesmo nome, agora só orquestra) |
| `DotOreBlock`, `DotiumSword`, `DotiumLantern` | `dev.dotopia.gameplay.dotium.*` |
| `DotiumInHand`, `DotiumGrip`, `DotiumParticles`, `SwordModel`, `LanternModel`, `TotemModel`, `LanternLight` | `dev.dotopia.gameplay.dotium.client.*` |
| — (novo) | `dev.dotopia.gameplay.dotium.client.DotiumClient` (entrypoint de cliente) |
| `dev.dotopia.avatar.**`, `dev.dotopia.mixin.*` | sem mudança |
| Testes `CoreLogicTest`, `CompanionActivityTest` | `src/test/java/dev/dotopia/core/` |
| Teste `DotSyncTest` | `src/test/java/dev/dotopia/network/` |
| `tools/dot-ore-test/java/dev/dotopia/{DotOreGameTest,HeldItemScenes}` | `.../java/dev/dotopia/gameplay/dotium/` |
| `tools/two-dots-test/java/dev/dotopia/TwoDotsGameTest` | `.../java/dev/dotopia/network/` |

### 4.2 Arquivos e pastas

| Antigo | Atual | Observação |
|---|---|---|
| Workspace `dotopia-assets` (fora do Git do mod) | `avatar-engine/` | Mesmos scripts; `.blend` continua local |
| Clone `Dotopia-Lab`, branch `codex/dot-ore` | Esta branch (merge `ab91dd7`) | Depois reorganizado pela §3.7 |
| `AGENTS.md` do Lab (pasta irmã `../Dotopia`) | `AGENTS.md` da raiz deste repositório | Não existe mais pasta irmã de referência |
| README: seções de voz, LAN e instalação | `docs/guides/WHISPER.md`, `LAN.md`, `INSTALL.md` | README mantém o resumo |
| `docs/DOT_ORE.md`, `docs/LAMPIAO.md`, `docs/TESTES_ITENS.md` | `docs/dotium/` | Links internos ajustados |
| `docs/*.png`, `docs/*.mp4`, `docs/*.wav` (Dotium) | `docs/dotium/media/` | 24 arquivos, mesmos nomes |
| `tools/DotiumSprites.java`, `DotiumTotem.java`, `dot-ore-sounds.py`, `dotium-pulse.py`, `dotium-lantern.py` | `tools/dotium/` | Rodar da raiz do repositório |
| `Iniciar Dotopia Lab.bat` (raiz), `tools/sync-minecraft.ps1` | `tools/lab/` | O `.bat` volta para a raiz antes do Gradle |

Os IDs `dotopia:*` nunca mudaram: o minério manteve `dotopia:dot_ore`. Os relatórios históricos em
`docs/integration/` e `docs/companion-core/` citam os caminhos da época e não foram reescritos.

## 5. Integrar trabalho feito na estrutura antiga

> **Somente quando o responsável pelo workspace solicitar integração.** Para recuperar contexto, leia as versões remotas dos documentos (`git fetch origin`, `git show origin/main:docs/ARCHITECTURE.md`, `git show origin/main:docs/REPOSITORY_MIGRATION.md`) e compare sem modificar os arquivos locais. Não execute merge, pull, rebase, checkout, stash, commit ou reorganização automática.

Para código, assets ou experimentos locais ainda não publicados (por exemplo, do Felipe) feitos antes de `89cd75c`.
O objetivo é trazer a lógica para os pacotes novos **sem descartar nada**: preserve a lógica, os assets e os testes experimentais; adapte os pontos de integração, os pacotes e os contratos quando necessário.

1. **Guardar o trabalho primeiro.** Commite numa branch própria (`git switch -c wip/<descricao>`, revisão do diff, `git add <arquivos-revisados>`,
   `git commit`). Não use `reset --hard`, `clean -fd` nem `checkout -- .`.
2. **Trazer a estrutura nova por merge.** Na branch do experimento, rode `git fetch origin` e depois
   `git merge origin/main`.
   - O Git pode detectar renomeações porque muitos arquivos mudaram pouco além da linha `package`; revise conflitos e o resultado.
   - Uma alteração sua num arquivo antigo, por exemplo `dev/dotopia/WorldOps.java`, pode ser aplicada no caminho novo
     (`core/WorldOps.java`).
   - Se o Git não detectar, rode `git merge -X find-renames=40% ...`. Prefira merge a rebase quando houver muitos
     commits.
3. **Arquivos novos seus continuam no caminho antigo.** Uma classe criada em `src/main/java/dev/dotopia/` fica lá
   depois do merge. Mova-a com `git mv` para o pacote da responsabilidade dela:

   | O experimento é… | Vai para |
   |---|---|
   | comando, ação, rota da API, voz, TTS, percepção, ponte | `core/` |
   | item, bloco, receita, mecânica de jogo | `gameplay/dotium/`, ou `gameplay/<tema>/` se não for Dotium |
   | modelo na mão, partícula, luz, efeito de cliente | `gameplay/<tema>/client/` |
   | pacote de rede, sincronização entre jogadores | `network/` |
   | aparência, animação, editor do avatar | `avatar/` (subpacote correspondente) |
   | mixin | `mixin/` (e listar em `dotopia.client.mixins.json`) |

4. **Corrigir `package` e `import`.** Troque os imports antigos pelos novos (tabela §4.1). Exemplo em Git Bash, só
   nos arquivos do experimento:
   ```bash
   sed -i -E 's/import dev\.dotopia\.(Action|Actions|ApiServer|Bridge|CompanionActivity|Config|DotopiaClient|EventLog|Session|Speech|Surroundings|VoiceInput|WorldOps)\b/import dev.dotopia.core.\1/;
              s/import dev\.dotopia\.DotSync\b/import dev.dotopia.network.DotSync/;
              s/import dev\.dotopia\.(DotOreBlock|DotiumSword|DotiumLantern)\b/import dev.dotopia.gameplay.dotium.\1/;
              s/import dev\.dotopia\.(DotiumInHand|DotiumGrip|DotiumParticles|SwordModel|LanternModel|TotemModel|LanternLight)\b/import dev.dotopia.gameplay.dotium.client.\1/' <arquivos>
   ```
   - Código que estava no pacote raiz não tinha `import` das classes vizinhas. Depois de mover, adicione os imports
     que o compilador pedir.
   - `Dotopia.ORE`, `RAW`, `INGOT` e `TOTEM` viraram `DotiumContent.ORE`, `RAW`, `INGOT` e `TOTEM`.
5. **Registros.**
   - Um item ou bloco novo se registra a partir de `DotiumContent.register()`, ou de um `register()` próprio
     chamado por ele.
   - Uma inicialização de cliente do Dotium vai em `DotiumClient.onInitializeClient()`, não mais no
     `DotopiaClient`.
   - Se o experimento editava o `Dotopia.onInitialize()` antigo, o conflito do merge aparece em `Dotopia.java`.
     Leve as linhas novas para `DotiumContent.register()`.
6. **Acesso entre pacotes.** Se o experimento usava membros package-private de classes que agora estão em outro
   pacote:
   - prefira colocar a classe nova no mesmo pacote do que ela usa;
   - só torne `public` o mínimo necessário, e registre o motivo no commit;
   - não abra o estado interno de `DotopiaClient` para outros pacotes: código que precisa dele pertence a `core/`.
7. **Assets e dados.** `src/main/resources/assets/dotopia/` e `data/dotopia/` não mudaram de lugar. Texturas,
   modelos, sons e receitas do experimento entram sem ajuste. Mídias de referência vão em `docs/dotium/media/`,
   ou numa pasta equivalente do tema.
8. **Patches soltos (`.patch`/`.diff`).** `git apply` falha nos caminhos antigos. Use `git am -3` ou
   `git apply -3` a partir de um commit antigo, ou edite os caminhos do patch pela tabela §4.
9. **Validar.** `gradlew clean build`. O teste de isolamento do Core falha se `core/` importar `avatar` ou
   `gameplay`. Depois rode a cena de cliente da área tocada (CONTRIBUTING §2).
10. **Registrar.** Se a integração criar pacote novo ou mudar fronteira, atualize este arquivo e o
    ARCHITECTURE.md no mesmo conjunto de commits.

## 6. Updating an existing development workspace

Estes passos são para uma atualização explicitamente solicitada pelo responsável do ambiente. Para contextualização somente, siga a nota da §5.

Para quem tem um clone de antes da consolidação: o projeto original, o Dotopia-Lab ou uma cópia de outro agente.
Nenhum passo é destrutivo.

1. **Verificar alterações locais:** `git status --short` e `git stash list`. Anote arquivos fora do Git que
   importam (mundos em `run/saves/`, `run/config/`, assets locais).
2. **Preservar trabalho não publicado:** crie uma branch com o estado atual e commite nela
   (`git switch -c wip/<descricao>`, depois revisar o diff, `git add <arquivos-revisados>` e `git commit`). Não use `reset --hard`, `clean -fd` nem
   `checkout -- .`.
3. **Buscar a versão remota:** `git remote -v` deve apontar para `https://github.com/FelipeSGomes06/Dotopia`
   (ajuste com `git remote add origin ...` se faltar). Depois rode `git fetch origin`.
4. **Identificar divergências:**
   - `git log --oneline --left-right --graph HEAD...origin/main`;
   - `git diff --stat -M HEAD origin/main` (`-M` mostra as renomeações).
   - Se o seu clone é o Lab (`codex/dot-ore`), os commits dele já estão no remoto (merge `ab91dd7`). Compare antes
     de reaplicar qualquer coisa.
5. **Atualizar com segurança:**
   - sem commits próprios: `git switch main` e
     `git merge --ff-only origin/main`;
   - com commits próprios ainda necessários: siga a §5 (merge com detecção de renomeação, depois mover e ajustar
     pacotes).
   - Nunca force push. Nunca reaplique patches antigos das Integrations 04/05 sobre correções mais novas.
6. **Atalho do Lab:** se você usava `Iniciar Dotopia Lab.bat` na raiz, ele agora está em `tools/lab/`. Atualize
   atalhos da área de trabalho que apontavam para o caminho antigo.
7. **Ler os novos documentos:** [ARCHITECTURE.md](ARCHITECTURE.md), [CONTRIBUTING.md](CONTRIBUTING.md),
   [`../CLAUDE.md`](../CLAUDE.md), [`../AGENTS.md`](../AGENTS.md) e este arquivo.
8. **Build e testes:** `gradlew clean build`. O número de testes do último relatório está em
   `docs/integration/integration-05-report.md`. Depois, se mexer em comportamento, rode a cena de cliente
   correspondente (CONTRIBUTING §2).
9. **Retomar:** implemente seguindo os pacotes e regras de ARCHITECTURE.md. Se a sua mudança alterar estrutura,
   contratos ou procedimentos, registre neste arquivo no mesmo conjunto de commits.

Mundos de teste antigos continuam compatíveis: os IDs não mudaram. Mesmo assim, use mundos descartáveis.

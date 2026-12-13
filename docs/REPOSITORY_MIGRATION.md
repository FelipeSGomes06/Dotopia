# DOTOPIA — Registro de mudanças estruturais e migração

Registra as mudanças reais na organização do repositório desde o projeto original do Felipe (`main`,
`f0c7447`). Também explica como atualizar um workspace antigo. Só entram mudanças que aconteceram, com o commit
correspondente. A arquitetura vigente está em [ARCHITECTURE.md](ARCHITECTURE.md).

## 1. Árvore atual (resumo, branch `feature/avatar-runtime-integration`)

```
.
├── AGENTS.md, CLAUDE.md          instruções para agentes (ver CONTRIBUTING.md)
├── CHANGELOG.md                  notas da primeira versão
├── README.md                     visão geral e links
├── build.gradle, settings.gradle, gradle.properties, gradlew(.bat), gradle/
├── Iniciar Dotopia Lab.bat       atalho local do laboratório (opcional, Windows)
├── src/main/java/dev/dotopia/
│   ├── (Core)      DotopiaClient, ApiServer, Session, EventLog, Action(s), WorldOps, Surroundings,
│   │               VoiceInput, Speech, Bridge, Config, CompanionActivity
│   ├── (Gameplay)  Dotopia (entrypoint main), DotOreBlock, DotiumSword, DotiumLantern
│   ├── (Efeitos)   DotiumInHand, DotiumGrip, DotiumParticles, SwordModel, LanternModel, TotemModel, LanternLight
│   ├── (Rede)      DotSync
│   ├── avatar/     Avatar Runtime + customização + RemoteDots
│   │   └── activity/ animation/ asset/ model/ render/
│   └── mixin/      SwordPickupMixin, TerrainDataMixin, TerrainShaderMixin, TerrainSizeMixin
├── src/main/resources/
│   ├── fabric.mod.json, dotopia.client.mixins.json, dotopia/speak.ps1
│   ├── assets/dotopia/   lang, models, items, blockstates, textures, sounds, particles, shaders
│   └── data/dotopia/     recipe, advancement, loot_table, tags, worldgen, block_sound_set
├── src/test/java/dev/dotopia/    JUnit (Core, DotSync, avatar)
├── avatar-engine/                Avatar Engine (Blender/bpy) + exports/release-v1-rc/ (assets canônicos)
├── docs/
│   ├── ARCHITECTURE.md, CONTRIBUTING.md, REPOSITORY_MIGRATION.md
│   ├── guides/                   guias de jogador (instalação, configuração, uso, Whisper, LAN, Dotium, ...)
│   ├── DOT_MINECRAFT.md          guia da API para agentes externos
│   ├── DOT_ORE.md, LAMPIAO.md, TESTES_ITENS.md (+ imagens e vídeos de referência do Dotium)
│   ├── companion-core/           handoff técnico do Core
│   └── integration/              relatórios e progresso das Integrations 01–05, WORK_HANDOFF.md, evidence/
└── tools/
    ├── dot-test.ps1              smoke da API local
    ├── dot-ore-test/, two-dots-test/   testes de cliente opt-in (init scripts Gradle)
    └── DotiumSprites.java, DotiumTotem.java, dot-ore-sounds.py, dotium-pulse.py, dotium-lantern.py,
        sync-minecraft.ps1        geradores de assets e script do laboratório
```

## 2. Mudanças registradas

### 2.1 Avatar Engine importado em `avatar-engine/` (`395c508`)
- **Antes:** o pipeline de assets vivia num workspace separado do Breno (`dotopia-assets`), fora do repositório
  do mod.
- **Agora:** `avatar-engine/` dentro do repositório. Inclui scripts, catálogo, schemas, docs e a release canônica
  `exports/release-v1-rc/`. Arquivos `.blend`, renders de trabalho e referências originais continuam fora do Git.
- **Motivo:** fonte única dos assets do avatar junto do código que os consome.
- **Impacto:** o runtime lê só `exports/release-v1-rc/`, copiada para o JAR pelo `processResources`. O Engine não
  depende do Minecraft.

### 2.2 Avatar Runtime em `dev.dotopia.avatar` (`e7cd606`, `6a4d3e6`, `ee8806a`, `ed2bbd7`, `330dcab`)
- **Antes:** só o Core em `dev.dotopia`, com um entrypoint de cliente.
- **Agora:** pacote `dev.dotopia.avatar` (subpacotes `activity`, `animation`, `asset`, `model`, `render`), com
  segundo entrypoint de cliente `AvatarClient`.
- **Arquivos novos:**
  - `CLAUDE.md` na raiz;
  - `docs/companion-core/` (handoff técnico do Core);
  - `docs/integration/`.
- **Nova responsabilidade do Core:** `CompanionActivity` (`4e60f0d`), fronteira somente leitura para o avatar.
  O Core ganhou só uma linha de publicação em `DotopiaClient`, `Actions`, `VoiceInput` e `Speech`.

### 2.3 Customização (Integration 04, `9faf5c3`, `ee74dd1`)
- **Novas classes:** `AppearanceScreen`, `AppearanceEditor`, `EditorLayout`, `AvatarPreview`, `PreviewMotion`.
  Configuração em `config/dotopia-avatar.json`.
- **Impacto:** opções sempre vindas do catálogo V1 (`AvatarCatalog`).

### 2.4 Conteúdo do Dotopia-Lab integrado (`ab91dd7` merge, `438d566`)
- **Antes:** o Dotium era desenvolvido num clone separado (Dotopia-Lab, branch `codex/dot-ore`), com o próprio
  `AGENTS.md`, que apontava para uma pasta irmã `../Dotopia`.
- **Agora:**
  - Entrypoint `main` `dev.dotopia.Dotopia`, que registra minério, materiais, espada, lampião e totem.
  - Mixins de cliente (`dotopia.client.mixins.json`).
  - Recursos em `assets/dotopia/` e `data/dotopia/`.
  - Testes de cliente em `tools/dot-ore-test/` e geradores em `tools/`.
  - `docs/DOT_ORE.md`, `docs/LAMPIAO.md` e `docs/TESTES_ITENS.md`.
- **`fabric.mod.json`:** ganhou `main` e `mixins`; continua `"environment": "client"`.
- **Impacto:**
  - o mod registra bloco e itens, então mundos passam a guardar IDs `dotopia:*`;
  - participantes de LAN precisam do mod.

### 2.5 Sincronização em LAN (`c623fee`, ajuste `17cc01f`)
- **Antes:** o avatar só aparecia no single-player do próprio jogador.
- **Agora:** `DotSync` (comum) repassa aparência e escala pelo servidor do mundo, e `avatar/RemoteDots` desenha os
  Dots dos outros jogadores. `17cc01f` limitou o cache de modelos remotos.

### 2.6 Documentação consolidada (Integration 05, esta etapa)
- **Novos:**
  - `docs/ARCHITECTURE.md`, `docs/CONTRIBUTING.md`, este arquivo;
  - `docs/guides/` (guias de jogador);
  - `CHANGELOG.md`.
- **`AGENTS.md`:** deixou de ser o guia do laboratório separado. Agora é o guia compartilhado de agentes do
  repositório; o conteúdo útil do Lab (animação de itens, geradores, cenas de teste) foi preservado nele.
- **`CLAUDE.md`:** atualizado para o produto consolidado; aponta para os documentos canônicos em vez de repetir
  regras.
- **README:** passa a ser a visão geral com links; os detalhes de instalação, voz e LAN ficam em `docs/guides/`.
- Nenhum arquivo de código foi movido ou renomeado nesta etapa.

## 3. Caminhos antigos → atuais

| Antigo | Atual | Observação |
|---|---|---|
| Workspace `dotopia-assets` (fora do Git do mod) | `avatar-engine/` | Mesmos scripts; `.blend` continua local |
| Clone `Dotopia-Lab`, branch `codex/dot-ore` | Esta branch (merge `ab91dd7`) | Arquivos nos mesmos caminhos relativos |
| `AGENTS.md` do Lab (pasta irmã `../Dotopia`) | `AGENTS.md` da raiz deste repositório | Não existe mais pasta irmã de referência |
| README: seções de voz, LAN e instalação | `docs/guides/WHISPER.md`, `LAN.md`, `INSTALL.md` | README mantém o resumo |

Nenhuma classe foi renomeada. Os IDs `dotopia:*` nunca mudaram: o minério manteve `dotopia:dot_ore`.

## 4. Updating an existing development workspace

Para quem tem um clone de antes da consolidação: o projeto original, o Dotopia-Lab ou uma cópia de outro agente.
Nenhum passo é destrutivo.

1. **Verificar alterações locais:** `git status --short` e `git stash list`. Anote arquivos fora do Git que
   importam (mundos em `run/saves/`, `run/config/`, assets locais).
2. **Preservar trabalho não publicado:** crie uma branch com o estado atual e commite nela
   (`git switch -c wip/<descricao>`, depois `git add` e `git commit`). Não use `reset --hard`, `clean -fd` nem
   `checkout -- .`.
3. **Buscar a versão remota:** `git remote -v` deve apontar para `https://github.com/FelipeSGomes06/Dotopia`
   (ajuste com `git remote add origin ...` se faltar). Depois rode `git fetch origin`.
4. **Identificar divergências:**
   - `git log --oneline --left-right --graph HEAD...origin/feature/avatar-runtime-integration`;
   - `git diff --stat HEAD origin/feature/avatar-runtime-integration`.
   - Se o seu clone é o Lab (`codex/dot-ore`), os commits dele já estão no remoto (merge `ab91dd7`). Compare antes
     de reaplicar qualquer coisa.
5. **Atualizar com segurança:**
   - sem commits próprios: `git switch feature/avatar-runtime-integration` e
     `git merge --ff-only origin/feature/avatar-runtime-integration`;
   - com commits próprios ainda necessários: crie uma branch a partir do remoto
     (`git switch -c feature/<tarefa> origin/feature/avatar-runtime-integration`) e traga só o que falta, com
     `git cherry-pick <sha>` ou um merge revisado.
   - Nunca force push. Nunca reaplique patches antigos das Integrations 04/05 sobre correções mais novas.
6. **Ler os novos documentos:** [ARCHITECTURE.md](ARCHITECTURE.md), [CONTRIBUTING.md](CONTRIBUTING.md),
   [`../CLAUDE.md`](../CLAUDE.md), [`../AGENTS.md`](../AGENTS.md) e este arquivo.
7. **Build e testes:** `gradlew build`. O número de testes do último relatório está em
   `docs/integration/integration-05-report.md`. Depois, se mexer em comportamento, rode a cena de cliente
   correspondente (CONTRIBUTING §2).
8. **Retomar:** implemente seguindo os módulos e regras de ARCHITECTURE.md. Se a sua mudança alterar estrutura,
   contratos ou procedimentos, registre neste arquivo no mesmo conjunto de commits.

Mundos de teste antigos continuam compatíveis: os IDs não mudaram. Mesmo assim, use mundos descartáveis.

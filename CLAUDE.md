# DOTOPIA — instruções para Claude Code

@AGENTS.md
@docs/CONTEXT_SYNC.md

O arquivo acima (`AGENTS.md`) é a fonte canônica das regras comuns: arquitetura, Git, preservação de experimentos locais, segurança, testes e o guia de itens do Dotium. A `main` é a base oficial consolidada da V1. Em uma tarefa apenas de contextualização, leia o remoto sem integrar mudanças no workspace. Este arquivo acrescenta o que é
específico do Claude Code e dos assets do avatar. Documentos canônicos:
- [`docs/CONTEXT_SYNC.md`](docs/CONTEXT_SYNC.md) — **leitura obrigatória** antes de qualquer tarefa: preservação do workspace e sincronização com a `main`;
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — módulos, fronteiras, threads, onde implementar;
- [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md) — build, testes, padrões de código, commits, revisão;
- [`docs/REPOSITORY_MIGRATION.md`](docs/REPOSITORY_MIGRATION.md) — mudanças estruturais e atualização de workspaces;
- [`avatar-engine/CLAUDE.md`](avatar-engine/CLAUDE.md) — pipeline de assets (Blender/bpy). Vale dentro de `avatar-engine/`.

## 1. Produto
DOTOPIA é um mod Fabric para **Minecraft Java 26.4**. Traz um companion inteligente, o Dot, que conversa por texto
e voz, age no mundo por uma API local e tem um avatar 3D modular, animado e customizável. Inclui conteúdo de
gameplay (Dotium) e mostra os companions de todos numa LAN. *Every companion is unique.* Projeto de **Breno
Redusino** e **Felipe Gomes**. Os dois podem trabalhar em qualquer módulo.

## 2. Comandos
```powershell
$env:JAVA_HOME = "<caminho do JDK 25>"
.\gradlew.bat build        # JUnit + JAR em build\libs\
.\gradlew.bat runClient    # cliente de desenvolvimento em run\ (mundo descartável)
.\tools\dot-test.ps1 smoke # API local, com o cliente aberto
```
Versões fixadas em `gradle.properties` (não atualizar sem decisão): Minecraft 26.4, Fabric Loader 0.20.1,
Fabric API 0.169.2+26.4, Loom 1.19.7, Gradle 9.8.2, Java 25. Testes de cliente (Dotium, LAN): `AGENTS.md` §4 e
`docs/CONTRIBUTING.md` §2.

Blender/Python só para quem regenera assets do avatar (o mod não precisa disso para compilar): Blender 5.2.5 LTS,
sempre `blender -b --factory-startup -P script.py -- args` a partir de `avatar-engine/`. Caminhos de máquina nos
scripts são exemplos locais, não requisitos.

## 3. Contrato de assets (Engine → Runtime)
- Release canônica: `avatar-engine/exports/release-v1-rc/` + `RELEASE_MANIFEST.json` (sha256 de cada arquivo).
  Os arquivos são **byte-exatos** (`-text` no `.gitattributes`); nunca editar à mão. Nova release = novo diretório.
- O `processResources` do Gradle copia para o jar, em `assets/dotopia/avatar/`, só o necessário: `models/`,
  `textures/`, `contracts/`, `materials/`, `catalog/catalog.v1.json`, `catalog/default-companion-config.v1.json`.
  Amostras, docs, renders, `.blend` e relatórios não entram no jar.
- Convenções (handoff `docs/runtime-integration-handoff.md` §19 dentro da release): glTF Y-up, frente +Z,
  1 unidade = 1 bloco, origem do `root` no chão, `hover` a 0,75, corpo com diâmetro 1,0; rig semântico de 14 nós em
  todo GLB; malhas rígidas (sem skinning); morphs para expressões; acessórios **já encaixados** por corpo (não
  aplicar offset extra); cor do corpo = `colors[id].srgb` do catálogo.
- Composição: o rig vem do corpo; um componente define a pose de repouso dos nós que **só ele** usa (o rosto Dot
  posiciona `eye_left/right` diferente do Oval gravado no corpo). Trilhas de clipe que só repetem a pose de repouso
  do próprio arquivo são descartadas (a `idle` do corpo chaveia todos os nós).
- Materiais: Smooth = matcap `smooth_golden` × cor; Fuzzy = matcap split + `tex_fuzzy_detail` com os parâmetros de
  `materials/mat_fuzzy.params.json`; olhos e acessórios usam o material do próprio GLB (extras `dotopia_runtime_*`).
- IDs fora da V1 → fallback do catálogo (`release_v1.fallbacks`).

## 4. Escopo da V1 (congelado em 2026-12-12)
- Avatar: 11 corpos, 10 cores, olhos Oval e Dot, Smooth e Fuzzy, acessórios nenhum/fones/coroa/gravata borboleta
  (1.760 combinações). Produção de assets da V1 **encerrada**: não regenerar corpos, rostos ou acessórios; backlog
  pós-V1 (Round, VP, Winged, Starry, Ringed, Half-lidded, eyewear, demais acessórios) só com aprovação.
- Core, customização (tecla B), LAN (aparência e escala) e Dotium como descritos em `docs/ARCHITECTURE.md`.
- Feature freeze: só correções. Ideias novas vão para o backlog do relatório da Integration 05.

## 5. Preservar o que funciona
- Não alterar endpoints REST, autenticação, semântica de sessão, payloads de eventos, idempotência de
  `request_id`, validação e limites de ações, voz, TTS, chat, percepção, ponte com o Red, LAN e restrições do `WorldOps`.
- O cursor lógico do Core **não** é a posição do avatar. Não unir os dois sem decisão de arquitetura.
- O avatar é subsistema **opcional** e só do cliente: entrypoint próprio (`dev.dotopia.avatar.AvatarClient`),
  config própria (`config/dotopia-avatar.json`, `enabled: false` desliga), e qualquer falha dele é registrada e
  desliga só o avatar. O mod roda no cliente e no servidor integrado (single-player/LAN); servidor dedicado não é
  suportado.
- Pacotes (definitivos na V1): `core` (Core, API, voz, TTS, ponte), `network` (`DotSync`), `gameplay.dotium`
  (lógica) e `gameplay.dotium.client` (render), `avatar` (runtime, customização, `RemoteDots`), `mixin`. O
  entrypoint `main` (`dev.dotopia.Dotopia`) só chama `DotiumContent.register()` e `DotSync.register()`; os de
  cliente são `DotiumClient`, `DotopiaClient` e `AvatarClient`, nessa ordem. `core/` não importa `avatar` nem
  `gameplay` (há teste). Não torne membros públicos só para atravessar pacotes. Ver
  `docs/REPOSITORY_MIGRATION.md` §1–§2. IDs `dotopia:*` publicados nunca mudam (mundos guardam os IDs).
- Sem parsing de GLB nem I/O por frame: carregar em thread de trabalho, desenhar de dados imutáveis.
  Custo de CPU por frame: `-Ddotopia.avatar.profile=true` registra média e máximo a cada 1.200 frames.

## 6. Trabalho do Claude Code
- Conversa, documentação e relatórios em **português brasileiro**; código em inglês. Diferenciar **fato
  verificado**, **hipótese** e **proposta**.
- Integrações: `docs/integration/integration-NN-progress.md` (retomada) e `integration-NN-report.md` (entrega).
  Relatórios antigos não são sobrescritos (nova revisão = novo arquivo).
- Quando o desenvolvedor estiver acompanhando pelo celular, forneça evidências e relatórios no chat, arquivos de até 25 MiB quando possível e pendências num bloco copiável. Para código Java o artefato principal é a branch Git.
- Não instalar dependências, drivers ou ferramentas na máquina sem aprovação explícita de seu responsável.

## 7. Instruções reconciliadas (histórico)
- A regra antiga do Avatar Engine "não implementar renderer/gameplay" valia para o workspace de assets isolado.
  No repositório integrado o **renderer existe** (`dev.dotopia.avatar`); o **módulo de geração** continua sem
  depender do Minecraft.
- O escopo V1 de 2026-12-11 (8 estilos de olho, 6 eyewear, 9 acessórios) é **histórico**; vale o escopo da §4.
- Caminhos absolutos históricos em `avatar-engine/CLAUDE.md` e em scripts são exemplos locais, não configuração compartilhada.
- O protocolo remoto do Breno (evidência no chat, ZIP de revisão ≤ 25 MiB) continua valendo para entregas do
  Avatar Engine; para código Java o artefato principal é a branch Git.
- O `AGENTS.md` do antigo Dotopia-Lab (que apontava para a pasta irmã `../Dotopia`) foi substituído pelo
  `AGENTS.md` compartilhado da raiz (Integration 05). Ver `docs/REPOSITORY_MIGRATION.md`.
- As fases "Integration 01–03" e a lista "fora do escopo até decisão" (UI de customização, sincronização
  multiplayer) são históricas: customização (Integration 04), LAN e Dotium foram integrados; vale o escopo da §4.

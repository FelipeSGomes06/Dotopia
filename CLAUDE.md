# DOTOPIA — instruções compartilhadas para Claude Code

DOTOPIA é um mod client-side para **Minecraft Java 26.4 (Fabric)** com um companion inteligente — o Dot —
que conversa, age no mundo e tem um avatar 3D customizável. *Every companion is unique.*

Este arquivo orienta qualquer sessão no repositório inteiro. Instruções especializadas:
- `avatar-engine/CLAUDE.md` — pipeline de assets (Blender/bpy, catálogo, release V1). Vale dentro de `avatar-engine/`.
- `README.md` (API local, instalação, roteiro de teste) e `docs/DOT_MINECRAFT.md` (guia para agentes) — do Companion Core.

## 1. Identidade do produto (permanente)
- Projeto colaborativo de **Breno Redusino** e **Felipe Gomes**. Nenhum dos dois tem território exclusivo: os dois
  precisam conseguir entender, manter e melhorar todos os módulos.
- **Pixie** (do Breno) e **Red** (do Felipe) são **exemplos** de companions customizados. Não são mascotes, identidades
  padrão nem entidades da arquitetura. Código, nomes, testes e docs ficam genéricos (`avatar_*`, `companion_*`).
  O preset `preset_pixie` do Avatar Engine é só composição de referência de teste.
- A integração **estende** o Companion Core com capacidades complementares; não substitui um projeto pelo outro.
- "Red" também é o nome do **serviço remoto** do Felipe (ponte `Bridge`). Esse serviço não está neste repositório
  e não deve ser modificado.

## 2. Organização do repositório
```
CLAUDE.md, README.md, build.gradle, settings.gradle, gradle.properties, gradlew(.bat), gradle/
src/main/java/dev/dotopia/          Companion Core (API, sessão, ações, voz, TTS, ponte, percepção)
src/main/java/dev/dotopia/avatar/   Avatar Runtime (carrega GLB, compõe e desenha o avatar no jogo)
src/main/resources/                 fabric.mod.json, lang, speak.ps1, shader do avatar (`shaders/core/avatar.*`), textura branca de fallback
src/test/java/dev/dotopia/          JUnit (CoreLogicTest + testes do avatar)
avatar-engine/                      Avatar Engine (fonte dos assets; independente do Minecraft)
  exports/release-v1-rc/            release V1 canônica (fonte única dos assets de runtime)
docs/                               DOT_MINECRAFT.md, companion-core/ (handoff técnico), integration/
tools/dot-test.ps1                  smoke test da API local
```
O projeto Gradle fica na **raiz** (não mover para subpasta). Não renomear pacotes nem classes do Core.

## 3. Responsabilidades
| Módulo | Responsável por | Não faz |
|---|---|---|
| **Companion Core** (`dev.dotopia`) | API REST local com token, sessões, eventos, fila/idempotência de ações, `WorldOps`, `Surroundings`, chat `/dotopia`, voz (whisper-cli), TTS, ponte com o Red, LAN | Nada visual além de chat/overlay |
| **Avatar Engine** (`avatar-engine/`) | Geometria procedural, materiais, rig, morphs, catálogo, contratos, export GLB, release | Código de Minecraft; não depende do runtime |
| **Avatar Runtime** (`dev.dotopia.avatar`) | Ler a release empacotada, compor corpo + rosto + acessório, desenhar no cliente, ciclo de vida do avatar | Alterar contratos do Core; lógica server-side |

Regra de dependência: Runtime → (lê) release do Engine. Engine nunca depende do Runtime. Runtime não muda o Core;
o vínculo com sessões/ações do Core será definido explicitamente (Integration 02+).

## 4. Comandos
**Java / Fabric** (JDK 25; `JAVA_HOME` apontando para ele — exemplo local do Breno: `C:\Tools\jdk-25.0.5.1+2`):
```powershell
.\gradlew.bat test        # JUnit (Core + avatar)
.\gradlew.bat build       # jar em build\libs\ + testes
.\gradlew.bat runClient   # cliente de desenvolvimento, diretório de jogo run\ (mundo descartável)
```
Versões fixadas (não atualizar sem decisão): Minecraft 26.4, Fabric Loader 0.20.1, Fabric API 0.169.2+26.4,
Loom 1.19.7, Gradle wrapper 9.8.2, Java 25.

**Blender / Python** (só para quem regenera assets; o mod **não** precisa disso para compilar):
- Blender 5.2.5 LTS, sempre `blender -b --factory-startup -P script.py -- args`, executado a partir de `avatar-engine/`.
- Caminhos da máquina são configuráveis: `BLENDER` (executável) e o Python do sistema (stdlib) para validadores.
  Os padrões em scripts (`C:\Tools\blender-5.2-lts\...`, `C:\Python314\python.exe`) são exemplos locais do Breno.
- Validador do catálogo: `python avatar-engine/scripts/validate/validate_catalog.py`.

## 5. Testes obrigatórios
- Antes e depois de mudar Java: `gradlew test` e `gradlew build`. Os 7 testes de `CoreLogicTest` continuam passando.
- Mudança no Runtime: testes JUnit do que for determinístico + `runClient` em **mundo descartável** quando afetar o
  desenho. Nunca usar mundos pessoais; nunca rodar ações destrutivas fora de mundo de teste.
- API: `tools\dot-test.ps1` (ver README) com o cliente aberto.
- Nunca relatar teste que não foi executado. Registrar o backend gráfico usado (OpenGL ou Vulkan).

## 6. Contrato de assets (Engine → Runtime)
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

## 7. Escopo atual (V1, congelado)
- 11 corpos, 10 cores, olhos Oval e Dot, Smooth e Fuzzy, acessórios nenhum/fones/coroa/gravata; sem eyewear e sem
  avatares especiais. 1.760 combinações teóricas, composição modular em runtime. Release r2 (coroa do sapo assimétrica).
- Produção de assets da V1 **encerrada**: não regenerar corpos, rostos ou acessórios. Fase 4 · T02 e backlog pós-V1
  (Round, VP, Winged, Starry, Ringed, Half-lidded, eyewear, demais acessórios) só com aprovação.
- Integração em fases: Integration 01 = repositório unificado + prova de renderização; Integration 02 = runtime V1
  (rig/pose/morphs, matcap Smooth/Fuzzy, posição em 1ª pessoa, idle/piscar/relaxar); Integration 03 = olhar e vínculo
  com sessões e ações do Core (só com aprovação). Fora do escopo até decisão: UI de customização completa,
  sincronização multiplayer, novas mecânicas.

## 8. Segurança
- O repositório é **público**: nada de tokens, `config/dotopia.json` reais, caminhos com dados pessoais, e-mails ou
  credenciais. A API local exige token; a ponte com o Red usa token próprio — nunca registrar valores reais.
- Referências visuais originais (`avatar-engine/references/`) **não** são versionadas (sem autorização de redistribuição).
- Assets são originais, feitos a partir de referências; nunca extrair modelos ou texturas proprietários.
- Não adicionar dependência de runtime (jar) sem aprovação explícita; avaliar licença e empacotamento antes.
- Não instalar/atualizar drivers nem dependências da máquina sem aprovação do Breno.

## 9. Fluxo Git
- Trabalho em branches `feature/*`; nunca direto na `main`. Nunca `push --force`, nunca apagar branches históricas.
- Commits locais pequenos e explicáveis. **Push, merge, PR e publicação só com autorização explícita.**
- Preservar mudanças não commitadas de terceiros; em conflito, relatar em vez de descartar.
- `.blend` e saídas locais (`previews/`, `review-package/`, `exports/experimental/`) ficam fora do Git
  (decisão sobre Git LFS pendente). Saídas seladas do Engine são somente leitura.

## 10. Preservar o que funciona
- Não alterar endpoints REST, autenticação, semântica de sessão, payloads de eventos, idempotência de
  `request_id`, validação e limites de ações, voz, TTS, chat, percepção, ponte com o Red, LAN e restrições do `WorldOps`.
- O cursor lógico do Core **não** é a posição do avatar. Não unir os dois sem decisão de arquitetura.
- O avatar é subsistema **opcional** e só do cliente: entrypoint próprio (`dev.dotopia.avatar.AvatarClient`),
  config própria (`config/dotopia-avatar.json`, `enabled: false` desliga), e qualquer falha dele é registrada e
  desliga só o avatar. Nenhuma instalação server-side é exigida.
- Sem parsing de GLB nem I/O por frame: carregar em thread de trabalho, desenhar de dados imutáveis.
  Custo de CPU por frame: `-Ddotopia.avatar.profile=true` registra média e máximo a cada 1.200 frames.

## 11. Qualidade de código
Nomes em inglês com responsabilidade clara (`GlbFile`, `GlbScene`, `AvatarModelLoader`, `AvatarRenderer`);
classes coesas, métodos pequenos, dados imutáveis, erros tratados com log útil (nada de catch vazio), sem caminhos
de máquina nem identidades fixas no código, sem abstração para recurso hipotético. Seguir o estilo existente
(tabs, comentários curtos explicando o porquê).

## 12. Documentação
- Conversa, docs e relatórios em **português brasileiro**; código e identificadores em inglês.
- Diferenciar **fato verificado**, **hipótese** e **proposta**.
- README, `docs/DOT_MINECRAFT.md`, documentação da API e handoffs originais são preservados; a reorganização da
  documentação pública é feita por Breno e ChatGPT. Atualizar apenas o que a própria mudança tornar incorreto.
- Integração: `docs/integration/integration-NN-progress.md` (retomada) e `integration-NN-report.md` (entrega).
- Relatórios antigos não são sobrescritos (nova revisão = novo arquivo).

## 13. Instruções reconciliadas (histórico)
- A regra antiga do Avatar Engine "não implementar renderer/gameplay" valia para o workspace de assets isolado.
  No repositório integrado o **renderer existe** (`dev.dotopia.avatar`); o **módulo de geração** continua sem
  depender do Minecraft.
- O escopo V1 de 2026-12-11 (8 estilos de olho, 6 eyewear, 9 acessórios) é **histórico**; vale o escopo da §7.
- Caminhos absolutos do Breno em `avatar-engine/CLAUDE.md` e em scripts são exemplos locais, não configuração compartilhada.
- O protocolo remoto do Breno (evidência no chat, ZIP de revisão ≤ 25 MiB) continua valendo para entregas do
  Avatar Engine; para código Java o artefato principal é a branch Git.

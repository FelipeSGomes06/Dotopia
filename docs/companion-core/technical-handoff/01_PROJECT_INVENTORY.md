# 01 — Inventário do projeto

## 1. Snapshot do repositório principal (VERIFIED)

| Campo | Valor |
|---|---|
| Repositório | `Dotopia` (remote `origin` = `https://github.com/FelipeSGomes06/Dotopia.git`) |
| Caminho local analisado | `C:\Users\<user>\Desktop\Dotopia` |
| Branch atual | `main` (rastreia `origin/main`) |
| Commit SHA | `f0c7447235e3f7e09898547c2f5ebdcd6bbe16e1` — "Envia ao Dot o entorno de quem fala a cada mensagem" (2026-12-09 10:13 -0300) |
| Total de commits | 8 (primeiro: `40ad38f`, 2026-12-08 21:39 -0300) |
| Working tree no início | limpo (`git status --porcelain` vazio) |
| Submodules | nenhum (`.gitmodules` inexistente; `git submodule status` vazio) |
| Versão do mod | `0.1.0` (`gradle.properties:13`) |
| Arquivos versionados | 29 |
| Linhas de Java (main) | ~1 860 em 12 classes + 110 linhas de teste |

### Histórico (VERIFIED — `git log`)

| SHA | Data | Assunto |
|---|---|---|
| `40ad38f` | 12-08 21:39 | Protótipo: API REST local para o Dot no Minecraft 26.4 (Fabric) |
| `e3fcd0d` | 12-08 21:49 | Guia do Dot para integrar com o Dotopia |
| `2d09a9b` | 12-08 21:53 | Guia do Dot: ciclo para agente com terminal |
| `b09bbc2` | 12-08 22:12 | Ponte com o Red para o Dot jogar de fora do PC |
| `040fd94` | 12-08 22:29 | Amigos e os Dots deles no mesmo mundo |
| `f9766a0` | 12-08 23:10 | Registra a ponte conectada ao Red de produção |
| `b90d81d` | 12-08 23:14 | Dot roda comandos do Minecraft (`command`) |
| `f0c7447` | 12-09 10:13 | Envia ao Dot o entorno (`Surroundings`) a cada mensagem |

## 2. Componentes identificados

| Componente | Responsabilidade | Linguagem / framework | Versão | Localização | Ponto de entrada | Artefato | Execução | Estado |
|---|---|---|---|---|---|---|---|---|
| **Mod Dotopia** (Companion Core) | API local, sessões, ações no mundo, voz, TTS, ponte | Java 25, Fabric | 0.1.0 | `Dotopia/src/main` | `dev.dotopia.DotopiaClient#onInitializeClient` (`fabric.mod.json:10-12`) | `build/libs/dotopia-0.1.0.jar` | Cliente Minecraft Java 26.4 + servidor integrado do host | Protótipo funcional — VERIFIED |
| **Testes unitários** | Lógica sem Minecraft (eventos, ações, idempotência) | JUnit Jupiter 5.13.4 | — | `src/test/java/dev/dotopia/CoreLogicTest.java` | `gradlew test` | `build/test-results` | JVM local | 7 testes — VERIFIED |
| **Script de teste E2E** | Smoke/echo/watch/stale contra a API real | PowerShell 5.1/7 + `curl.exe` | — | `tools/dot-test.ps1` | `powershell -File tools\dot-test.ps1 <modo>` | — | PC com o jogo aberto | DOCUMENTED (17/17 em 08/12) |
| **Script TTS embutido** | Fala o texto via `System.Speech` (voz pt-BR) | PowerShell | — | `src/main/resources/dotopia/speak.ps1` | chamado por `Speech.start` | dentro do jar | Windows | VERIFIED |
| **whisper.cpp** (externo, opcional) | Speech-to-text local | binário C++ | não fixada (build x64 CPU do release) | `.minecraft/dotopia/whisper/` (instalação manual) | `whisper-cli.exe` | — | Windows | DOCUMENTED; não testado no README:351 |
| **Servidor Red** (outro repositório) | Ponte HTTP (long poll) entre Dots remotos e o mod; contas; credenciais | Rust (Axum, Tokio, rusqlite/SQLite) | commit `4623409` do `Dot_No_Android` | `Desktop/Dot_No_Android/backend` (acessível localmente, lido só para documentar a ponte) | binário `red` | `dist/red` (Docker) | VPS atrás de proxy HTTPS (DOCUMENTED) | Em produção segundo README:340-343 |
| **Agente Dot** (externo) | Decide o que dizer e fazer; chama a API | **UNKNOWN** | UNKNOWN | **Não está em nenhum repositório acessível** | — | — | "terminal" do agente (DOCUMENTED em `docs/DOT_MINECRAFT.md:18-24`) | Implementação interna UNKNOWN |
| **App/Widget Android do Red** (outro repositório) | Mostra notícias do Red/Dot no celular | Kotlin, Compose, Glance | — | `Dot_No_Android/android` | — | APK | Android | Não relacionado ao Minecraft — VERIFIED (sem referência a Minecraft/Dotopia) |
| **Arte 3D Red/Dot** (outro repositório) | Personagens em three.js r128 → quadros WebP para o widget | HTML/JS (three.js) + Python | — | `Dot_No_Android/arte/dot3d`, `arte/red3d` | `index.html` | `quadros/*.webp` | Navegador | Referência visual; **não** usada pelo mod — VERIFIED |

> O diretório `Desktop/Redzin_No_Celular` é um clone anterior do `Dot_No_Android` (mesmo README, commit `93fddb7`), sem código Minecraft. Ignorado.

## 3. Estrutura comentada do repositório Dotopia (VERIFIED)

```
Dotopia/
├── .gitattributes              # gradlew em LF, *.bat em CRLF
├── .gitignore                  # ignora .gradle/, build/, run/, IDEs
├── README.md                   # 352 linhas: instalação, API, voz, ponte, validação manual
├── build.gradle                # plugin net.fabricmc.fabric-loom; deps: minecraft, loader, fabric-api, junit
├── settings.gradle             # repositórios Fabric Maven, Maven Central, Gradle Plugin Portal
├── gradle.properties           # minecraft_version=26.4, loader 0.20.1, loom 1.19.7, fabric_api 0.169.2+26.4, version 0.1.0
├── gradlew / gradlew.bat       # wrapper
├── gradle/wrapper/
│   ├── gradle-wrapper.jar
│   └── gradle-wrapper.properties   # Gradle 9.8.2
├── docs/
│   └── DOT_MINECRAFT.md        # Guia do agente (401 linhas): ciclo, eventos, ações, erros, ponte
├── tools/
│   └── dot-test.ps1            # Roteiro de teste E2E (smoke/echo/watch/stale)
└── src/
    ├── main/
    │   ├── java/dev/dotopia/
    │   │   ├── DotopiaClient.java  # 218 l. Entrypoint, ciclo de sessão, /dotopia, eventos Fabric
    │   │   ├── ApiServer.java      # 206 l. HttpServer do JDK em loopback, auth, rotas
    │   │   ├── Bridge.java         # 168 l. Ponte de saída com o servidor Red
    │   │   ├── Action.java         # 101 l. Ações (sealed interface + records) e validação
    │   │   ├── Actions.java        #  87 l. Fila limitada + idempotência por request_id + identidade do Dot
    │   │   ├── Session.java        #  84 l. Sessão, snapshot de posição, cursor lógico
    │   │   ├── EventLog.java       #  80 l. Buffer de eventos com IDs monotônicos e long poll
    │   │   ├── WorldOps.java       # 241 l. Execução no servidor integrado, limites, bloqueios, /command
    │   │   ├── Surroundings.java   # 235 l. Snapshot do entorno do jogador anexado a player.message
    │   │   ├── VoiceInput.java     # 214 l. Push-to-talk, Java Sound, whisper-cli
    │   │   ├── Speech.java         # 100 l. TTS via PowerShell + System.Speech
    │   │   └── Config.java         #  95 l. config/dotopia.json
    │   └── resources/
    │       ├── fabric.mod.json     # id dotopia, environment "client", entrypoint client
    │       ├── assets/dotopia/lang/en_us.json, pt_br.json   # só nomes da tecla/categoria
    │       └── dotopia/speak.ps1   # script TTS fixo
    └── test/java/dev/dotopia/
        └── CoreLogicTest.java      # 7 testes JUnit
```

**Não existem** no repositório (VERIFIED por listagem): `*.mixins.json`, `*.accesswidener`/`*.classtweaker`, modelos (`.json` de geometria, `.bbmodel`, `.geo.json`, `.obj`, `.glb`, `.gltf`), texturas (`.png`), shaders (`.vsh/.fsh/.glsl`), sons, CI (`.github/`), Dockerfile, OpenAPI.

## 4. Arquivos gerados e locais não versionados (VERIFIED, conteúdo sensível não lido)

| Caminho | O que é | Observação |
|---|---|---|
| `.gradle/` | Cache do Gradle/Loom do projeto | inclui `loom-cache/minecraftMaven/.../minecraft-merged-11758013b2-26.4.jar` |
| `build/libs/dotopia-0.1.0.jar` | Jar do mod (43 entradas, 79 021 bytes) | gerado 2026-12-09 10:02 -0300 |
| `build/test-results/test/TEST-dev.dotopia.CoreLogicTest.xml` | Resultado JUnit | 7 testes, 0 falhas |
| `run/` | Diretório do `runClient` | contém `run/config/dotopia.json` (**contém token — não lido nem copiado**), `logs/`, `saves/New World`, `options.txt`, `usercache.json` (dados de jogador — não copiados) |
| `~/.gradle/caches/fabric-loom/minecraftMaven/net/minecraft/minecraft-merged-deobf/26.4/` | Minecraft 26.4 com nomes oficiais | usado para `javap` (ver `evidence/`) |

## 5. Dependências declaradas (VERIFIED — `build.gradle`, `gradle.properties`)

| Escopo | Coordenada | Versão |
|---|---|---|
| plugin | `net.fabricmc.fabric-loom` | 1.19.7 |
| minecraft | `com.mojang:minecraft` | 26.4 |
| implementation | `net.fabricmc:fabric-loader` | 0.20.1 |
| implementation | `net.fabricmc.fabric-api:fabric-api` | 0.169.2+26.4 |
| testImplementation | `org.junit.jupiter:junit-jupiter` | 5.13.4 |
| testRuntimeOnly | `org.junit.platform:junit-platform-launcher` | (gerenciada pelo BOM do JUnit) |

Bibliotecas usadas transitivamente pelo código (fornecidas pelo Minecraft): Gson (`com.google.gson`), SLF4J, JOML (via API de render), Brigadier (via `Commands`). JDK: `com.sun.net.httpserver`, `java.net.http.HttpClient`, `javax.sound.sampled`. **VERIFIED** pelos imports.

Nenhuma dependência opcional, de renderização ou animação (GeckoLib, Iris, Sodium, etc.). **VERIFIED**.

## 6. Repositório relacionado acessível: `Dot_No_Android` (VERIFIED, somente leitura)

| Campo | Valor |
|---|---|
| Caminho | `Desktop/Dot_No_Android` |
| Branch / SHA | `main` / `4623409e3794e77c0f8a6d4e27feaf6e25def3e5` (merge do PR "ponte-minecraft") |
| Working tree | 1 arquivo não versionado preexistente (`red-ponte.tgz`) — **não tocado** |
| Partes relevantes ao Dotopia | `backend/src/ponte.rs` (túnel), `backend/migrations/0003_ponte.sql`, `backend/src/main.rs:137-144` (rotas), `docs/OPERACAO.md:103-124`, `docs/DECISOES.md` item 23 |
| Partes relevantes ao avatar | `arte/dot3d/index.html` (Dot procedural em three.js: elipsoides, olhos ovais, fones, touca; materiais `MeshStandardMaterial`, pelo por shader), `arte/dot3d/previa.html` (acabamentos Pelúcia, Veludo, Liso) |

## 7. Serviços externos

| Serviço | Uso | Acesso nesta análise |
|---|---|---|
| Servidor Red em produção (VPS, HTTPS) | Ponte para Dots remotos | **Não contatado** (proibido). Endereço não registrado aqui. |
| Agente Dot | Consumidor da API | UNKNOWN — repositório/serviço não acessível |
| whisper.cpp releases / HuggingFace | Download manual de binário e modelo | Não contatado |
| Fabric Maven / Maven Central | Resolução de dependências do build | Não contatado (cache local usado) |

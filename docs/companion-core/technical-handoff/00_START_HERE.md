# DOTOPIA — Companion Core · Technical Handoff

> **Comece por aqui.** Pacote de transferência de conhecimento do Companion Core (mod Dotopia) para a integração do Modular Avatar Engine.
> Commit de referência: `f0c7447235e3f7e09898547c2f5ebdcd6bbe16e1` (branch `main`, repositório `Dotopia`), working tree limpo no início da análise.
> Data da análise: 2026-12-10. Escopo: somente leitura do código; nenhuma alteração de código, configuração, dependência, branch ou infraestrutura.

## Legenda de classificação usada em todos os documentos

| Tag | Significado |
|---|---|
| **VERIFIED** | Confirmado diretamente no código, no bytecode das dependências (`javap`) ou por evidência executada/registrada. |
| **DOCUMENTED** | Encontrado na documentação do projeto (README, docs), sem verificação completa da implementação. |
| **INFERRED** | Interpretação fundamentada do código; não testada. |
| **PROPOSED** | Recomendação técnica, ainda não implementada. |
| **UNKNOWN** | Informação indisponível; o documento diz que fonte a confirmaria. |
| **NOT IMPLEMENTED** | Funcionalidade inexistente ou incompleta. |

## Resumo executivo (1 minuto)

1. **O Dotopia é um mod Fabric client-only para Minecraft Java 26.4** (Fabric Loader 0.20.1, Fabric API 0.169.2+26.4, Loom 1.19.7 sem remapeamento/nomes oficiais Mojang, Java 25, Gradle 9.8.2). **VERIFIED** — `gradle.properties`, `build.gradle`, `fabric.mod.json`.
2. **Ele não contém inteligência artificial.** O mod é uma *ponte de I/O*: expõe uma API REST local (`127.0.0.1:8765`, Bearer token) com três rotas — `GET /v1/session`, `GET /v1/events` (long poll), `POST /v1/actions` — para um **agente externo, o "Dot"**, que decide tudo. **VERIFIED** — `ApiServer.java:75-89`; README:8-9 ("MCP, conta do Dot, modelos de linguagem e nuvem ficam fora desta entrega").
3. **O companion hoje não tem corpo.** Não há entidade, renderer, modelo, textura, shader nem animação. O Dot é uma **identidade lógica** (`Actions.Dot(id, name)`) com um **cursor invisível** (`Session.cursor*`). **VERIFIED** — README:6, `docs/DOT_MINECRAFT.md:7`, ausência de qualquer registro de `EntityType`/renderer no código.
4. **Funcionalidades reais:** chat por `/dotopia <msg>` (inclusive visitantes LAN sem o mod), push-to-talk (tecla V → Java Sound → `whisper-cli` local), TTS Windows (`System.Speech` via PowerShell), seis ações (`inspect`, `move`, `place_block`, `break_block`, `say`, `command`), percepção do entorno a cada mensagem (`Surroundings`), idempotência por `request_id`, sessões por entrada no mundo, ponte de saída opcional com o servidor **Red** (Rust/Axum, outro repositório) para Dots remotos e vários Dots no mesmo mundo. **VERIFIED**.
5. **Para a integração visual, o ponto crítico é que tudo precisa ser criado do zero:** o Minecraft 26.4 oferece um pipeline extract/submit (`EntityRenderer.extractRenderState` → `submit(..., SubmitNodeCollector, ...)`), geometria arbitrária por frame (`submitCustomGeometry` + `VertexConsumer`), `RenderPipeline` com shaders GLSL próprios e *depth bias*, e backends **OpenGL e Vulkan**. **Não existe** suporte a glTF/GLB, morph targets ou animação esquelética — nem no Minecraft nem nas dependências. **VERIFIED** via `javap` no jar `minecraft-merged-deobf-26.4.jar` e no `fabric-rendering-v1`.
6. **Restrição arquitetural mais importante:** o mod é client-only e o recurso "visitante LAN conversa com o Dot sem instalar o mod" (README:114-115) depende de não haver conteúdo registrado no servidor. Registrar uma `EntityType` customizada tende a quebrar esse recurso. **Recomendação PROPOSED:** renderizar o avatar como **representação virtual client-side** (sem entidade), alimentada pelo estado já existente (`Session`, `EventLog`), via evento de render da Fabric API.

## Estado atual em uma tabela

| Área | Estado |
|---|---|
| Build / versão | `0.1.0`, jar `build/libs/dotopia-0.1.0.jar` (79 021 bytes, 2026-12-09) — VERIFIED |
| Testes unitários | 7/7 passaram na última execução registrada (2026-12-09T13:02Z, `build/test-results`). Não foi possível reexecutar neste ambiente (JVM sem loopback) — VERIFIED/limitação |
| Teste manual E2E | `tools/dot-test.ps1 smoke` 17/17 documentado em 08/12/2026 — DOCUMENTED |
| Renderização do companion | NOT IMPLEMENTED |
| Animação / emoções | NOT IMPLEMENTED |
| Customização de aparência | NOT IMPLEMENTED |
| IA / LLM no repositório | NOT IMPLEMENTED (agente externo; implementação UNKNOWN) |
| Multiplayer | Somente mundo single-player do host aberto para LAN; servidor dedicado não suportado — VERIFIED |
| Mobile | Nenhum mecanismo de Minecraft no celular. "Mobile" no ecossistema = o **agente** rodando fora do PC e chegando ao jogo pela ponte do Red — VERIFIED |

## Ordem de leitura recomendada

| # | Documento | Para quê |
|---|---|---|
| 1 | `00_START_HERE.md` | Este resumo |
| 2 | `19_CONTEXT_FOR_AI.md` | Contexto autossuficiente para Claude Code / ChatGPT |
| 3 | `09_RENDERER_DEEP_DIVE.md` | **Prioridade máxima:** o que existe e o que o Minecraft 26.4 oferece para render |
| 4 | `10_AVATAR_AND_ANIMATION_INTEGRATION.md` | Compatibilidade com GLB, rig, morphs, shaders, animações |
| 5 | `15_INTEGRATION_QUESTIONS_Q1_Q14.md` | Respostas Q1–Q14 |
| 6 | `16_INTEGRATION_ROADMAP.md` | Plano incremental e PoC mínimo |
| 7 | `18_SOURCE_CODE_MAP.md` | Mapa de arquivos e *reading order* do código |
| 8 | `04_MINECRAFT_MOD_INTERNALS.md` | Ciclo de vida, threads, sessão |
| 9 | `03_SYSTEM_ARCHITECTURE.md` | Diagramas Mermaid |
| 10 | `05`, `06`, `07`, `08` | Funcionalidades, agente, contratos, identidade/segurança |
| 11 | `11`, `12`, `13`, `14` | Estado/customização, plataformas, setup, regressão |
| 12 | `17_RISKS_AND_OPEN_DECISIONS.md` | Riscos e decisões pendentes |
| 13 | `01`, `02`, `20`, `21`, `22` | Inventário, stack, manifestos, contrato JSON, relatório final |

## Conteúdo complementar

| Pasta | Conteúdo |
|---|---|
| `diagrams/` | Os 7 diagramas Mermaid de `03_SYSTEM_ARCHITECTURE.md` em arquivos `.mmd` separados |
| `contracts/` | OpenAPI 3.1 sanitizado da API local do mod e do subconjunto observado da ponte do Red |
| `schemas/` | JSON Schemas de ações, eventos e de uma configuração de aparência **PROPOSED** |
| `examples/` | Config de exemplo sanitizada e payloads de uma interação completa (fictícios) |
| `evidence/` | Superfície de API de render do MC 26.4 (`javap`), resultado JUnit, trechos sanitizados de log |
| `SHA256SUMS.txt` | Hash SHA-256 de todos os arquivos do pacote |

## Glossário curto (evita confusões de nome)

- **Dot** — duas coisas no código: (a) o **agente externo** que chama a API; (b) o **nome do companion** no chat (`[Dot]`, `[Dot de <conta>]`). Cada Dot tem um `id` (`local`, `principal` ou `cta_…`).
- **Red** — também duas coisas: (a) o companion do Felipe citado no briefing; (b) o **servidor Red** (binário Rust `red`, repositório `Dot_No_Android`) que hospeda a *ponte*.
- **Ponte** — túnel HTTP de saída do mod até o servidor Red (`Bridge.java`).
- **Sessão** — uma entrada num mundo single-player; novo `session_id` a cada entrada (`Session.java`).
- **Cursor** — posição lógica invisível do Dot usada por `inspect`/`move` (`Session.cursorX/Y/Z`).
- **Host** — quem hospeda o mundo (dono do PC com o mod); visitantes entram por "Abrir para LAN".

DOTOPIA — Every companion is unique.

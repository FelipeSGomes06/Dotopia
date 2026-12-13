# Integration 01 — progresso (retomada)

- **Repositório:** https://github.com/FelipeSGomes06/Dotopia
- **Commit original (main):** `f0c7447235e3f7e09898547c2f5ebdcd6bbe16e1` (conferido com `git ls-remote` em 2026-12-12)
- **Branch:** `feature/avatar-runtime-integration` (local; **sem push**)
- **Clone de trabalho (exemplo local do Breno):** `C:\dev\Dotopia`. Workspace de assets original preservado em
  `<pasta local>\dotopia\dotopia-assets` (fora deste repositório).
- **Atualizado:** 2026-12-12

## Tarefas
| # | Tarefa | Estado |
|---|---|---|
| 1 | Preflight: workspace, remoto, Java, disco, handoff do Felipe | feito |
| 2 | Clone limpo, branch, baseline `test` + `build` | feito (7/7, build OK) |
| 3 | Importar Avatar Engine para `avatar-engine/` | feito (`d7ee290`) |
| 4 | CLAUDE.md compartilhado + reconciliação do `avatar-engine/CLAUDE.md` | feito |
| 5 | Loader GLB, composição, recursos no jar, testes | feito (`4d9806f`) |
| 6 | Renderer no cliente + ciclo de vida | feito (`4d9806f`) |
| 7 | `runClient`: Vulkan, OpenGL, falha de asset, avatar desligado, smoke da API | feito |
| 8 | Relatório + commit de docs | feito (último commit da branch) |

## Commits locais
1. `d7ee290` Importa o Avatar Engine em avatar-engine/
2. `4d9806f` Adiciona o Avatar Runtime: GLB, composição e render no cliente
3. (último) Documenta a Integration 01: relatório, progresso, handoff do Core e reconciliações

## Build e testes (resultado real)
- Baseline (código original, JDK Temurin 25.0.5.1+2): `gradlew test` OK — CoreLogicTest 7/7; `gradlew build` OK.
- Depois da integração: `gradlew build` OK — 23/23 (CoreLogicTest 7, GlbLoadingTest 8, AvatarCatalogTest 4,
  AvatarLifecycleTest 4). Jar 5,0 MiB com 66 GLB + contratos/catálogo/materiais/texturas.
- `runClient` (mundo descartável `run/saves/dotopia-teste`): ver relatório §7.

## Bloqueios atuais
Nenhum. Pendências de decisão no relatório §8/§10 (Git LFS para `.blend`, escala Q7, push/PR).

## Próximo passo
Aguardar revisão do Breno/ChatGPT. Push e PR só com autorização explícita.
Para reproduzir: `JAVA_HOME` = JDK 25 → `.\gradlew.bat build` → `.\gradlew.bat runClient --args="--quickPlaySingleplayer dotopia-teste"`
(o mundo precisa existir em `run\saves\`; na primeira vez, crie pelo menu).

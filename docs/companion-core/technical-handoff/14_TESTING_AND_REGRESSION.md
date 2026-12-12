# 14 — Testes e matriz de regressão

## 1. Testes existentes

| Tipo | Existe? | Onde | Observação |
|---|---|---|---|
| Unitários | **Sim (7)** | `src/test/java/dev/dotopia/CoreLogicTest.java` | Cobrem só classes sem Minecraft |
| Integração (com Minecraft) | Não automatizados | — | — |
| End-to-end | **Manual/scriptado** | `tools/dot-test.ps1` (`smoke` 17 checks, `echo`, `watch`, `stale`) | Exige jogo aberto |
| Rede/ponte | Manual | `dot-test.ps1 smoke -Base <red>/api/editor/minecraft -Token <editor>` | 17/17 com Red local (README:336-339) |
| Comandos (`command`) | Unitário só do parsing | `parsesAndValidatesActions` | Execução não testada automaticamente |
| IA | Não aplicável (sem IA no repo) | — | `echo` simula um agente |
| Gráficos | Não (não há gráficos) | — | — |
| Multiplayer | Parcial manual | README:344-349 (dois Dots); LAN com segundo jogador real **não testado** | |
| Mobile | Não aplicável | — | |
| Coverage | Não configurado | — | |
| CI | **Não existe** | — | |
| Mocking | Não há framework; o núcleo foi desenhado sem tipos do Minecraft para testar sem mocks | `Actions.java:11` | |

### Testes unitários (VERIFIED — nomes e asserções)

| Teste | Verifica |
|---|---|
| `eventsAreOrderedAndWindowed` | IDs monotônicos, janela do buffer, `Gone` com `oldest/latest`, cursor de outra instância |
| `longPollWakesOnPublishAndTimesOut` | timeout de ~100 ms e despertar por `publish` |
| `parsesAndValidatesActions` | coerção/limites de todas as ações, prefixo `minecraft:`, limpeza de texto, `/` em comandos, tamanhos |
| `requestIdIsIdempotentPerSession` | 202 repetido sem duplicar, 409 conflito, 409 sessão velha/inativa |
| `twoDotsHaveSeparateRequestIds` | espaço de `request_id` por Dot, decodificação de nome, fallback de id inválido |
| `fullQueueIsRejectedWithoutRemembering` | 429 não memoriza o `request_id` |
| `cleansWhisperMarkers` | limpeza de `[BLANK_AUDIO]` etc. |

### Resultados reais

| Execução | Resultado | Fonte |
|---|---|---|
| Última execução registrada no disco | **7 testes, 0 falhas, 0 erros, 0 skipped**, 0,197 s, `2026-12-09T13:02:30Z` | `build/test-results/test/TEST-dev.dotopia.CoreLogicTest.xml` (cópia sanitizada em `evidence/junit-CoreLogicTest-2026-12-09.md`) |
| Tentativa nesta análise (`gradlew test --offline`, JDK 25) | **Não executou**: `java.io.IOException: Unable to establish loopback connection` ao iniciar o daemon do Gradle | Limitação do ambiente de análise, não do projeto |
| E2E `smoke` | 17/17 (08/12/2026); pela ponte local 17/17; Dot do amigo 16/17 (falha explicada por `out_of_range`) | README:322-349 (DOCUMENTED) |

## 2. Lacunas de teste relevantes para a integração

- `WorldOps`, `Surroundings`, `DotopiaClient` (ciclo de sessão), `ApiServer` (HTTP real), `Bridge`, `Speech`, `VoiceInput` (captura) não têm testes automatizados.
- Nenhum teste de desempenho/FPS.
- Nenhum teste em backend OpenGL documentado (só Vulkan observado no log).

## 3. Matriz de regressão para a integração visual

Executar **antes** (baseline) e **depois** de cada etapa do roadmap. "Como" referencia procedimentos existentes.

| # | Área | Cenário | Como verificar | Esperado |
|---|---|---|---|---|
| R1 | Build | `gradlew build` | terminal | sucesso, 7/7 testes |
| R2 | Inicialização | Abrir jogo | log | `Dotopia API em ...`; sem exceções do avatar |
| R3 | Sessão | Entrar no mundo | `dot-test.ps1 watch` | `world.opened` com posição real |
| R4 | Sessão | Sair/voltar | `watch` + `stale -OldSession` | `world.closed`; nova sessão; 409 com a antiga |
| R5 | Chat | `/dotopia olá` (host) | chat + `watch` | `player.message` com `surroundings`; linha cinza para todos |
| R6 | Chat LAN | visitante sem mod usa `/dotopia` | 2º cliente vanilla | funciona igual (**crítico** para decisão entidade vs virtual) |
| R7 | Voz | segurar V (com whisper) | HUD + `watch` | "Gravando", "Transcrevendo", `player.message source=voice` |
| R8 | Voz cancelada | sair do mundo gravando | log | resultado descartado, temporários apagados |
| R9 | `say` + TTS | `dot-test.ps1 smoke` | chat + áudio | `[Dot] ...`, `tts=queued` |
| R10 | `inspect`/`move` | smoke | resultados | cursor atualizado |
| R11 | Construção | smoke place/break ouro | mundo | bloco aparece e some |
| R12 | Proteções | smoke negativos | resultados | `out_of_range`, `out_of_world_height`, 400s, 410 |
| R13 | Idempotência | smoke repetição/conflito | HTTP | 202 sem duplicar; 409 |
| R14 | `command` | `{"command":"time set day"}` | chat + resultado | `[Dot] /time set day`; `ok:true` |
| R15 | Pausa | Esc + ação | HTTP | 202 `paused:true`; executa ao voltar |
| R16 | Ponte | `ponte.url` local de teste | log + smoke via `-Base` | `Ponte conectada`; 17/17 |
| R17 | Vários Dots | dois Dots | chat | `[Dot]` e `[Dot de X]` com `request_id` separados |
| R18 | Dimensão | ir ao Nether | `inspect` | cursor acompanha o host |
| R19 | Encerramento | fechar jogo | log/processos | sem threads/processos órfãos; `world.closed client_stopping` |
| R20 | Avatar — visual | aparece ao entrar, some ao sair | visual | sem flicker; some em `world.closed` |
| R21 | Avatar — desempenho | cenário fixo | ver `10_` §9 | dentro do limite combinado |
| R22 | Avatar — backends | OpenGL e Vulkan | visual + log | idêntico nos dois |
| R23 | Avatar — luz | caverna, noite, água, Nether | visual | segue lightmap e fog |
| R24 | Avatar — 1ª/3ª pessoa | F5 | visual | não bloqueia a câmera |
| R25 | Avatar — falha de asset | GLB ausente/corrompido | log | fallback/sem avatar; jogo e API seguem |

Identidade, persistência e resumos: não há persistência além da config (R2) e não há resumos (NOT IMPLEMENTED). Mobile: não aplicável.

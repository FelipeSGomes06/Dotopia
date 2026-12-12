# 17 — Riscos, limitações, dívida técnica e decisões abertas

> O projeto é um protótipo funcional e bem delimitado; as limitações abaixo são, em sua maioria, escolhas conscientes de escopo (várias marcadas no próprio código como `shortcut`). Nenhuma foi corrigida nesta análise.

## 1. TODO / FIXME / workarounds no código

Busca por `TODO|FIXME|XXX|HACK`: **nenhuma ocorrência**. Marcadores encontrados:

| Marcador | Local | Conteúdo |
|---|---|---|
| `shortcut:` | `Session.java:34` | só os últimos 1024 `request_id` são deduplicados |
| comentário de workaround | `DotopiaClient.java:118-121` | sessão "pendente" porque o JOIN do cliente chega antes da posição real |
| comentário | `DotopiaClient.java:20` | comandos 26.x exigem `StringArgument` em vez de tipos Brigadier puros |

## 2. Riscos para a integração visual

Severidade/probabilidade: A = alta, M = média, B = baixa.

| ID | Risco | Sev. | Prob. | Impacto | Evidência | Mitigação | Decide |
|---|---|---|---|---|---|---|---|
| R-01 | Registrar `EntityType` quebra visitantes LAN sem mod | A | M | Perda de recurso documentado | `fabric.mod.json:9`, README:114-115 (INFERRED) | Avatar virtual client-side; testar R6 antes de qualquer entidade | Felipe |
| R-02 | Shaders próprios falham em um dos backends (Vulkan "Experimental") | A | M | Avatar invisível/incorreto | `PreferredGraphicsApi`, lang `options.graphicsApi.*` | Testar os dois desde o PoC; modo básico | Breno |
| R-03 | Shaderpacks/mods gráficos (Iris/Sodium) incompatíveis | M | U | Avatar quebra para parte do público | ausência no projeto | Definir requisito (Q4); fallback | Felipe |
| R-04 | Ausência de suporte glTF/morph | M | Certa | Esforço de implementação | Q5 | Loader mínimo + validador no pipeline | Breno |
| R-05 | Z-fighting dos olhos (folga 0,6 mm) | M | M | Artefatos faciais | Q11 | Depth bias, folga maior, LOD | Breno |
| R-06 | Cintilação facial sem AA em < 64 px | M | A | Expressões ilegíveis à distância | Q14 | Traços ≥ 2 px, LOD facial | Breno |
| R-07 | Custo de CPU por frame (morphs, fur shells, vários avatares) | M | M | Queda de FPS | não medido | Medir (`10_` §9); LOD; fur opcional | Breno/Felipe |
| R-08 | Faltam eventos de "fim de fala", "gravando", "aceito" | B | Certa | Animações imprecisas | `Speech.speak`, `VoiceInput`, `Actions.submit` | Heurísticas → eventos pequenos depois | Felipe |
| R-09 | Acoplamento por estáticos em `DotopiaClient` | B | M | Avatar dependente de campos package-private | `DotopiaClient.java:41-46` | Ler somente; não mutar | — |
| R-10 | Um único cursor para todos os Dots | B | A | Avatar de cada Dot não tem posição lógica própria | `Session.cursor*` | Posição visual própria por Dot | Felipe |
| R-11 | Mudança de dimensão/pausa/morte sem eventos específicos | B | M | Avatar pode ficar no lugar errado | `WorldOps.java:55-60` | Derivar da posição do `LocalPlayer` no cliente | — |
| R-12 | APIs de render 26.x mudam com frequência | M | M | Retrabalho em upgrades | histórico Mojang | Isolar em `dev.dotopia.avatar` | — |

## 3. Limitações e dívidas do núcleo (não bloqueiam o avatar)

| ID | Item | Sev. | Evidência | Mitigação proposta |
|---|---|---|---|---|
| L-01 | `command` com GAMEMASTER contorna raio/negação | A (segurança) | `WorldOps.command:145-148`, `docs/DOT_MINECRAFT.md:203-204` | Allowlist/confirmação do host |
| L-02 | Tokens em texto puro na config | M | `Config.load` | DPAPI ou documentação |
| L-03 | TTS e voz só Windows | M | `Speech.java:35`, `.exe` padrão | Abstração por plataforma |
| L-04 | Sem evento de fim de fala; sem cancelamento de fala | B | `Speech.speak` | Callback |
| L-05 | `Bridge.handle`: `p.get("id").getAsLong()` fora do `try` → pedido malformado gera exceção na worker sem resposta | B | `Bridge.java:117` | Mover para o `try` |
| L-06 | `WorldOps.inspect` lê `Minecraft.getInstance().isPaused()` a partir do server thread | B | `WorldOps.java:203` | Usar `snapshot.paused` |
| L-07 | `Surroundings` faz ~4 900 leituras de bloco + 6 400 heightmaps por mensagem no server thread | B | `Surroundings.java:121-214` | Medir; cache curto se necessário |
| L-08 | Morte do host não tratada explicitamente | B | ausência | Documentar comportamento |
| L-09 | Sem CI; testes só do núcleo | M | ausência de `.github` | CI com `gradlew build` |
| L-10 | Headers `X-Dotopia-Dot-*` confiados | B | `ApiServer.java:175` | Só aceitar da `Bridge` |
| L-11 | Captura de microfone/whisper nunca testada de ponta a ponta | M | README:351 | Testar antes de animar "listening" |
| L-12 | Doc diz `reason` só `disconnect/client_stopping`; código emite `replaced` também | B | `DotopiaClient.java:105` vs README:177 | Atualizar doc |
| L-13 | Ponte/Red: estado em memória — reinício derruba pedidos em curso | B | `ponte.rs:11` | Aceito por design |

## 4. Decisões arquiteturais abertas

| # | Decisão | Opções | Recomendação | Responsável |
|---|---|---|---|---|
| D-1 | Avatar virtual ou entidade registrada | virtual / entidade / híbrido | Virtual (PoC e v1) | Felipe |
| D-2 | Quem vê o avatar | só host / host + visitantes com mod / todos | Só host no v1 | Felipe |
| D-3 | Número de avatares simultâneos | 1 / 4 / N | Projetar para 4 | Felipe |
| D-4 | Tamanho e posição do companion | escala, hover, offset | escala 0,6–0,8, ombro do host | Felipe/Breno |
| D-5 | Compatibilidade com shaderpacks | exigida / best-effort / não | best-effort + modo básico | Felipe |
| D-6 | Onde fica a aparência | config local / arquivo por Dot / Red | arquivo por `dot.id` → Red depois | Felipe |
| D-7 | Loader GLB próprio vs biblioteca | próprio / terceiros | próprio, subconjunto restrito | Breno |
| D-8 | Composição dinâmica vs pré-composta | dinâmica / pré | dinâmica com cache | Breno |
| D-9 | Fur shells no runtime | sim / não / LOD | opcional, desligado por padrão | Breno |
| D-10 | Novos eventos no núcleo (fala, gravação, aceitação) | adicionar / heurística | heurística primeiro | Felipe |
| D-11 | Interface de customização | tela / comando / Red / app | aberto | Felipe |

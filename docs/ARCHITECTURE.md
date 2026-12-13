# DOTOPIA — Arquitetura

Documento canônico da arquitetura do mod. Vale para pessoas e agentes de IA. Descreve o código da branch
`feature/avatar-runtime-integration` em 2026-12-12 (V1, feature freeze). Quando o código e este documento
divergirem, o código prevalece e este documento deve ser corrigido no mesmo conjunto de commits.

Os módulos abaixo são **responsabilidades técnicas**, não divisões de propriedade: Breno e Felipe podem contribuir
em qualquer área.

## 1. Visão geral

DOTOPIA é um mod Fabric para Minecraft Java 26.4. Ele tem duas partes que funcionam no mesmo JAR.
- **Companion inteligente (Dot).** Um agente externo conversa com o jogador e age no mundo por uma API local.
- **Avatar 3D modular.** Mostra o companion no jogo.

Também traz conteúdo próprio de gameplay (Dotium) e sincroniza a aparência dos companions numa LAN.

```
 agente externo ──HTTP 127.0.0.1──▶ Companion Core ──CompanionActivity──▶ Avatar Runtime ──▶ render do cliente
 serviço Red ◀──ponte HTTPS (saída)── Companion Core                            ▲
                                                                                 │ lê (somente leitura)
 Avatar Engine (Blender, fora do jogo) ──export──▶ avatar-engine/exports/release-v1-rc/ (assets canônicos)

 servidor do mundo (integrado/LAN) ◀──DotSync (aparência + escala)──▶ clientes ──▶ RemoteDots
```

## 2. Módulos e fronteiras

| Módulo | Onde | Responsável por | Não faz |
|---|---|---|---|
| **Companion Core** | `src/main/java/dev/dotopia/`: `DotopiaClient`, `ApiServer`, `Session`, `EventLog`, `Action(s)`, `WorldOps`, `Surroundings`, `VoiceInput`, `Speech`, `Bridge`, `Config` | API REST local com token, sessões, eventos, fila e idempotência de ações, percepção, chat `/dotopia`, voz (whisper.cpp), TTS (Windows), ponte com o serviço Red | Nada visual além de chat e overlay; não conhece o avatar |
| **Fronteira Core → avatar** | `CompanionActivity` | Fila limitada e somente leitura de sinais (sessão, mensagem, fala, ação), sem texto de conversa | Não recebe nada de volta |
| **Avatar Engine** | `avatar-engine/` | Geometria procedural, materiais, rig, morphs, catálogo, contratos, export GLB, release V1 | Código de Minecraft; não depende do runtime |
| **Assets do avatar** | `avatar-engine/exports/release-v1-rc/` | Fonte única dos assets de runtime (GLB, catálogo, contratos, texturas), byte-exata, com `RELEASE_MANIFEST.json` | Nunca editar à mão; nova release = novo diretório |
| **Avatar Runtime** | `dev.dotopia.avatar` (`asset/`, `model/`, `animation/`, `activity/`, `render/`, `AvatarClient`, `AvatarFollower`, `AvatarLifecycle`) | Ler a release do JAR, compor corpo, rosto e acessório, animar, olhar, seguir o jogador, desenhar | Alterar contratos do Core; lógica de servidor |
| **Customization** | `dev.dotopia.avatar`: `AppearanceScreen`, `AppearanceEditor`, `EditorLayout`, `AvatarPreview`, `PreviewMotion`, `AvatarSettings` | Editor (tecla **B**), preview 3D interativo, persistência em `config/dotopia-avatar.json` | Criar opções fora do catálogo V1 |
| **Multiplayer Synchronization** | `DotSync` (código comum), `avatar/RemoteDots` (cliente) | Compartilhar aparência e escala de cada companion pelo servidor do mundo; desenhar os Dots dos outros jogadores em repouso | Sincronizar fala, expressões ou ações remotas |
| **Gameplay e Dotium** | `Dotopia` (entrypoint `main`), `DotOreBlock`, `DotiumSword`, `DotiumLantern`; `src/main/resources/data/dotopia/` | Registro de bloco, itens, sons, partículas, receitas, geração de minério, mecânica de carga e pulso da espada, estado do lampião | Renderização |
| **Renderização, shaders e efeitos** | Avatar: `avatar/render/`, `assets/dotopia/shaders/core/avatar.*`. Dotium: `DotiumInHand`, `DotiumGrip`, `DotiumParticles`, `SwordModel`, `LanternModel`, `TotemModel`, `LanternLight`, `mixin/Terrain*`, `assets/dotopia/shaders/include/lantern*.glsl` | Modelos animados em mão, partículas, luz do lampião no terreno, matcap do avatar | Mudar estado de jogo |
| **Testes** | `src/test/java/` (JUnit, roda no `build`); `tools/dot-test.ps1`; `tools/dot-ore-test/`, `tools/two-dots-test/` (testes de cliente opt-in) | Lógica determinística; smoke da API; cenas de cliente reais | Entrar no JAR |
| **Ferramentas** | `tools/` (geradores de texturas, sons e modelos; scripts de laboratório); `avatar-engine/scripts/` | Regenerar assets a partir da fonte | Rodar no jogo |
| **Documentação** | `README.md`, `docs/`, `docs/guides/`, `docs/integration/`, `docs/companion-core/`, `avatar-engine/docs/` | Ver [§6](#6-mapa-da-documentação) | — |

### Regras de dependência
- O Avatar Runtime **lê** a release do Engine. O Engine nunca depende do Runtime.
- O Core não depende do Runtime. O Runtime consome o Core só por `CompanionActivity`.
- O código de gameplay (`DotiumSword`, `DotiumLantern`, `DotOreBlock`) não chama classes de render. O render lê o
  estado do item, como `CUSTOM_MODEL_DATA`.
- `DotSync` é código comum: sem classes de cliente. `RemoteDots` só existe no cliente.

## 3. Ciclo de vida e threads

| Fluxo | Thread | Observação |
|---|---|---|
| API HTTP do Core | Threads do `HttpServer` | Ações entram numa fila; o tick do cliente executa até `actions_per_tick` |
| Carga do avatar (GLB, catálogo) | Worker (`CompletableFuture`) | Troca do modelo pronto na thread do cliente; nada de I/O por frame |
| Comportamento e animação | Thread do cliente (tick e render) | Dados de modelo imutáveis depois da carga |
| `DotSync` no servidor | Thread do servidor | Valida formato e escala; repassa aos clientes com o mod |
| `RemoteDots` | Thread do cliente | Cache de modelos limitado a 32 e limpo ao sair do mundo |
| Voz e TTS | Processos externos com timeout | Arquivos temporários apagados sempre |

Falhas do avatar desligam **só o avatar**, com log; o jogo e o Core continuam.

## 4. Ambiente e multiplayer

- O `fabric.mod.json` declara `"environment": "client"`. O mod roda no cliente e no **servidor integrado**
  (single-player e "Abrir para LAN").
- **Servidor dedicado não é suportado:** o mod não carrega em servidor dedicado.
- O mod registra bloco e itens (Dotium). Por isso, numa LAN, os participantes precisam do mesmo mod. A entrada sem
  o mod não foi verificada.
- Sincronizado entre jogadores: aparência (corpo, cor, olhos, material, acessório) e escala. Os Dots remotos seguem
  o dono e ficam em repouso.
- Não sincronizado: fala, estados de atividade, expressões e reações dos Dots remotos. Também não sincroniza nada do
  Core: o Core e a API ficam no PC de quem hospeda.

## 5. Onde implementar funcionalidades futuras

| Tipo de mudança | Lugar | Cuidados |
|---|---|---|
| Endpoint, ação ou evento da API | Core (`ApiServer`, `Actions`, `WorldOps`, `EventLog`) + `docs/DOT_MINECRAFT.md` + OpenAPI em `docs/companion-core/technical-handoff/contracts/` | Não quebrar contratos existentes; testes em `CoreLogicTest` |
| Novo sinal para o avatar | `CompanionActivity` (uma linha de publicação no Core) | Sem texto de conversa |
| Corpo, olho, acessório, cor | `avatar-engine/` → nova release → catálogo | Feature freeze da V1: só com aprovação |
| Comportamento, animação, olhar | `avatar/animation/`, `avatar/activity/` | Testes JUnit determinísticos |
| Tela de customização | `AppearanceScreen`, `AppearanceEditor`, `EditorLayout` | Opções sempre vindas do catálogo |
| Sincronização em LAN | `DotSync` (validação no servidor) + `RemoteDots` | Validar tudo que vem de outro cliente; limitar tamanho e quantidade |
| Novo item ou bloco | Registro em `Dotopia` (ou classe própria chamada dali); dados em `src/main/resources/data/dotopia/`; visual em `assets/dotopia/` | Lógica separada do render; traduções em `pt_br` e `en_us` |
| Efeito visual de item | Classes de render do Dotium, partículas em `DotiumParticles` | Não ligar partículas da mão a coordenadas fixas do mundo |
| Shader de terreno | `mixin/Terrain*`, `shaders/include/` | Afeta todo o terreno; testar Vulkan e OpenGL |

Código novo de gameplay pode ganhar um subpacote próprio (por exemplo `dev.dotopia.dotium`) quando crescer. A
mudança precisa ser registrada em [REPOSITORY_MIGRATION.md](REPOSITORY_MIGRATION.md). **Proposta:** as classes
existentes continuam onde estão até uma decisão.

## 6. Mapa da documentação

| Assunto | Documento canônico |
|---|---|
| Instruções para agentes | [`../CLAUDE.md`](../CLAUDE.md), [`../AGENTS.md`](../AGENTS.md) |
| Contribuição, padrões, commits, revisão | [`CONTRIBUTING.md`](CONTRIBUTING.md) |
| Mudanças estruturais e atualização de workspaces | [`REPOSITORY_MIGRATION.md`](REPOSITORY_MIGRATION.md) |
| Guias de jogador | [`guides/`](guides/) |
| API para agentes externos | [`DOT_MINECRAFT.md`](DOT_MINECRAFT.md) |
| Handoff técnico do Core | [`companion-core/technical-handoff/`](companion-core/technical-handoff/) |
| Avatar Engine e contratos de assets | [`../avatar-engine/CLAUDE.md`](../avatar-engine/CLAUDE.md), `../avatar-engine/docs/` |
| Dotium (detalhes de implementação) | [`dotium/DOT_ORE.md`](dotium/DOT_ORE.md), [`dotium/LAMPIAO.md`](dotium/LAMPIAO.md), [`dotium/TESTES_ITENS.md`](dotium/TESTES_ITENS.md) |
| Histórico das integrações | [`integration/`](integration/) |

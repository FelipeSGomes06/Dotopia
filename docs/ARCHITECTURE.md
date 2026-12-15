# DOTOPIA — Arquitetura

Documento canônico da arquitetura do mod. Vale para pessoas e agentes de IA. Descreve a V1 consolidada na `main` após o merge do PR #1 (base `910543a`). Quando o código e este documento
divergirem, o código prevalece e este documento deve ser corrigido no mesmo conjunto de commits.

Os módulos abaixo são **responsabilidades técnicas**, não divisões de propriedade: Breno e Felipe podem contribuir
em qualquer área.

## 1. Visão geral

DOTOPIA é um mod Fabric para Minecraft Java 26.4. Ele tem duas partes que funcionam no mesmo JAR.
- **Companion inteligente (Dot).** Um agente externo conversa com o jogador e age no mundo por uma API local.
- **Avatar 3D modular.** Mostra o companion no jogo.

Também traz conteúdo próprio de gameplay (Dotium) e sincroniza a aparência dos companions numa LAN.

A inteligência é externa: o mod não implementa um LLM, navegador, leitor de vídeos ou interpretador de imagens. O agente planeja, usa as ferramentas disponíveis no seu próprio ambiente e converte decisões em ações do Core. Experiências de gameplay relatadas: [SHOWCASE](guides/SHOWCASE.md).

```
 agente externo ──HTTP 127.0.0.1──▶ Companion Core ──CompanionActivity──▶ Avatar Runtime ──▶ render do cliente
 serviço Red ◀──ponte HTTPS (saída)── Companion Core                            ▲
                                                                                 │ lê (somente leitura)
 Avatar Engine (Blender, fora do jogo) ──export──▶ avatar-engine/exports/release-v1-rc/ (assets canônicos)

 servidor do mundo (integrado/LAN) ◀──DotSync (aparência + escala + vida)──▶ clientes ──▶ RemoteDots
```

## 2. Módulos e fronteiras

| Módulo | Onde | Responsável por | Não faz |
|---|---|---|---|
| **Companion Core** | `dev.dotopia.core`: `DotopiaClient` (entrypoint), `Session`, `EventLog`, `Action(s)`, `WorldOps`, `DotCommands`, `Surroundings`, `Config` | Sessões, eventos, fila e idempotência de ações, percepção, chat `/dotopia`, configuração | Nada visual além de chat e overlay; não conhece o avatar nem o gameplay |
| **Comunicação e API** | `dev.dotopia.core`: `ApiServer`, `Bridge`, `VoiceInput`, `Speech` | API REST local com token, ponte com o serviço Red, voz (whisper.cpp), TTS (Windows) | Ficam no pacote do Core porque compartilham o estado package-private de `DotopiaClient` |
| **Fronteira Core → avatar** | `dev.dotopia.core.CompanionActivity` | Fila limitada de sinais (sessão, mensagem, fala, ação). Na inicialização, `attach(id)` informa a identidade configurada | Não expõe o texto das conversas |
| **Avatar Engine** | `avatar-engine/` | Geometria procedural, materiais, rig, morphs, catálogo, contratos, export GLB, release V1 | Código de Minecraft; não depende do runtime |
| **Assets do avatar** | `avatar-engine/exports/release-v1-rc/` | Fonte única dos assets de runtime (GLB, catálogo, contratos, texturas), byte-exata, com `RELEASE_MANIFEST.json` | Nunca editar à mão; nova release = novo diretório |
| **Avatar Runtime** | `dev.dotopia.avatar` (`asset/`, `model/`, `animation/`, `activity/`, `render/`, `AvatarClient`, `AvatarFollower`, `AvatarLifecycle`) | Ler a release do JAR, compor corpo, rosto e acessório, animar, olhar, seguir o jogador, desenhar | Alterar contratos do Core; lógica de servidor |
| **Customization** | `dev.dotopia.avatar`: `AppearanceScreen`, `AppearanceEditor`, `EditorLayout`, `AvatarPreview`, `PreviewMotion`, `AvatarSettings` | Editor (tecla **B**), preview 3D interativo, persistência em `config/dotopia-avatar.json`. Fica no pacote do avatar porque chama e é chamado por `AvatarClient` via membros package-private | Criar opções fora do catálogo V1 |
| **Multiplayer Synchronization** | `dev.dotopia.network.DotSync` (código comum), `dev.dotopia.avatar.RemoteDots` (cliente) | Compartilhar aparência, escala, `DotVitals` e `DefenseCast` pelo servidor do mundo e desenhar os Dots remotos | Sincronizar fala, expressões ou ações remotas |
| **Gameplay e Dotium** | `dev.dotopia.Dotopia` (entrypoint `main`, só orquestra); `dev.dotopia.gameplay.dotium`: `DotiumContent`, `DotOreBlock`, `DotiumSword`, `DotiumLantern`, `DotHunger`, `DotUpgrade`, `DotDefense`; `src/main/resources/data/dotopia/` | Registro de bloco, itens, sons, partículas, receitas, geração de minério, mecânica de carga e pulso da espada, estado do lampião, alimentação, reanimação e defesa do dono | Renderização |
| **Renderização, shaders e efeitos** | Avatar: `avatar/render/`, `DefensePose`, `DefenseEffect`, `assets/dotopia/shaders/core/avatar.*`. Dotium: `dev.dotopia.gameplay.dotium.client` (`DotiumClient` entrypoint, `DotiumInHand`, `DotiumGrip`, `DotiumParticles`, `SwordModel`, `LanternModel`, `TotemModel`, `LanternLight`, `RevivalCircle`), `dev.dotopia.mixin` (`LanternArmMixin`, `LanternGripMixin`, `Terrain*`, `SwordPickupMixin`), `assets/dotopia/shaders/include/lantern*.glsl` | Modelos animados em mão, partículas, luz do lampião no terreno, matcap do avatar | Mudar estado de jogo |
| **Testes** | `src/test/java/dev/dotopia/` (JUnit no pacote da classe testada, roda no `build`); `tools/dot-test.ps1`; `tools/dot-ore-test/`, `tools/two-dots-test/` (testes de cliente opt-in) | Lógica determinística; smoke da API; cenas de cliente reais | Entrar no JAR |
| **Ferramentas** | `tools/dotium/` (geradores de texturas, sons e modelos), `tools/lab/` (atalhos do laboratório), `tools/dot-test.ps1`; `avatar-engine/scripts/` | Regenerar assets a partir da fonte | Rodar no jogo |
| **Documentação** | `README.md`, `docs/`, `docs/guides/`, `docs/integration/`, `docs/companion-core/`, `avatar-engine/docs/` | Ver [§6](#6-mapa-da-documentação) | — |

### Regras de dependência
- O Avatar Runtime **lê** a release do Engine. O Engine nunca depende do Runtime.
- O Core não depende do Runtime nem do gameplay. O Runtime consome o Core só por `CompanionActivity` (e `Actions`
  no rastreador de atividade). `CompanionActivityTest` falha se `core/` importar `dev.dotopia.avatar` ou
  `dev.dotopia.gameplay`.
- O código de gameplay (`gameplay.dotium`) não chama classes de render. O render (`gameplay.dotium.client`) lê o
  estado do item, como `CUSTOM_MODEL_DATA`, só pelos membros públicos de leitura (`DotiumSword.charge`,
  `DotiumLantern.lit`, IDs de `DotiumContent`, tipos de partícula).
- Entrypoints: `main` = `dev.dotopia.Dotopia`; `client` = `DotiumClient`, `DotopiaClient` e `AvatarClient`, nessa
  ordem.
- O servidor integrado executa `DotHunger` antes de `WorldOps` no fim do tick. `DotSync` persiste `DotVitals` no jogador pelo attachment `dotopia:vitals` do Fabric, copiado no respawn e sincronizado com os clientes que acompanham o jogador. Durante o ritual o servidor atualiza o quadro a cada tick. Durante a vida, atualiza o relógio uma vez por segundo.
- O Core lê esse valor imutável de `network` para a sessão de quem hospeda. A API continua sem acesso ao render ou às regras de consumo. `RevivalPose` e `RevivalCircle` compartilham o centro e o tempo interpolado de `DotSync.ritualTime`. No cliente, o relógio de cada jogador suaviza atrasos da rede a cada quadro sem alterar a duração do ritual no servidor. O comando `/dotrevive` usa o attachment temporário `dotopia:revival_preview`. Só o visual e os efeitos usam essa prévia, enquanto a API continua lendo `dotopia:vitals`. A pose substitui temporariamente a posição do seguidor, sem alterar o cursor.
- O servidor guarda `DotLevel` e `DotChest` nos attachments `dotopia:level` e `dotopia:chest`, com persistência e cópia no respawn. Só o dono recebe o nível. O pedido C2S vazio `dotopia:open_chest` parte do editor B. O servidor valida o remetente, a vida e o menu atual. O `ChestMenu` sincroniza as linhas ativas pelo protocolo vanilla. A morte por fome fecha o menu, reduz o nível e conserva até 54 posições. No fim do ritual e ao reabrir, o excedente volta ao inventário até onde couber.
- `DotDefense` reage a `AFTER_DAMAGE` no servidor. O nível interno 1 é a base. Cada melhoria acrescenta um grau de defesa. O servidor escolhe o agressor, verifica a linha de visão e aplica dano mágico no tick 33. A recarga individual usa o tempo do mundo em `dotopia:defense_ready`, persistente e copiado no respawn. O attachment temporário `dotopia:defense` envia `DefenseCast` aos observadores com alvo, início, intensidade e ponto de impacto. `DefensePose` orienta o avatar local ou remoto e passa a posição interpolada a `DefenseEffect`. O cliente não escolhe o alvo nem solicita dano.
- `DotUpgrade` confere o pagamento na mão do jogador. `WorldOps` lê o nível, executa operações no mesmo baú aberto no servidor e aplica `DotCommands` antes de despachar comandos. As threads HTTP só usam instantâneos e resultados JSON. `Session` separa os cursores por UUID. A identidade visual do avatar não concede acesso. A API local usa o anfitrião e a ponte exige vínculo em `ponte.players` para agir. O servidor remoto do Red permanece externo.
- `DotSync` é código comum: sem classes de cliente. `RemoteDots` só existe no cliente.

O lampião, o ritual e o raio do avatar usam `dev.dotopia.client.DotiumRenderTypes`. A passagem aditiva testa profundidade sem gravá-la. O núcleo branco do raio grava profundidade na passagem opaca. `DefenseEffect` reúne as poses locais e remotas, prepara o lote antes do passe e desenha halo, espirais e faíscas depois do terreno translúcido com o estágio OIT correspondente. O avatar e o cliente do Dotium permanecem independentes.

## 3. Ciclo de vida e threads

| Fluxo | Thread | Observação |
|---|---|---|
| API HTTP do Core | Threads do `HttpServer` | Ações entram numa fila; o tick do servidor integrado executa até `actions_per_tick` |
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
- Sincronizado entre jogadores: aparência (corpo, cor, olhos, material, acessório) e escala, fome, morte, ritual e defesa. Fora do ritual e da defesa, os Dots remotos vivos seguem
  o dono e ficam em repouso.
- Não sincronizado: fala, estados de atividade, expressões e reações dos Dots remotos. Também não sincroniza nada do
  Core: o Core e a API ficam no PC de quem hospeda.

## 5. Onde implementar funcionalidades futuras

| Tipo de mudança | Lugar | Cuidados |
|---|---|---|
| Endpoint, ação ou evento da API | `core/` (`ApiServer`, `Actions`, `WorldOps`, `EventLog`) + `docs/DOT_MINECRAFT.md` + OpenAPI em `docs/companion-core/technical-handoff/contracts/` | Não quebrar contratos existentes; testes em `CoreLogicTest` |
| Novo sinal para o avatar | `core/CompanionActivity` (uma linha de publicação no Core) | Sem texto de conversa |
| Corpo, olho, acessório, cor | `avatar-engine/` → nova release → catálogo | Feature freeze da V1: só com aprovação |
| Comportamento, animação, olhar | `avatar/animation/`, `avatar/activity/` | Testes JUnit determinísticos |
| Tela de customização | `avatar/`: `AppearanceScreen`, `AppearanceEditor`, `EditorLayout` | Opções sempre vindas do catálogo |
| Sincronização em LAN | `network/DotSync` (validação no servidor) + `avatar/RemoteDots` | Validar tudo que vem de outro cliente; limitar tamanho e quantidade |
| Novo item ou bloco | Registro em `gameplay/dotium/DotiumContent` (ou classe própria chamada dali; outro tema = `gameplay/<tema>/`); dados em `src/main/resources/data/dotopia/`; visual em `assets/dotopia/` | Lógica separada do render; traduções em `pt_br` e `en_us` |
| Efeito visual de item | `gameplay/dotium/client/` (inicialização em `DotiumClient`), partículas em `DotiumParticles` | Não ligar partículas da mão a coordenadas fixas do mundo |
| Shader de terreno | `mixin/Terrain*`, `shaders/include/` | Afeta todo o terreno; testar Vulkan e OpenGL |

Estrutura de pacotes definitiva da V1: [REPOSITORY_MIGRATION.md §1–§2](REPOSITORY_MIGRATION.md). Conteúdo de
gameplay que não for Dotium ganha `dev.dotopia.gameplay.<tema>` (com `client/` para render). Não crie pacotes de
uma classe só sem motivo, nem torne membros públicos só para atravessar pacotes; qualquer pacote novo ou mudança
de fronteira entra no REPOSITORY_MIGRATION.md no mesmo conjunto de commits.

## 6. Mapa da documentação

| Assunto | Documento canônico |
|---|---|
| Sincronização de contexto e preservação do workspace (leitura obrigatória) | [`CONTEXT_SYNC.md`](CONTEXT_SYNC.md) |
| Instruções para agentes | [`../CLAUDE.md`](../CLAUDE.md), [`../AGENTS.md`](../AGENTS.md) |
| Contribuição, padrões, commits, revisão | [`CONTRIBUTING.md`](CONTRIBUTING.md) |
| Mudanças estruturais e atualização de workspaces | [`REPOSITORY_MIGRATION.md`](REPOSITORY_MIGRATION.md) |
| Guias de jogador | [`guides/`](guides/) |
| API para agentes externos | [`DOT_MINECRAFT.md`](DOT_MINECRAFT.md), [`CORE_REFERENCE.md`](CORE_REFERENCE.md) |
| Handoff técnico do Core (retrato de `f0c7447`, caminhos de código anteriores à reorganização) | [`companion-core/technical-handoff/`](companion-core/technical-handoff/) |
| Avatar Engine e contratos de assets | [`../avatar-engine/CLAUDE.md`](../avatar-engine/CLAUDE.md), `../avatar-engine/docs/` |
| Dotium (detalhes de implementação) | [`dotium/DOT_ORE.md`](dotium/DOT_ORE.md), [`dotium/LAMPIAO.md`](dotium/LAMPIAO.md), [`dotium/TESTES_ITENS.md`](dotium/TESTES_ITENS.md) |
| Histórico das integrações | [`integration/`](integration/) |

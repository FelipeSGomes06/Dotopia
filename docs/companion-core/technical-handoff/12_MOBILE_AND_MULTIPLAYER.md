# 12 — Multiplayer e compatibilidade entre plataformas

## 1. Modos de jogo (VERIFIED)

| Modo | Suporte | Evidência |
|---|---|---|
| Singleplayer | **Sim** — sessão criada no mundo do host | `DotopiaClient.openSession:104` (`mc.hasSingleplayerServer()`) |
| Servidor integrado | **Sim** — todo acesso ao mundo é no servidor integrado do host | `WorldOps.onServerTick:46` |
| Servidor dedicado | **Não** — mod é `environment: client`; README:128 "Servidor dedicado não é suportado" | `fabric.mod.json:9` |
| Cliente com mod entrando em servidor de outra pessoa | Sem sessão; API responde `session: null` | `openSession:104` |
| LAN ("Abrir para LAN") | **Sim** — visitantes entram normalmente; `/dotopia` funciona para eles mesmo sem mod; chat do Dot visível a todos; ações valem perto de **qualquer** jogador na dimensão | README:122-128, `WorldOps.target:175` |

## 2. Client-side vs server-side

- Tudo roda no processo do host. "Server-side" = servidor integrado do host.
- Instalação em outros clientes: **não obrigatória**. Visitantes não precisam do mod para conversar (comando de servidor) nem para ver blocos/comandos do Dot (efeitos vanilla).
- Compatibilidade de versões: visitantes precisam da mesma versão do Minecraft (26.4) — regra vanilla.
- Voz e TTS: só no host.

## 3. Visibilidade e conflitos

| Tema | Situação |
|---|---|
| Visibilidade do companion | Não há corpo; só chat (visível a todos) |
| Sincronização de estado | Nenhuma além do mundo vanilla |
| Permissões | `/dotopia` aberto a todos; ações do Dot com permissão GAMEMASTER independentemente de cheats |
| Ownership | Sessão = host; vários Dots compartilham sessão e **um único cursor** |
| Conflitos entre jogadores/Dots | Todos os Dots recebem todos os eventos; orientação textual para que cada Dot só responda ao seu jogador (`docs/DOT_MINECRAFT.md:369-371`). Dois Dots podem mover o mesmo cursor e agir no mesmo lugar — sem trava |

## 4. Implicações para o avatar

| Abordagem | Quem vê o avatar | Impacto em visitantes sem mod |
|---|---|---|
| Virtual client-side no host (recomendado PoC) | Só o host | Nenhum |
| Virtual client-side + pacote custom para visitantes com mod | Host + visitantes com mod | Fabric networking permite canal opcional; visitantes sem mod continuam funcionando se o canal for opcional (INFERRED; testar) |
| `EntityType` registrada | Todos com mod | Provável incompatibilidade com clientes vanilla (INFERRED; testar antes de decidir) |
| Entidades vanilla de display (`item_display`/`block_display`) + resource pack | Todos (com o pack) | Não suporta morphs/malhas arbitrárias sem pack; fora do pipeline do Breno |

## 5. Mobile — o mecanismo real

**Não existe Minecraft rodando no celular neste projeto.** VERIFIED (nenhum código, doc ou dependência de launcher móvel; o app Android do repositório `Dot_No_Android` é um widget de notícias sem relação com Minecraft).

O que existe de "mobile/fora do PC":

- O **agente Dot** pode rodar em qualquer lugar com HTTPS (outra máquina, nuvem, terminal remoto — potencialmente um celular) e alcançar o Minecraft do host pela **ponte do Red** (`Bridge.java` ↔ `/api/editor/minecraft/v1/*`). O nome do repositório `Dot_No_Android` refere-se ao Red/Dot no celular como app de notícias. VERIFIED.
- Portanto, para a integração visual, **o avatar só precisa rodar no cliente Java do host (Windows desktop)**.

Não se deve extrapolar para Bedrock: Bedrock não carrega mods Fabric; um avatar Bedrock seria outro projeto (add-on/resource pack) e está fora do escopo.

### Se no futuro o host jogar Java Edition num celular (launcher Android de Java) — riscos (INFERRED, não verificados)

| Tema | Risco |
|---|---|
| Java 25 / Minecraft 26.4 | Depende de o launcher suportar essa JVM e versão — UNKNOWN |
| Backend gráfico | MC 26.4 exige OpenGL (GLSL 330) ou Vulkan; GPUs móveis via camadas de tradução podem falhar com pipelines customizados |
| Memória / GPU | Morphs em CPU e fur shells aumentam custo; usar LOD agressivo |
| TTS e voz | Hoje Windows-only (`powershell.exe`, `whisper-cli.exe`) |
| API local | `127.0.0.1` dentro do dispositivo; ponte continua possível |

## 6. Diferenças de plataforma que afetam o avatar

1. **OpenGL vs Vulkan** no próprio PC (opção do jogador; Vulkan "Experimental"): shaders e pipelines do avatar devem ser testados nos dois.
2. **GPU/driver**: só NVIDIA RTX 3060 observado (log local).
3. **Shaderpacks/mods gráficos**: UNKNOWN para 26.4.
4. **Sistema operacional**: assets e render são portáveis; voz/TTS não.

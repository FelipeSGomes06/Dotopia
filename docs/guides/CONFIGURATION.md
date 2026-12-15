# Configuração

Os arquivos ficam na pasta `config` do jogo. As mudanças valem no próximo início do jogo, exceto a aparência
salva pelo editor, que vale na hora. Um arquivo inválido não derruba o jogo: o mod usa os padrões e registra no
log. **Nunca publique o seu `dotopia.json`:** ele contém o token da API e o da ponte.

## `config/dotopia.json` — Companion Core
| Campo | Padrão | Uso |
|---|---|---|
| `port` | `8765` | Porta da API local (`127.0.0.1`) |
| `token` | gerado no primeiro início | Token `Bearer` exigido em todas as rotas |
| `max_radius` | legado | Ignorado. O [nível](DOTIUM.md#níveis-e-baú-do-dot) determina o alcance. |
| `ponte.players` | `{}` | Mapa de conta do Red para UUID do jogador. Sem vínculo, a ponte recusa ações. Veja [a referência](../CORE_REFERENCE.md#jogando-com-amigos). |
| `actions_per_tick`, `queue_capacity`, `event_buffer` | `4`, `64`, `1024` | Limites da fila e do histórico de eventos |
| `commands_enabled` | `true` | Permite a ação `command` (comandos do Minecraft) do agente |
| `voice.enabled` | `true` | Push-to-talk com Whisper.cpp ([WHISPER.md](WHISPER.md)) |
| `voice.whisper_cli`, `voice.model` | `dotopia/whisper/...` | Caminhos relativos à pasta do jogo |
| `voice.language`, `threads`, `max_record_seconds`, `timeout_seconds` | `pt`, `2`, `15`, `60` | Transcrição |
| `tts.enabled`, `tts.timeout_seconds` | `true`, `30` | Narração das respostas (Windows, voz pt-BR) |
| `ponte.url`, `ponte.token` | vazios | Ponte HTTPS de saída com o serviço Red; vazio = desligada |

Detalhes da API e da ponte: [`../CORE_REFERENCE.md`](../CORE_REFERENCE.md) e [`../DOT_MINECRAFT.md`](../DOT_MINECRAFT.md).

**Atenção:** comandos permitem ao agente alterar o mundo e, no nível 5 com cheats, conceder itens. Conecte apenas agentes de confiança; desative `commands_enabled` se esse acesso não for desejado.

## `config/dotopia-avatar.json` — avatar
| Campo | Padrão | Uso |
|---|---|---|
| `enabled` | `true` | `false` desliga o avatar (o Core continua) |
| `scale` | `0.5` | Tamanho do companion, de 0,1 a 2,0; sincronizado na LAN |
| `appearance.body` | `body_sphere` | Um dos 11 corpos |
| `appearance.color` | `color_white` | Uma das 10 cores |
| `appearance.eyes` | `eyes_oval` | `eyes_oval` ou `eyes_dot` |
| `appearance.material` | `mat_smooth` | `mat_smooth` ou `mat_fuzzy` |
| `appearance.accessory` | `acc_none` | `acc_none`, `acc_headphones`, `acc_crown`, `acc_bow_tie` |
| `placement.side` / `forward` / `height` | `1.0` / `1.7` / `1.72` | Posição relativa ao jogador, em blocos |
| `companion_dot` | `auto` | Qual Dot do Core este avatar representa (`auto` = o primeiro Dot que agir na sessão) |

O jeito recomendado de mudar a aparência é o editor no jogo (tecla **B**, ver [USAGE.md](USAGE.md)). Os IDs válidos
estão em `avatar-engine/exports/release-v1-rc/catalog/catalog.v1.json` (`release_v1`). Um ID fora da V1 é trocado
pelo padrão do catálogo, com aviso no log.

## Teclas (Opções → Controles)
| Ação | Tecla padrão |
|---|---|
| Personalizar companion | **B** |
| Falar com o Dot (segurar) | **V** |

# Multiplayer em LAN

## Como jogar
1. Todos instalam o **mesmo JAR do DOTOPIA** e o Fabric API ([INSTALL.md](INSTALL.md)).
2. Quem hospeda abre o mundo single-player e usa **Abrir para LAN**. Os outros entram pela lista de servidores
   da rede local.
3. Cada jogador vê o próprio Dot e os Dots dos outros, com a aparência e a escala que cada um escolheu. Trocar o
   Dot no editor (tecla **B**) atualiza para todos.

## O que é sincronizado
| Recurso | Sincronizado? |
|---|---|
| Aparência (corpo, cor, olhos, material, acessório) e escala | Sim (`DotSync`, pelo servidor do mundo) |
| Nível e baú | Cada jogador mantém os próprios itens. O anfitrião configura [os vínculos de contas da ponte](../CORE_REFERENCE.md#jogando-com-amigos). |
| Fome, morte e ritual | O servidor guarda o estado por jogador e o envia aos clientes próximos. A API da sessão informa a fome do Dot de quem hospeda. |
| Defesa do dono | O servidor aplica o dano e envia a animação aos jogadores próximos. A recarga é individual. |
| Posição dos Dots remotos | Calculada localmente: cada Dot segue o próprio dono |
| Animação de repouso dos Dots remotos (flutuar, piscar, olhar para o dono) | Local, sem sincronização |
| Fala, escuta, ações, reações e expressões dos Dots remotos | **Não**: só o Dot local reage ao Core |
| Itens e blocos de Dotium, carga da espada, estado do lampião | Sim, como qualquer item do Minecraft |
| API local, voz e TTS | Só no PC de cada jogador; a sessão do Core é de quem hospeda |

Vários agentes podem agir no mundo de quem hospeda pela API local ou pela ponte com o Red. Ver o [guia de integração](../DOT_MINECRAFT.md) e a [referência da ponte](../CORE_REFERENCE.md).

## Requisitos e limites
- **Servidor dedicado não é suportado:** o mod declara ambiente de cliente e roda no servidor integrado.
- O mod registra bloco e itens, então todos os participantes precisam do mod. A entrada de um cliente sem o mod
  **não foi verificada** e não é suportada.
- O servidor só aceita IDs no formato do catálogo e escala entre 0,1 e 2,0. Cada cliente ainda troca IDs fora da V1
  pelo padrão do catálogo.
- Verificado em 2026-12-12 com dois clientes reais na mesma máquina (`tools/two-dots-test`). Com redes e máquinas
  diferentes, conta só o teste de jogo dos desenvolvedores.

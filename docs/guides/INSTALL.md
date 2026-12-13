# Instalação

Requisitos confirmados em `gradle.properties`, `build.gradle` e `fabric.mod.json`:

| Item | Versão |
|---|---|
| Minecraft Java | 26.4 (`~26.4`) |
| Fabric Loader | 0.20.1 ou superior |
| Fabric API | 0.169.2+26.4 |
| Java | 25 (o launcher oficial do Minecraft 26.4 já traz um Java compatível) |
| Sistema | Testado no Windows 11. A síntese de voz usa o Windows; o resto do mod não depende do sistema, mas só foi verificado no Windows |

## Jogador
1. Instale o Fabric Loader para o Minecraft 26.4 com o instalador oficial (https://fabricmc.net/use/installer/).
2. Coloque na pasta `mods` do jogo (no Windows, `%APPDATA%\.minecraft\mods\`):
   - o JAR do DOTOPIA (`dotopia-<versão>.jar`), obtido por build enquanto não houver uma release pública; remova versões anteriores do DOTOPIA da pasta `mods`;
   - o Fabric API `0.169.2+26.4` (Modrinth ou Maven do Fabric).
3. Abra o perfil Fabric no launcher. O primeiro início cria `config/dotopia.json` (Core) e
   `config/dotopia-avatar.json` (avatar). Ver [CONFIGURATION.md](CONFIGURATION.md).
4. Opcional:
   - voz: instale o Whisper.cpp ([WHISPER.md](WHISPER.md));
   - agente externo (necessário para respostas inteligentes e ações planejadas): [`../DOT_MINECRAFT.md`](../DOT_MINECRAFT.md). O JAR não contém um modelo de IA.

## Multiplayer
Single-player e LAN ("Abrir para LAN"): **todos os participantes** precisam do mesmo JAR do DOTOPIA e do Fabric
API. Servidor dedicado não é suportado. Ver [LAN.md](LAN.md).

## Remover o mod de um mundo
O DOTOPIA adiciona bloco e itens (Minério de Dotium, Dotium bruto, Barra, Espada, Lampião, Totem).
- Antes de remover o mod de um mundo que os usou, **faça backup do mundo**.
- Sem o mod, o Minecraft não reconhece esses IDs: blocos e itens `dotopia:*` somem do mundo e dos inventários.
- Teste o mod num mundo separado se não quiser esse risco.

## Desenvolvimento
Para compilar a partir do código-fonte, ver [`../CONTRIBUTING.md`](../CONTRIBUTING.md). O JAR sai em `build/libs/`.

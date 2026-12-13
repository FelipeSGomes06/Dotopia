# Solução de problemas

O log do jogo fica em `logs/latest.log`, na pasta do jogo. As linhas do mod começam com `dotopia` ou
`dotopia/avatar`.

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| O jogo não abre com o mod | Versão errada do Minecraft, Loader, Fabric API ou Java | Confira as versões em [INSTALL.md](INSTALL.md) |
| O Dot aparece, mas não responde | Nenhum agente conectado ou mundo sem sessão local | Confira [integração de agentes](../DOT_MINECRAFT.md), sessão e ponte; o avatar sozinho não inclui IA |
| O companion não aparece | `enabled: false` em `dotopia-avatar.json`, ou falha de carga | Procure `Avatar desativado` no log. O resto do mod continua funcionando |
| Log diz "is not in the V1 release; using ..." | ID inválido em `dotopia-avatar.json` | Use o editor (tecla **B**) ou IDs da [CONFIGURATION.md](CONFIGURATION.md) |
| Companion escuro | O avatar recebe a luz do lugar, como as entidades | Normal em cavernas e à noite |
| "whisper-cli nao encontrado" / "modelo nao encontrado" no chat | Whisper.cpp ausente ou caminho errado | [WHISPER.md](WHISPER.md) |
| A gravação não capta voz | Microfone padrão errado ou acesso bloqueado no Windows | [WHISPER.md](WHISPER.md#microfone) |
| As respostas não são narradas | Sem voz pt-BR no Windows, ou `tts.enabled: false` | Instale a voz (Configurações → Fala) |
| O agente recebe `401` | Token errado | Use o `token` de `config/dotopia.json` |
| O agente recebe `410` | Cursor de eventos fora da janela | Releia `GET /v1/session` ([`../DOT_MINECRAFT.md`](../DOT_MINECRAFT.md)) |
| Aviso amarelo da ponte | Ponte configurada e sem conexão com o Red | O mod tenta de novo sozinho; confira `ponte.url` (https) e o token |
| Não vejo o Dot de um amigo na LAN | Amigo sem o mod, em outra dimensão, ou no modo espectador | Todos precisam do mesmo JAR; os Dots aparecem para jogadores na mesma dimensão |
| Não acho Minério de Dotium | Chunks gerados antes do mod | Explore áreas novas entre Y 8 e 48 |
| A espada não carrega | Golpe sem barra de ataque cheia, alvo que não é mob, ou espada na mão secundária | Ataque mobs com a barra cheia, espada na mão principal |
| Itens de Dotium sumiram | O mundo foi aberto sem o mod | Restaure o backup ([INSTALL.md](INSTALL.md)) |
| Luz do lampião ausente ou estranha com shaderpacks / Sodium / Iris | Não suportados: a luz usa o shader de terreno do jogo | Desative o shaderpack; ver [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) |

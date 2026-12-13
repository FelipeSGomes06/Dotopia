# 11 — Customização e estado visual

## 1. Customização existente (VERIFIED)

| Item | Existe? | Onde / como |
|---|---|---|
| Nome do companion | **Sim, indireto** | Vem do Red: `"Dot"` (conta principal) ou `"Dot de <nome da conta>"` (`ponte.rs:227-237`); local = `"Dot"` (`Actions.Dot.LOCAL`). O mod limpa e limita a 40 chars (`Actions.java:20-29`). Não configurável no mod |
| Identificador único | **Sim** | `Dot.id` (`local`, `principal`, `cta_…`) |
| Aparência / cor / modelo / material / expressão | **Não** | — |
| Personalidade | **Não no mod** | Responsabilidade do agente (UNKNOWN) |
| Voz | **Parcial** | Primeira voz pt-BR do Windows; não selecionável; liga/desliga em `tts.enabled` |
| Idioma de transcrição | **Sim** | `voice.language` (padrão `pt`) |
| Preferências por companion | **Não** | — |
| Configurações individuais | **Só globais** | `config/dotopia.json` (um por instalação) |
| Interface de configuração (tela) | **Não** | Só arquivo JSON e rebinding da tecla em Opções → Controles → Dotopia |
| Comandos administrativos | **Não** | `/dotopia` é só para mensagens. Gestão de pontes é no Red (`red ponte ...`) |
| Presets | **Não** | — |
| Armazenamento remoto / sincronização entre dispositivos | **Não** no mod. O app Android guarda localmente a escolha de personagem RED/DOT (`Personagem.de(id)`), sem relação com o Minecraft |

**A customização é independente da identidade lógica?** Não há customização visual; a identidade lógica (`Dot.id`) já é a chave natural para mapear uma aparência (PROPOSED).

**O Dot externo fornece metadados de aparência?** **Não.** O único contrato com dados do Dot é `Pedido.dot = {id, nome}` (`ponte.rs:58-59`) e os headers `X-Dotopia-Dot-Id/Nome`. Nenhum campo de aparência. VERIFIED.

Referência visual existente fora do mod: o Dot em three.js (`Dot_No_Android/arte/dot3d`) com estados manhã/normal/noite, acabamentos Pelúcia/Veludo/Liso (`previa.html`), fones, touca, caneca, piscar e dormir. Pode servir de inspiração de estados, mas **não** é um formato reutilizável no Minecraft (geometria criada em código JS, materiais `MeshStandardMaterial`).

## 2. Estado visual proposto (PROPOSED — nada disso existe)

```
AvatarAppearance (dados, por dot.id)        AvatarRuntimeState (cliente, por instância)
 ├─ schemaVersion                            ├─ dotId, sessionId
 ├─ avatarId, ownerId                        ├─ worldPos, yaw (suavizados)
 ├─ bodyId, eyeStyleId, eyewearId,           ├─ animState (idle/listening/thinking/
 │  accessoryId, colorId, materialId         │   executing/speaking/success/error/sleeping)
 └─ (resolvido para assets compartilhados)   ├─ gazeTarget, blinkTimer
                                             ├─ morphWeights[], nodeTRS[]
                                             └─ lastEventId consumido
```

Regras recomendadas:

1. **Aparência é dado, não lógica**: nunca influencia ações, validação ou eventos.
2. **Chave = `dot.id`**: suporta vários Dots no mesmo mundo (o seu + o de cada amigo).
3. **Fallback**: aparência ausente/inválida → preset padrão; nunca derrubar o jogo (mesmo padrão de `Config.load`).
4. **Validação na fronteira**: ids desconhecidos ignorados, `schemaVersion` checado.

## 3. Sincronização necessária

| Destino | Precisa? | Situação atual | Observação |
|---|---|---|---|
| Entre dispositivos do mesmo usuário | Desejável | Não existe | Exigiria fonte remota (Red) — decisão do Felipe |
| Servidor integrado | Não para avatar virtual | — | Só se virar entidade |
| Outros jogadores | Só se tiverem o mod | Não há pacotes | Ver `12_` |
| Aplicação externa (Red/app) | Opcional | App usa personagens fixos | Unificar aparência é decisão de produto |

## 4. Onde armazenar

Ver análise completa em `08_IDENTITY_SECURITY_AND_PERSISTENCE.md` §8. Recomendação: PoC em bloco `avatar` local → v1 em `config/dotopia-avatars.json` por `dot.id` → v2 opcional no Red (campo `aparencia` em `Pedido.dot` ou rota própria).

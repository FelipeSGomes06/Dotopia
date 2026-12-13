# Evidência — trechos sanitizados de `run/logs/latest.log`

**Classificação:** VERIFIED (linhas copiadas do log local de um `runClient` anterior). **Sanitização:** URLs do Red, nomes de jogador, caminhos com nome de usuário e qualquer token removidos/substituídos por `REDACTED`. Somente as linhas abaixo foram extraídas; o log inteiro **não** faz parte do pacote.

```text
Loading Minecraft 26.4 with Fabric Loader 0.20.1
Backend library: LWJGL version 3.4.3-snapshot
Using graphics backend Vulkan, using drivers: 1.4.357 NVIDIA 621.24
Using graphics device: NVIDIA GeForce RTX 3060 (NVIDIA)
TTS: voz Microsoft Maria Desktop
TTS: 55 caracteres em 7626 ms (exit 0)
TTS: 55 caracteres em 7175 ms (exit 0)
TTS: 61 caracteres em 8798 ms (exit 0)
TTS: 61 caracteres em 8542 ms (exit 0)
Ponte conectada a REDACTED
Ponte: sem conexao com o Red: ConnectException   (x2)
Ponte: sem conexao com o Red: credencial de ponte recusada pelo Red
```

## O que estas linhas sustentam

| Fato | Linha | Uso no handoff |
|---|---|---|
| MC 26.4 + Fabric Loader 0.20.1 em runtime | 1 | `02_TECH_STACK.md` |
| O cliente local rodou com backend **Vulkan** (não OpenGL) nesta máquina | 3–4 | `09_RENDERER_DEEP_DIVE.md`: shaders precisam funcionar nos dois backends |
| Duração de TTS (processo PowerShell inteiro, inclui a fala) ~7–9 s para 55–61 caracteres | 6–9 | `10_AVATAR...`: não há evento de fim de fala; duração só aparece no log. **Não é benchmark**: 4 amostras, uma máquina. |
| A ponte conecta/desconecta e registra no log | 10–11 | `12_MOBILE_AND_MULTIPLAYER.md` |

Nenhuma medição de FPS/frame time foi feita (não existe renderer de avatar para medir).

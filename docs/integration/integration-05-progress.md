# Integration 05 — progresso (recuperação após o limite do Work)

Data: 2026-12-12. Recuperado pelo Claude Code a partir do workspace do Work, sem reiniciar a integração.

## Onde está o trabalho
- Workspace do Work: workspace local do Work, repositório `dot/`.
- Branch local `feature/integration-05-rc` sobre `fe635f9` (fim da Integration 04.1). Não houve push nem merge; o
  remoto continua em `5c2f920`.
- O escopo oficial da Integration 05 não está salvo no workspace. As pendências abaixo vêm de
  `integration-04-progress.md` e das evidências.

## Correções do Work preservadas (commit de recuperação)
- `AvatarClient.leaveWorld()`: na desconexão, libera mundo, seguidor, tracker, renderer e pose, mesmo que o jogador
  fique no título.
- `ActivityTracker`: uma conexão antiga que termina depois da substituição não zera a sessão nova (teste novo).
- `AvatarCatalog`: validação estrita da V1 (opções duplicadas ou vazias, cores `#RRGGBB`, padrão e fallback dentro
  da V1; testes novos).
- `AppearanceScreen`: sem rótulo duplicado quando a categoria e o item têm o mesmo nome.
- `Config` e `VoiceInput`: logs e mensagens sem caminhos locais.
- `fabric.mod.json`: descrição do produto e autores (Breno Redusino, Felipe Gomes). É metadado do Core: revisão do
  Felipe.

## Verificações concluídas (com evidência; não repetir)
| Verificação | Resultado | Evidência |
|---|---|---|
| Sessão longa Vulkan (2.120 ticks) | OK; mediana 74 fps; 61 frames > 50 ms; pico 292 ms; sem device lost | `outputs/RC05/QA/vk05-*`, `metrics.json` |
| Sessão longa OpenGL (2.260 ticks) | OK; mediana 73 fps; 57 frames > 50 ms; **pico 4,48 s**; sem device lost | `outputs/RC05/QA/gl05-*` |
| Smoke do Core nas duas sessões | 16/16 | `vk05-Smoke.txt`, `gl05-Smoke.txt` |
| Echo (mesma sessão, duas mensagens) | 8/8 nas duas | `vk05-Echo.txt`, `gl05-Echo.txt` |
| Corrida, estresse (10), Nether e relaxar | OK nas duas; desconexão exercida no OpenGL | `metrics.json` |
| Linha de base sem a mudança | OK (480 ticks) | `base-*` |
| Build e testes (recuperação, execução única) | **106/106**, 14 suítes | `recovery05-build.log` |
| JAR RC local | `outputs/RC05/dotopia-0.1.0-rc05.jar` (sha256 `37cfdfef…a87367c`) | — |

## Pendente
1. Investigar o pico de 4,48 s no OpenGL (provavelmente na desconexão ou no carregamento; **não confirmado**).
2. O que ficou da Integration 04: narrador, entradas físicas (teclado/controle) e estabilidade prolongada no perfil
   usual do Breno.
3. Revisão do Felipe para `fabric.mod.json` (metadado do Core).
4. **Antes de qualquer push:** os 4 commits da Integration 04 (`9faf5c3..fe635f9`) estão com o e-mail pessoal.
   Sanitizar como no §12 de `integration-03-report.md` (noreply `113599710+yBreno@users.noreply.github.com`).
5. Aprovação visual do Breno e relatório final da Integration 05.

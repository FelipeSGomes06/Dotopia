# Exemplos sanitizados

Todos os valores são fictícios (`EXAMPLE_*`, UUIDs `00000000-...`). Nenhum dado de jogador, token ou endereço real.

| Arquivo | O que é |
|---|---|
| `dotopia.example.json` | Config com os padrões de `Config.java`. `token` vazio **de propósito**: com token vazio (ou < 16 chars) o mod gera um aleatório no primeiro início (`Config.java:67-71`). Não use um token fixo copiado de exemplo. `ponte` vazia = ponte desligada (desenvolvimento sem credenciais). |
| `payloads/01_player_message_event.json` | Evento `player.message` com `surroundings` (passos 1–4 da interação) |
| `payloads/02_say_request.json` → `07_events_results.json` | Ações enviadas pelo agente e resultados (passos 6–8) |
| `payloads/08_bridge_pedido_resposta.json` | Mesma ação passando pela ponte do Red |
| `payloads/09_errors.json` | Respostas de erro representativas |

O passo 5 (decisão da IA) acontece fora do mod e não tem payload observável.

# Direção de produto — DOTOPIA

Data: 2026-12-09 · Revisão: r1 · Status: **permanente** (definida por Breno na abertura da Phase 2 · Task 02)

## Produto
DOTOPIA é um projeto colaborativo de **Breno e Felipe**. É um **sistema universal** para que cada jogador de Minecraft
crie e customize o próprio companion inteligente. *Every companion is unique.*

## Personagens existentes
| Personagem | Dono | Papel no projeto |
|---|---|---|
| Pixie | Breno | exemplo do sistema; **composição de referência** e preset de teste de integração (`preset_pixie`) |
| Red | Felipe | exemplo do sistema; **sem referência visual confirmada** no repositório de assets (não modelado) |

Nenhum dos dois é mascote oficial, identidade padrão ou foco do projeto. Ambos recebem o mesmo tratamento.

## Prioridades
1. Criatividade do jogador e customização.
2. Diversidade de personagens.
3. Assets modulares (corpo × olhos × expressão × óculos × acessório × cor × material).
4. Tratamento igual entre identidades de companion.
5. Qualidade visual compartilhada: uma melhoria vale para todo o catálogo.

## Regras para o pipeline de assets
- Arquitetura, nomes de scripts e especificações futuras são **genéricos** (`avatar`, `body`, `accessory`...), nunca
  nomeados por personagem. Os scripts históricos `*_pixie*` permanecem como registro da Phase 2 · Task 01; o código
  novo usa nomes genéricos.
- Folhas de apresentação mostram **diversidade** de composições, não um personagem.
- Composições de teste são técnicas (ex.: "white smooth sphere"), não personagens nomeados.
- Correções de material ou de acessório nunca são feitas só para uma cor ou um personagem, e a paleta global não é
  alterada para compensar defeitos de shading.
- Não afirmar que uma composição representa Red, ou qualquer personagem, sem referência confirmada.
- Relatórios históricos são preservados como foram escritos.

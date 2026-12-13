# Itens de Dotium

Conteúdo de gameplay do DOTOPIA: um minério, dois materiais derivados e três equipamentos. Os detalhes de implementação estão em [`../dotium/DOT_ORE.md`](../dotium/DOT_ORE.md),
[`../dotium/LAMPIAO.md`](../dotium/LAMPIAO.md) e [`../dotium/TESTES_ITENS.md`](../dotium/TESTES_ITENS.md).

## Minério de Dotium (`dotopia:dot_ore`)
- **Geração:** em chunks **novos** do Overworld. São 4 tentativas por chunk, com veios de tamanho 5 entre Y 8 e 48,
  substituindo pedra. Chunks gerados antes de instalar o mod não recebem minério.
- **Luz e efeitos:** emite luz nível 9, com cristais animados, faíscas nas faces expostas e sons próprios de
  golpe, quebra e coleta.
- **Mineração:**
  - picareta de **ferro ou superior** rende 1 Dotium bruto (Fortuna pode aumentar);
  - **Toque Suave** devolve o próprio minério;
  - outras ferramentas não rendem item.
- **Resistência:** 3,0, como os minérios comuns.

## Dotium bruto e Barra de Dotium
- Dotium bruto vira **Barra de Dotium** na fornalha ou no alto-forno, com o tempo e a experiência do ferro.
- Na mão, os dois têm brilho, estrelas e animação de saque, inclusive nas duas mãos.

## Espada de Dotium
- **Receita:** 2 barras de Dotium sobre 1 graveto (em coluna, como as espadas comuns).
- **Combate:** dano e durabilidade de espada de ferro.
- **Carga:**
  - cada golpe com ataque carregado (barra de ataque cheia) num mob, com a espada na **mão principal**, soma
    1 carga, até 3;
  - o brilho da lâmina mostra a carga.
- **Pulso de Dotium:** com 3 cargas, **agache e clique com o botão direito**.
  - Empurra os mobs a até 3 blocos, **sem dano**.
  - Zera a carga e entra em recarga de 10 s.
- Coleta do chão com espiral de partículas; saque e balanço em primeira e terceira pessoa.

## Lampião de Dotium
- **Receita** (bancada):

  | | | |
  |---|---|---|
  | | Pepita de ferro | |
  | Vidraça | Dotium bruto | Vidraça |
  | | Barra de ferro | |

- Vem aceso. **Botão direito** liga e desliga; o estado fica salvo no item.
- Projeta um feixe na direção da mira que ilumina o terreno até cerca de 96 blocos e respeita obstruções.
  - A luz é **visual**: não muda os níveis de luz do mundo nem o surgimento de criaturas.
  - Funciona em qualquer mão.
  - O jogo desenha até 8 lampiões acesos de jogadores próximos.

## Totem de Dotium
- **Receita** (bancada): Dotium bruto nos cantos, Minério de Dotium nas laterais e uma esmeralda no centro.
- Item épico, não empilhável, com corpo, asas e cristal animados na mão e no chão.
- **Na V1 o totem é decorativo/colecionável:** não tem efeito de jogo e **não ressuscita** jogadores nem companions. A ressurreição de companions é uma intenção futura, ainda sem implementação.

## Remover o mod
Blocos e itens `dotopia:*` somem de mundos abertos sem o mod. Faça backup antes ([INSTALL.md](INSTALL.md)).

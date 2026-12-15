# Itens de Dotium

Conteúdo de gameplay do DOTOPIA: um minério, dois materiais derivados, três equipamentos e a Tocha de Dotium. Os detalhes de implementação estão em [`../dotium/DOT_ORE.md`](../dotium/DOT_ORE.md),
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
  | | Barra de ferro | |
  | Barra de ferro | Dotium bruto | Barra de ferro |
  | Barra de ferro | Barra de ferro | Barra de ferro |

- Vem aceso. **Botão direito** liga e desliga; o estado fica salvo no item.
- Projeta um feixe na direção da mira que ilumina o terreno até cerca de 96 blocos e respeita obstruções.
  - A luz é **visual**: não muda os níveis de luz do mundo nem o surgimento de criaturas.
  - Funciona em qualquer mão.
  - O jogo desenha até 8 lampiões acesos de jogadores próximos.

## Tocha de Dotium

Coloque **1 Dotium bruto sobre 1 graveto** na grade de fabricação para obter **4 tochas**. A receita aparece no livro ao pegar Dotium bruto. Use o mesmo item no chão ou na parede. A tocha emite luz de nível 14 e deixa o jogador passar.

Para marcar a volta, coloque a primeira tocha na entrada e siga pela caverna. Cada nova tocha procura a mais próxima com o caminho livre entre os cristais, a até 24 blocos. **Siga os pontos de luz em movimento** para voltar. Nas curvas, coloque uma tocha antes de perder a linha de visão. Se o caminho der uma volta sobre si mesmo, a tocha mais próxima pode estar em outro trecho.

Quando uma tocha quebra, as que apontavam para ela tentam se ligar de novo. Sem um destino válido, o trecho fica separado. Com partículas mínimas, o feixe e os pontos de direção continuam visíveis. Veja os [detalhes da tocha](../dotium/TOCHA.md).

## Totem de Dotium
- **Receita** (bancada): Dotium bruto nos cantos, Minério de Dotium nas laterais e uma esmeralda no centro.
- Item épico, não empilhável, com corpo, asas e cristal animados na mão e no chão.
- Reanima o seu Dot. Não ressuscita jogadores.

## Fome e reanimação

Seu Dot começa alimentado. Após **40 minutos de jogo** sem comer, ele morre de fome, desaparece e fica sem falar ou agir. O chat avisa quando faltam 10, 5 e 1 minuto. O relógio acompanha o jogador no mundo salvo, inclusive no criativo. Ele para fora do mundo, na pausa real do servidor, na tela de morte e no modo espectador. Desligar a exibição do avatar não desliga a fome.

- **Alimentar** — segure um Minério de Dotium ou um Dotium bruto e clique com o botão direito no ar. Um item repõe os 40 minutos. No primeiro minuto o Dot ainda está cheio. Mirar um bloco com o minério continua permitindo colocá-lo.
- **Reanimar** — com o Dot morto, olhe para uma área plana e livre e use o Totem de Dotium. O círculo surge cerca de três blocos à frente, sobre um bloco sólido com dois espaços de ar. Se faltar espaço ou o Dot estiver vivo, você conserva o Totem.
- **Ritual** — o Dot levita no centro por cerca de seis segundos. Um feixe desce, soa o impacto e ele desperta, volta para perto de você e recupera os 40 minutos. Se você sair no meio, o ritual continua quando voltar.

Para testar, digite `/dotrevive` no chat com espaço livre três blocos à frente. A prévia dura seis segundos e também aparece para jogadores próximos na LAN. Não exige Totem, não alimenta o Dot e não ressuscita um Dot morto. A fome continua contando normalmente. Aguarde o fim da animação antes de repetir.

Em sobrevivência, cada uso válido consome uma unidade. No criativo os itens são preservados.

## Níveis e baú do Dot

Pressione **B** e escolha **Baú** ao lado da câmera. Se estiver personalizando o Dot, salve ou cancele as alterações antes de abrir o baú. O título mostra o nível atual. O baú acompanha o jogador, inclusive na morte e no renascimento do personagem. Caixas de shulker e sacos de qualquer cor ficam de fora.

Para subir **um nível por vez**, segure o pagamento numa única pilha, agache e use o item no ar. O servidor desconta o custo também no criativo. Aponte para o céu para evitar colocar a cabeça como bloco. Alimentar e reanimar continuam usando outros itens.

| Nível | Pagamento | Alcance | Espaços | O que o Dot passa a poder fazer |
| --- | --- | --- | --- | --- |
| 1 | Inicial | 8 blocos | 9 | Conversar, inspecionar e mover o cursor |
| 2 | 4 barras de Dotium | 16 blocos | 18 | Colocar e quebrar blocos e defender o dono |
| 3 | 8 barras de Dotium | 32 blocos | 27 | Consultar localização, hora e semente |
| 4 | 16 barras de Dotium | 64 blocos | 36 | Ajustar a hora, teleportar o próprio jogador e aplicar efeitos leves |
| 5 | 1 cabeça de esqueleto Wither | Sem limite de distância | 54 | Alterar o clima e usar `kill` |

Os níveis acumulam as habilidades anteriores. O Dot só manipula blocos em chunks carregados. Para construir, coloque os materiais no baú. Cada colocação consome uma unidade. Ao quebrar, ele guarda o que cairia com a mão vazia. Terra volta para o baú e pedra não dá item. Se faltar espaço, o excedente cai no local do bloco.

**Se o Dot morrer de fome**, ele volta ao nível 1 e o baú fecha. Os itens ficam guardados durante toda a reanimação. As nove primeiras posições continuam no baú. Quando o ritual termina, as pilhas das outras linhas voltam ao inventário do jogador até onde couberem. Se ainda houver pilhas guardadas, libere espaço e reabra o baú. Subir de nível também libera as posições correspondentes.

## Defesa do dono

O Dot começa sem defesa. Para desbloqueá-la, faça a primeira melhoria com quatro barras de Dotium. A partir daí, quando uma criatura ou jogador causar dano a você, o Dot vivo reúne uma aura e dirige um raio ao agressor. Se uma flecha atingir você, o alvo é quem atirou. Quedas e golpes totalmente bloqueados não ativam a defesa.

| Nível no editor | Melhorias pagas | Dano base em pontos | Recarga |
| --- | --- | --- | --- |
| 1 | 0 | Desativado | — |
| 2 | 1 | 3 | 30 s |
| 3 | 2 | 5 | 28 s |
| 4 | 3 | 7 | 26 s |
| 5 | 4 | 9 | 24 s |

A recarga começa quando a aura aparece. O Dot só reage a um novo golpe depois da recarga. Ele precisa enxergar o agressor a partir da posição do dono e não muda de alvo se perder a linha de visão. A defesa respeita aliados e as regras de PvP. O dano efetivo depende das proteções e do intervalo de invulnerabilidade do alvo.

Os efeitos sonoros combinam gravações CC0 da [Versilian Community Sample Library](https://github.com/sgossner/VCSL), de [bambu por qubodup](https://opengameart.org/content/swish-bamboo-stick-weapon-swhoshes) e de [gelo por bart e Stephan](https://opengameart.org/content/ice-spells).

## Remover o mod
O baú inteiro, inclusive os itens vanilla guardados, e os blocos e itens `dotopia:*` somem de mundos abertos sem o mod. Faça backup antes ([INSTALL.md](INSTALL.md)).

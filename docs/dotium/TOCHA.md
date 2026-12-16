# Tocha de Dotium · modelo, animação e feixe

Minecraft Java 26.4 · Fabric · **Implementada e testada no Lab**

![A tocha de chão em quatro ângulos e a tocha de parede](media/Tocha.png)

[Ver o caminho de tochas e a conexão de uma tocha nova](media/Tocha-caminho.mp4) · [Ver de perto o cristal, as estrelas e as motas do feixe](media/Tocha-detalhe.mp4)

As imagens e os vídeos são **prévias renderizadas fora do jogo** por `tools/dotium/dotium-torch-preview.py`, a partir dos mesmos modelos de bloco e texturas que o jogo carrega. A luz da caverna é uma aproximação. Para avaliar a aparência no jogo, use as cenas de cliente abaixo.

A tocha marca o caminho de volta, por exemplo para sair de uma caverna. Cada tocha se liga a outra por um feixe fino de luz. Pequenas motas correm pelo feixe da tocha mais nova para a mais antiga. Seguindo as motas, o jogador volta pelo caminho que fez.

> **Escopo.** A tocha é um experimento local. A inclusão na V1 congelada e a publicação dos IDs dependem da decisão de Felipe e Breno.

## Arquivos

| Arquivo | Conteúdo |
| --- | --- |
| `assets/dotopia/models/block/dotium_torch.json` | Tocha de chão, 16 elementos. |
| `assets/dotopia/models/block/dotium_wall_torch.json` | Tocha de parede: os mesmos elementos inclinados como a `template_torch_wall` do jogo. |
| `assets/dotopia/models/item/dotium_torch.json` | Item 3D com o modelo do bloco como pai, como o lampião. |
| `assets/dotopia/blockstates/dotium_torch.json`, `dotium_wall_torch.json` | Estados como os da tocha comum (`facing` nas quatro direções). |
| `assets/dotopia/items/dotium_torch.json` | Definição do modelo do item. |
| `assets/dotopia/textures/block/dotium_torch.png` (+ `.mcmeta`) | Textura do corpo e do cristal, 32 × 32, 24 quadros. |
| `assets/dotopia/textures/block/dotium_torch_twinkle.png` (+ `.mcmeta`) | Estrelas cintilantes, 16 × 16, 24 quadros. |
| `tools/dotium/dotium-torch.py` | Gera todos os arquivos acima e imprime os pontos de ancoragem do feixe. |
| `tools/dotium/dotium-torch-preview.py` | Referência do feixe em Python e prévias em `build/dotium-preview/tocha/`. |

Os IDs `dotopia:dotium_torch` e `dotopia:dotium_wall_torch` seguem o padrão `torch`/`wall_torch` do jogo. O item único usa o ID da tocha de chão. Os IDs registrados no Lab ainda não foram publicados.

## Modelo

Unidades de modelo (1/16 de bloco). Peças de baixo para cima:

| Peça | Material | Medidas |
| --- | --- | --- |
| Pé | metal escuro | 2,5 × 0,75 × 2,5 |
| Haste | metal com a trama cruzada da empunhadura da espada | 1,8 × 6,75 × 1,8 |
| Duas faixas | liga lilás de Dotium | 2,3 de largura, em y 2,25 e 4,5 |
| Soquete | metal escuro com borda lilás | 3,2 × 1,1 × 3,2, em y 7,5 |
| Quatro garras | liga lilás, inclinadas 22° para fora | 0,7 × 2,1 nos cantos do soquete |
| Cristal | Dotium bruto, girado 45° | três degraus de 2,1, 1,3 e 0,5 de largura, até y 14,2 |
| Dois fragmentos | Dotium bruto, inclinados para fora | 1 × 2,5 e 0,9 × 1,8 |
| Estrelas | dois planos cruzados | 8 × 8, de y 8 a 16 |

- O cristal, os fragmentos e as estrelas têm `light_emission: 15` e `shade_direction_override: "up"`, então aparecem acesos e sem sombra direcional, como a chama da tocha comum. As garras têm emissão 9 e o soquete 6. O metal usa o sombreamento normal para manter o volume.
- As faces do cristal alternam entre facetas claras (perolado e lilás, com um veio ciano) e facetas geladas (ciano e azul). Por isso, qualquer ângulo mostra uma faceta de cada tipo.
- A paleta vem de `DotiumSprites.java`, `DotiumTotem.java` e da empunhadura da espada em `dotium-pulse.py`.
- Na parede, a tocha é deslocada para o bloco de apoio e inclinada −22,5° em z em torno de (0; 3,5; 8), como `template_torch_wall`. Os elementos que já giram (cristal, garras, fragmentos) usam rotação `x`/`y`/`z`. O 26.4 aplica `Rz · Ry · Rx` (`CuboidRotation.EulerXYZRotation` chama `rotationZYX`), então a inclinação da parede soma em `z` sem desmontar as peças.
- O modelo usa só alfa 0 ou 255. A camada **recortada** (cutout) basta. Não use a translúcida.
- O gerador ajusta `display` para as duas mãos, a terceira pessoa e o chão. A tocha usa o modelo 3D do bloco sem o efeito extra de `DotiumInHand`.

### Mapa da textura `dotium_torch.png`

Em unidades de UV (0 a 16; 1 unidade = 2 pixels). As faces laterais leem uma faixa vertical pela altura da peça no modelo. Assim, o brilho sobe pelos três degraus do cristal ao mesmo tempo.

| Região U × V | Uso |
| --- | --- |
| 0–4 × 0–8 | Facetas claras do cristal (V = 14,4 − y) |
| 4–8 × 0–8 | Facetas geladas do cristal (V = 14,4 − y) |
| 8–12 × 0–4 | Topos e bases do cristal |
| 8–12 × 4–16 | Laterais do metal (V = 16 − y) |
| 12–16 × 0–16 | Laterais da liga lilás (V = 16 − y) |
| 0–4 × 8–12 | Topos e bases do metal |
| 4–8 × 8–12 | Topos e bases da liga |

## Animação

- **Cristal** (`dotium_torch.png`): 24 quadros de 2 ticks com interpolação, o mesmo ciclo de 2,4 s do Dotium bruto, da barra e do totem. Um brilho branco sobe pela ponta a cada ciclo. O cristal “respira” junto, com o pico no quadro 0. O metal fica parado.
- **Estrelas** (`dotium_torch_twinkle.png`): 24 quadros de 2 ticks, sem interpolação. Três estrelas acendem em sequência ao lado e acima da ponta, cada uma por 6 quadros: ponto, cruz, estrela e de volta. As cores são as da faísca `dotium_spark`.
- Ambas são animações de textura do jogo e não precisam de código.
- `DotiumTorch.animateTick` emite faíscas `END_ROD` ocasionais sobre o cristal. O filtro normal do jogo as suprime em partículas mínimas. As motas fazem parte do feixe e continuam visíveis.

## Feixe

O feixe é geometria aditiva com cor por vértice, como o feixe do lampião e o círculo do totem. A implementação de referência são as funções `profile`, `breath`, `motes`, `link` e `node` em `tools/dotium/dotium-torch-preview.py`. Medidas em blocos, tempo em ticks de jogo (20 por segundo).

### Renderização

- O Lab compartilha `dev.dotopia.client.DotiumRenderTypes.additive()` com o lampião. `TorchBeam` grava a profundidade do núcleo estreito após o terreno opaco para proteger o feixe contra nuvens. Ligações que cruzam água usam só a fita aditiva projetada para evitar pontos brancos nas transições. Sem OIT, o cliente envia o brilho em `END_MAIN`, depois da composição das nuvens. Com OIT, usa os estágios de `AFTER_TRANSLUCENT_TERRAIN` sem repetir o desenho no fim do passe. A mistura aditiva testa profundidade sem gravá-la.
- O feixe é uma fita voltada para a câmera em torno do eixo entre os dois cristais: `lado = normalizar(eixo × (ponto − câmera))`.
- A cor vai no vértice como no lampião: `setColor(r, g, b, alfa)` com `rgb = E / max(E)` e `alfa = max(E)`. A emissão `E` de cada canal fica entre 0 e 1.

### Pontos de ancoragem

O feixe começa e termina no centro visual do cristal, (8, 11, 8) no modelo de chão. Coordenadas dentro do bloco, impressas por `dotium-torch.py`:

| Bloco | x | y | z |
| --- | --- | --- | --- |
| Chão | 0,5 | 0,6875 | 0,5 |
| Parede, `facing=east` | 0,2631 | 0,8539 | 0,5 |
| Parede, `facing=south` | 0,5 | 0,8539 | 0,2631 |
| Parede, `facing=west` | 0,7369 | 0,8539 | 0,5 |
| Parede, `facing=north` | 0,5 | 0,8539 | 0,7369 |

### Perfil e largura

- Raios a uma distância `D` da câmera: núcleo `rc = max(0,025; 0,001·D)` e halo `rg = max(0,09; 0,0034·D)`. O feixe é fino de perto e mantém 1 a 2 pixels de longe.
- Nove amostras atravessam a fita em `u ∈ {−1; −0,6; −0,3; −0,12; 0; 0,12; 0,3; 0,6; 1}`, com deslocamento lateral `u · rg`. São oito faixas.
- Emissão: `E(u) = CORE·0,75·exp(−(u·rg/rc)²) + GLOW·0,22·(1−u²)² + FRINGE·0,10·exp(−((|u|−0,72)/0,16)²)`.
  - `CORE` = (232, 252, 255), branco gelado.
  - `GLOW` = (123, 209, 255), a cor do feixe do lampião.
  - `FRINGE` = (195, 148, 255), o lilás do totem, só na borda.
- Como `rc/rg` quase não muda com a distância, a tabela abaixo (calculada a 8 blocos) vale para qualquer distância. Os valores negativos de `u` repetem os positivos.

| Fita | u | rgb | alfa |
| --- | --- | --- | --- |
| feixe | 0 | 207, 242, 255 | 247 |
| feixe | 0,12 | 204, 241, 255 | 213 |
| feixe | 0,3 | 184, 233, 255 | 106 |
| feixe | 0,6 | 155, 188, 255 | 39 |
| feixe | 1 | — | 0 |
| mota | 0 | 208, 243, 255 | 255 |
| mota | 0,12 | 206, 242, 255 | 229 |
| mota | 0,3 | 194, 237, 255 | 135 |
| mota | 0,6 | 151, 220, 255 | 31 |
| mota | 1 | — | 0 |

### Ao longo do feixe

`s` é a distância a partir do cristal da tocha **mais antiga**, e `L` é o comprimento do feixe.

- Pontas: `fim(s) = suave(0,1; 0,4; s) · suave(0,1; 0,4; L − s)`. O feixe nasce logo fora de cada cristal, sem corte.
- Respiração: `respiro(t) = 0,8 + 0,2·(0,5 + 0,5·cos(2π·t/48))`, no período do cristal.
  - **Hipótese:** a animação de textura conta ticks do cliente desde o carregamento do atlas. Por isso a fase do cristal e a do feixe podem não coincidir. O período coincide.
- Alfa de cada vértice: valor da tabela × `fim(s)` × `respiro(t)`.
- Estações: nas pontas (0; 0,1; 0,25; 0,4 e as simétricas) e a cada 1 bloco, porque a largura muda com a distância.

### Motas (sentido do caminho)

- As motas saem da tocha nova e correm para a antiga, a 0,12 bloco/tick (2,4 blocos/s), a cada 3,2 blocos. Seguir as motas leva ao começo do caminho.
- Posição: `s_k = L − ((0,12·t + φ) mod 3,2) − 3,2·k`, para `0 < s_k < L`.
- `φ` é um deslocamento por ligação, entre 0 e 3,2, para que ligações vizinhas não pulsem juntas. Por exemplo, um hash das posições.
- Cada mota é uma fita curta própria, de `s_k − 3σ` a `s_k + 3σ`, com σ = 0,22.
  - É 1,5 vez mais larga (núcleo 1,8 vez) e usa as linhas “mota” da tabela.
  - Intensidade ao longo: `exp(−((s − s_k)/σ)²) · fim(s)`.
- Desenhar a mota por cima do feixe evita subdividir o feixe inteiro.

### Conexão, chegada e desconexão

| Evento | Duração | Animação |
| --- | --- | --- |
| Conexão (tocha nova colocada) | 14 ticks | O feixe sai da tocha nova. O trecho visível vai de `s = L·(1 − easeOutCubic(idade/14))` até `L`, com frente suave de 0,3 bloco e uma faísca na frente (mota de σ = 0,3). |
| Chegada | depois de 14 ticks | O cristal antigo pisca com intensidade `1,4·exp(−(idade − 14)/5)`. |
| Desconexão (uma das tochas quebrada) | 10 ticks | O feixe recolhe para a tocha que ficou: `[0, L·(1−e)]` se a nova caiu, `[L·e, L]` se a antiga caiu, com `e = easeOutCubic(idade/10)`. O alfa é multiplicado por `1 − e`. |

### Estrela de cada tocha ligada

- Sobre o cristal de cada tocha ligada fica uma estrela aditiva de quatro pontas, voltada para a câmera.
  - Raios de 0,26 bloco nos eixos da tela e de 0,06 nas diagonais.
  - Centro com `CORE × min(1; 0,3·respiro(t) + 0,9·chegada)`. Pontas com alfa 0.
- `chegada = Σ_k exp(−(s_k/0,45)²)`, mais a piscada da conexão. O cristal “recebe” cada mota que chega.

## Implementação no Lab

Os arquivos Java ficam em `src/main/java/dev/dotopia/gameplay/dotium/`.

- `DotiumContent.registerTorch` registra chão, parede, a entidade de bloco e um único `StandingAndWallBlockItem` na aba de blocos funcionais. `DotiumTorch` usa a sustentação das tochas comuns. As duas variantes compartilham a tabela de saque e o nome traduzido.
- `TorchLink` guarda a posição anterior e o tick da ligação. O servidor envia esses dados na carga do chunk e nas atualizações padrão da entidade de bloco. A tocha não depende de `DotSync`.
- `TorchLinks.nearest` ordena os candidatos pela distância entre cristais, com desempate pela ordem natural de `BlockPos`. O servidor procura em chunks carregados e traça um raio contra formas de colisão, sem fluidos. Vidro entre as tochas bloqueia uma nova ligação. A visibilidade é avaliada na escolha do destino. Um obstáculo colocado depois encobre o feixe sem refazer a rede.
- Na quebra, o servidor separa os dependentes diretos e procura outro destino para cada um. Descendentes e trajetos cuja ausência de ciclo não pode ser confirmada por falta de chunks carregados ficam de fora. Uma tocha carregada de um mundo salvo confere a existência do destino quando o chunk dele estiver disponível. Sem destino válido, ela passa a ser raiz de outro trecho.
- `client/TorchBeam` acompanha as entidades carregadas, seleciona as 64 ligações visíveis mais próximas dentro da distância de renderização e retém as pontas por 10 ticks na quebra. `client/TorchRibbon` reutiliza duas linhas de vértices e soma os pulsos de chegada antes de desenhar uma estrela por cristal.

### Ajustes em relação à prévia

- A cada tick, o cliente verifica a altura da água em intervalos de 0,25 bloco nas ligações visíveis. Dentro da água, o feixe e as motas partem de 56% da intensidade, ganham 32% de largura e tendem ao ciano. A intensidade cai com a espessura da água entre o feixe e a câmera. Nas ligações que cruzam água, `TorchRibbon` calcula a projeção da fita e das motas na mesma grade, preservando a largura aparente e respeitando blocos opacos à frente. Uma média ponderada com raio de 0,75 bloco suaviza cor, brilho e largura nas bordas. A busca é limitada a 12 blocos por amostra. O teste de profundidade continua ocultando o trecho atrás de pedra.
- A seleção de chão usa `Block.box(6, 0, 6, 10, 14.5, 10)`. Três caixas rotacionadas por direção acompanham a inclinação na parede. Ambas as variantes emitem luz 14 e não têm colisão.
- O Minecraft 26.4 escolhe a camada pela transparência do material. A cena verifica `CUTOUT` nas duas variantes e rejeita qualquer face translúcida.
- O passe aditivo mudou de classe no Lab. A ordem dos vértices segue a face visível do lampião. A faísca perde intensidade nos 0,3 bloco à frente da fita para evitar uma borda reta. O cliente inicia a animação ao receber uma ligação recente e preserva a idade das antigas.
- A receita rende quatro tochas com um Dotium bruto sobre um graveto. Pegar Dotium bruto desbloqueia a receita. Consulte o [guia de jogo](../guides/DOTIUM.md).

## Verificação

- **Fato verificado:** o Minecraft 26.4 aceita `rotation` com `x`, `y` e `z` e ângulos livres. Conferi pelo bytecode de `CuboidModelElement$Deserializer` e de `CuboidRotation$EulerXYZRotation` no jar do Loom. A chave `shade` não existe mais; a tocha comum usa `shade_direction_override`.
- **Fato verificado:** os dois modelos, as texturas e o feixe aparecem nas prévias. O renderizador lê os JSON, aplica as rotações como o jogo (`Rz · Ry · Rx`) e mapeia as UVs como o `FaceBakery`.
- **Fato verificado:** os pontos de ancoragem do gerador e os da prévia coincidem.
- **Fato verificado:** a autoverificação `check()` da prévia passa. Ela cobre o começo da conexão, a piscada de chegada, o recolhimento e o desaparecimento após a desconexão.

### Testes no jogo

Na raiz do Lab, com JDK 25, execute um comando por vez.

```powershell
.\gradlew.bat --offline build
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle -PtorchTest=true runClient
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=dotopia:dotium_torch" runClient
```

- `TorchLinksTest` cobre alcance inclusivo, âncora fora do raio, visibilidade, ausência de destino e empate.
- `TorchScenes` usa um mundo descartável. Verifica receita, desbloqueio, colocação no chão e na parede, luz, colisão, modelos, obstrução, queda do item, sincronização e religação. Veja `*_torch-*.png` em `build/client-tests/game/screenshots/`. Compare conexão, chegada, motas, partículas mínimas, água e vidro, quebra e religação. As últimas capturas mostram o cristal de perto, o item solto no chão, uma grade de 90 tochas e o feixe atravessando uma cascata com pedra à frente (`torch-waterfall`). As capturas `torch-clouds-noon` e `torch-clouds-midnight` mostram o feixe contra o céu com nuvens. A cena `torch-water-diagonal` verifica visualmente as transições na entrada e na saída da água.
- `HeldItemScenes` grava `*_held-dotopia_dotium_torch-*.png` no mesmo diretório. Confira as mãos isoladas e juntas, a terceira pessoa, a água e o céu.
- Na validação com dois clientes locais por TCP, o convidado recebeu as ligações existentes, uma colocação nova e a religação após a quebra. O teste usou o servidor integrado e o endereço de loopback. A comunicação entre duas máquinas e o desempenho em hardware diferente ainda precisam de validação.

## Regenerar

Na raiz do repositório, com Python 3, Pillow, NumPy e imageio-ffmpeg:

```powershell
python tools/dotium/dotium-torch.py
python tools/dotium/dotium-torch-preview.py
```

O primeiro comando regrava os modelos, os estados e as texturas. O segundo grava `tocha.png`, `detalhe.png`, `detalhe.mp4`, `caminho.png` e `caminho.mp4` em `build/dotium-preview/tocha/` em cerca de 2 minutos. As mídias desta página são cópias dessas prévias.

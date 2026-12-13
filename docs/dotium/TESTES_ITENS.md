# Testes visuais de itens no Dotopia-Lab

Use estas cenas para revisar itens novos ou mudanças de modelo, animação, brilho e partículas. O teste usa o cliente Fabric 26.4 com um mundo descartável em `build/client-tests/game`. O código de teste fica fora do JAR de jogo.

## Executar

No PowerShell, na raiz do laboratório, troque o ID de exemplo pelo de qualquer item registrado. O primeiro comando de teste coloca o mesmo item nas duas mãos. O segundo compara dois itens e grava 125 quadros opcionais da troca.

```powershell
$env:JAVA_HOME = "$HOME\.jdks\jdk-25.0.5.1+2"
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=dotopia:raw_dotium" runClient
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=minecraft:diamond" "-PoffhandItem=dotopia:raw_dotium" -PdotiumPreview=true runClient
```

Sem `-PheldItem`, o teste completo do [Dotium](DOT_ORE.md) também verifica geração, mineração, sons e fundição. O modo por ID pula essas verificações específicas e usa a pilha padrão de cada item nas cenas compartilhadas.

## Espada de Dotium

[Ver a coleta, o saque e o golpe](media/Espada-Dotium.mp4) · [Comparar com o Dotium bruto](media/Espada-Dotium.png)

```powershell
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=dotopia:dotium_sword" "-PoffhandItem=dotopia:raw_dotium" -PdotiumPreview=true runClient
```

Antes das cenas compartilhadas, o jogador caminha até a espada no chão. O teste confirma que o item desapareceu do mundo e entrou na mão principal. Em seguida, define as cargas de 0 a 3 para conferir as faixas ciano, simula um golpe no ar e captura a espada com partículas mínimas. A prévia grava também `sword-000.png` até `sword-144.png`. As cargas são simuladas para testar o visual sem depender de acertos em criaturas.

Na coleta, procure uma espiral curta de luz. Ao equipar, a mão ergue a espada e gira o pulso. As faíscas devem acompanhar a lâmina durante o golpe e sumir com partículas mínimas. As faixas de carga continuam visíveis.

## Reanimação do Dot

```powershell
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle -PrevivalTest=true -PdotiumPreview=true runClient
```

Com o avatar ligado, a cena prepara uma sala em mundo descartável na dificuldade pacífica, adianta a fome e usa os controles do cliente em sobrevivência. Testa `/dotrevive` com o Dot vivo, preservação da fome e do inventário, alimentação com bruto e minério, Totem preservado com o Dot vivo, morte, consumo do Totem, eventos de áudio e retorno alimentado. A segunda reanimação usa partículas mínimas. A prévia opcional grava `ritual-000.png` a `ritual-404.png` em `build/client-tests/game/screenshots/`. A cena renderiza três quadros por tick, nas frações 0, 1/3 e 2/3. Use 60 fps ao montar o vídeo. A captura pode levar mais tempo que a reprodução.

Confira os olhos fechados durante a subida, a transição suave do feixe até o Dot e o brilho circular no piso. Observe o contorno das linhas mais distantes durante a rotação. Na segunda reanimação, confira se o círculo reaparece com partículas mínimas no mesmo local.

## Totem de Dotium

[Ver o totem no chão e na mão](media/Totem-Dotium.mp4) · [Ver a receita na bancada](media/Totem-receita.png)

```powershell
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=dotopia:dotium_totem" "-PoffhandItem=dotopia:raw_dotium" -PdotiumPreview=true runClient
```

O Dotium bruto libera a receita. Use quatro unidades nos cantos, quatro blocos de Minério de Dotium no meio das bordas e uma esmeralda no centro. Para obter os blocos, use uma picareta de ferro ou superior com Toque Suave. Para reanimar o Dot, veja [Fome e reanimação](../guides/DOTIUM.md#fome-e-reanimação).

A cena abre a bancada, testa o centro com diamante e depois com esmeralda, retira o totem e verifica o consumo dos ingredientes. A prévia grava `totem-000.png` a `totem-159.png` a 20 quadros por segundo. Confira as asas, a pulsação do cristal e os quatro fragmentos em órbita. Com partículas mínimas, as asas e o cristal continuam animados e os efeitos ao redor desaparecem.

## Conferir as capturas

Abra `build/client-tests/game/screenshots` e procure por `held-` seguido dos IDs. Os dois-pontos viram sublinhados. Repetir o mesmo teste pode substituir as imagens. Salve as referências que quiser manter fora de `build`.

| Cena | Conferência visual |
| --- | --- |
| equip, hands | Entrada e repouso, escala, rotação, brilho e frequência das partículas. |
| main-only, off-only | Encaixe do primeiro item em cada mão e ausência de efeitos residuais na outra. |
| third-person | Posição em relação ao braço e ausência de mãos duplicadas. |
| water | Água atrás de vidro deve ficar atrás da silhueta opaca. |
| sky e sky-45 até sky-315 | Verifique os oito ângulos. Procure uma nuvem alinhada com o item e confirme que ela não atravessa os pixels opacos. |
| hand-000 a hand-124 | Com a prévia habilitada, confira a troca e a continuidade da animação a 20 quadros por segundo. |

O teste verifica os IDs e o equipamento no cliente. A avaliação das imagens é visual. A posição das nuvens, as skins e as partículas variam. Um item comum mantém a renderização própria do Minecraft. Não espere que ele herde os braços, a emissão de luz ou os efeitos do Dotium.

## Referências aprovadas do Dotium

[Mãos e partículas](media/Dotium.png) · [Animação](media/Dotium.mp4) · [Água](media/Dotium-agua.png) · [Nuvens](media/Dotium-nuvens.png) · [Defeito antigo de profundidade](media/Dotium-antes.png)

As cenas ficam em `tools/dot-ore-test/java/dev/dotopia/gameplay/dotium/HeldItemScenes.java`. A entrada do Fabric em `DotOreGameTest.java` chama o mesmo conjunto de cenas nos dois modos. Essa separação permite testar materiais que não possuem bloco ou receitas.

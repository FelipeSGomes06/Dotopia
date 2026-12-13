# Lampião de Dotium

Minecraft Java 26.4 · Fabric · Referência técnica da V1

![Feixe de Dotium a 68 blocos](media/Lampiao.png)

[Ver o balanço, o interruptor e a obstrução do feixe](media/Lampiao.mp4)

Use `/give @s dotopia:dotium_lantern` ou procure o lampião na aba de ferramentas e utilidades. O lampião novo vem aceso. Segure em qualquer mão e use o botão direito para alternar o estado, que fica salvo no próprio item. A mão principal tem prioridade se os dois lampiões estiverem acesos.

## Bancada de trabalho

| Esquerda | Centro | Direita |
| --- | --- | --- |
| | Barra de ferro | |
| Barra de ferro | Dotium bruto | Barra de ferro |
| Barra de ferro | Barra de ferro | Barra de ferro |

## Luz e movimento

O corpo gira em torno da alça, com balanço suave em repouso e maior durante a caminhada. O foco acompanha a mira. A luz incide nas superfícies do terreno, com queda de intensidade de 80 até 96 blocos. O círculo é mais nítido numa parede perpendicular à mira. O alcance visível depende da distância de renderização e da neblina.

Em terceira pessoa, `LanternArmMixin` ergue o braço que segura o lampião, mesmo com o interruptor desligado. A pose usa o equipamento de cada jogador e acompanha levemente a inclinação da cabeça. `LanternGripMixin` compensa a rotação do braço na palma da mão para deixar a alça apoiada e o corpo pendurado. A primeira pessoa continua usando `DotiumGrip`.

Para quem observa outro jogador, o início do feixe vem do centro do cristal na transformação final de `LanternModel`, já com o movimento da mão e o balanço da alça. `LanternLight.Emitter` usa essa mesma transformação. O alvo continua na linha de visão do portador.

O cliente traça um raio central para o feixe e usa a profundidade do terreno para a iluminação em primeira pessoa. Em terceira pessoa, uma grade de 9 × 9 raios aproxima a sombra a partir do jogador. A luz não altera os níveis de iluminação do mundo nem o surgimento de criaturas. O efeito foi feito para o renderizador padrão do Minecraft utilizado no Lab. Mods que substituem os shaders de terreno podem exigir adaptação.

O gerador `python tools/dotium/dotium-lantern.py` recria o modelo de cubos e os mapeamentos de textura. O atlas de blocos usa referências ao cristal animado e à faísca existentes.

## Verificação no cliente isolado

Com JDK 25, execute na raiz do repositório.

```powershell
.\gradlew.bat --offline build
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle -PlanternTest=true -PdotiumPreview=true runClient
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=dotopia:dotium_lantern" runClient
```

A cena do túnel testa o interruptor, a parede a 68 blocos e a barreira parcial a 10 blocos. A opção de prévia salva 125 quadros em `build/client-tests/game/screenshots/lantern-000.png` até `lantern-124.png`. O último comando executa as [cenas de mão e câmera](TESTES_ITENS.md).

Nas capturas `lantern-guest-side` e `lantern-guest-offhand`, confira de perfil o jogador remoto simulado. A alça deve tocar a mão, e o feixe deve partir do cristal nas duas posições. Em `lantern-guest-off`, o braço continua erguido e o feixe desaparece.

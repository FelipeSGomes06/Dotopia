# Testes visuais de itens no Dotopia-Lab

Use estas cenas para revisar itens novos ou mudanças de modelo, animação, brilho e partículas. O teste usa o cliente Fabric 26.4 com um mundo descartável em `build/client-tests/game`. O código de teste fica fora do JAR de jogo.

## Executar

No PowerShell, na raiz do laboratório, troque o ID de exemplo pelo de qualquer item registrado. O primeiro comando de teste coloca o mesmo item nas duas mãos. O segundo compara dois itens e grava 125 quadros opcionais da troca.

```powershell
$env:JAVA_HOME = "$HOME\.jdks\jdk-25.0.5.1+2"
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=dotopia:raw_dotium" runClient
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=minecraft:diamond" "-PoffhandItem=dotopia:raw_dotium" -PdotiumPreview=true runClient
```

Sem `-PheldItem`, o teste completo do [Dotium](DOT_ORE.md) também verifica geração, mineração, sons e fundição. O modo por ID pula essas verificações específicas. Ele usa a pilha padrão de cada item e não simula ações especiais de uso.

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

[Mãos e partículas](Dotium.png) · [Animação](Dotium.mp4) · [Água](Dotium-agua.png) · [Nuvens](Dotium-nuvens.png) · [Defeito antigo de profundidade](Dotium-antes.png)

As cenas ficam em `tools/dot-ore-test/java/dev/dotopia/HeldItemScenes.java`. A entrada do Fabric em `DotOreGameTest.java` chama o mesmo conjunto de cenas nos dois modos. Essa separação permite testar materiais que não possuem bloco ou receitas.

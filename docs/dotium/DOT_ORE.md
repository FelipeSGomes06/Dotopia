# Dotium Ore · Referência técnica

> Registro original do Dotopia-Lab, integrado à V1 e reorganizado na `main`. As seções de validação e patches abaixo registram o histórico; não reaplique patches antigos. Para jogar, veja [o guia de Dotium](../guides/DOTIUM.md).

11 de dezembro de 2026 • Minecraft Java 26.4 • Fabric Loader 0.20.1 • Fabric API 0.169.2+26.4 • JDK 25

![O personagem segura o Dotium bruto na mão esquerda e a barra na direita](media/Dotium.png)

[Assistir à troca de itens e aos reflexos na caverna](media/Dotium.mp4) · [Ver o minério na mão](media/Dotium-minerio.png)

## Jogar no laboratório

Abra `tools/lab/Iniciar Dotopia Lab.bat` (o atalho volta para a raiz do repositório). O atalho pressupõe JDK 25 e dependências no cache local do Gradle; alternativamente, execute o wrapper conforme [CONTRIBUTING.md](../CONTRIBUTING.md). Crie um mundo de teste. O minério está na aba de blocos naturais. O bruto e a barra estão nos ingredientes.

| Em inglês | Em português | Comando em um mundo com comandos habilitados |
| --- | --- | --- |
| Dotium Ore | Minério de Dotium | `/give @s dotopia:dot_ore` |
| Raw Dotium | Dotium bruto | `/give @s dotopia:raw_dotium` |
| Dotium Ingot | Barra de Dotium | `/give @s dotopia:dotium_ingot` |

Historicamente, o clone local partiu do commit `f0c7447235e3f7e09898547c2f5ebdcd6bbe16e1` na branch `codex/dot-ore`. Naquele laboratório ainda não havia remoto Git; hoje o código integra a `main`. Os mundos e as configurações ficam em `run` dentro do clone. A configuração inicial daquele laboratório usava a porta 18766 e desativa voz, síntese e comandos da API do Dot. O token é gerado pelo mod localmente. Essas opções não alteram o JAR. O laboratório compartilha o JDK e os caches de dependências do PC.

## Decisões de jogo

- Preservei o ID `dotopia:dot_ore` ao renomear o bloco para manter as pilhas e os blocos já colocados. A camada animada dos cristais tem brilho máximo independente da pedra. O bloco ilumina a área no nível 9.
- As faces expostas emitem faíscas brancas. Uma picareta válida ativa partículas no primeiro golpe. A coleta tem uma rajada de partículas e três notas de cristal.
- A picareta de ferro ou superior rende uma unidade de Dotium bruto. Fortuna pode aumentar a quantidade. Toque Suave conserva o bloco. Ferramentas inadequadas não dão item.
- Uma unidade de Dotium bruto vira uma barra na fornalha ou no alto-forno. Usei o padrão do ferro no Minecraft 26.4 para tempo, experiência e desbloqueio no livro de receitas. Não há receitas de bancada.
- Desenhei os itens em 32 × 32 com facetas brancas, lilás e ciano inspiradas nas duas referências. As 24 imagens da textura formam um ciclo de 2,4 segundos. Para gerar as texturas novamente, rode `java tools/dotium/DotiumSprites.java` na raiz do repositório com JDK 25.
- Em primeira pessoa, o jogo desenha a mão da skin do jogador junto ao Dotium. O braço acompanha o movimento do item e respeita a opção de mostrar a manga em cada lado. O encaixe considera os modelos de braço largo e fino. O braço extra só aparece para o jogador local visível, fora do modo espectador. Em terceira pessoa o personagem já tem braços, então essa camada fica desativada.
- Equipar uma das três formas inicia uma elevação com rotação de 13 ticks. O brilho continua com o item na mão principal ou secundária. As faíscas menores usam as partículas do minério, e as estrelas acompanham a geometria da mão. A opção de partículas mínimas oculta esses enfeites.
- Aumentei em 20% as partículas contínuas por mão. As estrelas passaram de 10 para 12 no modo normal e de 5 para 6 no reduzido. A chance de soltar uma faísca por tick em primeira pessoa passou de 1/12 para 1/10. Mantive a rajada inicial de três faíscas, o tamanho, a intensidade e o efeito do bloco colocado.
- O brilho na mão é visual. Ele mantém o cristal visível no escuro sem mudar a iluminação do mundo. Só o bloco colocado emite luz de nível 9.
- Em novas regiões do Overworld, há quatro tentativas por chunk, com tamanho de veio configurado em 5 e origem entre Y 8 e 48. A geração substitui rochas da tag `stone_ore_replaceables`. A distribuição inicial pode ser ajustada nos arquivos de `worldgen`.
- A V1 suporta single-player e LAN no servidor integrado. Todos os participantes precisam do mod; os testes de rede posteriores estão no [relatório Integration 05](../integration/integration-05-report.md). Use um mundo separado para evitar perda de blocos ao remover o mod.

## Profundidade do Dotium na mão

[Antes, com a nuvem atravessando o cristal](media/Dotium-antes.png) · [Nuvens após a correção](media/Dotium-nuvens.png) · [Água atrás dos itens](media/Dotium-agua.png)

Reproduzi o defeito em terceira pessoa com a câmera frontal. A camada `RenderTypes.eyes` sozinha deixava a composição de superfícies transparentes atingir os pixels do item. A camada `itemCutout` sozinha corrigiu a oclusão, mas escureceu as facetas. A versão final prepara as duas passagens ao carregar os modelos. A primeira grava a profundidade da silhueta e a segunda mantém o brilho. A pedra permanece separada e o bloco colocado no mundo continua com o modelo anterior.

O teste visual adiciona uma parede de água atrás de vidro e uma plataforma elevada com oito ângulos de câmera. Confira as capturas `dotium-water` e `dotium-sky*` em `build/client-tests/game/screenshots`. A posição das nuvens varia entre execuções. É necessário verificar visualmente os contornos nas imagens.

## Som do Dotium Ore

[Ouvir a prévia de duas minerações](media/Dot-Ore.wav) · [Comparar a versão anterior com a nova](media/Dot-Ore-comparacao.wav)

Na comparação, as duas primeiras minerações são da versão anterior. A nova começa perto de 5 s. Ajustei o volume integrado de ambas para cerca de −22 LUFS nessa demonstração. A prévia usa os mesmos volumes relativos do cliente, sem captar outros sons do computador.

O som de mineração usa nove gravações sintetizadas para o Dotium Ore. Há quatro variações de impacto, três de fratura e duas da sequência de coleta. Os golpes misturam o contato da pedra e os estalos de pequenas lascas, sem a variação brusca de tom da primeira versão. Para suavizar a coleta, fiz as três notas (Mi, Si, Mi) se sobreporem com ataques graduais e ressonâncias levemente desafinadas. O som ainda é sintetizado. Colocação, passos e queda continuam usando os sons de ametista do jogo.

Os arquivos OGG Vorbis são mono a 48 kHz para o jogo posicionar cada som na origem. O `sounds.json` compensa os multiplicadores de altura do Minecraft 26.4 para golpe e quebra. A coleta usa o evento de mineração bem-sucedida do servidor integrado. Os três eventos têm legendas em português e inglês. A prévia WAV combina os OGG decodificados em duas sequências, nas proporções de volume verificadas no cliente. O volume geral da prévia foi normalizado.

Para alterar os timbres, ajuste `tools/dotium/dot-ore-sounds.py` e execute `python tools/dotium/dot-ore-sounds.py` na raiz. O script gera novamente os nove efeitos e a prévia, usando NumPy, SciPy e imageio-ffmpeg. Nenhuma dessas dependências é necessária para jogar. O código e os sons gerados são originais, sem amostras de terceiros.

## Verificação original do Lab (histórico)

Para reutilizar as cenas com outros itens, siga o [guia de testes visuais](TESTES_ITENS.md).

A compilação passou e os sete testes do projeto também. O teste adicional do Fabric criou um mundo de terreno normal, verificou a geração, a luz e o item, simulou a quebra em sobrevivência e capturou a imagem acima numa câmara preparada. O teste também simula a picareta de ferro com o controle de ataque do cliente, confere as nove variantes carregadas e verifica a reprodução dos eventos de impacto, quebra e coleta. A mão, as picaretas de madeira, pedra, cobre e ouro e o machado de ferro deram zero. As picaretas de ferro, diamante e netherita deram uma unidade bruta cada. Verifiquei o bloco com Toque Suave, os resultados das receitas de fornalha e alto-forno e a exibição em terceira pessoa. Conferi nas capturas em primeira pessoa o minério, o bruto e a barra em cada mão, inclusive com as duas ocupadas. Não fiz teste estatístico de Fortuna.

Para repetir no PowerShell na raiz do clone, com o JDK 25 disponível, execute

```powershell
$env:JAVA_HOME = "$HOME\.jdks\jdk-25.0.5.1+2"
.\gradlew.bat --offline build
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle runClient
```

A opção Gradle `-PdotiumPreview=true` grava também 125 quadros do jogo na pasta de capturas, sem redimensionar a janela. O teste de integração usa `build/client-tests/game` e a porta 18765. O JAR de jogo fica em `build/libs` e exclui o teste.

## Integração pelo Claude (histórico — não executar na V1 consolidada)

O pacote original continha o JAR, as prévias e dois patches alternativos. Os dois patches abaixo já foram integrados; ficam apenas como referência histórica.

- `dotium.patch` inclui tudo desde a base original `f0c7447`.
- `dotium-particulas.patch` aplica somente o aumento das partículas à versão com profundidade corrigida em `cb69231`.

Os patches incluem os arquivos do mod, os geradores e o teste. O launcher e as configurações locais ficam no laboratório. O procedimento original para a base anterior era

```powershell
$patch = "$HOME\.codex\entregas-para-claude\Dotopia-Dotium-Particulas-2026-12-11\dotium.patch"
git apply --check "$patch"
if ($LASTEXITCODE -eq 0) { git apply "$patch" }
```

Não execute esses comandos sobre a V1 atual. Para adaptar experimentos locais, veja [REPOSITORY_MIGRATION.md](../REPOSITORY_MIGRATION.md). O JAR mantém o identificador `dotopia`. Carregue apenas uma versão por instância.

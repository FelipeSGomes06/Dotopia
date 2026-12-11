# Dot Ore · Dotopia Lab

11 de dezembro de 2026 • Minecraft Java 26.4 • Fabric Loader 0.20.1 • Fabric API 0.169.2+26.4 • JDK 25

![Dot Ore no mundo de teste](Dot-Ore.png)

## Jogar no laboratório

Abra `Iniciar Dotopia Lab.bat` na raiz do clone. O arquivo usa o JDK 25 instalado neste PC e o cache local do Gradle. Crie um mundo de teste. Na aba de blocos naturais procure **Minério de Dot** ou, se tiver comandos habilitados no mundo, use `/give @s dotopia:dot_ore 1`.

O clone local partiu do commit `f0c7447235e3f7e09898547c2f5ebdcd6bbe16e1` na branch `codex/dot-ore`. Não há remoto Git. Os mundos e as configurações ficam em `run` dentro do clone. A configuração inicial do laboratório usa a porta 18766 e desativa voz, síntese e comandos da API do Dot. O token é gerado pelo mod localmente. Essas opções não alteram o JAR. O laboratório compartilha o JDK e os caches de dependências do PC.

## Decisões de jogo

- O bloco e seu item usam `dotopia:dot_ore`. A camada animada dos cristais tem brilho máximo independente da pedra. O bloco ilumina a área no nível 9.
- As faces expostas emitem faíscas brancas. Uma picareta válida ativa partículas no primeiro golpe. A coleta tem uma rajada de partículas e três notas de cristal.
- Em sobrevivência, ferro, diamante e netherita rendem uma unidade do próprio bloco. A ferramenta errada pode quebrar o bloco e perde o minério, como na mineração padrão. Sem item bruto, bônus de Fortuna, receitas ou fundição.
- Em novas regiões do Overworld, há quatro tentativas por chunk, com tamanho de veio configurado em 5 e origem entre Y 8 e 48. A geração substitui rochas da tag `stone_ore_replaceables`. A distribuição inicial pode ser ajustada nos arquivos de `worldgen`.
- O escopo continua sendo o cliente e o servidor integrado para um jogador. O novo registro de bloco pode exigir o mesmo mod nos visitantes da LAN. Não foi testado em rede. Use um mundo separado para evitar perda de blocos ao remover o mod.

## Som do Dot Ore

[Ouvir a prévia de duas minerações](Dot-Ore.wav) · [Comparar a versão anterior com a nova](Dot-Ore-comparacao.wav)

Na comparação, as duas primeiras minerações são da versão anterior. A nova começa perto de 5 s. Ajustei o volume integrado de ambas para cerca de −22 LUFS nessa demonstração. A prévia usa os mesmos volumes relativos do cliente, sem captar outros sons do computador.

O som de mineração usa nove gravações sintetizadas para o Dot Ore. Há quatro variações de impacto, três de fratura e duas da sequência de coleta. Os golpes misturam o contato da pedra e os estalos de pequenas lascas, sem a variação brusca de tom da primeira versão. Para suavizar a coleta, fiz as três notas (Mi, Si, Mi) se sobreporem com ataques graduais e ressonâncias levemente desafinadas. O som ainda é sintetizado. Colocação, passos e queda continuam usando os sons de ametista do jogo.

Os arquivos OGG Vorbis são mono a 48 kHz para o jogo posicionar cada som na origem. O `sounds.json` compensa os multiplicadores de altura do Minecraft 26.4 para golpe e quebra. A coleta usa o evento de mineração bem-sucedida do servidor integrado. Os três eventos têm legendas em português e inglês. A prévia WAV combina os OGG decodificados em duas sequências, nas proporções de volume verificadas no cliente. O volume geral da prévia foi normalizado.

Para alterar os timbres, ajuste `tools/dot-ore-sounds.py` e execute `python tools/dot-ore-sounds.py` na raiz. O script gera novamente os nove efeitos e a prévia, usando NumPy, SciPy e imageio-ffmpeg. Nenhuma dessas dependências é necessária para jogar. O código e os sons gerados são originais, sem amostras de terceiros.

## Verificação

A compilação passou e os sete testes do projeto também. O teste adicional do Fabric criou um mundo de terreno normal, verificou a geração, a luz e o item, simulou a quebra em sobrevivência e capturou a imagem acima numa câmara preparada. O teste também simula a picareta de ferro com o controle de ataque do cliente, confere as nove variantes carregadas e verifica a reprodução dos eventos de impacto, quebra e coleta. A mão, as picaretas de madeira, pedra, cobre e ouro e o machado de ferro deram zero. As picaretas de ferro, diamante e netherita deram um bloco cada.

Para repetir no PowerShell na raiz do clone, com o JDK 25 disponível, execute

```powershell
$env:JAVA_HOME = "$HOME\.jdks\jdk-25.0.5.1+2"
.\gradlew.bat --offline build
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle runClient
```

O teste de integração usa `build/client-tests/game` e a porta 18765. O JAR de jogo fica em `build/libs` e exclui o teste.

## Integração pelo Claude

O pacote externo contém o patch completo com as fontes, recursos e teste opcional, uma captura, a prévia e o JAR para teste. Para atualizar a versão inicial do minério sem som próprio, use somente `dot-ore-audio.patch`. Se já estiver com o primeiro áudio personalizado (revisão `9e08a8c`), use somente `suavizar.patch`. O launcher local fica somente no clone. O patch foi validado em um índice separado na revisão de origem. Somente o Claude deve aplicar as alterações no projeto original. Na raiz da cópia que ele mantém, pode conferir e aplicar com

```powershell
$patch = "$HOME\.codex\entregas-para-claude\Dotopia-Dot-Ore-Audio-Suave-2026-12-11\dot-ore.patch"
git apply --check "$patch"
if ($LASTEXITCODE -eq 0) { git apply "$patch" }
```

Se houver conflito com mudanças recentes, preserve os registros existentes e mescle as entradas de idioma e de inicialização. Execute os testes acima após a integração. O JAR mantém o identificador `dotopia`. Carregue apenas uma versão por instância.

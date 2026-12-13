# DOTOPIA · Integration 04.1

## Resultado de 12 de dezembro de 2026

Código local ee74dd19044b9b01f335303a21380eb63b3e673b em feature/companion-customization. Patch cumulativo integration-04.1.patch desde 5c2f920d7848052dc7517d74f95bed78f552aa94. O registro de 04 ao final é histórico. Os resultados abaixo atualizam os bloqueios e controles anteriores.

**Gradle clean build** passou com 102 testes, 93 anteriores e nove novos, sem falhas, erros ou omissões. O JAR final foi recompilado depois de remover os comandos de QA, contadores e capturas. Sem mudanças no Companion Core, assets, README ou metadados.

### API e sessão

O 000 era ausência de resposta na chamada externa ao ambiente do cliente. O servidor usa loopback e a configuração indicava 8765. Com o mesmo cliente 04 ativo, o comando isolado terminou em curl 28 enquanto o teste lançado junto ao Gradle obteve 401 anônimo e passou nas 16 verificações do script tools/dot-test.ps1. Na 04.1 repetimos o smoke com sucesso nas sessões Vulkan de 6 e 16 chunks. O teste usou uma cópia do mundo. A verificação de fala confirmou mensagem no chat com TTS indisponível. Agente externo, microfone e síntese de voz continuam sem validação. Consulte QA/diagnostico-core.md e os registros de smoke sem credenciais.

### GPU e ciclo de vida

O Fabric mantém um pool de superfícies por índice e reinicia o índice em cada frame. Em uma grade estável, o herói e cada miniatura recebem superfícies separadas. A inspeção não comprovou recriação a cada alternância entre chamadas na 04. A ordem pode mudar enquanto GLBs chegam, ao mudar abas ou ao retirar uma prévia. Por isso o estado de renderização agora pertence ao visor, independente da posição no pool.

Cada AvatarPreview mantém uma cena por modelo atual. A tela mantém o herói e no máximo 11 miniaturas. A troca de aba descarta as referências das miniaturas e invalida callbacks. Fechar libera também o herói. Frames já enviados podem terminar com a cena anterior. O Fabric fecha as superfícies e texturas de destino. Não introduzimos cache global ou outro renderer. O tempo e o AvatarAnimator são preservados nas trocas compatíveis de cor, material e acessório. Novo corpo ou olhos exigem novas ligações de animação. Uma pose nova acompanha cada modelo. As miniaturas entram sem redimensionar a textura a cada quadro da transição.

A última composição válida permanece visível durante a carga ou em erro. A confirmação exige correspondência exata com o rascunho, sem trabalho pendente ou erro. A mesma escolha não dispara carga redundante. A galeria aguarda 90 ms para evitar trabalho em abas transitórias. A prévia principal responde imediatamente ao pedido.

### Uso e acessibilidade

O layout aprovado foi preservado. Olhos e materiais têm legendas. Opções têm nomes localizados, dica no foco e mensagem para o narrador. A e D giram, menos e igual alteram o zoom e R restaura a câmera. Os cinco botões discretos também funcionam pelo mouse. Arrastar e rolar permanecem disponíveis. O limite de aproximação considera a extensão da geometria com acessórios. A verificação numérica usou as 44 combinações de corpo e acessório, 24 amostras animadas por combinação com rotação horizontal conservadora e zoom máximo. Não equivale a inspecionar todas as 1.760 combinações no jogo.

### Sessões no Minecraft 26.4

Entradas automatizadas no cliente de desenvolvimento usando KeyMapping.click e eventos de mouse. Em cada ciclo abrimos com B, alternamos dez vezes as abas e solicitamos 11 corpos em sequência, arrastamos, usamos a roda e restauramos a câmera. Selecionamos coroa, retornamos a Corpo e verificamos a prévia e as 11 miniaturas. Alternamos salvar e cancelar. A cada fechamento conferimos o modelo persistido em memória. As capturas por corpo e os arquivos de telemetria ficam em QA e Screenshots.

| Execução | Idioma e escala | Ciclos | Desenhos | Renderers criados | Heap amostrado em MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| Vulkan 6 chunks antes da espera de galeria | pt-BR 2 | 12 | 17.451 | 725 | 364–1.455 |
| OpenGL 6 chunks | en-US 3 | 12 | 13.998 | 527 | 369–1.284 |
| Vulkan 16 chunks | pt-BR 2 | 12 | 15.831 | 538 | 326–915 |

Ao todo, 36 fechamentos corretos, 18 salvamentos e 18 cancelamentos. Cada rodada percorreu os 11 corpos. Os 12 ciclos da primeira rodada usaram a versão intermediária. Os outros 24 incluíram a espera de galeria. O limite foi de 60 FPS, com janela 1280 × 720. Os dados são observações de execuções distintas. Não isolam um ganho percentual de desempenho. Uma execução adicional com códigos de clique incorretos manteve a grade fixa. Foi excluída dos ciclos e serviu apenas para medir 32.270 desenhos com 12 renderers na mesma grade (stressPT.csv).

Amostras da JVM a cada 20 ticks, em bytes. Heap inclui o jogo, carregamento do mundo e mod. Buffers da JVM não medem VRAM. Não foi medido o consumo exclusivo de GPU nem executado teste de longa duração. As contagens são cumulativas, não representam renderers vivos.

### Investigação de VK_ERROR_DEVICE_LOST

Na 04, em 12/12 às 16h27, a exceção ocorreu na espera de semáforo durante a reciclagem de StagedVertexBuffer. O avatar havia carregado cerca de um segundo antes. A abertura programada exigia 75 ticks dentro do mundo e o registro não comprova que a tela chegou a abrir. A pilha indica o ponto de detecção, sem identificar a origem do trabalho de GPU. O aviso da camada Vulkan do Overwolf ignorada também aparece em sessões bem-sucedidas. Não há causa raiz confirmada. Não alteramos driver nem overlay.

Nenhuma nova perda de dispositivo nas execuções registradas em 04.1, inclusive com 16 chunks. Isso não prova correção definitiva. Para continuar a investigação, repetir em 16 chunks com a configuração original de FPS, comparando 03 e 04.1 no mesmo mundo e driver. Registrar falhas antes e depois de abrir a tela, tempos, uso de VRAM e eventos de driver. A versão de desenvolvimento usou NVIDIA 610.88.

### Evidência e reprodução

O MP4 contém 440 capturas reais do framebuffer a 20 quadros por segundo, sem áudio. Mostra abertura, rotação, zoom, escolha de coelho, olhos de ponto, rosa, material felpudo, gravata e aplicação no mundo. O roteiro de entrada foi automatizado. Os comandos de teste ficaram fora do JAR final.

Criar uma branch local a partir da base exata. Executar git apply --check integration-04.1.patch e depois git apply integration-04.1.patch. Não aplicar sobre quem já recebeu 04. Com JDK 25, executar .\gradlew.bat clean build e .\gradlew.bat runClient. Conferir a câmera, seleção, cancelamento e persistência com B em mundo local. Verificar manualmente narrador, remapeamento e navegação por teclado no ambiente do jogador.

**Pendência para a Integration 05:** revisar créditos de Breno Redusino e Felipe Gomes, descrição e metadados do mod. A etapa não foi iniciada.

---

## Histórico da Integration 04 original


Implementação local em feature/companion-customization, código 9faf5c36f280d5759d1d0425e6d5e4f06277e3ff.
Patch cumulativo integration-04.patch sobre 5c2f920d7848052dc7517d74f95bed78f552aa94. Sem publicação. Aguardando QA final de Breno e Felipe.

## Uso e decisões

Em mundo local com avatar habilitado, pressione B (configurável em Controles, Diversos). Arraste para girar e use a roda para aproximar. Tab e Shift+Tab percorrem os controles, setas movem o foco, Enter ou Espaço ativam, A e D giram, Esc cancela. O jogo continua em andamento durante a edição.

O primeiro mockup orientou o painel grafite, seleção menta, título marfim, galeria e ordem Corpo, Olhos, Cor, Material e Acessórios. O fundo mostra o mundo atual com o desfoque configurado pelo jogador. Mantivemos a fonte do jogo, a cor original dos fones e as dez cores V1. Não há bege na release. A esfera ocupa a segunda posição. As miniaturas de corpo omitem o acessório para mostrar a silhueta. A prévia grande mantém a composição completa.

## Implementação

AvatarCatalog lê release_v1 em ordem. AppearanceEditor mantém um rascunho imutável por seleção, uma carga ativa e a última solicitação. Uma geração por galeria descarta callbacks obsoletos. O carregamento de GLBs ocorre fora da thread gráfica. Salvar exige o mesmo modelo já carregado, grava primeiro e troca a referência de mundo no cliente. A revisão impede que uma carga inicial atrasada reverta a escolha. O Core e a sessão não são reiniciados.

AvatarSettings preserva chaves desconhecidas e configurações válidas em dotopia-avatar.json, repara campos inválidos e cria cópia de segurança de JSON ilegível ao salvar. A gravação usa arquivo temporário ao lado do destino, movimento atômico quando disponível e substituição comum se não suportado. O arquivo dotopia.json do Core permanece separado.

AvatarPreview usa PictureInPictureRendererRegistry do Fabric e o AvatarRenderer existente, com luz cheia, câmera, pose e relógio próprios. A animação idle inclui piscadas e inclinações. A troca produz um pequeno impulso vertical. O Fabric administra as superfícies de renderização. Fechar invalida callbacks e solta as referências da galeria.

## Verificação em 12 de dezembro de 2026

- JDK 25, Minecraft 26.4, Fabric Loader 0.20.1, API 0.169.2+26.4, Loom 1.19.7. Gradle offline build aprovado. 93 testes JUnit, 82 preservados e 11 novos, sem erros, falhas ou omissões. Inclui falhas de carga e escrita, restauração, cancelamento, seleção rápida, isolamento do arquivo do Core e layout em seis dimensões.
- Cliente de desenvolvimento em cópia de mundo de teste, 1280 × 720, escala 2, pt-BR. Instrumentação temporária de entrada e captura removida antes do build final. Em Vulkan, salvar coral e fones atualizou o mundo. Em OpenGL após reinício a aparência foi recuperada. Fuzzy e coroa apareceram no rascunho e Cancelar preservou o JSON. No último Vulkan foi simulada a tecla configurada com KeyMapping.click e acionada a seleção de olhos e cor pelo código da tela. Capturas originais de etapas diferentes. A margem superior foi ajustada depois para evitar a notificação de tutorial e verificada por teste de layout.
- Uma execução intermediária Vulkan teve VK_ERROR_DEVICE_LOST ao aguardar um semáforo, antes da abertura programada da tela. O novo teste com 6 chunks e limite de 60 FPS completou. Causa indeterminada. Sem alteração de drivers ou preferências do perfil original.
- O log anunciou a API na porta 8765. O teste externo não conseguiu conectar a 127.0.0.1, inclusive com o mundo ativo (curl 28, HTTP 000). Não há aprovação do smoke do Core nesta etapa. Voz e agentes externos não validados.

## Como reproduzir e concluir QA

1. Na base exata, criar a branch de trabalho e conferir com git apply --check integration-04.patch antes de git apply integration-04.patch. Quem já estiver nos commits locais não deve reaplicar.
2. Com JAVA_HOME no JDK 25, executar .\gradlew.bat build e .\gradlew.bat runClient. Usar mundo descartável. Abrir com B, testar remapeamento, mouse, zoom, teclado, inglês e português. Conferir textos em escala pequena, recorte de orelhas e coroa e alternância rápida.
3. Salvar, reabrir, cancelar uma troca e restaurar o padrão sem confirmar. Comparar config/dotopia-avatar.json após reinício. Conferir um companion com sessão ativa.
4. Em outro terminal, com o cliente no mundo de teste, executar .\tools\dot-test.ps1 smoke. Esse roteiro modifica blocos do mundo de teste. Repetir em Vulkan e OpenGL nas configurações usuais, incluindo várias aberturas e fechamento, e verificar memória gráfica e estabilidade. Registrar qualquer nova perda de dispositivo.

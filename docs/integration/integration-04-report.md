# DOTOPIA · Integration 04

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

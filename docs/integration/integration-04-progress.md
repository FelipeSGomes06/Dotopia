# Integration 04 · Progresso

Base local confirmada em feature/avatar-runtime-integration, 5c2f920d7848052dc7517d74f95bed78f552aa94.
Trabalho isolado em feature/companion-customization. Sem alterações no Core, na release V1 ou na main.

## 12 de dezembro de 2026

- Revisão de AvatarClient, AvatarSettings, AvatarCatalog, GLBs, contratos e APIs de GUI 26.4.
- Breno escolheu o primeiro dos três conceitos. Grafite quente, marfim, menta, mundo ao fundo, marca à esquerda e painel à direita. Corpo abre primeiro. A forma salva tem prioridade.
- AvatarCatalog expõe opções na ordem da release. AppearanceEditor controla seleção, cancelamento, restauração, carga e publicação da galeria.
- AvatarSettings mantém campos de extensões, repara valores isolados e protege o arquivo antes de recuperar JSON ilegível. AvatarClient reaproveita o modelo aprovado e impede uma carga inicial atrasada de sobrescrevê-lo.
- AvatarPreview usa PictureInPictureRenderer e o renderer existente. AppearanceScreen e EditorLayout cuidam de entrada e disposição. Traduções em en_us.json e pt_br.json.
- AppearanceEditorTest cobre carga rápida, falhas, preservação, geometria da tela e transições. Ver relatório para resultados finais.
- Gradle offline com cache local isolado. A primeira geração do JAR combinado produziu um arquivo vazio. A cópia do cache Loom compatível do projeto base permitiu compilar.
- Validação em cópia descartável do mundo de teste. A primeira inicialização exigiu concluir a etapa de acessibilidade no perfil de desenvolvimento. Nenhum dado do jogador deve ser enviado no patch.

## Continuidade

Revisar as evidências gráficas e executar os itens ainda pendentes do relatório antes de aprovar a etapa. Integration 05 fora do escopo.

## Checkpoint 04.1 · 12 de dezembro de 2026

- Código local ee74dd1 sobre a 04. Base cumulativa 5c2f920. Sem publicação, merge ou alterações de assets.
- AppearanceEditor e AppearanceScreen mantêm o preview válido, bloqueiam gravação pendente e invalidam callbacks. Espera de 90 ms só para a galeria.
- AvatarPreview e PreviewMotion vinculam cenas a visores, preservam movimento compatível e calculam o limite de zoom. EditorLayout e os idiomas en_us e pt_br incluem câmera, rótulos e foco.
- AppearanceEditorTest recebeu nove testes. Build limpo com 102 aprovados. Smoke com 16 verificações aprovado ao compartilhar o ambiente de loopback do cliente.
- 36 ciclos válidos, dos quais 24 com a espera final de galeria, em Vulkan e OpenGL. Vídeo real em português. Telemetria e instruções no relatório. Falha Vulkan anterior sem reprodução nesta rodada e sem causa raiz estabelecida.
- Antes da aprovação definitiva, conferir o narrador, entradas físicas e estabilidade prolongada no perfil usual. Reservar créditos, descrição e metadados para 05. Não iniciar sem aprovação.

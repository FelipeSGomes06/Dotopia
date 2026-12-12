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

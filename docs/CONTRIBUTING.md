# Contribuindo com o DOTOPIA

Vale para pessoas e agentes de IA (Claude Code, ChatGPT Work, Codex e outros). A arquitetura está em
[ARCHITECTURE.md](ARCHITECTURE.md). As instruções específicas de agentes estão em [`../CLAUDE.md`](../CLAUDE.md)
e [`../AGENTS.md`](../AGENTS.md).

## 1. Antes de começar
1. A fonte de verdade arquitetural é a `main` do GitHub, que já recebeu a V1. Nunca presuma que o seu workspace está atualizado.
2. Rode `git status`, `git fetch` e compare a sua branch com a remota. Se o seu workspace for de antes da
   consolidação, siga [REPOSITORY_MIGRATION.md](REPOSITORY_MIGRATION.md).
3. Leia [ARCHITECTURE.md](ARCHITECTURE.md) e o documento do módulo que vai mudar.
4. Preserve o trabalho dos outros: alterações não commitadas, arquivos novos, mundos e configurações locais.
5. Se o pedido for apenas recuperar contexto, leia o remoto sem atualizar a árvore de trabalho. A migração de experimentos locais só ocorre quando seu responsável solicitar; siga a seção 5 de [REPOSITORY_MIGRATION.md](REPOSITORY_MIGRATION.md).

## 2. Build e testes
Requisitos: JDK 25. As versões fixadas estão em `gradle.properties`: Minecraft 26.4, Fabric Loader 0.20.1,
Fabric API 0.169.2+26.4 e Loom 1.19.7. O wrapper do Gradle é o 9.8.2.

```powershell
$env:JAVA_HOME = "<caminho do JDK 25>"
.\gradlew.bat build          # compila, roda a suíte JUnit e gera build\libs\dotopia-<versão>.jar
.\gradlew.bat test           # só os testes
.\gradlew.bat runClient      # cliente de desenvolvimento em run\ (use um mundo descartável)
.\tools\dot-test.ps1 smoke   # smoke da API local, com o cliente aberto num mundo
```

Testes de cliente opt-in. Eles não entram no JAR e usam diretórios descartáveis em `build/`:
- `-I tools/dot-ore-test/init.gradle runClient`: minério, geração, drops, Toque Suave, fundição, sons e cenas de
  mão. Ver [dotium/TESTES_ITENS.md](dotium/TESTES_ITENS.md).
- `-I tools/dot-ore-test/init.gradle -PlanternTest=true runClient` verifica o [lampião](dotium/LAMPIAO.md) no túnel. Confira o encaixe da alça e a origem do feixe nas duas mãos do jogador remoto simulado.
- `-I tools/dot-ore-test/init.gradle -PrevivalTest=true runClient` verifica a alimentação e o ritual em sobrevivência. Mantenha o avatar ativo para conferir a pose. O teste adianta o relógio por meio de `DotSync` no servidor descartável.
- `-I tools/dot-ore-test/init.gradle -PdefenseTest=true runClient` verifica a defesa em mundo descartável com avatar ativo. Confira as imagens `defense-1-*` e `defense-4-*` em `build/client-tests/game/screenshots/`. O número indica melhorias pagas. Com `-PdotiumPreview=true`, a cena também grava 219 quadros por ataque a 60 fps. O teste simula fontes de dano direto e de flecha, aguarda as recargas e ergue uma parede durante a terceira carga.
- `-I tools/dot-ore-test/init.gradle -PchestTest=true runClient` abre o editor B e verifica pagamentos, menu, bloqueios, ações, fome e respawn. Use o avatar ativo. A cena empilhada reduz a área lógica da tela dentro da janela. Para o teste manual `smoke`, tenha terra no baú a partir do nível 2 para testar a colocação.
- `-I tools/two-dots-test/init.gradle -Ptwo=host runClient` mais `-Ptwo=guest` numa **segunda cópia** do projeto
  (por exemplo `git worktree add`): LAN com dois clientes reais. O convidado registra a defesa do anfitrião sobre uma cachoeira e o céu em `build/two-dots/guest/screenshots/*friend-*.png`. Confira o brilho, as espirais e as faíscas sobre a água. Repita com `-PdefenseFar=true` no anfitrião para ver a cena a 14 blocos com um pilar entre a câmera e o feixe.

Regras:
- Nunca rodar dois Gradle sobre o mesmo `build/`.
- Nunca usar mundos pessoais em testes.
- Registrar o backend gráfico (Vulkan ou OpenGL).
- **Nunca relatar teste que não foi executado.** Um build verde não valida o visual.

## 3. Padrões de código
- **Nomes em inglês**, com responsabilidade clara (`AvatarModelLoader`, `DotiumSword`). Documentação e mensagens de
  commit podem ser em português brasileiro.
- **Pacotes** (estrutura definitiva da V1; detalhes em REPOSITORY_MIGRATION.md §1–§2):
  - `dev.dotopia`: só o entrypoint `main` (`Dotopia`);
  - `dev.dotopia.core`: Companion Core, API, voz, TTS e ponte (`DotopiaClient` é o entrypoint);
  - `dev.dotopia.network`: sincronização multiplayer (`DotSync`);
  - `dev.dotopia.gameplay.dotium`: lógica do Dotium; `...dotium.client`: render e efeitos (`DotiumClient`);
  - `dev.dotopia.avatar.*`: Avatar Runtime, customização e Dots remotos;
  - `dev.dotopia.mixin`: mixins.
  - Classe nova vai para o pacote da responsabilidade dela. Não crie pacote de uma classe só sem motivo e não torne
    membros `public` só para atravessar pacotes: se a classe precisa de estado interno de outra, ela pertence ao
    pacote dessa outra. Pacote novo ou fronteira nova entra em REPOSITORY_MIGRATION.md.
  - Testes JUnit ficam no mesmo pacote da classe testada (`src/test/java/dev/dotopia/<pacote>/`).
- **Classes coesas**, métodos pequenos, dados imutáveis depois da carga. Evite classes gigantes, duplicação e
  abstrações sem uso concreto.
- **Gameplay separado de renderização:** o servidor decide o estado (por exemplo `CUSTOM_MODEL_DATA`); o cliente
  só desenha.
- **Itens e blocos:**
  - registro em `gameplay/dotium/DotiumContent.register()` (chamado pelo entrypoint `main`); render e efeitos em
    `gameplay/dotium/client/`, inicializados em `DotiumClient`;
  - IDs `dotopia:<snake_case>`, nunca renomeados depois de publicados (mundos guardam os IDs);
  - dados (receitas, loot, tags, worldgen) em `src/main/resources/data/dotopia/`;
  - visual em `assets/dotopia/`;
  - traduções em `lang/pt_br.json` **e** `lang/en_us.json`.
- **Rede:**
  - payloads com tipo próprio (`dotopia:<nome>`) e limites de tamanho na leitura;
  - o nível é sincronizado só com o dono. Os itens usam a sincronização do menu vanilla. Nunca aceite nível, dono ou pilhas enviados no pedido de abertura.
  - a vida do Dot é um attachment do jogador controlado pelo servidor. Mantenha o codec limitado e o instantâneo da sessão imutável para as threads HTTP.
  - tudo o que vem de outro cliente é validado no servidor e de novo no cliente;
  - caches alimentados pela rede são limitados;
  - nunca confiar em IDs fora do catálogo.
- **Threads:** I/O e parsing fora da thread de render. A troca de estado acontece na thread do cliente ou do
  servidor. Nada de I/O por frame.
- **Assets:** o runtime lê só o que o `processResources` copia da release. Nunca editar arquivos da release à mão.
  Texturas e sons gerados por script são regenerados pelo gerador em `tools/dotium/` (rodar da raiz do repositório).
- **Configurações:**
  - `config/dotopia.json` (Core) e `config/dotopia-avatar.json` (avatar);
  - valores inválidos voltam ao padrão com log; o jogo nunca cai;
  - nada de caminhos absolutos de uma máquina no código ou nos documentos como requisito.
- **Erros:** log útil, sem `catch` vazio; falha visual desliga só o recurso afetado.
- **Dependências:** nenhuma dependência nova de runtime sem aprovação explícita dos dois desenvolvedores.
- **Segurança:**
  - o repositório é público: nada de tokens, `dotopia.json` reais, e-mails, caminhos pessoais ou logs;
  - assets de terceiros só com direito de redistribuição.

## 4. Commits e branches
- Trabalhe em `feature/*`, `fix/*` ou `docs/*`. Nunca commit direto na `main`, nunca `push --force`, nunca apagar branches de outros.
- Commits pequenos e revisáveis, com mensagem que explique **o quê e por quê**.
- Use o e-mail noreply do GitHub nos commits publicados.
- Push, merge, PR, tags e releases só com autorização dos desenvolvedores.
- Mudou arquitetura, organização de arquivos, contratos entre módulos ou procedimento de desenvolvimento? Atualize
  ARCHITECTURE.md, CONTRIBUTING.md e REPOSITORY_MIGRATION.md **no mesmo conjunto de commits**. A documentação
  arquitetural faz parte da Definition of Done.

## 5. Revisão de código
Confira em cada mudança:
- responsabilidades e fronteiras da §2 de ARCHITECTURE.md;
- validação de entradas de rede;
- segurança entre threads;
- recursos liberados ao sair do mundo;
- persistência tolerante a arquivos inválidos;
- testes para lógica determinística;
- ausência de código temporário e de instrumentação de teste no JAR;
- traduções nas duas línguas.

## 6. Feature freeze da V1
A V1 está congelada desde 2026-12-12. Correções são bem-vindas. Funcionalidades novas (corpos, olhos, acessórios,
itens, minérios, poderes, sistemas novos) ficam para versões posteriores e precisam de decisão dos dois
desenvolvedores.

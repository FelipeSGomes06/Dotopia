# DOTOPIA — instruções compartilhadas para agentes

Vale para qualquer agente de desenvolvimento (Claude Code, ChatGPT Work, Codex e outros) e para pessoas. Claude Code
lê também [`CLAUDE.md`](CLAUDE.md), que importa este arquivo. Regras completas de contribuição:
[`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md). Arquitetura: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## 1. Instrução permanente
**Leitura obrigatória antes de qualquer tarefa:** [`docs/CONTEXT_SYNC.md`](docs/CONTEXT_SYNC.md) (preservação do
workspace local, o que pode e o que não pode ser executado, sincronização com a `main`).

Antes de implementar qualquer funcionalidade, consulte a arquitetura atual na `main` e compare o workspace
com a base oficial. Sincronização não significa apagar ou sobrescrever experimentos locais. Não recrie estruturas antigas, não duplique módulos existentes e não ignore
decisões arquiteturais documentadas.

Sempre que uma implementação alterar significativamente a arquitetura, a organização de arquivos, os contratos entre
módulos ou os procedimentos de desenvolvimento, atualize os documentos correspondentes (`docs/ARCHITECTURE.md`,
`docs/CONTRIBUTING.md`, `docs/REPOSITORY_MIGRATION.md`) no mesmo conjunto de commits. A documentação arquitetural
faz parte da Definition of Done.

## 2. Regras essenciais
- **Fonte de verdade:** a branch oficial no GitHub (`https://github.com/FelipeSGomes06/Dotopia`,
  `main`, após o merge da V1). Antes de começar:
  1. `git status`;
  2. `git fetch`;
  3. comparar com a remota;
  4. preservar o trabalho local, inclusive arquivos fora do Git, mundos e configurações.
  - Workspace antigo: [`docs/REPOSITORY_MIGRATION.md`](docs/REPOSITORY_MIGRATION.md).
  - Se o pedido for somente contextualização, use leitura do remoto (por exemplo `git fetch` e `git show origin/main:<arquivo>`); não execute pull, merge, rebase, checkout, commit, stash ou reorganização local. Não envie arquivos privados.
  - Experimentos locais pertencem ao desenvolvedor. Integre-os à arquitetura vigente somente quando solicitado; preserve lógica, assets, testes e histórico.
- **Produto:** projeto colaborativo de Breno Redusino e Felipe Gomes; módulos são responsabilidades técnicas
  compartilhadas. Pixie e Red são exemplos de companions, não identidades fixas: código, nomes e testes ficam
  genéricos. "Red" também é o serviço remoto da ponte (`Bridge`), que não está neste repositório e não deve ser
  modificado daqui.
- **V1 congelada (2026-12-12):** só correções. Sem novos corpos, olhos, acessórios, itens, minérios, receitas,
  poderes ou sistemas sem decisão dos dois desenvolvedores.
- **Git:**
  - trabalhar em `feature/*`, `fix/*` ou `docs/*` a partir da base apropriada;
  - nunca commitar direto na `main`, nunca `push --force`, nunca `reset --hard` sobre trabalho alheio;
  - push, merge, PR, tags e releases só com autorização.
- **Segurança:** o repositório é público. Nada de tokens, `config/dotopia.json` reais, e-mails pessoais, caminhos
  pessoais, logs ou mundos no Git. Assets de terceiros só com direito de redistribuição.
- **Testes:**
  - `gradlew build` antes de entregar (roda a suíte JUnit);
  - cenas de cliente quando a mudança for visual;
  - mundos descartáveis, nunca mundos pessoais;
  - nunca rodar dois Gradle sobre o mesmo `build/`;
  - nunca relatar teste que não foi executado;
  - alterações somente documentais: conferir fatos, links, exemplos e consistência; não declarar nova execução de build ou QA sem executá-la.
- **Idioma:** documentação e relatórios em português brasileiro; código e identificadores em inglês.
- **Estrutura de pacotes (definitiva na V1):** `dev.dotopia` (só o entrypoint `main`), `core` (Core, API, voz,
  TTS, ponte), `network` (`DotSync`), `gameplay.dotium` (lógica) e `gameplay.dotium.client` (render e efeitos),
  `avatar` (runtime, customização, Dots remotos) e `mixin`. Classe nova vai para o pacote da sua responsabilidade;
  não crie pacote de uma classe só sem motivo e não torne membros `public` só para atravessar pacotes. Código
  vindo da estrutura antiga (tudo em `dev.dotopia`): siga `docs/REPOSITORY_MIGRATION.md` §5.

## 3. Limites de produto e comunicação

A V1 não contém um LLM próprio. Planejamento, interpretação de vídeos/imagens/links e decisões autônomas pertencem ao agente externo. Documente exemplos de gameplay como experiências demonstradas, não garantias universais. Preserve o escopo atual, a identidade genérica de cada Dot, os IDs do jogo, a separação entre cursor lógico e avatar, e a distinção entre funcionalidades entregues e backlog. O Totem de Dotium reanima o Dot do jogador. Preserve a decisão do servidor sobre fome e consumo.

## 4. Guia de itens, animações e efeitos do Dotium

Ponto de partida para itens, animações e efeitos. Consulte diretamente os arquivos indicados para a mudança em questão; a investigação inicial já foi feita. Atualize esta seção quando mudar o fluxo. Guia de jogador: `docs/guides/DOTIUM.md`. O avatar fica ligado nas cenas de teste; para capturas só dos itens, grave `{"enabled":false}` em `build/client-tests/game/config/dotopia-avatar.json`.

### Onde começar

Minecraft Java 26.4, Fabric Loom, JDK 25. Confirme versões em `gradle.properties` e `build.gradle`. Os caminhos Java abaixo partem de `src/main/java/dev/dotopia/gameplay/dotium/`: lógica de jogo na raiz do pacote, render e efeitos em `client/`. Os recursos visuais ficam em `src/main/resources/assets/dotopia/`.

| Alteração | Arquivos e responsabilidades |
| --- | --- |
| Registro e comportamento | `DotiumContent.java` registra o minério e os materiais e chama os registros de `DotiumSword.java` e `DotiumLantern.java`. O entrypoint `main` (`dev.dotopia.Dotopia`) só chama `DotiumContent.register()` e `DotSync.register()`. Mantenha a lógica de jogo separada da renderização. |
| Cliente | `client/DotiumClient.onInitializeClient()` (entrypoint de cliente próprio) inicializa `DotiumInHand`, `LanternModel`, `LanternLight` e `DotiumParticles`. O cliente só lê o estado público da lógica (IDs, `DotiumSword.charge`, `DotiumLantern.lit`, tipos de partícula). |
| Aparência de um item | Siga o ID de `items/<id>.json` até `models/item/<modelo>.json` e `textures/item/<textura>.png`. Traduções em `lang/pt_br.json` e `lang/en_us.json`. Receitas e tags ficam em `src/main/resources/data/`. |
| Referência do minério | `dotopia:dot_ore`, `dotopia:raw_dotium` e `dotopia:dotium_ingot`. Veja `docs/dotium/DOT_ORE.md`, `docs/dotium/media/Dotium.png` e `docs/dotium/media/Dotium.mp4`. `DotOreBlock.java` controla as faíscas do bloco no mundo. |

### Como animar um item

1. Em `DotiumInHand.initialize()`, o plugin de modelos do Fabric registra a estrela `item/dotium_spark` e adapta os modelos depois do bake. Prepare a geometria uma vez. Em `ItemModel.update`, escolha as camadas e calcule a pose do quadro. Preserve a aparência do inventário e das molduras.
2. Para minério, bruto e barra, siga `DotiumInHand.update`. O evento `END_CLIENT_TICK` acompanha separadamente a mão esquerda e a direita. `equipAge` usa o instante em que o tipo de item mudou. Uma mudança de carga na mesma espada não deve repetir o saque. Use ticks da entidade mais a fração do quadro e marque o estado animado com `state.setAnimated()`.
3. Para a espada, siga `client/SwordModel.java`. A pose gira em torno da empunhadura. Em primeira pessoa, a matriz do pulso posiciona o braço da skin com `client/DotiumGrip.appendAt` e a lâmina com `ItemTransform.NO_TRANSFORM`. O saque espera a descida do item anterior. O golpe compensa parte da rotação do Minecraft para manter a manga abaixo da câmera. Em terceira pessoa, preserve o braço do personagem e a transformação do modelo.
4. Aplique a mesma pose à lâmina, às faixas e às estrelas. As estrelas percorrem a diagonal da arte da guarda à ponta, inclusive durante o golpe. São 12 mais duas por carga, metade em partículas reduzidas e nenhuma em mínimas. A espada no chão também usa esse efeito. Evite ligar partículas decorativas da mão a coordenadas fixas do mundo.
5. Para brilho, reutilize `DotiumInHand.emissive`. A passagem opaca recortada escreve profundidade antes da camada luminosa. Isso impede que água e nuvens apareçam sobre a silhueta. Preserve o brilho de encantamento na base.
6. Para modelos de cubos com peças móveis, veja `client/LanternModel.java` e `docs/dotium/LAMPIAO.md`. O lampião gira pela alça e separa estrutura e cristal. Em terceira pessoa, `LanternArmMixin` ergue o braço e `LanternGripMixin` mantém o lampião pendurado. Preserve a mesma transformação para o cristal e o emissor do feixe. A iluminação do terreno usa `client/LanternLight.java` e os mixins de terreno, independentemente do brilho do item.
7. Para o Totem de Dotium, `client/DotiumInHand` envia as quatro camadas a `client/TotemModel.java`. Os índices 0 a 3 correspondem ao corpo, à asa esquerda, à asa direita e ao cristal. A animação reutiliza o cristal nas órbitas e a estrela compartilhada nos rastros. Consulte a cena de fabricação em `docs/dotium/TESTES_ITENS.md`.
8. `DotHunger` controla fome e ritual. `network/DotSync` persiste e sincroniza `DotVitals`. `client/RevivalCircle` desenha o círculo e o feixe, e `avatar/RevivalPose` posiciona o Dot local e os remotos. Ambos usam `DotSync.ritualTime`. A prévia do ritual com `-PdotiumPreview=true` tem três quadros por tick (60 fps). Use `-PrevivalTest=true` na cena do Dotium com o avatar ligado.

9. `DotUpgrade` trata o pagamento agachado no ar. `network/DotSync` registra nível, baú e pedido de abertura pelo editor B. `DotChest` preserva as pilhas na morte por fome e devolve o excedente após o ritual. `core/WorldOps` usa o dono vinculado e `DotCommands` aplica os limites. Teste com `-I tools/dot-ore-test/init.gradle -PchestTest=true runClient` e avatar ativo.
10. `DotDefense` controla a defesa após a primeira melhoria (nível interno 2). `network/DefenseCast` sincroniza o ataque, `avatar/DefensePose` orienta o seguidor e `avatar/DefenseEffect` desenha aura, cristal e raio. A passagem aditiva do raio, do lampião e do ritual fica em `dev.dotopia.client.DotiumRenderTypes`. O núcleo do raio grava profundidade antes do halo. Os sons ficam em `sounds/dot/`. Rode a cena com `-PdefenseTest=true` e avatar ligado.

11. `DotiumContent.registerTorch` registra a Tocha de Dotium. `DotiumTorch` define chão e parede. `TorchLink` salva e sincroniza o vínculo pelos pacotes de bloco do jogo. A escolha de destino fica em `TorchLinks`. No cliente, `client/TorchBeam` acompanha as ligações e usa o passe compartilhado `DotiumRenderTypes.additive()` depois do terreno translúcido. `TorchRibbon` suaviza a transição nas bordas da água. Confira `torch-waterfall` com o pilar de pedra à frente e `torch-water-diagonal` nas duas bordas da cascata. `client/TorchRibbon` desenha fitas, motas e estrelas. Veja [TOCHA.md](docs/dotium/TOCHA.md) e rode `-PtorchTest=true` e `-PheldItem=dotopia:dotium_torch` em cenas separadas.

#### Feixe sobre água, nuvens e detalhes à distância

- **Regressão recorrente em feixes contra nuvens.** Antes de criar ou alterar um feixe, confira as duas passagens. Em `client/TorchBeam`, prepare dois lotes em `BEFORE_RENDER_PASS`. Desenhe um núcleo estreito com `entityCutout`, textura branca e luz máxima em `AFTER_OPAQUE_TERRAIN` para gravar profundidade antes das nuvens. Desenhe halo e motas com `DotiumRenderTypes.additive()`, sem escrita de profundidade. No 26.4 sem transparência aprimorada, `LevelRenderer.blitClouds` vem depois de `AFTER_TRANSLUCENT_TERRAIN` e pode recortar o halo mesmo com o núcleo protegido. Use `END_MAIN` nesse caso. Com OIT, use `AFTER_TRANSLUCENT_TERRAIN` em cada estágio e pule `END_MAIN` para evitar brilho duplicado. Mantenha o teste de profundidade nos dois lotes.
- Gere ambos a partir das mesmas amostras de `TorchRibbon.Row`. Afine o núcleo nas pontas e na retração. Em ligações que atravessam água, omita o núcleo opaco na ligação inteira para evitar pontos brancos na transição projetada. Preserve o pequeno recuo do núcleo para que o próprio brilho não seja recortado. Use a projeção vertical e a altura do alvo para manter a meia largura em pelo menos 0,65 pixel no trecho seco, sem pontilhado nas diagonais.
- Rode `-PtorchTest=true` e abra `*torch-clouds-noon.png`, `*torch-clouds-midnight.png` e `*torch-clouds-close.png`. Confira se uma borda de nuvem cruza a linha entre os cristais. Se aparecer só céu limpo atrás do feixe, ajuste o enquadramento e repita. Compare também `*torch-water-diagonal.png` e `*torch-waterfall.png` para verificar a transição e a oclusão pela pedra.

- No raio do Dot, a passagem opaca do núcleo grava profundidade. Isso sozinho preserva só a linha branca. Se a água ao fundo apagar o halo, as espirais ou as faíscas, confira a ordem das passagens em `avatar/DefenseEffect`.
- Colete a pose interpolada de cada Dot em `COLLECT_SUBMITS`. Prepare o lote de brilho em `BEFORE_RENDER_PASS` e faça `upload()` antes de consultar `isEmpty()` e reservar índices. Desenhe o lote em `AFTER_TRANSLUCENT_TERRAIN`, com o estágio OIT ativo quando houver. Preserve o teste de profundidade de `client/DotiumRenderTypes` sem gravar profundidade no halo. Libere o quadro em `AFTER_RENDER_PASS`. A passagem aditiva do lampião é compartilhada, mas o raio exige essa ordem explícita.
- Para evitar que traços finos desapareçam entre pixels, estime o tamanho do pixel no mundo com a distância à câmera, a altura do alvo de renderização e a projeção vertical. Aplique um mínimo visual à espessura e à separação das espirais. Ao alargar linhas e estrelas pequenas, reduza sua opacidade. Não altere alcance, colisão ou dano para compensar a distância.
- Repita a cena LAN de dois clientes com o avatar ativo. Inspecione `*friend-beam.png` e `*friend-impact.png` do convidado a 6 blocos. Repita com `-PdefenseFar=true` no anfitrião a 14 blocos. A cachoeira atrás deve preservar a espiral colorida e os anéis. O pilar à frente deve ocultar só o trecho encoberto. Confira também o céu com nuvens.

#### Coleta, equipamento e combate

- **Coleta do chão** ocorre quando o cliente recebe a confirmação. `src/main/java/dev/dotopia/mixin/SwordPickupMixin.java`, registrado em `src/main/resources/dotopia.client.mixins.json`, chama `DotiumParticles.pickup` antes da remoção do item. A espiral acompanha a coleta nativa mesmo se a espada for para outro espaço do inventário.
- **Equipamento** ocorre quando a espada entra em uma mão, inclusive pela barra rápida. O saque e o balanço ficam em `SwordModel`.
- **Carga e pulso** ficam em `DotiumSword.java`. O servidor atualiza a carga de 0 a 3 no primeiro float de `CUSTOM_MODEL_DATA`. Os efeitos de combate `GLINT`, `SHARD` e `WAVE` usam os provedores de `client/DotiumParticles.java`. Preserve a mecânica ao alterar apenas o visual.

### Texturas e geradores

Edite a fonte da arte quando houver gerador. Execute somente o gerador necessário a partir desta raiz e confira os arquivos produzidos antes de concluir.

| Comando | Saída |
| --- | --- |
| `java tools/dotium/DotiumSprites.java` | Sprites de 32 px do bruto e da barra e estrela compartilhada `dotium_spark.png`. |
| `java tools/dotium/DotiumTotem.java` | Quatro texturas de 24 quadros de 32 × 32 e metadados de animação do totem. |
| `python tools/dotium/dotium-pulse.py` | Espada, máscaras, partículas, sons e prévias em `build/dotium-preview/`. Também regrava recursos de áudio e JSON. Confira o diff para evitar mudanças alheias. |
| `python tools/dotium/dotium-torch.py` | Modelos, estados e texturas da tocha. Edite os transforms de mão e chão neste gerador. |
| `python tools/dotium/dotium-lantern.py` | Modelo de cubos e UVs do lampião. |

O arquivo `items/dotium_sword.json` usa `range_dispatch` para os modelos `dotium_sword_0` a `dotium_sword_3`. A base fica em `layer0`. Nas cargas 1 a 3, `layer1` aponta para `dotium_lit_1` a `dotium_lit_3`. O código separa a máscara pelo índice de cor 1. Mantenha base e máscara alinhadas nos 16 quadros de 32 × 32 de cada PNG vertical de 32 × 512. Cada `.png.mcmeta` usa `frametime: 2` e interpolação. A textura anima o reflexo, enquanto o Java move a espada. Ao mudar a diagonal da arte, revise o pivô e o percurso das estrelas em `SwordModel`.

### Compilar e testar as cenas de cliente no PowerShell

Use um JDK 25 e o wrapper do projeto. `--offline` só funciona com as dependências já no cache do Gradle. Execute o build e escolha a cena adequada à mudança.

```powershell
$env:JAVA_HOME = "<caminho do JDK 25>"
.\gradlew.bat --offline build

# Espada e Dotium bruto, com gravação de quadros
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle "-PheldItem=dotopia:dotium_sword" "-PoffhandItem=dotopia:raw_dotium" -PdotiumPreview=true runClient

# Minério, geração, mineração, sons e fundição
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle runClient

# Lampião no túnel
.\gradlew.bat --offline --no-configuration-cache -I tools/dot-ore-test/init.gradle -PlanternTest=true -PdotiumPreview=true runClient
```

Para testar dois Dots no mesmo mundo (LAN), rode `-I tools/two-dots-test/init.gradle -Ptwo=host runClient` na raiz e, ao mesmo tempo, `-Ptwo=guest` numa segunda cópia do projeto, por exemplo `git worktree add ../Dotopia-guest` (dois Gradle não compartilham `build/`; remova a cópia depois com `git worktree remove`). As capturas ficam em `build/two-dots/<papel>/screenshots/`.

Para outro item, troque `-PheldItem`. Omitir `-PoffhandItem` coloca o mesmo item nas duas mãos. Sem `-PdotiumPreview=true`, o teste ainda salva as capturas principais. Execute uma cena por vez, pois compartilham o mundo de teste e os nomes das imagens.

- O build roda os testes unitários e gera o JAR em `build/libs/`. O script `tools/dot-ore-test/init.gradle` empacota os testes visuais separadamente e usa um mundo descartável em `build/client-tests/game/`. A entrada e as cenas ficam em `tools/dot-ore-test/java/dev/dotopia/gameplay/dotium/{DotOreGameTest,HeldItemScenes}.java`.
- Examine as imagens em `build/client-tests/game/screenshots/`. Confira saque, repouso, mãos isoladas, terceira pessoa, água e céu. Procure ponta cortada, manga solta, braço duplicado, faíscas residuais e transparência incorreta. Um build aprovado sozinho não valida o visual.
- Com a espada como item principal, a cena verifica a coleta real, simula as quatro cargas, executa um golpe no ar e captura partículas mínimas. Confira se as faixas continuam visíveis. A prévia salva `sword-000.png` a `sword-144.png` e 125 quadros da troca de mãos, a 20 quadros por segundo. A simulação das cargas não testa acertos em criaturas.
- Consulte `docs/dotium/TESTES_ITENS.md`, `docs/dotium/media/Espada-Dotium.mp4` e `docs/dotium/media/Espada-Dotium.png`. Preserve referências úteis fora de `build/`, pois repetir a cena pode sobrescrever as capturas.

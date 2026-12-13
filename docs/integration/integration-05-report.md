# Integration 05 — Relatório final: QA, consolidação, documentação e fechamento da V1

Data: 2026-12-12 · Branch: `feature/avatar-runtime-integration` · Executor: Claude Code · Revisão: 1

Legenda das evidências:
- **[E]** executado nesta etapa;
- **[H]** teste histórico reaproveitado;
- **[G]** gameplay aprovado pelos desenvolvedores (Breno e Felipe);
- **[N]** não realizado.

## 1. Estado inicial do repositório
- **Workspaces encontrados:**
  - `C:\dev\Dotopia`: workspace original do Claude Code, branch em `5c2f920`, limpo, com remoto `origin`;
  - workspace recuperado do ChatGPT Work: branches `feature/integration-05-rc` (`8da0098`),
    `feature/companion-customization` e `backup/integration-05-rc-pre-sanitize`, sem remoto configurado;
  - backup local `backup/avatar-runtime-integration-pre-sanitize`.
- **Escolha:** o workspace original. Ele já tinha `origin` e o RC05 é ancestral do remoto. Atualizado por
  **fast-forward** de `5c2f920` para `c623fee`. Nenhum reset, nenhuma exclusão; os backups foram preservados.
- **Remoto (`git ls-remote`):** `feature/avatar-runtime-integration` = `c623fee`; `main` = `f0c7447` (intocada).

## 2. Commit remoto utilizado
Base: `c623fee3ba537485b12ead78b0740dda4f739b09`, a mesma informada pelo arquiteto. Reconsultado antes do push:
o remoto não avançou durante a execução.

## 3. Mudanças recebidas após o RC05 (`8da0098..c623fee`, 11 commits)
- **Dot Ore e Dotium (Codex, no Dotopia-Lab; 8 commits de 11/12):**
  - minério luminoso, sons, faíscas e geração;
  - Dotium bruto e barra, com fundição e animação nas duas mãos;
  - braços da skin em primeira pessoa;
  - profundidade diante de água e nuvens;
  - partículas;
  - cenas de teste de cliente.
- **Felipe:**
  - `ab91dd7`: merge do Lab;
  - `438d566`: espada com carga e Pulso, lampião com luz no terreno (mixins), totem animado, receitas, sons,
    `AGENTS.md`;
  - `c623fee`: `DotSync` e `RemoteDots` (Dots de todos os jogadores em LAN; o avatar deixou de ser só
    single-player), 2 testes novos;
  - log da ponte em `Bridge`, sem conteúdo de mensagens.
- **Tamanho:** 153 arquivos, +4.242 linhas, com 26 `.java`, 33 `.png`, 11 `.ogg`, 6 `.mp4` e 2 `.wav`.

## 4. Escopo definitivo da V1 (feature freeze)
Preservado como está no código:
- **Core:** texto, voz (Whisper.cpp), TTS, API local autenticada, ponte Red, percepção, ações e comandos.
- **Avatar:**
  - 11 corpos, 10 cores, olhos Oval e Dot, Smooth e Fuzzy, acessórios nenhum/fones/coroa/gravata borboleta
    (1.760 combinações);
  - animação, expressões e reações, olhar, movimento com desvio;
  - editor (B) com preview 3D e persistência.
- **LAN:** aparência e escala sincronizadas. Fala, ações e expressões remotas **não** são sincronizadas.
- **Dotium:** minério, bruto, barra, espada (carga e Pulso), lampião, totem (decorativo, **sem ressurreição**),
  receitas, geração, animações, partículas, sons, luz.
- Nenhuma funcionalidade nova foi adicionada.

## 5. Testes executados
| Teste | Tipo | Resultado |
|---|---|---|
| `gradlew clean build` (base `c623fee`) | [E] | OK; **108/108**, 15 suítes |
| `gradlew clean build` final (`77f7ddc`) | [E] | OK; **108/108**, 0 falhas, 0 ignorados |
| `tools/dot-ore-test`, Vulkan (backend padrão), com avatar ativo | [E] | OK, detalhe na §11 |
| `tools/two-dots-test` (host + convidado, dois clientes reais) | [E] | OK, detalhe na §10 |
| Sessão OpenGL no mundo descartável `dotopia-teste` (frog Fuzzy) | [E] | Itens abaixo |
| ↳ IDs inválidos na configuração (`color_green`, `acc_bowtie`) | [E] | Fallback para o padrão com aviso; sem queda |
| ↳ `tools/dot-test.ps1 smoke` (API do Core) | [E] | Todos os testes passaram (401, say, inspect, move, place/break, 202/409, limites, 400, 410) |
| ↳ Ações `command` do agente, reações do avatar (EXECUTING_ACTION, SUCCESS) | [E] | OK |
| ↳ Lampião aceso na mão principal + espada na secundária + avatar, à noite | [E] | Feixe no terreno, partículas, avatar visível |
| ↳ Troca de dimensão Overworld → Nether → Overworld | [E] | Avatar seguiu, itens ativos, 0 erros `dotopia` no log |
| ↳ Saída do mundo (WM_CLOSE) | [E] | Salvou e fechou normalmente |
| Sessões longas Vulkan/OpenGL, smoke e echo do RC05 | [H] | Ver `integration-05-progress.md` |
| Sword scene do Lab com avatar; two-dots do Felipe | [H] | Mensagens de `438d566` e `c623fee` |
| Gameplay conjunto de Breno e Felipe | [G] | Direção aprovada |
| Ataque real da espada contra mobs, carga real, Pulso em mobs | [N] | Exige entrada do jogador; só [G] e simulação visual do Lab |
| Fortuna (loot table com `apply_bonus` verificada por leitura) | [N] | Sem teste automatizado |
| Troca de aparência no editor durante sessão LAN | [N] | Coberto por [G] (Felipe) |
| Voz real (Whisper.cpp) | [N] | whisper-cli não instalado nesta máquina |
| TTS | [E] parcial | Ação `say` respondeu `tts=queued` (narração não avaliada) |
| Cliente sem o mod entrando na LAN, rede entre máquinas diferentes, shaderpacks | [N] | Documentado como limitação |

## 6. Correções realizadas
| ID | Severidade | Problema | Correção |
|---|---|---|---|
| I05-1 | P1 (rede) | `RemoteDots` guardava um modelo por aparência recebida, sem limite e sem limpar ao sair do mundo. Os IDs de outro cliente só passam por filtro de formato, então um cliente com defeito ou mal-intencionado podia fazer o cache crescer sem fim | Cache limitado a 32 modelos (descarta os que não estão em uso) e limpo ao sair do mundo. Commit `17cc01f`; LAN reverificada |
| I05-2 | P2 (docs/metadados) | `fabric.mod.json`, README e CLAUDE.md descreviam um protótipo single-player sem animação | Descrição atualizada (ID, autores e licença mantidos); docs consolidados (`77f7ddc`) |

Nenhum P0 encontrado.

## 7. Resultado do build
`BUILD SUCCESSFUL`. A verificação do JAR (`dotopia-0.1.0.jar`, 419 entradas) cobriu:
- os 95 arquivos de `src/main/resources` estão presentes: receitas, loot, tags, worldgen, sons, texturas,
  shaders, idiomas, mixins, `speak.ps1`;
- os 96 assets do avatar são **byte-idênticos** à release `release-v1-rc`;
- **0** classes ou recursos de teste: `DotOreGameTest`, `HeldItemScenes` e `TwoDotsGameTest` ficam nos JARs opt-in
  de `build/`;
- sem `.blend`, amostras, relatórios, `.py`, `.wav` ou `.mp4`;
- `-Ddotopia.avatar.profile` e `-Ddotopia.avatar.preview` continuam no código: são flags de diagnóstico, inertes
  sem a propriedade de sistema.

## 8. Testes aprovados
**108/108** (JUnit, 15 suítes, 0 falhas, 0 erros, 0 ignorados). Coincide com o informado no último commit.

## 9. Evidências de integração
Em `docs/integration/evidence/`:

| Arquivo | Mostra |
|---|---|
| `int05-lan-anfitriao.png` | O anfitrião vê o próprio Dot e o do convidado |
| `int05-lan-convidado.png` | O convidado vê o próprio Dot e o do anfitrião |
| `int05-dotium-com-avatar.png` | Cena do Dot Ore com o avatar ativo |
| `int05-opengl-lampiao-espada-avatar.jpg` | OpenGL, noite: lampião, espada e avatar |
| `int05-opengl-nether.jpg` | Mesmo conjunto no Nether |

## 10. LAN
- **[E] Teste:** `two-dots-test` com dois clientes reais na mesma máquina, porta 25599.
  - O anfitrião (esfera coral Smooth com fones) viu o convidado (coração ciano Fuzzy com coroa), e vice-versa.
  - Cada um viu o próprio Dot. O convidado desconectou e o anfitrião continuou.
- **Implementado e documentado:**
  - só aparência e escala são sincronizadas;
  - Dots remotos em repouso;
  - todos precisam do mod;
  - sem servidor dedicado (`environment: client`).
- **Revisão:**
  - o servidor valida formato e escala;
  - o cliente limita o cache (I05-1);
  - não há limite de frequência no servidor (P2, documentado).

## 11. Dotium
- **[E] `dot-ore-test`:**
  - 44 minérios naturais gerados;
  - luz 9;
  - drops corretos por ferramenta: ar, madeira, pedra, cobre, ouro e machado de ferro → 0; picareta de ferro,
    diamante e netherite → 1;
  - Toque Suave preserva o minério;
  - fundição e alto-forno;
  - registro e reprodução dos sons;
  - cenas de mão, terceira pessoa, água e céu (14 capturas).
- **[E] OpenGL:**
  - lampião aceso com feixe no terreno;
  - espada na mão secundária com estrelas;
  - itens mantidos ao trocar de dimensão.
- **Leitura de código:**
  - espada = material de ferro; carga só com a espada na mão principal e golpe carregado em `Mob`; Pulso com
    agachar + botão direito, raio de 3 blocos, sem dano, recarga de 10 s;
  - estado do lampião no próprio item;
  - totem é um `Item` simples, épico, não empilhável e sem mecânica.
- **[N]:** combate real, persistência do lampião após reabrir o mundo, lampião em LAN, Fortuna.

## 12. Limitações conhecidas
Ver `docs/guides/KNOWN_LIMITATIONS.md`. Principais:
- servidor dedicado não suportado;
- todos na LAN precisam do mod;
- só aparência e escala sincronizadas;
- shaderpacks e Sodium/Iris não verificados (o lampião modifica o shader de terreno);
- TTS só no Windows;
- Whisper instalado à parte;
- remover o mod apaga itens e blocos `dotopia:*`;
- em primeira pessoa, item grande na mão principal pode cobrir parte do companion (P2);
- engasgo de 4,48 s em OpenGL do RC05 **sem causa confirmada e não reproduzido**: não declarado corrigido;
- sem limite de frequência no `DotSync` do servidor (P2).

## 13. Documentação produzida
- **Novos:**
  - `docs/ARCHITECTURE.md`, `docs/CONTRIBUTING.md`, `docs/REPOSITORY_MIGRATION.md`;
  - `docs/guides/` (README, INSTALL, CONFIGURATION, USAGE, WHISPER, LAN, DOTIUM, TROUBLESHOOTING,
    KNOWN_LIMITATIONS);
  - `CHANGELOG.md`;
  - este relatório e `integration-05-publication-checklist.md`.
- **Atualizados:**
  - `README.md` (proposta técnica para revisão de Breno e ChatGPT);
  - `AGENTS.md` (guia compartilhado de agentes, mantendo o guia de itens do Lab);
  - `CLAUDE.md` (importa AGENTS.md, sem contradições);
  - `fabric.mod.json` (descrição);
  - `integration-05-progress.md`.
- **Organização compartilhada (seção 21 do pedido):**
  - **Estrutura:** nenhum código movido ou renomeado. As mudanças estruturais históricas reais (Avatar Engine,
    Avatar Runtime, customização, merge do Lab, LAN, docs) estão registradas, com commits, em
    `REPOSITORY_MIGRATION.md`, junto com a árvore atual e a tabela de caminhos antigos → atuais.
  - **Migração:** a seção "Updating an existing development workspace" tem 8 passos não destrutivos, inclusive
    para o clone do Dotopia-Lab.
  - **Decisões consolidadas:**
    - fonte de verdade = branch oficial;
    - módulos como responsabilidades compartilhadas;
    - Runtime → lê Engine; Core ↛ Runtime; `DotSync` comum + `RemoteDots` cliente;
    - gameplay separado de render;
    - IDs `dotopia:*` imutáveis;
    - documentação arquitetural na Definition of Done.
  - **Futuras implementações:** a tabela "onde implementar" está em `ARCHITECTURE.md` §5. A instrução permanente
    está em `AGENTS.md` §1, importado por `CLAUDE.md`.

## 14. SHA final do Git
- **JAR gerado de:** `77f7ddc391c5d6494d62d39d522104bf93936244`.
- **Topo da branch:** o commit deste relatório, filho de `77f7ddc`, só com documentação. O SHA vai na mensagem de
  entrega.

## 15. Caminho absoluto do JAR
`C:\dev\Dotopia-RC\dotopia-0.1.0-rc-final.jar` (5.672.516 bytes)

## 16. SHA-256 do JAR
`8881db94c2b95802b4b6dfd4e578451573286a13a2a851cc7097d1628de2fc51`

## 17. Pendências obrigatórias antes da publicação
1. Decisão de versão: manter `0.1.0` ou adotar `1.0.0` (proposta: `1.0.0` para a V1 pública; exige trocar
   `version` em `gradle.properties` e gerar o JAR de novo).
2. Decisão de licença: hoje `All-Rights-Reserved`, num repositório público.
3. Revisão final do README e dos guias por Breno e ChatGPT; identidade visual.
4. Merge na `main` e criação da tag/release, pelos desenvolvedores.
5. Teste manual curto de combate real da espada (carga e Pulso em mobs) e de Fortuna, se quiserem evidência além
   do gameplay.
6. Confirmar a procedência das mídias do Dotium:
   - verificado: texturas sem correspondência com assets vanilla e sons sintetizados por `tools/dot-ore-sounds.py`;
   - os vídeos e imagens em `docs/` são capturas do jogo.
7. Opcional: limpar no PC do Breno os backups locais pré-sanitização e o `refs/original`. Nada disso foi publicado.

## 18. Backlog sugerido (versões futuras)
- Sincronizar estados, fala e expressões dos Dots remotos em LAN; limite de frequência no `DotSync`.
- Suporte a servidor dedicado (separar ambiente cliente e servidor).
- Compatibilidade com Sodium/Iris e shaderpacks.
- Investigar o engasgo histórico em OpenGL; pré-compilar shaders do avatar.
- Mecânica do totem; demais ideias do backlog (amizade, níveis, dungeons etc.) só com decisão de produto.
- Itens do pós-V1 do avatar (olhos Round/VP/Winged/Starry/Ringed/Half-lidded, eyewear, acessórios).
- Escolha de microfone na configuração; TTS fora do Windows (Piper).
- Ajuste automático da posição do companion quando um item grande está na mão principal.

## Veredito
**Pronto para publicação técnica como Release Candidate**, sem P0 aberto:
- build e testes verdes;
- LAN e Dotium verificados nos fluxos principais;
- documentação consolidada.
A publicação depende das decisões de versão e licença e da revisão final da documentação pública (§17).

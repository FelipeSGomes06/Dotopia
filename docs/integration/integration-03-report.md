# Integration 03 — Comportamento do companion, ligação com o Core e animação

| | |
|---|---|
| Branch | `feature/avatar-runtime-integration` (local, **sem push**) |
| Base | `f18d581` (fim da Integration 02) |
| Data | 2026-12-12 |
| Revisão | r1 |
| Estado | Implementado, testado (82/82), validado no mundo descartável `dotopia-teste`; aguardando revisão do Breno |

Legenda: **fato verificado** (executado e observado), **hipótese**, **proposta**.

## 1. Resumo executivo
- O avatar agora reflete o que o Core faz, por uma fronteira pequena e somente leitura (`CompanionActivity`).
  Ele não lê texto de conversa, token nem credencial.
- Seis estados observáveis: IDLE, LISTENING, WAITING_RESPONSE, SPEAKING, EXECUTING_ACTION e RELAXED. Têm
  prioridade fixa, timeouts e vínculo à sessão. Nenhum estado finge raciocínio do LLM: WAITING só existe entre a
  mensagem do jogador e a primeira resposta real.
- O olhar dirigido segue o contrato do engine: tabela por olho, corretivos com sinal e limites por combinação. Além
  do alcance dos olhos, o corpo gira.
- Uma camada viva comum aos 11 corpos traz flutuação irregular, inclinações, olhares curiosos e reações (sucesso,
  falha, acordar). A locomoção tem inércia e inclinação.
- O seguidor busca, entre posições limitadas, uma livre de colisão e visível dos olhos do jogador, com histerese. No
  pior caso esconde o companion atrás da cabeça do jogador. Nunca atravessa blocos e não usa entidade no servidor.
- No jogo foram vistos todos os estados, exceto LISTENING (voz não instalada nesta máquina; ver §11). Também foram
  vistos: parede, túnel 1×2, árvores, teleporte para lugar confinado, Nether, saída e reentrada, Smooth e Fuzzy em
  Vulkan e OpenGL. O agente foi **simulado** por um fixture que usa a API local real.

## 2. Comportamento entregue
| Situação | O que o jogador vê |
|---|---|
| Ocioso | Flutuação com duas senoides de períodos incomensuráveis (não repete em loop), leve balanço, piscadas irregulares (às vezes duplas), olhares curiosos para os lados a cada 3–8 s |
| Jogador parado e nada acontecendo por 15 s | RELAXED: afunda um pouco, flutua mais devagar e fecha os olhos (clipe `relax_in`) |
| Mensagem do jogador (`/dotopia` ou voz) | Acorda (`relax_out` + pulinho), olha para o jogador; WAITING: balanço de antecipação e olhares curtos |
| Voz gravando | LISTENING: inclina a cabeça para um lado e fica atento |
| Linha do Dot exibida / TTS tocando | SPEAKING: balanço rítmico com envelope irregular, olha para o jogador |
| Ação aceita (`place_block`, `break_block`, `move`) | EXECUTING_ACTION: se inclina e olha o bloco alvo (o corpo gira até 55°, os olhos fazem o resto) |
| Ação concluída com sucesso | Pulinho com antecipação, estiramento e amortecimento (squash/stretch sutil, volume preservado) |
| Ação com falha | Inclinação lateral, pequeno recuo e um "não" que decai |
| Andar e correr | Inclina na direção do movimento, com atraso e acomodação |
| Parede, árvore, túnel | Procura outro lugar livre e visível; em corredores fica à frente, abaixo da mira |
| Teleporte, troca de dimensão, respawn | Reaparece direto num lugar livre, sem rastro nem velocidade herdada |

## 3. Arquitetura
```
Core (threads do Core)                         Avatar (thread de cliente/render)
 DotopiaClient / Actions / VoiceInput / Speech
   └─ CompanionActivity.publish(...)  ──fila limitada (256)──►  AvatarClient (tick, 20 Hz)
        (no-op sem consumidor; nunca lança)                        ├─ drain → ActivityTracker (lógica pura)
                                                                    ├─ AvatarFollower + WorldSpace (colisão real)
                                                                    └─ estado/atenção/reação
                                                              Render (por frame, sem I/O nem parsing)
                                                               AvatarAnimator: clipe idle → CompanionBehavior.applyBody
                                                                 → rosto (piscar/relaxar) → GazeRig (olhos + corretivos)
```
- **Fronteira:** `dev.dotopia.CompanionActivity`. Sinais com tipo, sessão, id do Dot, tipo de ação, ok/falha, bloco
  alvo (dimensão + x, y, z) e **comprimento** do texto. Não há campo de texto (o teste `CompanionActivityTest` garante
  isso). O Core não importa nada de `dev.dotopia.avatar` (também testado).
- **Threads:** o Core só publica numa fila. O cliente drena no tick. O render lê o estado já calculado. Nada bloqueia
  a thread de render. Não há polling nem parsing por frame. As verificações de ambiente (colisão, visada) rodam no
  tick, não no frame.
- **Falha isolada:** um erro no comportamento desliga só o avatar (`lifecycle.renderFailed()`, log "Avatar
  desativado apos erro no comportamento"). O Core continua. O fallback de render da Integration 02 foi mantido.
- **Identidade:** `companion_dot` em `config/dotopia-avatar.json`. O padrão `auto` vincula o avatar ao primeiro Dot
  que age na sessão. Outros Dots no mesmo mundo não animam este avatar. Não há nome de companion fixo no código.

## 4. Arquivos do Core modificados
Uma linha de publicação em cada ponto onde o fato já acontecia. Endpoints, payloads, idempotência, fila de ações,
voz e TTS não mudaram (o smoke do Core passou inteiro).

| Arquivo | Mudança |
|---|---|
| `CompanionActivity.java` (novo) | Sinais, fila limitada (descarta o mais antigo), inerte até `attach()` |
| `DotopiaClient.java` (+9/−1) | SESSION_STARTED/ENDED, PLAYER_MESSAGE, LINE_SHOWN (após `speech.speak`), ACTION_FINISHED |
| `Actions.java` (+2) | ACTION_ACCEPTED só na primeira aceitação (repetição idempotente não publica) |
| `VoiceInput.java` (+2) | VOICE_STARTED em `begin`, VOICE_ENDED no `finally` do job |
| `Speech.java` (+3) | SPEECH_STARTED / SPEECH_ENDED no worker do TTS |

## 5. Tabela de transição de estados
Prioridade, da maior para a menor: **LISTENING > SPEAKING > EXECUTING_ACTION > WAITING_RESPONSE > RELAXED > IDLE**.
O estado é recalculado a cada tick a partir dos fatos abaixo.

| Fato (sinal) | Efeito | Fim |
|---|---|---|
| VOICE_STARTED | LISTENING | VOICE_ENDED, ou timeout de 60 s |
| PLAYER_MESSAGE | WAITING_RESPONSE | Primeira resposta do Dot (linha ou ação), ou timeout de 20 s |
| ACTION_ACCEPTED `say` | SPEAKING já (`SAY_GRACE` 1 s até a linha aparecer) | — |
| LINE_SHOWN | SPEAKING pelo tempo de leitura (0,06 s/caractere, 1,6–8 s) | O que terminar por último: leitura ou TTS |
| LINE_SHOWN com TTS na fila | SPEAKING enquanto o TTS deste Dot não começar (até 6 s) | SPEECH_STARTED |
| SPEECH_STARTED / ENDED (FIFO, só se a linha for deste Dot) | SPEAKING enquanto toca (máx. 40 s) | SPEECH_ENDED |
| ACTION_ACCEPTED (outras) | EXECUTING_ACTION; atenção no bloco alvo por 2,6 s | ACTION_FINISHED + 1,4 s, ou timeout de 10 s |
| ACTION_FINISHED | Reação única SUCCESS ou FAILURE | Fim do one-shot (0,8 s ou 1,35 s) |
| 15 s sem atividade **e** jogador parado há 15 s | RELAXED | Qualquer sinal ou movimento do jogador (com WAKE) |
| SESSION_ENDED | Zera tudo e ignora sinais atrasados dessa sessão | — |
| Sinal de uma sessão nova | Zera tudo e adota a sessão nova | — |
| Saída do mundo, respawn, troca de nível | Zera o tracker e o seguidor | — |

## 6. Movimento e colisão
- **Modelo:** posição polar em torno do jogador (ângulo, raio, altura), com molas críticas amortecidas. O centro
  segue o jogador suavizado, sem orbitar.
- **Zona morta de 22°:** olhar em volta não arrasta o companion; virar de verdade o reposiciona.
- **Colisão real:** `level.noBlockCollision(null, AABB)` sobre a caixa inteira do avatar, proporcional à escala, com
  margem de 6 cm. A visada usa `level.clip(... COLLIDER ...)` partindo dos olhos do jogador. Não há entidade no
  servidor e o sentido da ação `move` não mudou.
- **Busca limitada e determinística:** posição preferida, depois 20 alternativas em ordem fixa (ângulos, mais perto,
  mais alto, mais baixo e duas "à frente, abaixo da mira" para corredores), depois o último recurso atrás da cabeça.
  - **Histerese:** volta à preferida só depois de 8 ticks livres; uma alternativa que continua válida é mantida.
  - **Passo bloqueado:** tenta um componente por vez (ângulo, raio, altura); senão, segura.
  - **40 ticks preso:** faz um corte limpo para o destino, sem interpolar pelo meio do bloco e sem pico de velocidade.
- **Teleporte (> 8 blocos), dimensão e respawn:** reposiciona direto num lugar livre, com velocidade zero.

## 7. Animação e olhar
- **Camadas por frame:** clipe `idle` → `CompanionBehavior.applyBody` (mexe só em `hover` e `body_motion`) → rosto
  (máquina de piscar/relaxar da Integration 02) → `GazeRig` (olhos e morphs corretivos).
- **Independência de frame rate:** molas com subpassos fixos de 1/120 s; o teste compara 30 e 240 fps.
- **Acessórios estáveis:** a camada de corpo não toca nós abaixo de `body_motion` nem pesos de morph. O
  `head_anchor` fica fixo em relação ao corpo (testado com coelho e fones) e a balançada das orelhas continua sendo
  a do clipe.
- **Olhar:**
  - **Fato verificado:** a tabela vale no espaço do bone `body` passando pela translação de `eyes_gaze`. Comparado
    ao clipe `gaze` autoral, o erro é < 1,5 mm no sapo, cápsula e coração (sapo: 0,58 mm; sem a translação: 16,6 mm).
  - **Interpolação:** clamp na grade e nlerp bilinear com sinais alinhados, como no contrato.
  - **Corretivos:** acoplamento `c` calculado por malha, com pesos w·(1−c), w·c e w·4c(1−c).
  - **Limites:** `face_fitting.v1.json` por combinação de corpo e olho (triângulo com Oval usa o alcance da tabela).
  - **Divisão olhos/corpo:** os olhos usam até 60% do alcance; o excesso vira giro do corpo (até 55°) e inclinação
    (até 14°).
- **No jogo:** os olhos apontam para o jogador (quadros 2, 3 e 11 da folha). Na ação, o corpo gira para o bloco.

## 8. Testes
**Fato verificado:** `gradlew test` dá **82/82** e `gradlew build` passou. Os 43 testes anteriores continuam; só
`AvatarPoseTest` mudou uma tolerância (a flutuação agora soma duas senoides), com a mesma intenção.

| Suíte | Testes | Cobre |
|---|---|---|
| CoreLogicTest | 7 | Core (inalterada) |
| CompanionActivityTest (nova) | 6 | Inerte sem consumidor, fila limitada, sem texto, alvo, aceitação única com idempotência intacta, Core sem dependência do avatar |
| ActivityTrackerTest (nova) | 12 | Fluxo de conversa, prioridades, timeouts, TTS, outros Dots, vínculo `auto`, atenção/reação, fim e troca de sessão, relaxar, WAITING→SPEAKING sem lacuna |
| GazeRigTest (nova) | 7 | 22 rostos dentro dos limites, repouso intacto, clamp, sinais, grade = tabela, acoplamento de corretivos, clipe autoral < 1,5 mm |
| CompanionBehaviorTest (nova) | 7 | Independência de fps, giro do corpo além dos olhos, sem saltos entre estados, acordar, reações que assentam, acessórios fixos, olhares e não repetição |
| AvatarFollowerObstacleTest (nova) | 7 | Parede, árvore sem atravessar, corrida ao lado da parede, túnel 1×2, histerese, teleporte/dimensão, zona morta |
| AvatarFollowerTest, Lifecycle, Pose, Catalog, Material, Compat, GlbLoading | 36 | Integrações 01 e 02 |

- **Smoke do Core** (`tools/dot-test.ps1 smoke`, jogo aberto): todos os testes passaram. Isso inclui 401, `say`,
  `inspect`, `move`, `place`/`break`, idempotência (202 e 409), fora do raio, altura, bedrock, coordenada inválida,
  bloco não vanilla e cursor velho (410).

## 9. Validação no jogo (mundo `dotopia-teste`)
| # | Item | Resultado | Backend | Evidência |
|---|---|---|---|---|
| 1 | Seguir | ✅ estável, fora da mira | Vulkan e OpenGL | folha 6–12 |
| 2 | `/dotopia` | ✅ RELAXED → WAITING_RESPONSE no log e na tela | Vulkan e OpenGL | folha 2, vídeo |
| 3 | Resposta e ações | ✅ SPEAKING, EXECUTING + SUCCESS ×2, FAILURE ×1 (agente simulado) | Vulkan e OpenGL | folha 3–5, vídeo |
| 4 | Relaxar e acordar | ✅ olhos fecham com 15 s parado; a mensagem acorda | Vulkan e OpenGL | folha 1–2 |
| 5 | Olhar | ✅ olhos seguem o jogador; o corpo gira para o bloco alvo | Vulkan e OpenGL | folha 3, 4, 11 |
| 6 | Árvores e paredes | ✅ não entra em tronco, folhas nem parede; troca de lado sem salto | Vulkan | folha 6, 8 |
| 7 | Espaço confinado | ✅ túnel 1×2: fica à frente, abaixo da mira (ver nota de luz em §11) | Vulkan | folha 7 |
| 8 | Teleporte | ✅ teleporte para dentro do túnel: aparece livre na hora | Vulkan | folha 9 |
| 9 | Dimensão | ✅ Nether e volta; ~1 s oculto no Nether enquanto os chunks carregavam | Vulkan | folha 10 |
| 10 | Sair e reentrar | ✅ volta acordado, sem erro (mesmo processo e reinício) | Vulkan | folha 12 |
| 11 | Smooth e Fuzzy | ✅ Smooth esfera/Vulkan; Fuzzy coelho/Vulkan; Smooth coração/OpenGL; Fuzzy sapo/OpenGL | ambos | folha 11–12 |

- **Agente simulado:** um fixture local chamou a API REST real (`/v1/session`, `/v1/actions`) com o token do
  `config/dotopia.json` de teste. Foram `say`, `place_block`, `break_block` e um `place_block` num bloco ocupado,
  para gerar a falha.
- **Logs:** nenhum erro do Dotopia. Os únicos erros são do Minecraft offline (Realms/401 e oshi).

## 10. Desempenho
- **Fato verificado:** OpenGL, coração Smooth com coroa (5.084 triângulos), `-Ddotopia.avatar.profile=true`.
  - CPU do avatar: média de **0,46–0,49 ms/frame** e máxima de **0,80–0,97 ms** em janelas de 1.200 frames.
  - O primeiro bloco depois de carregar teve máxima de **72 ms** (hitch de shader conhecido, ver §11).
- O perfil em Vulkan não foi medido nesta integração (a Integration 02 mediu).
- O custo novo por frame é a camada de comportamento mais o olhar: molas, uma célula de grade e algumas
  multiplicações de quaternion, sem alocação.

## 11. Limitações e problemas conhecidos
| Item | Situação |
|---|---|
| Atravessar blocos | **Resolvido:** caixa inteira, colisão real e visada; testes e jogo |
| Olhar | **Resolvido:** contrato do engine, corretivos e limites; testes e jogo |
| Teleporte | **Resolvido:** reaparece livre e sem rastro; testes e jogo |
| Escala 0,5 | **Mantido:** ainda sem confirmação do Breno |
| Hitch de shader | **Mantido:** pico de 72 ms no primeiro bloco depois de carregar (OpenGL) |
| Multiplayer | **Mantido:** não verificado; o vínculo a um Dot (`companion_dot`) já está pronto |
| LISTENING | Coberto por teste unitário; **não visto no jogo** (whisper-cli não instalado nesta máquina). Existe o fixture `-Ddotopia.avatar.preview=LISTENING`, registrado como simulação no log, mas não foi exercitado no jogo |
| Escuridão | No túnel sem luz o companion fica escuro, como qualquer entidade (usa a luz do lugar). A captura do túnel usou visão noturna para mostrar a posição |
| Giro do corpo | Olhando um bloco atrás de si, mostra 3/4 de perfil. Reduzido de 75° para 55° depois do teste no jogo |
| Corredor estreito | Ao lado de uma parede, a posição alternativa chega perto da mira sem cobri-la |
| Captura | Com Vulkan, o PrintWindow devolveu quadros pretos nesta sessão; usei cópia da área da janela na tela. Num trecho de uma gravação a câmera girou para o céu sem comando meu (causa não determinada); esse trecho ficou de fora |

## 12. Git e privacidade (auditoria antes do primeiro push)
**Fato verificado:** o branch tem 9 commits só locais (`d7ee290` → `a8b8242` e o commit desta documentação), sem
upstream. Somam 498 blobs (~20,5 MiB, maior arquivo 0,5 MB), dentro dos limites do GitHub sem LFS.

Varredura de todos os commits do branch: texto, GLB, PNG, JPG e NPZ, buscando usuário do Windows, caminhos pessoais,
e-mail, tokens e chaves.

| Achado | Onde | Risco |
|---|---|---|
| Caminho local com o **nome de usuário do Windows** (2 linhas) | `avatar-engine/reports/phase-00/task-01-report.md` (commit `d7ee290`) | Médio |
| Caminho parcial "OneDrive\Área de Trabalho\…" (sem usuário) | `docs/integration/integration-01-progress.md:7` | Baixo |
| **E-mail pessoal** do Breno como autor/committer nos 9 commits | Metadados dos commits | Médio: fica público no push |
| Nomes "Breno Redusino" e "Felipe Gomes" | Documentação (créditos) | Intencional? Confirmar |
| Tokens, chaves, senhas | Nenhum valor real (só `EXAMPLE_TOKEN` / `REDACTED`) | — |
| Metadados em imagens e GLB | Nenhum caminho nem nome encontrado | — |

**Por que um commit de correção não basta:** o conteúdo de `d7ee290` continuaria acessível no histórico publicado.

**Proposta (não executada; precisa da autorização do Breno):**
1. Como o branch ainda não foi publicado, reescrever só o intervalo `f0c7447..HEAD`, numa **cópia** do branch. O
   original fica como backup local. `main`, o histórico do Core e o repositório do Felipe não são tocados.
2. Sem dependências novas:
   - `git filter-branch --tree-filter` (embutido no Git) troca o caminho pelo marcador `C:\Users\<user>\…` nos dois
     arquivos;
   - `--env-filter` troca o e-mail pelo endereço *noreply* do GitHub do Breno (ele escolhe).
3. Verificar antes de qualquer push:
   - `git log -p` da cópia sem o usuário e sem o e-mail;
   - `git diff <original> <cópia>` mostrando só as redações;
   - `gradlew build` e testes verdes.
4. Publicar só a cópia, com a autorização do Breno.

## 13. Commits desta integração (locais)
- `2b5b667` — Core: feed de atividade observável (`CompanionActivity`).
- `95af44c` — Avatar: estados, olhar dirigido, comportamento vivo e desvio de blocos.
- `a8b8242` — Avatar: ajustes da validação no jogo (fala sem lacuna, giro de 55°, túnel, fixture de prévia).
- Commit de documentação, com este relatório, o progresso e as evidências (`int03-*`).

## 14. Prontidão para a Integration 04
Pronto do lado do avatar, sem bloqueio técnico conhecido. A fronteira de sinais, os estados, o olhar e o seguidor
estão estáveis e testados. Antes de começar:
- autorização para a reescrita do histórico (§12) e para o primeiro push;
- confirmação da escala 0,5;
- decisão sobre instalar o whisper-cli nesta máquina, para ver LISTENING no jogo.

A Integration 04 **não** foi iniciada.

## Evidências
- `docs/integration/evidence/int03-contact-sheet.jpg`: folha com 12 quadros.
- `docs/integration/evidence/int03-conversa-simulada.mp4`: 36 s, OpenGL, estados legendados, agente simulado.
- `int03-acao-sucesso-opengl.jpg`, `int03-parede-vulkan.jpg`, `int03-tunel-vulkan.jpg`,
  `int03-nether-vulkan.jpg`, `int03-sapo-fuzzy-opengl.jpg`.

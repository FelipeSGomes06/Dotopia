# Integration 02 — Avatar Runtime modular: materiais, posição e comportamento visual

- **Data:** 2026-12-12 · **Branch:** `feature/avatar-runtime-integration` (local, sem push)
- **Base:** `cde9581` (fim da Integration 01) · **Commits:** `a0b05f8`, `9e1a0e0` e o commit de documentação
- **Backends testados:** Vulkan 1.4 e OpenGL 3.3, NVIDIA 610.88 (RTX 4060), MC 26.4, Fabric API 0.169.2
- **Estado:** entregue para revisão. **Sem aprovação visual do Breno.**

## 1. Resumo
O avatar deixou de ser uma prova de renderização e virou o runtime da V1.
- **Materiais:** o corpo usa os materiais reais: Smooth em matcap e Fuzzy em matcap split com textura de detalhe. Olhos e acessórios mantêm o próprio material.
- **Rig:** o rig é avaliado por frame, com hierarquia, pose, morphs com pesos com sinal e clipes glTF.
- **Animação:** o avatar flutua, pisca em intervalos irregulares e fecha os olhos (relaxado) quando o jogador fica 15 s parado.
- **Posição:** o avatar agora aparece dentro da visão em 1ª pessoa (antes ficava ~70° fora do centro).
- **Testes:** todos verificados no jogo nas 4 configurações pedidas, em Vulkan e OpenGL. O teste no jogo achou dois defeitos de composição, já corrigidos e cobertos por teste.

## 2. Funcionalidade (fatos verificados no jogo)
| Item | Resultado |
|---|---|
| Smooth (matcap `smooth_golden` × cor) | ok: brilho no alto à esquerda, sombreamento suave (esfera branca, sapo lima) |
| Fuzzy (matcap split + `tex_fuzzy_detail`, `m` 0,84, spec 0,12, detalhe 0,12) | ok: superfície fosca com grão fino (coelho rosa, coração coral) |
| Cores do catálogo (sRGB → linear no shader) | ok: branco, rosa, lima e coral conferem com o catálogo |
| Olhos e acessórios com material próprio | ok: olhos `#282828`, fones `#141418`/`#1E1E23`, coroa dourada `#E8B33F`, gravata `#141418` |
| Coroa do sapo (r2, assimétrica) | ok: sobre a protuberância esquerda do personagem |
| 1ª pessoa | ok: à direita e um pouco acima da mira, sem cobri-la, corpo inteiro visível |
| 3ª pessoa (atrás e frontal) | ok: ao lado do jogador, virado para ele |
| Flutuação (idle) | ok: oscilação vertical de ~3,2 s medida em capturas |
| Piscar | ok: 2 piscadas a 5,5 s de intervalo, capturadas a ~25 fps |
| Relaxar e acordar | ok: olhos fecham após 15 s parado e reabrem ao andar |
| Teleporte de 40 blocos | **sem evidência visual**: o jogador caiu dentro de um bloco e a captura ficou escura. O salto (> 8 blocos) está coberto só pelo JUnit. |
| Troca de dimensão (Overworld → Nether → Overworld) | ok: o avatar acompanha, com a luz e a névoa da dimensão |
| Falha do shader (erro proposital no `.fsh`) | ok: log de erro e fallback para o sombreamento vanilla; o avatar continua visível |
| Core com o avatar ativo | ok: `dot-test.ps1 smoke`, todos os testes passaram (com matcap e com fallback) |

As 4 configurações usam os IDs reais do catálogo:
1. `body_sphere` · `color_white` · `eyes_oval` · `mat_smooth` · `acc_none`
2. `body_bunny` · `color_pink` · `eyes_dot` · `mat_fuzzy` · `acc_headphones`
3. `body_frog` · `color_lime` · `eyes_dot` · `mat_smooth` · `acc_crown`
4. `body_heart` · **`color_coral`** · `eyes_oval` · `mat_fuzzy` · `acc_bow_tie`

A V1 não tem `color_red`; coral é a cor mais próxima e a mesma do exemplo do handoff (§19.11).

## 3. Arquitetura (`dev.dotopia.avatar`)
- **`model/`** — dados imutáveis:
  - `AvatarRig`: nós com pai antes do filho, TRS de repouso.
  - `AvatarModel.Part`: malha no espaço do próprio nó, com o índice do nó e o material.
  - `MorphMesh`: morph linear com sinal, só nos vértices tocados.
  - `AnimationClip`, `AvatarMaterial`, `FuzzyParameters`, `Srgb`.
- **`asset/`** — carregamento em thread de trabalho:
  - `GlbScene` lê UVs, extras de material e animações.
  - `AvatarModelLoader` compõe corpo + rosto + acessório.
  - `AvatarMaterialResolver` decide o material de cada parte.
- **`animation/`** — estado por frame, sem alocação:
  - `AvatarPose`: TRS por nó, pesos por parte, matrizes de mundo.
  - `BoundClip`: clipe ligado ao modelo; LINEAR, STEP e slerp.
  - `AvatarAnimator`: camadas idle, flutuação, piscar e relaxar.
- **`render/`**:
  - `AvatarRenderTypes` monta 3 pipelines a partir do shader `dotopia:core/avatar` (Smooth, Fuzzy e acessório) e confere se compilam antes do primeiro uso. Em qualquer falha, cai no `entitySolid` vanilla.
  - `AvatarRenderer` faz 1 draw por tipo de sombreamento e só refaz o morph quando os pesos mudam.
- **`AvatarFollower`** (posição em coordenadas polares) e **`PlayerStillness`** (contador de imobilidade).
- O cursor lógico do Core continua separado da posição visual do avatar.

**Regras de composição novas.** O teste no jogo mostrou que eram necessárias:
- **Pose de repouso do componente.** O rosto Dot posiciona `eye_left/right` mais afastados que os olhos Oval gravados no GLB do corpo. Isso vale para 10 dos 11 corpos; no sapo coincidem. Por isso, um componente define a pose de repouso dos nós que só ele usa. Nó compartilhado mantém a pose do corpo e gera um aviso.
- **Trilhas de clipe.** A `idle` exportada chaveia todos os 14 nós na pose de repouso do próprio arquivo, o que devolvia os olhos Oval a cada frame. Trilhas que só repetem a pose de repouso do arquivo de origem agora são descartadas; no arquivo de origem elas não fazem nada.

## 4. Materiais
- **Shader:** um único shader com variantes por `#define` (`MATCAP_SPLIT`, `DETAIL_AMPLITUDE`). As contas são em espaço linear e a conversão para sRGB vem no fim, seguida de lightmap do Minecraft e névoa.
- **Matcap:** `uv = n_view.xy·0,5 + 0,5`, com o v invertido para a convenção do MC. Validado no jogo: o brilho aparece no alto à esquerda, como no Blender.
- **Vértice:** cor = albedo em sRGB; alfa = nível de especular (o `spec_level` do GLB); UV0 = UV de detalhe do corpo.
- **Fuzzy:** albedo = `0,84 × linear(cor)`; especular 0,12; detalhe ±12 %. Os valores saem de `materials/mat_fuzzy.params.json`, sem constante duplicada no código. As cascas de pelo (`fur_mask`) não são usadas: o handoff §7.2 define o runtime sem cascas.
- **Discrepância documentada:** para a armação dos fones, `materials.v1.json` diz `#2A2A30`; o GLB e `dotopia/materials.py` dizem `#141418`. Vale o GLB.

## 5. Posição (padrões e motivo)
| Parâmetro (`placement` em `config/dotopia-avatar.json`) | Padrão | Limites |
|---|---|---|
| `side` (à direita do jogador, m) | 1,0 | ±3 |
| `forward` (à frente, m) | 1,7 | 0,5–4 |
| `height` (centro do corpo acima dos pés, m) | 1,72 | 0–3 |
| `scale` (já existia) | 0,5 (corpo de 0,5 bloco) | — |

**Por que esses padrões:**
- O avatar fica a 30,5° da mira e a ~2 m do jogador. Com a FOV padrão (70° vertical, ~51° horizontal em 16:9), o corpo inteiro fica visível com margem e a mais de 12° da mira.
- A altura de 1,72 m põe o avatar ~3° acima da linha dos olhos, acima do item na mão.

**Movimento:**
- O avatar gira em volta do jogador por ângulo e raio, sem cortar caminho por dentro dele.
- Suavização: centro 0,45, ângulo 0,22, altura 0,25, rotação 0,25 por tick, interpolados entre ticks pelo arco mais curto.
- Salto direto quando o jogador se afasta mais de 8 blocos (teleporte).
- Recomeça do zero em mundo novo ou dimensão nova.

**Orientação:** o avatar se vira para o jogador, não para a câmera, então não gira a cada frame quando a câmera mexe.

## 6. Animação
- **`idle` do GLB:** `hover` e `body_motion`; no coelho, também o balanço das orelhas.
- **Flutuação procedural:** senoide de 0,05 unidade, período 3,2 s.
- **Piscar:** clipe `blink`, a cada 2,5–6 s aleatórios; nunca durante o relaxado.
- **Relaxar:** `relax_in` e `relax_out` após 15 s de imobilidade. Os estados finais conferem com `contracts/expressions.v1.json` (teste JUnit).
- **Transições:** não se interrompem no meio. O fecho de olhos espera o fim de uma piscada.
- **Para a Integration 03:** a clipe `gaze` já é carregada, mas ainda não é usada.

## 7. Testes executados
- **JUnit:** `gradlew build`, **43/43**.
  - Os 23 originais continuam com o mesmo nome e a mesma intenção. Três foram adaptados à nova representação: as partes agora ficam no espaço do nó, e a geometria de repouso é calculada via `AvatarPose`. Os três são `composesDefaultAvatarFromSeparateComponents`, `composesFittedAccessoryWithoutExtraOffset` e `followerStaysBesideThePlayer`.
  - 20 testes novos cobrem:
    - seleção de material: Smooth, Fuzzy, desconhecido → Smooth, olhos/fones/coroa/gravata;
    - conversão sRGB e independência da cor do corpo;
    - todas as 1.760 combinações resolvem para 66 arquivos existentes;
    - as 4 configurações carregam com material, clipes e orçamento;
    - hierarquia do rig e herança pai-filho;
    - LINEAR/STEP/slerp e pesos com sinal;
    - morph esparso igual à fórmula completa;
    - estados de relaxar do contrato, sem piscar enquanto relaxado;
    - intervalos de piscar e flutuação;
    - posição em 1ª pessoa, giro sem atravessar o jogador e a costura ±180°;
    - imobilidade;
    - olhos Dot na posição do rosto, inclusive com a `idle` do corpo.
- **No jogo** (mundo descartável `dotopia-teste`): tudo da tabela da §2.
  - Vulkan: as 4 configurações.
  - OpenGL: configurações 4 e 2.
  - A config do avatar voltou ao padrão (esfera branca) e `options.txt` voltou a `preferredGraphicsBackend:"default"`.
- **Core:** `tools\dot-test.ps1 smoke`, todos OK em três execuções (matcap e fallback).
  - Uma execução intermediária teve 2 falhas de ambiente: havia um bloco de grama logo acima do jogador, então o `place_block` recebeu `not_empty`. Repetida em campo aberto, passou inteira.
- **Não testado:** shaderpacks, multiplayer e servidor dedicado.

## 8. Desempenho (medido)
Medição com `-Ddotopia.avatar.profile=true`: CPU de pose + submit + escrita de vértices. Caso mais pesado: coelho Fuzzy com fones, 5.558 triângulos e morph das orelhas a cada frame.

| Medição (OpenGL, 75 Hz com vsync, 75 fps) | Média | Máximo |
|---|---|---|
| Antes do morph esparso | 542–788 µs | 1,4 ms (regime) |
| Depois do morph esparso | **454 µs** | 833 µs |
| Primeiro bloco de 1.200 frames (inclui compilar o pipeline) | 733 µs | 63 ms, uma vez |

- Nenhuma leitura de arquivo nem parsing por frame, e nenhuma alocação por frame no renderer.
- **Não medidos:** tempo de GPU e FPS sem o avatar.
- **Estimativa, não medida:** o custo restante é dominado pela escrita de ~16,7 mil vértices por frame (triângulos sem índice).
- **Otimização possível, não feita:** um submit por parte com a matriz na `PoseStack` tiraria uma transformação por vértice.

## 9. Limitações conhecidas
- **Blocos:** o avatar atravessa blocos (sem colisão nem desvio); foi visto encostado num tronco.
- **Perspectiva:** em 1ª pessoa a borda da FOV alonga o corpo ~14 % na horizontal. É perspectiva, não distorção: perto do centro a esfera mede 69×68 px.
- **Luz:** o matcap é em espaço de visão (o brilho não segue o sol); a luz do mundo entra só pelo lightmap, como no handoff.
- **Engasgo inicial:** ~60 ms no primeiro frame do avatar, ao compilar o pipeline.
- **Constantes fixas:** intervalos de piscar e o tempo para relaxar não são configuráveis.
- **Orelhas do coelho:** parecem mais curtas que no render de referência. A malha está intacta (topo a 0,832 acima do centro) e o render de referência é visto de cima; fica para a revisão visual.

## 10. Prontidão para a Integration 03
- **Já pronto:**
  - `AvatarAnimator.setTargetExpression` (ponto de entrada para estados vindos do Core);
  - nós `eye_left`/`eye_right` próprios de cada rosto e a clipe `gaze` carregada;
  - `AvatarPose` aceita camadas aditivas;
  - posição visual separada do cursor do Core.
- **Falta:** olhar dirigido, vínculo com sessões e ações do Core e decisão sobre colisão. Nada disso foi iniciado; aguarda aprovação.

## 11. Pendências
- **Autorização de push/PR** da branch (Integration 01 e 02). Ainda não respondida.
- **Privacidade antes de publicar:** `avatar-engine/reports/phase-00/task-01-report.md` (commit local `d7ee290`) cita o caminho local com o nome de usuário do Windows (2 linhas). Proposta: trocar por `C:\Users\<user>` num commit novo antes do push. Nenhuma credencial, e-mail, token ou `.blend` foi encontrado nos arquivos versionados.
- **Git LFS:** decisão continua pendente. Hoje não há `.blend` versionado e nada usa LFS.
- **Escala (Q7):** padrão 0,5 bloco. Confirmar com o Breno depois de ver as capturas.
- **Aprovação visual do Breno** para Smooth, Fuzzy, posição e acessórios.

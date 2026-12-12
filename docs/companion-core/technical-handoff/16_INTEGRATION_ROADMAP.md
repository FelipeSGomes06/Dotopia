# 16 — Roadmap de integração proposto (PROPOSED — nada implementado)

## 1. Alternativas avaliadas

| Alternativa | Complexidade | Desempenho | Compatibilidade (LAN sem mod) | Dependências | Manutenção | Risco de regressão | Mobile | Customização futura |
|---|---|---|---|---|---|---|---|---|
| A. Estender o renderer existente | — | — | — | — | — | — | — | — |
| *(não existe renderer — descartada)* | | | | | | | | |
| B. Substituir só a representação visual | Equivalente a C (não há o que substituir) | | | | | | | |
| **C. Interface entre companion lógico e avatar visual (observador client-side)** | Média | Boa (CPU por frame, ~6 k tris) | **Preserva** | Nenhuma nova | Alta (isolada em `dev.dotopia.avatar`) | **Baixo** | Neutro | Alta |
| D. `EntityType` + `EntityRenderer` | Alta | Boa (culling/luz automáticos) | **Provável quebra** | Nenhuma nova | Média | Médio/alto | Neutro | Alta |
| E. Loader GLB dedicado próprio | Média | Controlado | — | Nenhuma | Média (subconjunto restrito) | Baixo | Neutro | Alta |
| F. Biblioteca glTF Java de terceiros | Baixa no loader | Depende | — | **Nova dependência no jar** | Depende do upstream | Baixo | Neutro | Alta |
| G. Adapter para contratos de assets (JSON por corpo, anchors, gaze) | Baixa/média | Irrelevante | — | Nenhuma | Alta | Nenhum | Neutro | **Essencial** |
| H. Reutilizar bibliotecas existentes (GeckoLib etc.) | Média | Boa | Exige mod nos clientes | Nova dependência + formato próprio | Média | Médio | — | Incompatível com morphs/matcap do pipeline |

**Recomendação**: **C + E + G** — avatar virtual client-side, loader GLB mínimo próprio, adapter para os contratos JSON do Modular Avatar Engine. D fica para quando houver requisito de visibilidade para todos.

## 2. Arquitetura-alvo

```mermaid
flowchart LR
    subgraph Existente["Existente (nao alterar)"]
        S["DotopiaClient.session"]
        E["DotopiaClient.EVENTS"]
    end
    subgraph Novo["dev.dotopia.avatar (novo)"]
        C["AvatarController<br/>client tick, estados"]
        A["AvatarAssets<br/>GLB + contratos, cache"]
        P["AvatarPipelines<br/>RenderTypes e shaders"]
        R["AvatarRenderer<br/>extract + submit"]
    end
    F["Fabric LevelRenderEvents / LevelExtractionEvents"]
    S --> C
    E --> C
    A --> R
    P --> R
    C --> R
    F --> R
```

## 3. Etapas incrementais e critérios de aceitação

| # | Etapa | Entregável | Critério de aceitação | Reversível? |
|---|---|---|---|---|
| 0 | Reproduzir o build atual | `gradlew build` com JDK 25 | 7/7 testes; jar gerado | — |
| 1 | Baseline funcional | Rodar matriz R1–R19 de `14_` | Tudo conforme; registrar FPS de referência (OpenGL e Vulkan) | — |
| 2 | Esqueleto do subsistema | `AvatarSystem.register()` chamado do entrypoint; feature flag `avatar.enabled` (padrão false) | Com flag off, nenhuma diferença em R1–R19 | Sim (flag) |
| 3 | Esfera experimental | `COLLECT_SUBMITS` + `submitCustomGeometry` com RenderType vanilla, esfera procedural a 2 blocos do host | Esfera visível, iluminada pelo lightmap, sem erros nos dois backends | Sim |
| 4 | Vincular ao companion | Spawn em `world.opened`, despawn em `world.closed`; follow suave com `partialTick` | Aparece/some com a sessão; sem jitter | Sim |
| 5 | Cor e material | RenderType/pipeline próprio (`TRIANGLES`), shader matcap smooth, cor por vértice | Matcap correto; luz/fog/água coerentes; fallback "modo básico" funcionando | Sim |
| 6 | Hierarquia de nós (GLB) | Loader GLB mínimo; corpo real com `root/hover/body_motion/body` | Corpo correto em escala/orientação (teste com asset assimétrico) | Sim |
| 7 | Olhos | `eyes_gaze`, `eye_left/right`, gaze table bilinear; depth bias | Sem z-fighting até a distância-alvo; olhar segue alvo | Sim |
| 8 | Morph targets | Blending CPU (`blink`, `hide`, `relax_*`, `gaze_corr_*` com pesos negativos) | Piscar e expressões corretos; normais OK; custo medido | Sim |
| 9 | Animações | Amostrador LINEAR/STEP/CUBICSPLINE; máquina de estados ligada a eventos (ver `10_` §6) | idle/speaking/success/error visíveis nos momentos certos | Sim |
| 10 | Composição modular | Anchors + acessórios + eyewear de GLBs separados | Combinações do catálogo montam sem interpenetração (keepouts) | Sim |
| 11 | Persistência de aparência | Bloco `avatar`/arquivo por `dot.id` | Mudança aplicada; arquivo inválido → padrão; jogo nunca cai | Sim |
| 12 | Interface de customização | (decidir: tela in-game, comando, ou Red) | Definido pelo Felipe | Sim |
| 13 | Validar funcionalidades originais | Matriz R1–R25 | Nenhuma regressão | — |
| 14 | Validar desempenho | Procedimento `10_` §9 | Dentro do limite acordado | — |
| 15 | Validar plataformas | OpenGL, Vulkan; (shaderpacks se requisito) | Comportamento documentado | — |

Eventos extras opcionais (mudanças pequenas em arquivos existentes, cada uma revisada pelo Felipe): fim de fala em `Speech`, estado de gravação em `VoiceInput`, `action.accepted` em `Actions`. **Não são necessários** até a etapa 9; antes disso, usar heurísticas.

## 4. Menor proof of concept que valida a arquitetura

**"Esfera matcap que segue o host e pisca em `action.result`"** (etapas 2+3+4+5 condensadas):

1. Um entrypoint/registro novo, zero mudanças em `Action/Actions/ApiServer/Bridge/WorldOps/Surroundings/EventLog`.
2. Esfera UV gerada em código (≈ 960 triângulos), RenderType próprio `TRIANGLES` com shader matcap + lightmap + fog.
3. Segue o host a ~1,5 bloco com hover senoidal, interpolado por `partialTick`.
4. Ao ler `action.result` (via `EVENTS.poll(after, 0)`), escala rápida (ok) ou tom avermelhado (erro).
5. Rodar em OpenGL e Vulkan; R1–R19 sem regressão; visitante LAN vanilla continua usando `/dotopia`.

Se o PoC passar, as decisões críticas (virtual vs entidade, emissão por frame, shader próprio nos dois backends, leitura não intrusiva de eventos) estão validadas.

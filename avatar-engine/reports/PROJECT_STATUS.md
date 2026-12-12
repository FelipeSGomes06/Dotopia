# DOTOPIA Assets — Status do projeto (cumulativo)

Última atualização: 2026-12-12 (**V1 Release Candidate aprovado; produção de assets da V1 encerrada**; Fase 4 · T02 suspensa)

## V1 — aprovação e encerramento (2026-12-12)
- Breno aprovou o RC com uma alteração: coroa do sapo sobre a protuberância do olho esquerdo do personagem,
  inclinada ~18° para fora (escala 0,55; 7,8 mm acima do olho em todos os estados). Só esse encaixe mudou.
- Testes da combinação afetada: gerador PASS, GLB 1/1, composição 1/1 (relatório completo: GLB 74/74, composição 33/33).
- Catálogo: `acc_crown`, `acc_bow_tie`, `eyes_dot` → approved; `release_v1.status` aprovado.
- **Produção de assets da V1 encerrada.** Saídas `release-v1-rc` seladas. Próximo passo: integração no mod (dev externo).
  Relatório: `reports/release-v1/v1-release-candidate-report-r2.md`. ZIP atualizado.

## V1 Release Sprint (2026-12-12) — release candidate entregue, aguardando aprovação
- **Escopo final do V1** (roadmap r2): 11 corpos, 10 cores, olhos Oval e Dot, Smooth/Fuzzy, acessórios nenhum /
  fones / **coroa (nova)** / **gravata (nova)**; sem eyewear e sem avatares especiais; 1.760 combinações modulares.
- **Fase 4 · T02 suspensa** em checkpoint (09:50): 23 builds preservados, nada apagado; adiada para pós-V1 junto com
  Round, VP, Winged, Starry, Ringed, Half-lidded, eyewear e demais acessórios (catálogo: `release: post_v1`).
- Baseline reaproveitado byte a byte dos pacotes selados (corpos, rostos Oval/Dot, fones); T02 não afetou Oval/Dot.
- Coroa e gravata: 1 desenho canônico cada, encaixe por corpo (`scripts/generate/acc_v1.py`), 1 iteração de refino
  (coroa +40 %, gravata +65 % e mais baixa); 11/11 cada no gerador; QA de release: GLB 74/74, composição 33/33.
- Limitações: coroa pequena/escondida no sapo, pequena no bunny e na roseta, inclinada em coração/borboleta/losango;
  aro da coroa assentado até ~8 mm no topo; nada testado no Minecraft. **Sem aprovação artística.**
- Entrega: `exports/release-v1-rc/` (108 arquivos, manifesto sha256), handoff r7 §19, ZIP
  `review-package/zips/DOTOPIA-V1-Asset-Release-Candidate.zip`. Relatório: `reports/release-v1/v1-release-candidate-report.md`.


## Fase atual
**Fase 4 — cosméticos** · Task 01 (estilos de olho modulares, Batch I: `eyes_round`, `eyes_dot`,
`eyes_vertical_pupil`) **entregue para revisão (2026-12-11), aguardando aprovação**:
- 33 combinações (11 corpos × 3 estilos) por metadados (`conform.eye_patch`); Round e VP de 2 tons (1 malha, 2 slots);
  GLBs experimentais 66, reimportados;
- `validate_avatar --eye-styles all --glb` 1110/1146; **sem penetração** (33/33); falhas: folga de centroide < 0,6 mm
  em 17, flutuação estrita > 1 mm em 12, provisória > 1,5 mm em 7 (coração Round fonte 2,06 mm);
- regressão facial dos estilos: Dot 4/4 PASS, **Round/VP 0/7** (pontos claros da esclera colapsada na linha fechada;
  olho distante some na vista rasante); correção proposta, não aplicada;
- tamanhos pequenos (opção B, amostra): AA sem falha em 21/27 (ovais 9/11, estilos 12/16); falhas só a 32 px;
  17 combinações não testadas (consolidação dos cosméticos / Fase 6);
- seguimento da Fase 3: losango PASS pelo contrato de interpolação (ADR-0005); métrica de tamanhos pequenos v2 com
  controles (bug de dither corrigido); polígono 32 px 3/4 confirmado como falha real;
- regressão final: `validate_avatar` 1406/1427 (igual à T04), Golden 66/66, contratos 11/11, selos 16/16;
- catálogo: os 3 estilos em `review`; handoff r6 §18.
Review package `review-package/phase-04/task-01/` + ZIP `review-package/zips/DOTOPIA-Phase04-Task01-Review.zip`
(partes ≤ 25 MiB em `review-package/zips/mobile/`). Relatório: `reports/phase-04/task-01-report.md`.

**Fase 3 encerrada (2026-12-10) para produção de assets**, aceita com exceções técnicas documentadas:
- os 11 corpos aprovados artisticamente (revisão independente do ChatGPT do arquivo da T04; o envio do prompt da
  Fase 4 pelo Breno autoriza o encerramento);
- exceções aceitas: sapo (corpo 4.432 tris, avatar com fones 6.282, continuidade runtime 13,8° provisória, a avaliar
  com LOD e desempenho no Minecraft); teto provisório do runtime 1,5 mm (meta estrita 1 mm mantida e reportada à parte);
- pendências técnicas levadas para a T01 da Fase 4: validador do losango (interpolação do contrato) e métrica de
  tamanhos pequenos do polígono;
- **nem todos os testes técnicos passaram**; compatibilidade com o Minecraft **não validada**.

(histórico) **Fase 3 — coleção de corpos** · Task 04 (Batch III + consolidação da coleção) **entregue para revisão**:
- `body_rosette`, `body_rounded_polygon`, `body_rounded_diamond` → **11 de 11 corpos**; IoU vs referência
  0,9935 / 0,9954 / 0,9768; continuidade fonte ≤ 1,28°, runtime ≤ 3,66°;
- rosto runtime do sapo corrigido: 2,53 → 0,95 mm, folga 0,651 mm, quadro 269 PASS; custo: continuidade runtime
  13,8° (falha aberta) e exceção de orçamento (corpo 4.432, avatar com fones 6.282);
- inventário dos 11 corpos (fonte ≤ 1 mm 11/11; runtime ≤ 1 mm 5/11; ≤ 1,5 mm 11/11; folga ≥ 0,6 mm 11/11);
- `validate_avatar` 1406/1427 (gate provisório 1386/1391); falhas abertas: continuidade do sapo, folga do losango
  num estado diagonal da tabela (bilinear 0,610 mm), AA 32 px do polígono em 3/4;
- errata: triângulo runtime = 3.784 tris (não 2.786).
Review package `review-package/phase-03/task-04/` + ZIP `review-package/zips/DOTOPIA-Phase03-Task04-Review.zip`
(partes ≤ 25 MiB em `review-package/zips/mobile/`). Consolidação: `reports/phase-03/phase-03-consolidation.md`.
**Fase 3 não aprovada.** Os 9 corpos novos seguem **sem aprovação artística**. Fase 4 **não iniciada**.

(histórico) Task 03 (Batch II + consolidação facial) entregue em 2026-12-10, aguardando aprovação.
(histórico) Task 02 (sistema facial compartilhado + refinamento do Batch I) entregue em 2026-12-10, aguardando aprovação.

## Painel de fases

| Fase | Status | Observação |
|---|---|---|
| 0 — Ambiente e validação técnica | 🟢 Concluída | Blender 5.2.5 LTS; smoke test 7/7; GLB round-trip exato; SDF viável |
| 1 — Golden Model: Sphere | 🟢 Aprovada como referência (revisão do ChatGPT repassada pelo Breno na abertura da Phase 2) | Métricas: IoU 0,994, erro dos olhos ≤ 0,004 R, ΔE 8 pts 0,57 (A) / 0,49 (B); validação técnica no relatório; GLB experimental |
| 2 — Sistema modular de avatares | 🟢 Aprovada como fundação da produção de corpos (revisão do ChatGPT da T02, repassada na abertura da Fase 3). fuzzy de runtime **provisório** (lê como fosco; refino artístico adiado para a Fase 5); fur shells opcionais/experimentais; integração Minecraft não validada | T01: geometria/composição aprovadas pelo ChatGPT. T02: mat_fuzzy compartilhado (runtime matcap split, grão −75 %; fonte L/croma 2,4×), shading de acessórios, rosto sem afundamento + regressão facial por render, contrato genérico de attachment + gate de clearance, 7 presets genéricos, handoff de runtime; validação 213/213 + Fase 1 66/66. Risco aberto: folga olho↔corpo 0,05–0,10 mm em frames combinados |
| 3 — Coleção de corpos | 🟢 Encerrada para produção de assets (2026-12-10): 11 corpos aprovados artisticamente (ChatGPT), aceita com exceções técnicas documentadas; Minecraft não validado | T04: Batch III (roseta, polígono, losango), coleção 11/11, IoU 0,9935 / 0,9954 / 0,9768; sapo runtime 0,95 mm (continuidade 13,8° aberta, avatar 6.282 tris exceção); inventário reconciliado; validação 1406/1427 (gate provisório 1386/1391). T03: Batch II (sapo, coração, borboleta), IoU 0,984 / 0,968 / 0,981; esfera/bunny folga densa 0,647 / 0,607 mm; corretivos opcionais (cápsula ±12°/±8°, flor ±8°/±6°); `blink_bulge`; validação 1009/1031 (gate provisório 1001/1007); orçamento ≤ 5.810 tris por avatar. Risco aberto: olho runtime do sapo (2,53 mm). T02: corretivos de olhar (fonte 0,55 mm, runtime 1,46 mm > meta 1 mm), folga densa 0,620 mm, flor q113 corrigida, AA 24/24, triângulo suavizado, validação 566/570 (4 falhas = meta runtime). T01:  cápsula, triângulo arredondado e flor; IoU de silhueta vs referência 0,984 / 0,958 / 0,994; olhar por deslizamento na superfície (limites por corpo); folga facial ≥ 0,6 mm; lock de execução do Blender; validação 565/567. Risco aberto: flutuação do olhar no triângulo 1,75 mm |
| 4 — Cosméticos | 🟡 T01 entregue (2026-12-11), aguardando aprovação (estilos de olho: round, dot, vertical pupil) | validação 1110/1146 sem penetração; regressão facial Round/VP 0/7 (pontos claros na linha fechada); 17 combinações sem teste de tamanhos pequenos |
| 5 — Materiais e animações | ⚪ Não iniciada | |
| 6 — Composição e QA | ⚪ Não iniciada | |
| 7 — Avatares customizados | ⚪ Não iniciada | |

## Assets aprovados
- **Golden Sphere** (Phase 1) — referência aprovada pela revisão do ChatGPT. Arquivos preservados: a regressão da
  Phase 2 confirmou os hashes e `validate_golden.py` 66/66.
- **Fase 2 (sistema modular)** — aprovada como fundação da produção de corpos (revisão do ChatGPT da T02, repassada
  na abertura da Fase 3): esfera, bunny, mat_smooth, fuzzy de estúdio, matcap split, shading de acessórios, fones,
  componentes e transições faciais, contrato 1.0.0-experimental, rig, gate de clearance. **Provisório:** aparência
  do fuzzy de runtime (Fase 5). Integração no Minecraft não validada.
- Fase 2: geometria esfera/bunny, SDF, composição modular, perfis por forma, geometria dos fones, mat_smooth, cores,
  rig semântico, GLB experimental e componentes faciais **aprovados pelo ChatGPT** (abertura da T02). Refinamentos da
  T02 (material, acessórios, transição facial, contrato) **não aprovados**, aguardam o Breno. Ver
  `reports/phase-02/task-02-report.md`.

## Ambiente
- Blender 5.2.5 LTS portátil em `C:\Tools\blender-5.2-lts\` (SHA-256 verificado).
- Render: **Cycles CPU**.
- ⚠️ **Instabilidade de GPU registrada:**
  - Cycles OptiX/CUDA falha com "out of GPU memory" até em cena vazia.
  - O EEVEE pode travar o processo (erro do compilador de shader).
  - Driver NVIDIA 610.88, RTX 4060.
  - Driver **não** alterado, conforme instrução ("Não instale, remova ou atualize drivers NVIDIA sem autorização explícita de Breno").
- RAM livre é limitada (~1,5 GB com os apps do usuário abertos): rodar **um Blender por vez**. Dois renders simultâneos causaram "out of memory" na Phase 1.

## Decisões

| ID | Tema | Status |
|---|---|---|
| ADR-0001 | Blender 5.2 LTS + bpy CLI; `radial_body` / `sdf_body`; Cycles CPU; EEVEE isolado | **Aprovado** (revisão Phase 1) |
| ADR-0002 | Hierarquia rígida agora, extensível (deformação localizada, secundário, skinning/morphs futuros) | **Aprovado com ressalvas** |
| ADR-0003 | Olhos independentes e conformados; pivôs separados de olhar/blink; antiadesivo | **Aprovado com ajustes** — implementado: patch de baixo relevo + morph `blink` |
| ADR-0004 | GLB modular + JSON (candidato); contrato depende do dev | **Aprovado provisoriamente** — GLB da Phase 1 é EXPERIMENTAL |
| ADR-0002/3/4 (seções T02) | contrato genérico + gate de clearance; expressões sem afundamento + runtime ajustado à malha de runtime; shader matcap split | **Aprovadas** (abertura da Fase 3); fuzzy de runtime provisório |
| ADR-0002/3 (seções T02 da Fase 3) | morphs corretivos (PCA + gêmeos _closed + tabela bilinear); isolamento e selagem de saídas | **Propostas** — aguardam revisão |
| ADR-0003 (seção T03 da Fase 3 · T03) | corretivos opcionais por corpo; limites com flutuação após o lift; `blink_bulge`; `runtime_mirror_x`; `lift_centroids`; teto provisório 1,5 mm | **Propostas** — aguardam revisão |
| ADR-0002/3 (seções T03) | campos aditivos do contrato; olhar por deslizamento na superfície (tabela por olho); limites de olhar por corpo; lift adaptativo (meta 0,6 mm) | **Propostas** — aguardam revisão |

## Bloqueios abertos
000. (Fase 3 · T02) Pendências 1–8 do relatório: aprovação do triângulo suavizado; abordagem dos corretivos; meta do
     olho runtime (1,46 mm); folga densa 0,507/0,596 mm na esfera/bunny aprovados; propagar ponta nova; critério de
     tamanho pequeno (AA); Q13/Q14 do handoff r3; orçamento do triângulo (3.784 tris runtime).
00. (Fase 3 · T01) Aprovação visual dos 3 corpos novos e 12 composições; decisão sobre o olhar em corpos não
    esféricos (limites reduzidos + flutuação residual do triângulo 1,75 mm, ou morphs corretivos); lateral da flor;
    Q11/Q12 do handoff r2 (profundidade do buffer; animação de nó nos olhos).
0. (T02) Aprovação visual do material fuzzy, acessórios, transição facial e traço da esfera; decisão sobre a folga
   olho↔corpo em frames combinados (lift sensível ao olhar ou depth bias no mod); perguntas Q1–Q11 do handoff
   (`docs/architecture/runtime-integration-handoff.md`).
1. (T01, histórico) Aprovação visual da Pixie, escolha do shading alvo e cor/densidade do fuzzy no source —
   endereçado pela T02.
2. Respostas do dev do mod ao contrato v0 (Q1–Q8, incl. shader customizado) — bloqueia o export de runtime definitivo.
3. Informações de referência: estilo do olho aberto da Pixie (hoje `eyes_oval` provisório), cores dos presets frog/blue, cor dos olhos em corpos escuros, vistas laterais e vídeo.
3a. Dev do mod: alpha test / multi-camada (fur shells), morph targets, matcap customizado, orçamento de triângulos.
4. (Opcional) Driver NVIDIA para recuperar a GPU no Blender — só com autorização do Breno.
5. (Opcional) Repositório Git próprio para `dotopia-assets/`.

## Histórico de relatórios

| Data | Relatório | Resumo |
|---|---|---|
| 2026-12-08 | `reports/phase-00/task-01-report.md` (r1) | Ambiente, referências medidas, toolchain, estratégia, contrato v0, plano do Golden Model; Blender ausente |
| 2026-12-08 | `reports/phase-00/task-02-report.md` (r1) | Blender 5.2.5 LTS instalado; smoke test 7/7 OK; GLB round-trip exato; SDF viável; GPU indisponível; primeira comparação com a referência |
| 2026-12-08 | `reports/phase-01/task-01-report.md` (r1) | Golden Model Sphere: luz recuperada da referência por inverse rendering; variantes A (Cycles) e B (matcap); olhos conformados + morph de blink; rig com pivôs de olhar/blink; idle/blink/gaze; 5 iterações; métricas atendidas; validação técnica + GLB experimental verificado vértice a vértice |
| 2026-12-09 | `reports/phase-02/task-01-report.md` (r1) | Golden Composite Pixie: corpo SDF (`body_bunny`), rosto conformado + `expr_relaxed_closed`, `acc_headphones` encaixado por corpo (bunny e esfera), `mat_fuzzy` em 3 níveis (source/runtime/shells) independente de cor, 6 combinações modulares, animações (idle/gaze/blink/relax/orelhas), GLB experimental, validação + regressão da Phase 1 |
| 2026-12-09 | `reports/phase-02/task-02-report.md` (r1) | Sistema modular: direção de produto permanente; mat_fuzzy compartilhado refinado (6 cores × 2 corpos); shading de acessórios; expressões sem afundamento + regressão facial por render (detecta o artefato do T01); regra de traço por espaçamento de olhos; contrato genérico de attachment + gate de clearance; 7 presets genéricos; 10 GLBs experimentais; handoff de runtime; validação 213/213 + Fase 1 66/66 |
| 2026-12-09 | `reports/phase-03/task-01-report.md` (r1) | Batch I: cápsula (sdf_body), triângulo e flor (Fourier medido); lock de execução do Blender; olhar por deslizamento + limites por corpo; folga facial ≥ 0,6 mm por lift adaptativo; fones com copo inclinável e envelope simétrico; contratos dos 5 corpos; 12 composições; 11 folhas, 3 turntables, 3 showcases; 25 GLBs experimentais; validação 565/567; reconciliação das contagens da T02 |
| 2026-12-10 | `reports/phase-03/task-02-report.md` (r1) | Sistema facial compartilhado: morphs corretivos de olhar (triângulo ±8°/±6°), flor q113, tamanhos pequenos, superfície (triângulo convexo), selagem de saídas; 566/570 |

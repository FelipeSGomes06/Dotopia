# DOTOPIA — Relatório Phase 0 · Task 02 — Instalação do Blender e smoke test de viabilidade

| Campo | Valor |
|---|---|
| Fase | Phase 0 — Environment and technical validation |
| Tarefa | Task 02 — Blender 5.2 LTS + smoke test end-to-end |
| Data | 2026-12-08 |
| Revisão | r1 |
| Autor | Claude Code (Claude Opus 5.5) |
| Status | **Concluída**, com uma limitação de ambiente (GPU do Cycles indisponível; renderização por CPU) |
| Relatório anterior | `reports/phase-00/task-01-report.md` |

---

## 1. Resumo executivo

**Pedido:** com a aprovação do Breno, instalar o Blender 5.2 LTS e demonstrar a viabilidade do pipeline: malha orgânica, olhos independentes, material, rig, renders multi-ângulo, SDF para bunny/frog e export GLB com reimportação.

**Resultado:**
- **Blender 5.2.5 LTS** instalado em modo portátil, a partir do zip oficial. O SHA-256 confere com o publicado por blender.org.
- **Smoke test aprovado nas 7 etapas** (`SMOKE_RESULT OK`, 77,8 s no total). A cadeia script → `.blend` → render → GLB → reimportação funciona sem nenhuma operação manual.
- **Round-trip glTF exato:** geometria idêntica (erro máximo de bounding box de 1,8×10⁻⁷), mesma contagem de triângulos e os 13 bones semânticos preservados.
- **SDF smooth-union viável:** o Blender 5.2 tem nativamente `Mesh to SDF Grid`, `SDF Grid Boolean`, `SDF Grid Fillet` e `Grid to Mesh`. A cadeia gerou uma união filetada de 24.380 vértices.
- ⚠️ **Problema de ambiente:** Cycles na GPU (OptiX e CUDA) falha mesmo numa cena vazia de 64×64 px, com "out of GPU memory" e ~5 GB de VRAM livres. O EEVEE travou o processo 2 vezes em 6 tentativas (erro do compilador de shader da NVIDIA). **Hipótese:** incompatibilidade entre o driver NVIDIA 610.88 e o Blender 5.2.5. Contorno adotado: Cycles por CPU (~16 s por vista a 768² com 128 samples) e EEVEE isolado em processo próprio.
- **Isto não é o Golden Model.** A primeira comparação com a referência mostra que proporções e posição dos olhos batem, mas iluminação e material ainda estão longe (§8).

---

## 2. Detalhes de implementação

### 2.1 Instalação

| Item | Valor |
|---|---|
| Fonte | `https://download.blender.org/release/Blender5.2/blender-5.2.5-windows-x64.zip` (oficial, 24/11/2026, 386,9 MB) |
| SHA-256 | `1fad54a676c3bb08fdcb5a2ae1eaaf02f8c492af02bd5ca292bcdbb28b6bb29a`, **confere** com `blender-5.2.5.sha256` oficial |
| Destino | `C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe` |
| Instalador / admin / PATH | Não / não / não alterado |
| `blender --version` | `Blender 5.2.5 LTS`, build 2026-11-24 |
| Python embutido | 3.13.13 + numpy 2.3.4 → métricas de imagem rodam dentro do Blender, sem instalar pacotes |
| Zip baixado | Removido após a extração |

### 2.2 Código criado

- `scripts/lib/dotopia/geometry.py`
  - `quad_sphere_bmesh`: cubo subdividido com distorção equal-angle (`tan`) e projetado na esfera → só quads, **sem polos**.
  - `oval_shell_on_sphere`: disco oval construído no plano tangente, cada vértice reprojetado na esfera e Solidify para dar espessura real.
  - `surface_direction`: converte azimute/elevação em direção (frente = −Y; esquerda do personagem = +X).
- `scripts/lib/dotopia/rig.py`: `build_semantic_rig` (13 bones do contrato) e `parent_to_bone` (fixação rígida, ADR-0002).
- `scripts/validate/env_smoke_test.py`: o smoke test.
  - Cada etapa é isolada, cronometrada e gravada em JSON assim que termina (sobrevive a crash nativo).
  - Variáveis de ambiente: `DOTOPIA_CYCLES_DEVICE` (`CUDA` | `OPTIX` | `CPU`) e `DOTOPIA_SKIP_EEVEE`.

### 2.3 Cena do teste

| Elemento | Configuração |
|---|---|
| Corpo | Quad-sphere com 23 cortes por face do cubo (3.456 quads) + Subdivision Surface no render (27.648 tris avaliados), diâmetro 1,0, centro a 0,75 da origem |
| Olhos | Dois ovais de 0,19R × 0,27R a ±11,8° de azimute e +5,7° de elevação; casca elevada 0,0015, espessura 0,004 para dentro |
| Material do corpo | Principled: base `#FFFFFF`, roughness 0,4, Specular IOR Level 0,4, Sheen 0,1, Subsurface 0,05 |
| Material dos olhos | Principled: base `#232323`, roughness 0,6 |
| Luz | Key de área alto-esquerda (220 W), fill frio baixo-direita (70 W), rim (60 W), fundo `#1E1E2E` — **provisório, não calibrado** |
| Câmeras | Ortográficas (escala 1,4): front, side, back e three_quarter (35° / 15°); perspectiva de 85 mm para apresentação |
| Color management | `Standard` nas vistas de comparação; `AgX` só no render de apresentação |

### 2.4 Bugs encontrados e corrigidos durante o teste
1. Com OptiX: `OPTIX_ERROR_INTERNAL_COMPILER_ERROR` → mudei para CUDA → mesma falha de memória → **CPU** (§7).
2. SDF vazio: o `Threshold` padrão do `Grid to Mesh` não extrai a iso-superfície de um SDF → `Threshold = 0.0`. Também confirmei que `SDF Grid Boolean` vem em `DIFFERENCE` por padrão e precisa de `operation = 'UNION'`.
3. Crash do EEVEE derrubava os resultados → o JSON passou a ser gravado após cada etapa, e o EEVEE roda por último.

---

## 3. Decisões arquiteturais

| Decisão | Status | Justificativa |
|---|---|---|
| Blender **portátil** em `C:\Tools\blender-5.2-lts` | Executada (aprovada pelo Breno) | Versão fixa, sem admin, fácil de remover |
| Cycles **CPU** como padrão do pipeline nesta máquina | **Proposta** | GPU falha de forma reproduzível; CPU é determinística e rápida o bastante para validação |
| EEVEE sempre em processo separado, nunca no meio de uma pipeline | **Proposta** | Crash intermitente do driver OpenGL |
| ADR-0002 (sem skinning) e ADR-0003 (olhos como malhas) | Propostos (task-01) — **agora com evidência**: as malhas fixadas nos bones exportam e reimportam corretamente | — |
| Família `sdf_body` via nós SDF nativos | Viabilidade **comprovada** | Elimina o fallback Voxel Remesh na maioria dos casos |

---

## 4. Arquivos e assets

| Caminho (relativo a `dotopia-assets/`) | Propósito |
|---|---|
| `scripts/lib/dotopia/__init__.py`, `geometry.py`, `rig.py` | Biblioteca comum reutilizável (Phase 1+) |
| `scripts/validate/env_smoke_test.py` | Smoke test reprodutível |
| `previews/phase-00-smoke/*.png` | Evidência visual (§6) |
| `previews/phase-00-smoke/smoke_results.json` | Resultado estruturado do último run |
| `previews/phase-00-smoke/smoke_scene.blend` | Cena gerada (`.blend1` é backup automático do Blender, ignorado pelo `.gitignore`) |
| `exports/_scratch/smoke_test.glb` | GLB de teste (525 KB) — pasta scratch, **não é export de runtime** |
| `CLAUDE.md`, `reports/PROJECT_STATUS.md` | Atualizados (Blender instalado, problema de GPU) |

Fora do workspace: `C:\Tools\blender-5.2-lts\` (instalação do Blender).

---

## 5. Especificações do modelo (do teste, não do asset final)

| Objeto | Tris (avaliados) | Observação |
|---|---|---|
| `body_sphere` | 27.648 | Fonte de render; runtime precisa de LOD de ~1,5k–3k tris |
| `eyes_oval_left` / `_right` | 1.152 cada | **Excessivo para runtime** (budget: ≤ 300 o par) → reduzir segmentos/anéis |
| Rig `rig_dotopia` | 13 bones | `root, hover, body_motion, body, face, eye_left, eye_right, glasses_anchor, head_anchor, left_anchor, right_anchor, bottom_anchor, secondary_motion` |
| GLB | 524,6 KB | Tamanho dominado pelo corpo em densidade de render |

---

## 6. Evidência visual

Pasta: `dotopia-assets/previews/phase-00-smoke/`

| Arquivo | Conteúdo |
|---|---|
| `comparison_front.png` | **Lado a lado:** referência `ref_02` ampliada × render front (mesma escala de diâmetro) |
| `cycles_front.png` | Ortográfica frontal, Cycles CPU, Standard |
| `cycles_side.png` | Ortográfica lateral (lado esquerdo do personagem) |
| `cycles_back.png` | Ortográfica traseira |
| `cycles_three_quarter.png` | Ortográfica ¾ (35° / 15°) |
| `cycles_presentation_agx.png` | Perspectiva de 85 mm, AgX |
| `eevee_front.png` | EEVEE frontal (run que não travou) |
| `eevee_presentation_standard_try1..3.png` | EEVEE perspectiva, Standard (3 execuções isoladas; imagens idênticas) |

Sem turntable nesta fase (fica para a Phase 1).

---

## 7. Resultados de validação (todos executados)

### 7.1 Smoke test — run final (`DOTOPIA_CYCLES_DEVICE=CPU`, `DOTOPIA_SKIP_EEVEE=1`)

| Etapa | Resultado | Tempo |
|---|---|---|
| `build_scene` | OK | 0,11 s |
| `studio_setup` | OK | 0,00 s |
| `render_cycles_ortho` (4 vistas, 768², 128 spp, CPU) | OK | 63,0 s (~16 s/vista) |
| `render_cycles_presentation_agx` | OK | 12,7 s |
| `sdf_smooth_union_probe` | OK — 24.380 vértices | 0,26 s |
| `save_blend` | OK | 0,03 s |
| `gltf_roundtrip` | OK — erro máximo de bbox 1,79×10⁻⁷; tris idênticos (27.648 / 1.152 / 1.152); 13/13 bones | 1,58 s |
| **Total** | **SMOKE_RESULT OK** | **77,8 s** |

Observação do round-trip: o importador glTF cria um objeto extra, `Icosphere`. **[H]** É a forma de exibição dos bones gerada pelo importador, não geometria exportada.

### 7.2 Diagnóstico de GPU (executado)

| Teste | Resultado |
|---|---|
| `nvidia-smi` | RTX 4060, driver **610.88**, 3.105 / 8.188 MiB em uso |
| Cycles OptiX (cena completa) | ❌ `OPTIX_ERROR_INTERNAL_COMPILER_ERROR` + "System is out of GPU memory"; processo encerrado |
| Cycles CUDA (cena completa) | ❌ "System is out of GPU memory"; processo encerrado |
| Cycles CUDA (cena vazia, 64², 4 spp, `--debug-cycles`) | ❌ Mesma falha logo após o sync do device |
| EEVEE (dentro da pipeline) | 1 sucesso (28,1 s) e 2 crashes: `Cg compiler terminated due to fatal error: out of memory - malloc failed` |
| EEVEE (processo isolado, 3×) | 3 imagens salvas; código de saída −1 ao encerrar |

**Conclusão verificada:** a GPU não serve hoje para Cycles e é instável para EEVEE. **Hipótese não verificada:** bug ou incompatibilidade do driver 610.88. Pode ser testado com uma instalação limpa de um driver Studio/estável da NVIDIA (ação do Breno, opcional).

### 7.3 Primeira comparação com a referência (8 pontos normalizados por R)

| Ponto | Referência | Render | Δ luminância |
|---|---|---|---|
| Centro | #EAEDF9 | #E0E0E5 | −13 |
| Highlight alto-esquerda | #FFFFFF | #FFFFFF | 0 |
| Alto-esquerda | #EFF0F9 | #FFFFFF | +15 |
| Topo | #E6EAF6 | #FBFAFB | +16 |
| Esquerda | #E3E7F5 | #DEDDDD | −10 |
| Baixo-direita | #D7DDEE | #8B90A3 | **−77** |
| Direita | #D6DCEE | #9296AB | **−69** |
| Base | #D8DEEF | #6C6F80 | **−110** |

Geometria medida no render: olho com 0,18R × 0,26R, distância entre centros de 0,41R, 0,10R acima do centro → **confere** com a spec.

---

## 8. Autocrítica

Comparando `comparison_front.png` com a referência:

1. **Contraste de iluminação muito alto.** A referência é *high-key*: o corpo inteiro fica entre #D6 e #FF, com tom lavanda uniforme. O render escurece até #6C na base. É preciso preencher muito mais as sombras (fill/ambiente forte e lavanda). Isso reforça a hipótese de que o app usa shading tipo matcap/estúdio e não iluminação física "realista".
2. **Olhos com aro brilhante.** A espessura e o especular criam uma borda clara, com cara de "adesivo colado". Na referência, os olhos parecem **pintados**, foscos e planos → reduzir a elevação, especular ~0 e borda sem bisel visível.
3. **Inclinação dos olhos.** Na referência ampliada, os olhos parecem levemente inclinados (topo para a direita). Pode ser efeito do gaze ou da perspectiva → medir na Phase 1 antes de decidir.
4. **Olhar da referência deslocado para a direita** (gaze), enquanto o nosso está neutro. É intencional: o neutro é centralizado.
5. **AgX acinzenta o branco** (`cycles_presentation_agx.png`): para apresentação, ajustar a exposição ou usar Standard.
6. Os olhos têm densidade de malha excessiva para runtime (1.152 tris cada).
7. Renderização por CPU limita a velocidade de iteração (~16 s/vista). É suficiente para a Phase 1, mas turntables de 36 quadros levam ~10 min.

---

## 9. Bloqueios e decisões pendentes

| # | Item | Para quem | Bloqueante? |
|---|---|---|---|
| 1 | Aprovar o **plano do Golden Model** (`docs/specifications/golden-model-sphere-plan.md`) e os ADRs 0001–0004 | ChatGPT / Breno | **Sim, para a Phase 1** |
| 2 | Direção de shading: buscar o look da referência com **luz de estúdio high-key** no Cycles (proposto) ou já prototipar um **matcap** no Blender, para casar com o Tier A do runtime | ChatGPT | Não (recomendo testar os dois na Phase 1, iteração 1) |
| 3 | Driver NVIDIA: atualizar ou reinstalar (opcional) para recuperar Cycles GPU / EEVEE estável | Breno | Não |
| 4 | Criar um repositório Git próprio para `dotopia-assets/` (pendente da task-01) | Breno | Não |
| 5 | Respostas do dev do mod (Q1–Q8 do contrato v0) | Dev | Não para a Phase 1; sim para export de runtime |
| 6 | Informações de referência pendentes (olho da Pixie, cores dos presets frog/blue, vistas laterais, vídeo) | Breno | Não para a Phase 1 |

---

## 10. Próximos passos recomendados

| # | Tarefa | Depende de | Critério de aceite |
|---|---|---|---|
| P1-T01 | **Golden Model Sphere**, iteração 1: calibrar a iluminação high-key pelos 8 pontos de amostragem, olhos "pintados" (sem aro), medir a inclinação, LOD de runtime, rig, `idle` e `blink`, turntable | Aprovação do item 9.1 | IoU ≥ 0,98; erro dos olhos ≤ 0,03R; ΔE2000 médio ≤ 4 nos 8 pontos; renders front/side/back/¾ + turntable + comparação; relatório `phase-01/task-01-report.md`; aprovação do Breno |
| P0-T03 | Enviar o contrato v0 ao dev | Breno | Q1–Q8 respondidas |

**Phase 0:** concluída do ponto de vista técnico. O pipeline está comprovado de ponta a ponta. **Checkpoint:** aguardo aprovação para iniciar a Phase 1.

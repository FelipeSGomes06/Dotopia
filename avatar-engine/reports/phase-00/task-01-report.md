# DOTOPIA — Relatório Phase 0 · Task 01 — Ambiente, toolchain e plano do Golden Model

| Campo | Valor |
|---|---|
| Fase | Phase 0 — Environment and technical validation |
| Tarefa | Task 01 — Inspeção, estratégia e plano |
| Data | 2026-12-08 |
| Revisão | r1 |
| Autor | Claude Code (Claude Opus 5.5) |
| Status | **Parcialmente concluída — bloqueada na instalação do Blender** (aguardando aprovação) |

---

## 1. Resumo executivo

**Pedido:** executar somente a Phase 0: inspecionar as referências e o ambiente, propor o workflow em Blender, avaliar a viabilidade (geometria orgânica, materiais smooth/fuzzy, olhos independentes, acessórios, animações), definir como o dev do mod recebe e renderiza os assets e planejar o Golden Model Sphere.

**Concluído:**
- As 6 capturas de referência foram localizadas, copiadas com hash para `references/original/` e analisadas. Paleta, proporções da esfera e posição dos olhos foram **medidas por script** (não estimadas a olho).
- Ambiente inspecionado. **Achado bloqueante: o Blender não está instalado.**
- MCPs e skills revisados: o MCP oficial do Blender Lab é viável mas opcional; Blockbench MCP e a skill `minecraft-model` são orientados a cuboides → **não servem** para corpos orgânicos.
- Workspace `dotopia-assets/` criado, com `CLAUDE.md`, arquitetura do pipeline, rascunho do contrato com o renderer, 4 ADRs, catálogo + schemas, validador do catálogo com 7 testes (todos passando) e o plano do Golden Model.

**Não concluído:** o smoke test de viabilidade no Blender (gerar malha, renderizar, exportar GLB, reimportar) **não foi executado**, porque o Blender não está instalado. Nenhum render 3D existe ainda.

---

## 2. Detalhes de implementação

### 2.1 Achados do ambiente (verificados em 2026-12-08)

| Item | Resultado |
|---|---|
| SO / hardware | Windows 11 Pro · AMD Ryzen 7 5700 · 15,9 GB RAM · **NVIDIA RTX 4060 (8 GB)** → suficiente para Cycles com GPU (OptiX/CUDA) |
| **Blender** | **Ausente** (não está no PATH, em `Program Files`, em `%LOCALAPPDATA%\Programs` nem no winget) |
| Blockbench | Ausente |
| Python | 3.14.5 (`C:\Python314`) e 3.13; **nenhum** pacote extra (sem PIL, numpy, trimesh, pygltflib) |
| Java | 1.8.0_431 no PATH (antigo; irrelevante para os assets, mas o mod moderno exige Java 21+) |
| Node / Git | Node v26.12.1 · Git 2.51.2 · `gh` ausente |
| Minecraft | `.minecraft` presente, com várias versões (1.8.9 … 26.4, Forge 1.20.x, OptiFine) → útil depois para testes com o build do dev |
| Git | ⚠️ A pasta `dotopia/` está **dentro de um repositório Git cuja raiz é `C:\Users\<user>`** (a pasta pessoal inteira). Nada foi commitado. Recomendo um repositório próprio para `dotopia-assets/` (ver §9). |

### 2.2 Análise das referências (detalhe em `docs/specifications/reference-analysis.md`)
- Medições feitas com scripts PowerShell + `System.Drawing` (nativos do Windows, sem instalar nada): `scripts/validate/reference/`.
- **Paleta:** as 10 cores provisórias conferem com os swatches da UI, com Δ ≤ 2 por canal → mantidas.
- **Cor renderizada ≠ cor do swatch:** a esfera smooth branca tem sombra lavanda (#D7DDEE); a fuzzy branca é neutra e mais escura; a Pixie renderizada (#C24190) é bem mais escura que o swatch pink. O frog verde (#74CC50) **não corresponde a nenhum swatch**.
- **Esfera:** 113×112 px (esfera real). Olhos: ovais verticais de 0,19R × 0,27R, centro 0,10R acima do centro do corpo, 0,41R entre centros, cor #222–#252525.
- **Gaze:** o ponto médio dos olhos varia de −0,07R a +0,10R entre capturas com o contorno parado → o preview do app anima o olhar. Isso confirma que olhos precisam ser componentes móveis.

### 2.3 Revisão de ferramentas

| Ferramenta | Avaliação | Recomendação |
|---|---|---|
| **Blender 5.2 LTS** (jul/2026, suporte até jul/2028) | Ferramenta principal da spec; bpy + CLI | **Instalar** (zip portátil oficial) |
| Blender 5.3 (nov/2026) | Versão regular mais nova | Não; preferir LTS |
| **MCP oficial Blender Lab** (`projects.blender.org/lab/blender_mcp`, v1.0.3, requer Blender ≥ 5.1; conector Claude "Anthropic verified") | Voltado a scripting, inspeção e documentação da API | Opcional, depois do Blender; o pipeline não depende dele |
| MCP for Blender (ex-`blender-mcp`, ahujasid) | Comunitário; 4 CVEs reportados em 2026 | **Não adotar** |
| `sosadly/blockbench-mcp` (MIT, 111★, 86 tools) | Cuboides + primitivas; `execute_script` sem sandbox; `install_plugin` | Não adotar para corpos; talvez útil só para inspecionar formatos GeckoLib, se o dev pedir |
| Skill `hairyf/skills/minecraft-model` | Instruções para modelo **cuboide** vanilla; nomes de tools incompatíveis com o blockbench-mcp atual | **Não adotar** |
| Libs de render de malha para Minecraft (Polymesh, GemRender, GeckoMesh, obj-import…) | Nenhuma cobre de forma clara glTF + loader atual + entidades com GPU | Decisão do dev (ver contrato) |

Nada foi instalado.

---

## 3. Decisões arquiteturais (todas **propostas**, aguardando revisão)

| ADR | Decisão | Alternativas consideradas | Trade-off |
|---|---|---|---|
| ADR-0001 | Blender 5.2 LTS + scripts bpy via `blender -b --factory-startup` como fonte da verdade; MCP opcional | MCP-first; Blockbench | Reprodutível e versionável; iteração visual via renders em batch |
| ADR-0002 | **Hierarquia rígida sem skinning**: cada peça é uma malha estática presa a um bone; squash/stretch via escala | Skinning glTF; morph targets | Runtime trivial para o dev; orelhas do bunny sem balanço próprio (decidir na Phase 2) |
| ADR-0003 | **Olhos como malhas separadas** conformadas à superfície; gaze = rotação do bone em torno do centro; blink = escala Y | Decal com atlas de textura | Nítido, sem alpha nem resolução de textura; gaze limitado em corpos não esféricos |
| ADR-0004 | Runtime: **GLB por componente + JSON** (profiles/clipes); shading **Tier A matcap** vs **Tier B vanilla**, escolhido via PoC | GeckoLib (rejeitado: cuboides); OBJ | Cor por tint (sem texturas por cor); Tier A exige shader customizado |

### Estratégia de modelagem (resumo de `docs/architecture/pipeline-overview.md`)
- **`radial_body`** (9 corpos: sphere, capsule, heart, flower, rosette, rounded_polygon, rounded_diamond, rounded_triangle, butterfly): **quad-sphere** sem polos, deformado por um contorno frontal paramétrico `R(θ)` e um perfil de espessura tipo superelipse → volume de "almofada", topologia idêntica entre corpos.
- **`sdf_body`** (bunny, frog): primitivas SDF unidas por **smooth-min** (junção orgânica, sem primitivas visivelmente interseccionadas) → malha → retopologia Quadriflow → reprojeção.
- Cosméticos: curvas com perfil de bevel e primitivas suavizadas, com espessura real; encaixe por `AttachmentProfile` com variantes por corpo quando necessário.

### Estratégia de materiais
- **smooth:** na fonte, Principled BSDF (roughness ~0,4, sheen/subsurface leves). O tom frio das sombras vem da **iluminação**, não do albedo (senão contamina as outras cores). No runtime, matcap "lit sphere" × tint.
- **fuzzy:** na fonte, sheen alto + bump fino (+ pelos curtos opcionais só para renders promocionais). No runtime, matcap fuzzy + textura de pelo tileável + **fur shells** opcionais (4–8 cascas, cutout) para a borda felpuda da Pixie. Sem simulação de pelos.
- Comparações de cor com view transform **Standard** (o Minecraft não faz tone mapping).

### Composição modular
O avatar é montado **pelo mod em runtime** a partir de componentes independentes. `catalog/catalog.json` é a fonte única de IDs. `scripts/compose/` monta combinações no Blender só para preview/QA, usando os mesmos profiles que o mod usará.

---

## 4. Arquivos e assets

Raiz: `<pasta local>\dotopia\`

| Caminho | Propósito |
|---|---|
| `CLAUDE.md` | Importa `dotopia-assets/CLAUDE.md` (sessões abertas na pasta-mãe também carregam as regras) |
| `dotopia-assets/CLAUDE.md` | Instruções permanentes: papéis, qualidade, convenções, toolchain, relatórios |
| `dotopia-assets/.gitignore` | Ignora backups `.blend1`, caches e pastas `_scratch` |
| `dotopia-assets/references/original/ref_01…ref_06*.png` + `MANIFEST.md` | Referências imutáveis com hash e notas de cobertura |
| `dotopia-assets/docs/specifications/reference-analysis.md` | Medições de paleta, esfera e olhos; leitura do catálogo; galeria |
| `dotopia-assets/docs/specifications/golden-model-sphere-plan.md` | Plano detalhado do Golden Model |
| `dotopia-assets/docs/architecture/pipeline-overview.md` | Workflow, modelagem, materiais, composição, animação, validação |
| `dotopia-assets/docs/architecture/renderer-integration-contract.md` | Rascunho v0 do contrato com o dev (perguntas, entregáveis, requisitos, budgets, PoC) |
| `dotopia-assets/docs/adr/ADR-0001…0004*.md` | Decisões arquiteturais |
| `dotopia-assets/catalog/catalog.json` | Catálogo completo (11/8/6/9/10/2 + expressões + presets) |
| `dotopia-assets/schemas/catalog.schema.json` | JSON Schema do catálogo |
| `dotopia-assets/schemas/attachment-profile.schema.json` | JSON Schema (rascunho) dos attachment profiles |
| `dotopia-assets/scripts/validate/validate_catalog.py` | Validador stdlib do catálogo |
| `dotopia-assets/scripts/validate/reference/measure_*.ps1` | Ferramentas de medição das referências |
| `dotopia-assets/tests/test_validate_catalog.py` | 7 testes unitários do validador |
| Pastas `source/`, `scripts/{generate,compose,render,export,lib}`, `exports/`, `previews/` | Estrutura vazia (`.gitkeep`) |

Nenhum arquivo fora de `dotopia/` foi modificado.

---

## 5. Especificações do modelo

Ainda não há modelo. Especificação-alvo do Golden Sphere (de `golden-model-sphere-plan.md`):

| Elemento | Alvo |
|---|---|
| Corpo | Esfera de diâmetro 1,0; quad-sphere com 6 subdivisões (~24,6k quads) na fonte; 1,5k–3k tris no runtime |
| Olhos | 2 ovais verticais de 0,19R × 0,27R, a ±11,8° de azimute e +5,7° de elevação, cor #232323 fosca, casca de ~0,004 |
| Material | `mat_smooth`, albedo `color_white` |
| Rig | `root > hover > body_motion > body > {face > {eye_left, eye_right, glasses_anchor}, head_anchor, left_anchor, right_anchor, bottom_anchor, secondary_motion}` |
| Animações | `idle` (bob ~3% do diâmetro, ~2,4 s) e `blink` (~150 ms) — interpretação original |
| Eixos | Blender Z-up, frente −Y → glTF Y-up, frente +Z; 1 unidade = 1 bloco |

---

## 6. Evidência visual

**Nenhum render 3D foi produzido** (Blender ausente). As evidências desta fase são as referências e as medições:

- `dotopia-assets/references/original/ref_02_editor_shape_tab_sphere_white.png` — esfera-alvo e paleta
- `dotopia-assets/references/original/ref_01_gallery_pixie_presets_customs.png` — Pixie e presets
- `dotopia-assets/references/original/ref_03_editor_eyes_tab.png`, `ref_04_editor_eyewear_tab.png`, `ref_05_editor_accessories_tab.png`, `ref_06_editor_textures_tab.png`

As saídas numéricas das medições estão em `reference-analysis.md` §2–§3.

---

## 7. Resultados de validação (apenas o que foi executado)

| Teste | Comando | Resultado |
|---|---|---|
| Validação do catálogo | `python scripts/validate/validate_catalog.py` | **OK**: contagens 11/8/6/9/10/2, **95.040** combinações teóricas |
| Testes unitários do validador | `python -m unittest discover -s tests -v` | **7/7 OK** (catálogo real válido; detecta corpo faltando, ID duplicado, prefixo inválido, desvio de cor, referência inválida em preset e em regra) |
| Medição de paleta | `measure_swatches.ps1` em `ref_02` | 10 swatches, Δ ≤ 2 da paleta provisória |
| Medição esfera/olhos | `measure_body_eyes.ps1` em 5 capturas | Valores consistentes entre capturas (tabela em reference-analysis §3) |
| Smoke test no Blender | — | **NÃO EXECUTADO** (Blender ausente) |
| Export/reimport de GLB | — | **NÃO EXECUTADO** |
| Performance no Minecraft | — | **NÃO EXECUTADO** (depende do dev) |

Os JSON Schemas foram escritos mas **não validados formalmente** com um validador JSON Schema (não há pacote `jsonschema` instalado). As regras equivalentes estão no validador stdlib.

---

## 8. Autocrítica

- A viabilidade técnica (malha orgânica, materiais, export GLB) está **argumentada, não demonstrada**. Sem o smoke test, a Phase 0 não pode ser considerada encerrada.
- As referências são pequenas (esfera de 113 px, olhos de 10×15 px) e só frontais. A espessura de todos os corpos não esféricos será interpretação até chegarem vistas laterais.
- A família `sdf_body` depende de nós de grid SDF do Blender 5.x, cuja disponibilidade exata **ainda não verifiquei** localmente. O fallback (Voxel Remesh + suavização) dá um filete menos controlado.
- O look do app parece shading tipo matcap/estúdio. Reproduzi-lo no Cycles físico pode exigir luzes "artísticas". No Minecraft, o look premium depende do Tier A (shader customizado), o que é uma decisão do dev.
- Os budgets de polígonos são estimativas iniciais, sem medição.
- A divergência de cores dos presets (frog, blue) não foi resolvida. Pode indicar cores fora da paleta de 10.

---

## 9. Bloqueios e decisões pendentes

### Para o Breno (aprovação)
1. **Instalar o Blender 5.2 LTS** (bloqueante). Proposta: baixar o **zip portátil oficial** de blender.org (~400–450 MB) e extrair em `C:\Tools\blender-5.2-lts\` (sem instalador, sem admin, versão fixa). Alternativa: instalador `.msi` ou winget.
2. **Repositório Git próprio** para `dotopia-assets/` (`git init`), já que hoje a pasta está dentro de um repositório na raiz do usuário.
3. Confirmar com o app: (a) qual estilo de olho está selecionado na Pixie; (b) qual swatch está selecionado nos presets frog e rounded_polygon blue; (c) cor dos olhos em corpos escuros (purple/blue).
4. Se possível, enviar capturas maiores (zoom) e **vistas laterais ou rotação** do preview, além de um vídeo curto do preview animado (idle, gaze, blink).

### Para o ChatGPT (arquitetura)
5. Aprovar ou ajustar os ADR-0001 a 0004, principalmente **sem skinning** (ADR-0002) e **olhos como malhas** (ADR-0003).
6. Validar a divisão `radial_body` / `sdf_body`.

### Para o dev do mod (via contrato v0)
7. Responder Q1–Q8 (versão/loader, malhas arbitrárias, shader customizado, Iris, formato, nº de companions, tamanho no mundo, animação).

---

## 10. Próximos passos recomendados

| # | Tarefa | Depende de | Critério de aceite |
|---|---|---|---|
| P0-T02 | Instalar o Blender 5.2 LTS e rodar o **smoke test**: gerar quad-sphere + olhos, material, render ortográfico (Cycles GPU) e EEVEE, export GLB, reimport e comparação de vértices/transformações; verificar nós SDF disponíveis | Aprovação (§9.1) | Render real inspecionado; GLB reimportado com contagem de vértices e transformações idênticas; relatório `phase-00/task-02-report.md` |
| P0-T03 | Enviar o contrato v0 ao dev e registrar as respostas | Breno | Q1–Q8 respondidas; contrato v1 |
| P1-T01 | **Golden Model Sphere** conforme `golden-model-sphere-plan.md` (≤ 5 iterações autônomas) | P0-T02 + aprovação deste plano | Métricas: IoU ≥ 0,98, erro dos olhos ≤ 0,03R, ΔE médio ≤ 4; renders front/side/back/¾ + turntable + comparação; aprovação do Breno |
| P1-T02 | Export runtime + PoC do dev no Minecraft | P1-T01 + formato acordado | Captura in-game reconhecível como o render aprovado |

**Checkpoint:** paro aqui e aguardo a revisão arquitetural e a aprovação para instalar o Blender.

---

### Fontes consultadas (pesquisa web em 2026-12-08)
- Blender 5.2 LTS — https://www.blender.org/releases/5-2/ · https://www.phoronix.com/news/Blender-5.2-Released
- Blender MCP oficial vs comunitário — https://mcpplaygroundonline.com/blog/blender-mcp-server · https://claude.com/connectors/blender · https://www.strayspark.studio/blog/official-blender-mcp-server-comparison-2026
- Blockbench MCP — https://github.com/sosadly/blockbench-mcp
- Skill minecraft-model — https://www.skills.sh/hairyf/skills/minecraft-model
- Libs de malha para Minecraft — https://modrinth.com/mod/polymesh · https://www.curseforge.com/minecraft/mc-mods/geckomesh · https://www.modpackindex.com/mod/211926/gemrender · https://www.curseforge.com/minecraft/mc-mods/obj-import

# ADR-0003 — Olhos como malhas separadas dirigidas por bones

Status: **Aprovado com ajustes** (revisão do ChatGPT, 2026-12-08) · Data: 2026-12-08

## Contexto
Requisitos: estilo de olho ≠ expressão; blink, gaze e transições sem bake na textura do corpo; visual minimalista "pintado".

## Opções
1. **Malhas finas conformadas** à superfície, presas a `eye_left/right`.
2. Decal com textura atlas num patch do rosto (UV offset para gaze, frames para blink).
3. Textura do corpo com frames (rejeitado: viola a separação).

## Decisão
Opção 1. Cada estilo é um conjunto de malhas (ex.: `oval` = 1 oval; `vertical_pupil` = esclera + pupila em camadas). Expressões trocam/transformam variantes (`open`, `half`, `closed_arc`, `happy_arc`, ...). Gaze = rotação dos bones dos olhos em torno do centro do corpo (desliza sobre a superfície). Blink = escala Y do bone.

## Consequências
+ Nítido em qualquer distância, sem alpha/sorting, sem resolução de textura.
+ Cor sólida → contraste por corpo ajustável (pendente: cor do olho em corpos escuros).
− Em corpos não esféricos, gaze grande pode descolar da superfície → limitar amplitude por `AttachmentProfile` e testar por corpo.
− Offset de casca precisa evitar z-fighting na distância (testar no PoC).

## Revisão arquitetural (ChatGPT, 2026-12-08) — ajustes exigidos
1. Olhos continuam componentes independentes, conformados à superfície.
2. **Pivôs de gaze e de blink separados.**
3. Blink no **eixo vertical local** do olho, sem deslocar o centro nem afastar o olho da superfície.
4. Gaze preserva a aderência do olho à geometria.
5. Eliminar o aspecto de adesivo: sem espessura visível, sem bordas brilhantes, sem reflexos excessivos.

## Implementação (Phase 1)
- Hierarquia: `face > eyes_gaze > {eye_left, eye_right}`.
  - `eyes_gaze` é o **pivô de gaze**, no centro do corpo. Girá-lo faz os olhos deslizarem sobre a esfera, que é exatamente conforme.
  - `eye_left`/`eye_right` são os **pivôs de blink**, no centro de cada olho, com eixos locais alinhados à superfície: Y = tangente vertical, Z = normal.
- Olho = **patch conformado de face única, em baixo relevo** (elevação ~0,0012 ≈ 0,24% de R), sem Solidify, material fosco (specular 0).
- **Blink = morph target `blink`** fechando o olho ao longo do eixo Y local do pivô de blink. As posições "fechadas" são reprojetadas na superfície, o que a escala de bone sozinha não garante:
  - Com escala rígida, um ponto a altura `v` do centro fica `v²(1−s²)/2R` abaixo da superfície. No topo do olho (v = 0,0675) isso dá até 0,0046, contra uma elevação de 0,0012 → o olho afundaria no corpo durante o blink.
  - Com o morph, a interpolação linear entre os estados aberto e fechado desvia no máximo `d²/8R ≈ 0,0011` (< elevação) → nunca intersecta.
- Consequência para o ADR-0002: o runtime precisa suportar **morph targets** nos olhos (≈ 50 vértices por olho, interpolação trivial na CPU). Fallback para renderer só-rígido: escala Y do pivô de blink, aceitando afundamento parcial.

## Revisão pós-Phase 1 (ChatGPT, 2026-12-08)
- **Aprovados:** malhas de olho independentes e conformadas; controles separados de olhar e blink; morph targets para blink preservando a superfície.
- **Phase 2 (corpos não esféricos):** não usar matemática de olhar específica da esfera. Usar conformação/reprojeção ou lógica de attachment por forma.
- **Expressão ≠ estilo de olho.** O estilo-base da Pixie segue **não confirmado** (provisório até o Breno confirmar).
## Fase 2 · Task 02 — expressões sem afundamento e rosto de runtime ajustado à malha de runtime (2026-12-09) · proposta
Problema observado no T01: `relax_in/relax_out` escondiam olho e traço afundando-os no corpo; nos frames
intermediários e em ângulos rasantes o traço aparecia fragmentado (picos da malha atravessando a peça), e o rosto
de runtime era ajustado ao SDF analítico, não à malha de runtime facetada.

Decisão (implementada, aguarda aprovação visual):
- [fato] **Nenhum morph afunda geometria.** Olhos: `blink`, `hide` (largura/altura zero no centro). Traço:
  `relax_mid`, `relax_line` (traço colapsado sobre a linha do olho fechado), `relax_vanish` (largura zero).
- [fato] Troca de visibilidade **em estado de forma idêntica**: o traço surge sobre a linha do olho fechado
  (cobertura 106 %) antes de o olho fechado sumir por baixo dele; só depois o traço se curva.
  Contrato em `dotopia.expressions` (estados, curvas de `relax_in`, `relax_out` = inversão temporal).
- [fato] Peças de runtime são ajustadas à **malha de runtime** (`dotopia.meshsdf.MeshSDF`, distância assinada por
  BVH), com lift de runtime próprio (olho 1,8 mm, traço 2,4 mm; fonte 1,2 / 1,8 mm). Todos os caminhos lineares
  de morph ficam acima da superfície (checagem por par de alvos no build); olhar ≥ 0,88 mm nos limites estáticos.
  Na animação combinada (olhar + piscar + relax + sway, 360 frames) a folga mínima medida do olho de runtime é
  **0,05 mm (esfera) / 0,10 mm (bunny)** — positiva, mas fina: risco de z-fighting à distância no renderer
  (pendente: lift sensível ao olhar ou polygon offset no mod).
- [fato] Testes de regressão: (a) geométrico — nenhum vértice facial abaixo do corpo em nenhum dos 360 frames do
  showcase (piscar + olhar + relax + idle + sway combinados), fonte e runtime; (b) cobertura contínua da área
  facial nas transições; (c) render — componentes conexos de pixels escuros por olho em frente/3⁄4/rasante
  (`scripts/validate/face_regression.py`), que também roda na composição arquivada do T01 para provar que detecta
  o artefato original.
- [fato] Regra genérica de layout do traço: definido relativo ao centro do olho do template (ref_01) e escalado
  pelo espaçamento de olhos de cada corpo (`s = min(1, ex/ex_template)`, espessura × √s). Sem ela, na esfera os
  dois traços relaxados se fundiam num "w". Bunny: s = 1 (inalterado); esfera: s = 0,58.
- A baseline Golden Sphere (Fase 1) segue intacta (hashes conferidos).

## Atualização — Fase 3 · T01 (2026-12-09)
- **Aprovado**: componentes faciais conformados à superfície e arquitetura de transição facial (T02).
- Risco T02 (folga 0,05/0,10 mm) tratado no nível do asset: *lift* adaptativo controlado por vértice, verificado em
  todos os estados combinados (caminhos de morph × grade de olhar × rolagem) — meta proposta 0,6 mm.
- Olhar por **deslizamento na superfície** (tabela de transformações rígidas por olho, bones `eye_left/right`) substitui a
  rotação rígida em torno de um pivô, que só segue uma esfera (medido: flor 2,6 mm, triângulo 4 mm, cápsula 13 mm fora da
  superfície a 6°). Na esfera os dois métodos coincidem. Limites de olhar e rolagem passam a ser restrição por corpo.

## Atualização — Fase 3 · T02 (2026-12-10)
- **Aprovado** (revisão da T01): geometria radial/SDF procedural, contratos genéricos, tabelas de olhar por corpo,
  folga facial adaptativa. Os 3 corpos novos continuam **sem aprovação artística**.
- **Morphs corretivos de olhar (opção B)**: o renderer não projeta nada na superfície; mistura morphs. Prova de conceito
  no triângulo (`gaze_mode: "surface_slide+corrective_morphs"`).
  - [fato] 4 morphs direcionais fixos (esq./dir./cima/baixo) não bastam: o erro do deslizamento rígido não é separável
    por eixo (≤ 1 mm só até ±4° / ±3°; 1,82 mm a ±8° / ±6°). Morphs de canto pioram.
  - [fato] Solução: base PCA de 4 morphs por lado, comum ao olho e ao traço (fonte e runtime), com pesos com sinal por
    nó da grade 9 × 7, interpolados bilinearmente como a tabela de transformações. Gêmeos `_closed` ajustados à geometria
    fechada, acoplados linearmente por `c = clamp(blink + relax_line + relax_vanish + 0,5·relax_mid, 0, 1)`.
  - [fato] Sem os gêmeos, piscar olhando para o lado penetrava −0,63 mm. Verificação do lift adaptativo em grade
    subdividida 4× (a verificação só nos nós deixava mínimos de 0,52 mm entre nós).
  - Limite medido: o olho de runtime (low-poly) não chega a ≤ 1 mm de flutuação; o resíduo vem da faceta da malha de
    runtime, não do olhar. Números no relatório T02.
- [fato] A verificação densa (25 × 17 direções fora dos nós) mostra que as garantias da T01 ("≥ 0,6 mm em tudo") valiam
  nos nós e pontos médios, não em toda a área: na esfera aprovada a folga mínima densa é ~0,51 mm (positiva). Esfera e
  bunny **não** foram alterados (regra da T02); registrado como pendência.
- Linha fechada da transição relaxed: ponta mais arredondada (expoente 0,3) e espessura mínima de 0,8 mm (eram 0,5 /
  0,2 mm). Corrige a fragmentação da flor no quadro 113 sem mexer no teste. Só o estado transitório muda. Aplicado
  aos corpos novos; esfera e bunny mantêm os assets da T01 (propagação depende de aprovação).

## Atualização — Fase 3 · T03 (2026-12-10)
- **Morphs corretivos de olhar viram capacidade opcional por corpo** (não automática). Avaliação rígido × PCA-4 no
  olho fonte (`previews/phase-03-task-03/gaze/evaluate_correctives.json`). Aplicados onde ampliam o olhar dentro de
  o teto (fonte ≤ 1 mm, runtime ≤ 1,5 mm, medidos **depois** do lift adaptativo): cápsula (±4°/±3° → ±12°/±8°),
  flor (±6°/±4° → ±8°/±6°), coração (±10°/±7°), borboleta (±8°/±6°), sapo (±6°/±4°, exceção no runtime). O build
  desce de candidato em candidato (`GAZE_STEP_DOWN`); se nenhum candidato satisfaz o runtime, mantém o maior em que a
  fonte passa (`GAZE_RESTORE`). Esfera e bunny continuam
  `surface_slide` sem corretivos.
- **Esfera e bunny**: verificação do lift adaptativo em grade subdividida 4× (`verify_sub: 4`). Muda só o olho de
  runtime e o traço (olho fonte e corpo idênticos: hashes). Traço transitório arredondado (0,8 mm) propagado.
- **Novo morph opcional `blink_bulge`** (peso `4·blink·(1−blink)`, calculado pelo renderer a partir de `blink`).
  [fato] A piscada linear é uma corda; num relevo muito curvo (protuberância do sapo, raio ~15 cm, olho ~13 cm) a
  meia piscada afundava ~2,6 mm e o lift adaptativo erguia o olho aberto inteiro (3,1 mm fonte em repouso). Com o
  morph, o olho fonte do sapo não precisa de lift adicional. Ativado em sapo, coração, borboleta e cápsula (corpos em
  que a meia piscada afundava); esfera, bunny, triângulo e flor sem o morph. A validação passa a checar a meia
  piscada (antes só os extremos).
- **Malha runtime espelhada** (opção por corpo, `mesh.runtime_mirror_x`): QuadriFlow não é simétrico; no sapo o olho
  runtime direito precisava de 3,8 mm de lift e o esquerdo de 1,05 mm. Espelhado a partir da metade +x.
- **Tolerância provisória**: olho runtime ≤ 1,5 mm (alvo estrito 1 mm mantido e reportado à parte). Fonte ≤ 1 mm.
- Tentativas descartadas (registradas): limitar o olhar do sapo a ±4°/±3° (a causa não era o olhar) e amostrar
  centroides de face no lift adaptativo **para todos os corpos** (a fragmentação vinha do olho acima do traço).
- **Centroides no lift como opção por corpo** (`lift_centroids`): só o sapo. Com amostragem por vértices, o olho
  runtime dele penetrava 0,062 mm no centro de triângulos; com centroides, folga ≥ 0,6 mm, ao custo de ~2,6 mm de
  flutuação no runtime (exceção registrada: folga positiva tem prioridade). A validação ganhou uma medida
  da folga nos centroides dos triângulos renderizados.

## Atualização — Fase 3 · T04 (2026-12-10) · proposta, aguarda revisão
- **Refino local do runtime sob o rosto** (opção por corpo, `mesh.runtime_refine`, `refine_runtime_region` em
  `avatar_components.py`): as faces do runtime a até `radius_m` do centro de cada olho são subdivididas e
  reprojetadas no SDF. Aplicado só no sapo (`radius_m` 0,11, 1 corte). [fato] Flecha das facetas sob o olho
  2,32 → 0,58 mm; flutuação do olho runtime 2,53 → **0,94 mm**; folga mínima densa 0,651 mm; sem penetração nos
  centroides. Custo: +472 tris (4.432; exceção de orçamento, ADR-0004). Efeito colateral: a borda fino/grosso cria
  uma quebra de continuidade de **13,8°** (limite 8°), registrada como falha aberta. Variantes testadas e descartadas
  (registradas no relatório): raio maior com base mais grossa, decimação QEM adaptativa (`runtime_adaptive`),
  relaxamento de faixa, regiões elípticas, ponte entre os olhos.
- **Malha runtime espelhada** também no losango (`mesh.runtime_mirror_x`). Sem espelho, o QuadriFlow deixava o olho
  direito com folga de centróide 0,445 mm (< 0,6 mm).
- **Almofada dos fones**: o fallback de malha espelhada (T02, antes só na almofada direita) vale para os dois lados,
  ainda condicional (só quando a malha padrão é non-manifold). Almofadas já manifold continuam byte a byte iguais.

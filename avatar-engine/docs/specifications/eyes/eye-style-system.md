# Sistema de estilos de olho modulares (Fase 4 · T01)

Data: 2026-12-10

## Separação de responsabilidades
| Camada | Onde | O que define |
|---|---|---|
| Definição do estilo | `source/faces/faces.params.json` → `eye_styles.<id>` | camadas (`shape` ou `sclera`+`pupil`), tamanhos em R, pupila (diâmetro, deslocamento, espelhamento), linha fechada, cores, deslocamento relativo ao oval |
| Posicionamento | `avatar_components.style_params` | centro = centro do oval do corpo + (dx, dz) × `style_offset_scale` do corpo; tamanho × `eye_style_scale` do corpo |
| Ajuste à superfície | `conform.eye_patch` (genérico) / `conform.oval_patch` (oval, inalterado) | projeção frontal sobre f = lift, frame local, alvos fechado/zero |
| Expressão | `dotopia.expressions` (inalterado) | morphs `blink`, `hide`, `blink_bulge`, `relax_*`; mesmos estados e transições |
| Correção de olhar | `dotopia.facefit` | tabela de olhar + PCA (`gaze_corr_*`) por corpo; interpolação **do contrato** (nlerp bilinear) |
| Material | `compose_dotopia` + `dotopia.matvariant` | slots por camada (esclera, pupila); variantes A/B por slot |
| Export | `export_avatar_glb` | 1 material glTF por slot (2 primitivas no olho de 2 tons) |

Nenhum ramo por corpo ou por estilo no renderer: diferenças são só metadados. O oval mantém seu caminho (`oval_patch`)
e seus arquivos (`face__<corpo>.blend`) intocados; estilos novos vão para `source/faces/styles/<estilo>__<corpo>.blend`.

## Regras novas (genéricas)
- **blink_bulge automático:** ativado quando a flecha do meio-piscar linear passa de 0,3 mm abaixo do lift (medida por olho).
- **Traço relaxado:** tamanho do corpo (escala pelo espaçamento do oval do corpo), centrado no olho do estilo; a linha fechada
  de transição tem o comprimento/espessura da linha fechada do estilo.
- **Limites de olhar:** partem dos limites aprovados do corpo; a regra de redução da T03 vale por estilo.
- Opções por corpo: `style_offset_scale` (sapo: 0 — olhos assentados nas protuberâncias), `eye_style_scale` (sapo: 0,7).

## Regras acrescentadas na iteração técnica (2026-12-11, build v5)
Todas genéricas (metadados ou medida por olho); nenhum ramo por corpo no renderer.
- **Limite de olhar por estilo** (`choose_style_limits`): em corpos com corretivos e sem `limits` fixo, o build escolhe o maior
  candidato de `CORR_CANDIDATES` (dentro dos limites do corpo) em que o olho fonte cabe: flutuação ≤ 1 mm **e**
  `TARGET_M − clearance mínima` ≤ 1 mm. Depois vale a redução da T03 (fonte ≤ 1 mm, runtime ≤ 1,5 mm).
- **Parada por resíduo estático:** se a fonte passa e o último passo ganhou < 0,05 mm de runtime, o resíduo é da faceta
  runtime (não do olhar) → para e restaura o maior limite cuja fonte passa; registra `runtime_float_exception`.
- **Corretivos half (`gaze_corr_i_half`):** gêmeo do meio-piscar, peso w_i·4c(1−c); alvo = deltas corrigidos do meio-piscar
  ideal − mistura linear dos gêmeos aberto/fechado em c = 0,5. Só em olhos de estilo com `blink_bulge` em corpos com
  corretivos. O contrato de interpolação não muda (`facefit.coupled` emite as chaves `_half`; `blend` ignora as ausentes).
- **Malha runtime por estilo** (`eye_styles.<id>.runtime_mesh`): round e vertical pupil usam **24×6** (segmentos × anéis);
  oval e dot mantêm 32×2. Histórico: 32×2 (uma faixa de esclera: centroides afundavam 5–6 mm na protuberância do sapo) →
  24×4 (penetração de centroides até −1,48 mm) → 24×6 (centroide em repouso +0,08 a +0,76 mm).
- **Lift adaptativo amostra centroides** em todos os estilos não-oval (fonte e runtime). Custo medido: flutuação runtime sobe
  para ~1,5–1,8 mm em alguns corpos (exceções registradas por combinação em `eye_styles.json`).

## Fase 4 · T02 — coleção completa (8/8) e correções compartilhadas (2026-12-11)
- Estilos por contorno (`outline.regions`): Winged (`winged`), Starry (`superellipse` × 3 regiões, 2 tons),
  Half-lidded (`tee`); Ringed usa o gerador de anéis (disco + anel). Ver ADR-0006.
- Olho de 2 tons fechado: esclera dentro e 0,2 mm atrás da linha escura, borda dividida, `hide_closed_sclera` após o lift.
  Check novo no `validate_avatar`: `style.closed_light_hidden` (vértices só-claros ≥ 0,1 mm abaixo da superfície escura no
  fechado e em todo nó do olhar com corretivos fechados).
- Meio-piscar `squash` com λ por (estilo, corpo) (`choose_half_lambda`, registrado em `eye_styles.json → parts.*.half_lid`).
- Faixa de borda `sclera_rim` (corpos com luminância ≥ 0,8); a pupila cede 1 anel à esclera (`rim_ring_from_pupil`).
  Medido (esfera, runtime 24×6, olhar 12°/8°, centróide aberto mínimo): Round −0,204 → +0,172 mm; VP −0,534 → −0,170 mm
  (sem faixa: Round +0,034, VP −0,217).
- Tesselação runtime avaliada (mesma medida, esfera): 32×5 Round −0,245 / VP −0,520 mm; 24×6 +0,172 / −0,170;
  20×7 +0,188 / +0,084 mm. Mantido 24×6 (silhueta de 24 lados; 20 lados aparece no runtime). 32×6 e 24×8 passam do
  orçamento de 288 tris por olho (352 e 360).
- Winged: ponta da asa em retângulo arredondado (`tip_corner` 0,45); a 1ª iteração (calota semicircular) lia como bulbo.
- Half-lidded: contorno reamostrado pelo perímetro (`n` pontos); sem isso as arestas retas do T geravam triângulos de
  22 cm que atravessavam o corpo (centróide −9,9 mm).

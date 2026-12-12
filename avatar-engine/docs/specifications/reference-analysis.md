# Análise das referências — Phase 0

Data: 2026-12-08 · Revisão: r1 · Fonte: `references/original/` (6 capturas, ver `MANIFEST.md`)

Legenda: **[F]** fato medido/observado · **[H]** hipótese · **[P]** proposta

## 1. Cobertura e limitações

- **[F]** Todas as referências são vistas frontais da UI do app; nenhuma vista lateral/traseira/superior.
- **[F]** Esfera de preview: 113 px de diâmetro. Pixie: ~110 px. Presets da galeria: ~70 px. Miniaturas de cosméticos: ~50 px (ícones 2D, não renders).
- **[F]** Nenhuma referência de movimento.
- **[H]** O preview do editor anima o olhar: a posição horizontal do par de olhos varia entre capturas (ver §3), enquanto o contorno da esfera não muda.
- Consequência: profundidade (espessura frente-trás) de todos os corpos não-esféricos é **interpretação** até chegarem vistas laterais.

## 2. Paleta — swatches medidos (média 5×5 px no centro, `ref_02`)

| id | Provisório (spec) | Medido no swatch | Δ máx/canal |
|---|---|---|---|
| white | #FFFFFF | #FFFFFF | 0 |
| pink | #FA71AB | #FA70AB | 1 |
| magenta | #DE6ADC | #DD6ADC | 1 |
| purple | #A25DFF | #A25BFF | 2 |
| blue | #4878FF | #4778FF | 1 |
| cyan | #00B0FF | #00B1FF | 1 |
| teal | #05BB9F | #04BB9F | 1 |
| lime | #B7D80B | #B6D80B | 1 |
| yellow | #FFCC39 | #FFCC38 | 1 |
| coral | #FF8066 | #FF8066 | 0 |

**[F]** A paleta provisória confere com os swatches (Δ ≤ 2, dentro do ruído de compressão/escala). Mantida como está.

### Cores renderizadas ≠ cores de swatch

| Personagem | Swatch esperado | Pixels do render (amostras) | Observação |
|---|---|---|---|
| Esfera smooth white | #FFFFFF | luz #FFFFFF, meio-tom #E9EDF9, sombra #D7DDEE | **[F]** sombreamento frio lavanda; **[H]** fill/ambiente azul-violeta, não albedo |
| Esfera fuzzy white (miniatura) | #FFFFFF | #D9D9D9 → #BDBEBF | **[F]** neutro (sem tom frio), mais escuro; **[H]** o material fuzzy reage diferente à luz |
| Pixie fuzzy pink | #FA71AB | #ED7ABC (luz), #C24190 (meio), #9C266C (sombra) | **[F]** bem mais escuro/saturado que o swatch |
| Rosette fuzzy coral | #FF8066 | #CF4644 | idem |
| Heart smooth magenta | #DE6ADC | #E36BDC | **[F]** praticamente igual ao swatch |
| Frog green | — | #74CC50 / #468F2A | **[F] não corresponde a nenhum swatch** (lime = #B7D80B) |
| Rounded polygon blue | #4878FF | #2879C4 / #2169AE | **[H]** mais escuro e mais ciano que `blue` |

- **[H]** Presets da galeria podem usar cores fora dos 10 swatches, ou o material fuzzy/iluminação altera muito o matiz. **Pendente de confirmação com Breno** (abrir o preset frog/blue no editor e ver qual swatch está selecionado).
- **[P]** Validar cor em espaço linear: albedo sRGB → linear no material; renders de comparação com view transform `Standard`.

## 3. Sphere (Golden Model) — medidas

Medições automáticas em 5 capturas (corpo = pixels com luminância > 120; olhos = pixels < 90 dentro de 0,85R).

| Medida | Valor (R = raio do corpo) | Consistência |
|---|---|---|
| Bounding box do corpo | 113 × 112–113 px | **[F]** esfera (achatamento ≤ 1 px, não significativo) |
| Olho — largura | 0,18–0,20 R (≈ 10–11 px) | **[F]** |
| Olho — altura | 0,27–0,28 R (≈ 15–16 px) | **[F]** oval vertical, razão ~1:1,45 |
| Olho — centro vertical | 0,09–0,11 R **acima** do centro | **[F]** estável |
| Distância centro-a-centro | 0,41 R (≈ 23 px) | **[F]** estável |
| Ponto médio do par (horizontal) | −0,07 R … +0,10 R | **[F]** varia → **[H]** animação de gaze |
| Cor dos olhos | #222222–#252525 | **[F]** preto suave, não #000 |
| Highlight especular | ~(−0,48 R, −0,53 R) do centro (alto-esquerda) | **[F]** largo, estourado em branco |
| Sombra mais fria | baixo-direita (#D6DCED) | **[F]** |

Ângulos na superfície (projeção ortográfica): olhos a ±11,8° de azimute e +5,7° de elevação a partir da frente. **[H]** Projeção do app pode ser perspectiva leve; diferença < 1 px nessa escala.

Sem boca, sem nariz, sem bochechas. **[F]**

## 4. Catálogo visual — leitura das miniaturas

### Formas (ordem da UI, `ref_02`)
flower (nuvem de ~6 lóbulos), sphere, rounded_triangle, capsule (horizontal), frog (corpo largo + 2 protuberâncias de olho no topo),
heart, butterfly (4 lóbulos em X), bunny (esfera + 2 orelhas verticais finas, leve assimetria/inclinação), rosette (borda ondulada ~12–14 lóbulos),
rounded_polygon (hexágono/heptágono irregular rotacionado), rounded_diamond (quadrado a 45°).

**[F]** No render (galeria), heart, triangle, diamond e polygon têm **volume inflado tipo almofada**, não extrusão plana.

### Olhos (`ref_03`) — miniaturas em branco sobre cinza; no render os olhos ovais aparecem pretos
winged (olho com traço lateral), oval, starry (brilho estelar), vertical_pupil (esclera branca + pupila), dot (pontos pequenos),
round (esclera branca + pupila olhando para cima), ringed (olho com anel), half_lidded (pálpebra reta, formato "T").
- **[H]** Estilos com esclera (vertical_pupil, round, ringed) têm duas cores (branco + preto); os demais são uma cor escura.
- **Pendente:** cor dos olhos em corpos escuros (purple/blue) — preto ou claro?

### Óculos (`ref_04`)
none, monocle (lente + corrente), oval_frames (armação fina dupla), square_shades (lentes escuras retas), cat_eye_shades (lentes com pontas superiores), round_shades (lentes redondas + ponte).

### Acessórios (`ref_05`)
none, headphones, bow_tie (no fundo do corpo), soft_cap (chapéu baixo/bucket), rounded_hat (chapéu de copa alta arredondada), beret (inclinado), antenna (haste curta + bola), side_tuft (tufo/laço lateral no topo-esquerda), crown (coroa pequena).

### Materiais (`ref_06`)
smooth (brilho controlado, sombra fria) e fuzzy (neutro, fosco, mais escuro; na Pixie a silhueta tem borda felpuda).

## 5. Galeria (`ref_01`) — presets observados

| Preset | Corpo | Cor | Olhos | Óculos | Acessório | Material |
|---|---|---|---|---|---|---|
| (sem nome) | flower | white | oval? | — | — | smooth |
| (sem nome) | rounded_triangle | yellow | ? | oval_frames | bow_tie | smooth |
| (sem nome) | heart | magenta | ? | round_shades | — | smooth |
| (sem nome) | rosette | coral | ? | monocle | — | fuzzy |
| (sem nome) | frog | verde (fora da paleta?) | ? | — | bow_tie | smooth? |
| **Pixie** | bunny | pink | fechados (expressão) | — | headphones | fuzzy |
| (sem nome) | rounded_polygon | blue/ciano escuro | ? | — | beret | smooth |
| (sem nome) | rounded_diamond | yellow | ? | square/cat_eye_shades | antenna | smooth |

**Pixie:** olhos fechados em arco com cílios — é **expressão** (relaxado/dormindo), não um estilo selecionável visível. O estilo base **não pode ser determinado** pelas referências atuais.

## 6. Avatares customizados (fora do escopo até Phase 7)
9 visíveis: blue hood, water, fire, owl, stone, sprout, server, retro bot, null bot (nomes provisórios). Têm anatomia própria (corpo + membros). Não analisados em detalhe.

# Análise da referência — Pixie (ref_01) · Phase 2

Fonte: `references/original/ref_01_gallery_pixie_presets_customs.png`, recorte linhas 10:150 × colunas 210:350.
Script: `scripts/validate/analyze_pixie.py`. Dados: `docs/specifications/data/pixie_analysis.json` e `pixie_masks.npz`.
Rótulos: `previews/phase-02-pixie/analysis/pixie_labels.png`. Ajuste de silhueta:
`scripts/validate/fit_bunny_silhouette.py` → `previews/phase-02-pixie/analysis/silhouette_fit.png`.

**Limite da medição:** o corpo tem 41,9 px de raio. 1 px equivale a 0,024R. A imagem é frontal, de baixa resolução,
com suavização e com bordas de pelo. Não são observáveis: a profundidade do corpo, a espessura das orelhas, a nuca e
a profundidade dos headphones.

## Medido [fato] (unidades de R = raio do corpo; x à direita da imagem = esquerda do personagem; y para cima)

| Item | Valor |
|---|---|
| Corpo | círculo de R = 41,86 px, resíduo rms 0,29 px; elipse 1,003 × 0,991 (≈ círculo); 112 pontos de borda usados (topo das orelhas e áreas junto aos copos excluídos) |
| Orelha esq. da imagem (direita do personagem) | maior; topo a +0,64R acima do topo do corpo; largura visível 0,68R; base de x −0,37 a +0,20 |
| Orelha dir. da imagem (esquerda do personagem) | menor e mais baixa; topo a +0,50R; largura 0,58R; inclinada para fora |
| Copos | centros em (−1,08; +0,06) e (+1,16; +0,07); 0,38–0,41R de largura × 0,69R de altura; pretos, com reflexo vertical |
| Banda | arco de raio 1,157R com centro em (+0,05; +0,10); ápice em +1,26R; espessura 0,096R; passa **à frente** das bases das orelhas |
| Olhos fechados ("‿") | centróides (−0,30; +0,21) e (+0,40; +0,22); largura 0,53–0,55R; ponta externa sobe (asa) |
| Ponto médio dos olhos | +0,05R à direita do centro do corpo |
| Cor (médias por região) | centro #BF418C · sup.-esq. #E268B0 · sup.-dir. #C64A93 · inf.-esq. #B12E7F · inf.-dir. #952366 · base #922364 · topo #CB4C98 |
| Fuzz | desvio de alta frequência da luminância 0,015 (p95 0,029); transição da borda ≈ 0,025R (≈ 1 px) |

## Inferido [hipótese / interpretação artística]

- **Profundidade do corpo:** esfera, igual ao `body_sphere` (o perfil frontal é um círculo perfeito).
- **Orelhas:** lóbulos curtos e grossos (espessura 0,24R), inclinados 8° para trás, posicionados em y = +0,06R.
  São valores escolhidos por leitura visual no 3/4, não medidos.
- **Olhos:** o deslocamento de +0,05R foi interpretado como um giro de cabeça de 3° (`face_yaw_deg` no perfil). O
  deslocamento equivalente de +0,04R dos headphones foi **mantido simétrico** e está declarado como discrepância.
- **Banda:** plano **derivado do SDF do corpo** (`headphone_fit` em `pixie_components.py`): face frontal mais à frente
  sob o arco (−0,182R) − meia largura − 0,03R de folga = **y = −0,277R**; folga medida banda×orelhas 8,1 mm.
  (O valor anterior, −0,17R, intersectava as orelhas engrossadas na iter-02 — detectado pela validação.)
  A largura axial de 0,13R é inferida.
- **Copos:** domo oval cortado no lado interno; a almofada é recortada pela superfície do corpo, com folga de 2 mm.
- **Estilo dos olhos abertos:** desconhecido (a Pixie só aparece de olhos fechados). Usei `eyes_oval` da Phase 1 como
  **neutro provisório**, que não é uma confirmação do estilo.
- **Cor:** a ref_01 é mais escura e saturada que o swatch `color_pink` #FA71AB. A diferença foi modelada como a
  resposta de cor do material fuzzy (m · lin(c)^k) mais a oclusão direcional das fibras, e não como uma cor diferente.

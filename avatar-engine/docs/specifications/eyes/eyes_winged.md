# Spec — `eyes_winged` (Fase 4 · T02)

Data: 2026-12-11 · Status: em produção (aguardando aprovação artística)

## Referência
- **Fonte:** `references/original/ref_03_editor_eyes_tab.png`, aba *Eyes*, 1º ícone (1ª linha, caixa 93×93 px em x=5, y=233).
  Recorte ×10: `previews/phase-04-task-02/reference/ref03_eyes_winged_x10.png`. Medidas: `reference/eye_icons.json`
  (`scripts/validate/measure_eye_icons.py`, cobertura sub-pixel).
- **Calibração:** a mesma da T01 (ícone:render ≈ 1:1; só medidas relativas ao oval do ícone).

## Medidas (fato medido no ícone, em R do disco)
| Item | Valor |
|---|---|
| Silhueta | 10×10 px → 0,314 × 0,303 R: corpo oval vertical (~7 px = 0,22 R de largura) + **asa** horizontal para fora |
| Asa | linhas 2–5 de 10 (raiz 0,13 R de altura, ponta ~0,10 R, ponta quase reta), comprimento ~3 px = 0,094 R além do corpo, no terço superior (+0,031 R) |
| Centro | ±0,204 R (corpo), +0,308 R → dx −0,003, dz +0,100 R em relação ao oval do ícone |
| Simetria | espelhado: a asa aponta para fora nos dois olhos |
| Cores | um tom (ícone branco = traço escuro no render, como oval e dot) |
| Detalhes internos | nenhum; sem cílios separados |

## Implementação (interpretação declarada)
- `conform.outline_patch` com a forma `winged` (metadados em `faces.params eye_styles.eyes_winged.outline`):
  elipse 0,22×0,30 R + asa (raiz 0,125 R, ponta 0,11 R) terminada em retângulo arredondado (`tip_corner` 0,45 da
  meia-altura); triangulação restrita (Delaunay com restrições). Iteração 1 (calota semicircular) lia como bulbo;
  iteração 2 aproxima a ponta quase reta do ícone.
- Fonte: contorno 120 pontos, malha 0,02 R. Runtime: 30 pontos, 0,075 R (≈ 50 tris por olho, orçamento 128).
- **Fechado:** achatamento vertical do desenho inteiro (linha com a "cauda" da asa).
  *Interpretação:* o fechado não é observável; mantém a família (todo olho fecha numa linha escura).
- Meio-piscar: achatamento (como o oval). Relaxado: traço compartilhado.

## Não observável / suposições
- Estado fechado/relaxado; leitura em 3/4 (a asa é 2D no ícone).
- "Winged" lido como delineado de gatinho (*cat-eye*); a referência não mostra cílios.

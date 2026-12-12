# Spec — `eyes_half_lidded` (Fase 4 · T02)

Data: 2026-12-11 · Status: em produção (aguardando aprovação artística)

## Referência
- **Fonte:** `ref_03_editor_eyes_tab.png`, 8º ícone (2ª linha, x=217, y=340). Recorte ×10:
  `previews/phase-04-task-02/reference/ref03_eyes_half_lidded_x10.png`.

## Medidas (fato medido no ícone)
| Item | Valor |
|---|---|
| Silhueta | forma em **T**: barra (pálpebra) 16×4 px → 0,50 × 0,126 R + haste arredondada 5–6 px de largura (0,17 R) × 5 px (0,157 R) |
| Centro da barra | ±0,33 R, +0,371 R → dx +0,123, dz +0,163 R em relação ao oval |
| Simetria | simétrico, espelhado |
| Cores | um tom (escuro no render) |

## Implementação (interpretação declarada)
- `outline_patch` forma `tee` (barra de cantos arredondados + haste superelíptica), um tom.
- Expressão de **repouso** própria do estilo (olhar entediado/sonolento): não é um estado de animação.
- **Fechado:** a haste sobe para a barra e a barra afina numa linha de 0,019 R **no lugar da barra**
  (eixo do fechado = centro da barra).
- Runtime ≈ 51 tris por olho (orçamento 128).

## Não observável / suposições
- Se a haste deveria ser a pupila (2 tons) e a barra a pálpebra (outra cor): o ícone é de um tom só → um tom.

# Spec — `eyes_ringed` (Fase 4 · T02)

Data: 2026-12-11 · Status: em produção (aguardando aprovação artística)

## Referência
- **Fonte primária:** `ref_03_editor_eyes_tab.png`, 7º ícone (2ª linha, x=111, y=340). Recorte ×10:
  `previews/phase-04-task-02/reference/ref03_eyes_ringed_x10.png`.
- **Fonte 3D:** `ref_01_gallery_pixie_presets_customs.png`, sapo da galeria (render 3D real): anel branco fino e
  pupila preta grande, levemente vertical, **sem** realce.

## Medidas
| Item | Valor |
|---|---|
| Silhueta | disco 12×12 px → 0,38 R (cobertura 0,22 R: anel fino) |
| Interior escuro | 7–8 px de 12 no ícone (0,62–0,67); ~0,8 no render do sapo → adotado **0,74** (0,28 R) |
| Realce | ícone: ponto claro à esquerda dentro do anel; render 3D: ausente |
| Centro | ±0,31 R, +0,123 R → dx +0,103, dz −0,085 R |
| Simetria | espelhado; pupila centrada |

## Implementação (interpretação declarada)
- `eye_patch` de 2 tons como o Round (24×6 no runtime, 264 tris), pupila centrada (`pupil_offset` 0).
- **Realce não modelado:** seguimos o render 3D da galeria (fonte mais próxima do produto) — declarado.
- Fechado / meio-piscar / borda em corpo claro: iguais ao Round (correções T02).

## Não observável / suposições
- O realce do ícone pode ser só estilo de UI. Se o Breno quiser o realce, entra como 3ª região clara (custo: tris).

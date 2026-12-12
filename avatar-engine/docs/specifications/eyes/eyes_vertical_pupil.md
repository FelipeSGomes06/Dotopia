# Spec — `eyes_vertical_pupil` (Fase 4 · T01)

Data: 2026-12-10 · Status: em produção (aguardando aprovação artística)

## Referência
- **Fonte:** `ref_03_editor_eyes_tab.png`, aba *Eyes*, 4º ícone (1ª linha, x=323, y=235). Recorte: `reference/ref03_eyes_vertical_pupil_x8.png`.
- **Leitura do nome:** o ícone mostra uma esclera **oval vertical** com pupila **redonda**. Não há pupila em fenda nem íris →
  o nome descreve a esclera vertical, não um olho de animal. Implementado como no ícone (pedido da tarefa: não ler o nome literalmente).

## Medidas (fato medido no ícone)
| Item | Valor |
|---|---|
| Silhueta | esclera branca oval vertical 10×16 px → 0,32 × 0,51 R (aspecto 1,6 vertical) |
| Centro | ±0,24 R, +0,04 R → relativo ao oval: dx = +0,031 R, dz = −0,169 R (mais baixo) |
| Pupila | disco escuro ~3 px → 0,10 R, centrado na horizontal, no terço superior (+0,19 A) |
| Simetria | espelhado (pupila centrada) |
| Cores | esclera branca, pupila escura; sem contorno |

## Implementação
- Mesmo gerador do Round (metadados diferentes): 1 malha por olho, 2 slots, sem sobreposição de camadas.
- Fechado: linha escura 0,24 R × 0,019 R. Relaxado: traço compartilhado.
- A esclera alta (0,51 R) colapsando para a linha cruza muita curvatura: o caminho linear do piscar afunda ~2–4 mm (medido
  na esfera) → `blink_bulge` ativado automaticamente (regra genérica `BULGE_SAG_M` = 0,3 mm).

## Não observável / suposições
- Estados fechados/relaxados; movimento da pupila; contraste em corpos claros (ver decisão pendente).

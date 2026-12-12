# Spec — `eyes_dot` (Fase 4 · T01)

Data: 2026-12-10 · Status: em produção (aguardando aprovação artística)

## Referência
- **Fonte:** `ref_03_editor_eyes_tab.png`, aba *Eyes*, 5º ícone (1ª linha, x=429, y=235). Recorte: `reference/ref03_eyes_dot_x8.png`.
- Ícone de **um tom** desenhado em branco, como o oval. O oval aparece branco no ícone e escuro (`#222`) no render real → um ícone branco de um tom = traço escuro no render (fato para o oval; aplicado ao dot como hipótese).

## Medidas (fato medido no ícone)
| Item | Valor |
|---|---|
| Silhueta | ponto redondo 5×5 px → 0,16 R de diâmetro (aspecto 1,0) |
| Centro | ±0,26 R, +0,20 R → relativo ao oval: dx = +0,053 R (mais afastados), dz ≈ 0 |
| Simetria | espelhado |
| Cor | um tom (render escuro `#222222`, material do oval) |
| Detalhes | nenhum. A linha horizontal tênue entre os pontos no ícone aparece também em round/ringed/half-lidded → tratada como artefato de UI e **não** implementada |

## Implementação
- Malha única (um slot), igual ao oval em topologia; tamanho **não** aumentado (pedido da tarefa).
- Fechado: linha escura 0,16 R × 0,019 R (espessura comum da coleção). Relaxado: traço compartilhado.
- Tamanhos pequenos: cobertura medida com a máscara de superfície visível (v2). Se no futuro faltar legibilidade em 32 px,
  a resposta é um LOD de runtime (ex.: tamanho mínimo em pixels), **não** aumentar o asset — registrar como necessidade de LOD.

## Não observável / suposições
- Fechado/relaxado (interpretação: mesma família do oval).

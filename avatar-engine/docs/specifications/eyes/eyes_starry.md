# Spec — `eyes_starry` (Fase 4 · T02)

Data: 2026-12-11 · Status: em produção (aguardando aprovação artística)

## Referência
- **Fonte:** `ref_03_editor_eyes_tab.png`, 3º ícone (1ª linha, x=217, y=233). Recorte ×10:
  `previews/phase-04-task-02/reference/ref03_eyes_starry_x10.png`; medidas em `reference/eye_icons.json`.

## Medidas (fato medido no ícone, em R do disco)
| Item | Valor |
|---|---|
| Silhueta | esclera branca retangular arredondada vertical, 14×22 px → 0,43 × 0,69 R (cobertura 0,428 × 0,558) |
| Estrela | escura, 4 pontas, ~7×10 px → 0,24 × 0,28 R; lados levemente côncavos; centrada, no terço superior (+0,16 da altura) |
| Brilho | ponto escuro pequeno ~2 px → 0,065 R, embaixo à direita da tela (+0,25 da largura, −0,11 da altura) |
| Centro | ±0,294 R, +0,254 R → dx +0,087, dz +0,046 R em relação ao oval do ícone |
| Simetria | posição espelhada; estrela e brilho **não** espelhados (mesma direção nos dois olhos, como a pupila Round) |
| Cores | dois tons: esclera clara, estrela/brilho escuros |

## Implementação (interpretação declarada)
- `outline_patch` de 2 tons: base `superellipse` (n 4,5) + estrela `superellipse` (n 0,9) + brilho (círculo).
  Uma malha, slots esclera/pupila (+ borda da esclera em corpo claro, T02).
- Runtime: contornos 32 / 16 / 8 pontos, malha 0,085 R (≈ 178 tris por olho, orçamento 288).
- **Fechado:** a estrela vira a linha escura (0,24 × 0,019 R); o brilho vira uma linha menor atrás dela; a esclera
  fecha **dentro e atrás** da linha (correção T02).
- Meio-piscar: "achatamento" com intensidade limitada pela curvatura (ver relatório).

## Não observável / suposições
- Se "starry" deveria ter brilho claro (realce) em vez de ponto escuro: o ícone mostra o ponto **escuro**; seguido.
- Estados fechado/relaxado.

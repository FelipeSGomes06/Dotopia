# Fase 3 — decisões de encerramento (registradas na Fase 4 · T01)

Data: 2026-12-10 · Fonte da autorização: prompt da Fase 4 · T01 enviado pelo Breno (revisão independente do ChatGPT
do arquivo da T04). Relatórios e pacotes históricos da Fase 3 **não** foram alterados (pastas seladas).

## Decisão
- **Fase 3 encerrada para produção de assets**, aceita **com exceções técnicas documentadas**.
- Os **11 corpos** (sphere, bunny, capsule, rounded_triangle, flower, frog, heart, butterfly, rosette, rounded_polygon,
  rounded_diamond) têm a **geometria aprovada artisticamente**. Catálogo: `status: approved` nos 11.
- **Nem todos os testes técnicos passaram** e a **compatibilidade com o Minecraft não foi validada**.

## Exceções aceitas
| Item | Valor | Situação |
|---|---|---|
| Sapo · orçamento do corpo runtime | 4.432 tris (nominal 4.000; concedido 4.500) | exceção aceita; revisar com LOD/desempenho |
| Sapo · avatar com fones | 6.282 tris (orçamento 6.000) | exceção aceita |
| Sapo · olho runtime | flutuação 0,95 mm; clearance 0,651 mm | dentro das metas |
| Sapo · continuidade runtime | 13,8° (limite global 8°) | exceção **provisória**; limite global **não** foi afrouxado; sapo não redesenhado |

## Metas mantidas (sem afrouxar)
- flutuação fonte ≤ 1 mm; runtime estrita ≤ 1 mm; runtime provisória ≤ 1,5 mm (reportadas **separadamente**);
- clearance ≥ 0,6 mm; sem penetração.

## Pendências técnicas levadas para a Fase 4 · T01 (tratadas no relatório da T01)
1. Validador do losango: alinhar os estados de validação ao contrato de interpolação (0,563 mm × ≈0,610 mm).
2. Métrica de tamanhos pequenos do polígono (AA 32 px, 3/4): separar cobertura facial do sombreamento do corpo
   (máscara de superfície visível + controles positivos/negativos), sem baixar limites.

# ADR-0001 — Blender 5.2 LTS + bpy via CLI como fonte da verdade

Status: **Aprovado** (revisão do ChatGPT, 2026-12-08) · Data: 2026-12-08

> Revisão: aprovados o pipeline Blender + Python procedural, as famílias `radial_body` e `sdf_body`, **Cycles CPU** como engine principal nesta máquina e EEVEE isolado em processo separado, só se necessário. Drivers NVIDIA não devem ser alterados sem autorização explícita do Breno.

## Contexto
Precisamos de malhas orgânicas reprodutíveis, materiais e rig, com automação. Blender não está instalado na máquina.
Opções de controle: scripts bpy via CLI; MCP oficial do Blender Lab (requer Blender ≥ 5.1, foco em scripting/inspeção, conector "Anthropic verified" desde abr/2026); MCP comunitário "MCP for Blender" (ex-blender-mcp, ahujasid; CVEs reportados em 2026); Blockbench MCP (cuboid/primitivas, `execute_script` sem sandbox).

## Decisão
- Instalar **Blender 5.2 LTS** (suporte até jul/2028), preferencialmente o **zip portátil** oficial de blender.org (sem instalador, sem admin, versão fixa por projeto).
- Todo asset é gerado por **scripts bpy executados com `blender -b --factory-startup`**. O `.blend` é artefato gerado + editável, nunca a única fonte.
- MCP do Blender Lab: **opcional**, apenas para inspeção interativa, após aprovação. MCP comunitário e Blockbench MCP: **não adotar** agora.

## Consequências
+ Reprodutível, versionável, sem dependência de estado do editor.
+ LTS evita mudanças de API no meio do projeto.
− Iteração visual depende de renders em batch (aceitável: é o método exigido).
− Blender 5.3 (nov/2026) tem recursos mais novos; reavaliar só se necessário.

## Revisão pós-Phase 1 (ChatGPT, 2026-12-08)
- **Golden Model Sphere aprovado como referência artística e arquitetural inicial.** A aprovação artística final é do Breno, e a integração de runtime segue pendente.
- **Confirmados:** pipeline Python reprodutível no Blender; geometria quad-sphere para o corpo esférico; Cycles CPU.
- **Phase 2:** valida o sdf_body com o corpo `body_bunny`. A implementação está registrada em "Implementação sdf_body (Phase 2)".
## Implementação sdf_body (Phase 2)

- **[fato]** `body_bunny` é gerado por um SDF analítico em numpy (`scripts/lib/dotopia/sdf.py`, `bunny.py`): esfera R
  + 2 elipsoides de orelha, unidos por smooth-min polinomial (k = 0,085R), malhados por *naive surface nets*, com
  projeção de Newton de cada vértice sobre f = 0 e relaxamento laplaciano tangencial. A malha source sai fechada
  (Euler 2, 0 arestas non-manifold), com erro de vértice < 1e-7 m em relação ao campo.
- **[fato]** Runtime: QuadriFlow (`bpy.ops.object.quadriflow_remesh`) com reprojeção no SDF; fallback documentado
  para Decimate, que não foi necessário.
- **Por que SDF analítico e não só os nós SDF de geometry nodes validados na Phase 0:** o mesmo campo é reutilizado
  para quatro coisas: reprojetar a malha, conformar olhos e expressão a qualquer corpo (`conform.py`), recortar a
  almofada dos headphones por corpo (`accessories.py`) e validar folgas. Além disso, o raio de blend é exato e o
  resultado é determinístico. Os nós de GN continuam disponíveis e não foram descartados.
- **[fato]** Parâmetros em `source/bodies/body_bunny.params.json`. As orelhas visíveis de frente foram ajustadas à
  silhueta da ref_01 por Nelder-Mead (`scripts/validate/fit_bunny_silhouette.py`, IoU 0,985). Profundidade,
  espessura e inclinação para trás são **[hipótese]**: a referência é só frontal.
## Atualização — Fase 3 · T04 (2026-12-10) · proposta, aguarda revisão
- **Construção suave por corpo** (`smooth_construction` em `body_*.params.json`, gerada por
  `scripts/generate/fit_batch3_bodies.py`, numpy, determinístico). A silhueta continua sendo a tabela r(θ) da família
  `radial_body` / `kind: radial_table`; muda só **de onde a tabela vem**: uma construção analítica C∞ ajustada à
  referência por Nelder–Mead, em vez de suavizar o contorno medido.
  - `body_rounded_polygon`: soma de Minkowski de um hexágono regular (girado 15°) com um disco (raio de canto
    0,476 hw). Ajuste RMS 0,9 mm.
  - `body_rounded_diamond`: quadrado a 45° com cantos arredondados (raio 0,337 hw). RMS 2,6 mm.
  - `body_rosette`: união log-sum-exp de um disco central e 12 discos de lóbulo, com **piso de suavidade**
    (`--t-min 0,045 hw`). Sem o piso, o vale ficava com raio ≈ 2,4 cm e o runtime passava de 8° de continuidade.
- Motivo: a série de Fourier truncada cria ondulação nos lados retos e vinco nos cantos; a construção suave dá lados
  retos de verdade e cantos de curvatura controlada (métrica de continuidade relativa à curvatura: fonte ≤ 3°,
  runtime ≤ 8°).
- Nada muda nos corpos anteriores (hashes idênticos, ver relatório T04 §7).

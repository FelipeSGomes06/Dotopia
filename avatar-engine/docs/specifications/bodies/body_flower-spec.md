# Especificação — `body_flower` (Fase 3 · Batch I)

Fonte de medição: `docs/specifications/data/body_batch1_analysis.json`. Parâmetros: `source/bodies/body_flower.params.json`.

| Item | Valor |
|---|---|
| Referências de origem | (1) `ref_02`, ícone da aba Forma (linha 1, coluna 1, recortado pela borda da tela), recorte (0, 230)–(75, 312); (2) `ref_01`, preset branco "nuvem" da galeria, recorte (120, 232)–(208, 318) — silhueta 3D e olhos |
| Silhueta frontal medida | **6 lóbulos** (harmônico dominante k = 6 nas duas referências), amplitude 0,0705 (ícone) / 0,0688 (render) do raio médio; harmônico 12 = 0,015 (lóbulos largos, vales mais estreitos); picos a 45° + 60°·n (a partir da direita, anti-horário) nas duas referências → a flor é **girada 15°** em relação ao eixo vertical |
| Largura / altura | 1,004 (ícone) / 1,007 (render); 0,980 m de largura |
| Simetria | rotacional de ordem 6; espelho IoU 0,83 (não simétrica em espelho por causa do giro de 15° — preservado) |
| Regiões convexas / côncavas | 6 lóbulos convexos; 6 vales côncavos rasos (r mín/máx = 0,90/1,07) |
| Traços distintivos | contorno de nuvem macia, lóbulos iguais, sem pétalas separadas |
| Perfil de profundidade (proposta) | meia-profundidade 0,42 m; modulação dos lóbulos só em r/ρ ∈ [0,5; 1] (rosto = domo liso; os lóbulos são relevo da borda, não pétalas soltas) |
| Posição do rosto | medido no preset: olhos ±0,201 R, +0,187 R; tamanho 0,171 × 0,284 R ≈ `eyes_oval` (0,183 × 0,271 R) |
| Regiões de encaixe | fones nas laterais (lóbulos), banda elíptica; topo entre dois lóbulos (giro de 15°) |
| Algoritmo | `radial_body` / estrela de Fourier (k = 6, 12, 18…, fase média ícone+render); surface nets + quadriflow |
| Inobservável / suposições | profundidade; se os lóbulos continuam na traseira (suposto: sim, mesma função radial) |

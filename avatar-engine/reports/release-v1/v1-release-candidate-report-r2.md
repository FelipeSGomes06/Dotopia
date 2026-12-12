# DOTOPIA — V1 Release Candidate · Relatório r2 (aprovação e encerramento)

- **Fase:** V1 Release Sprint
- **Tarefa:** ajuste final da coroa do sapo e encerramento da V1
- **Data:** 2026-12-12
- **Revisão:** r2. O r1 (`v1-release-candidate-report.md`) fica preservado e continua valendo para todo o resto do RC.
- **Status:** RC **aprovado pelo Breno** com uma alteração, que foi aplicada. **Produção de assets da V1 encerrada.**
- Nada foi validado no Minecraft.

## 1. Resumo executivo
- **Pedido do Breno:** coroa do sapo sobre uma das protuberâncias dos olhos, levemente inclinada para fora, sem obstruir o olho nem as expressões.
- **Aplicado:**
  - coroa sobre a protuberância do olho **esquerdo do personagem** (direita de quem olha de frente);
  - inclinada **18,5° para fora**, escala 0,55;
  - **7,8 mm acima** de todos os vértices do olho e do traço relaxado, em Oval e Dot, nos estados aberto, piscando e relaxado;
  - a **59 mm** do rosto.
- **Testes da combinação afetada:**
  - gerador PASS;
  - GLB 1/1;
  - composição 1/1.
- **Relatório completo de QA:** GLB 74/74, composição 33/33, catálogo OK.
- **Escopo do que mudou:**
  - nenhum outro modelo foi alterado;
  - foram gerados só 2 previews (frente e 3/4);
  - nenhum pipeline completo foi executado.

## 2. Implementação
1. **Gerador.** `scripts/generate/acc_v1.py` ganhou `CROWN_BUMP` (override de encaixe por corpo, hoje só o sapo) e `fit_crown_bump`, que faz:
   - busca da crista da protuberância do olho do lado escolhido;
   - ponto de assento no flanco externo, onde a normal da superfície inclina ~18° para fora;
   - eixo da coroa = essa normal;
   - mesma regra de assento das outras coroas: o aro pode afundar até 8 mm, as pontas nunca tocam;
   - maior escala que fica acima do olho (+3 mm) e a ≥ 8 mm do rosto.
2. **Primeira tentativa descartada** (registro): girar a coroa 14° sobre a crista fazia um lado do aro flutuar 27–94 mm.
3. **Reconstrução só do sapo.** `acc_v1.py -- --acc acc_crown --bodies frog --merge`: os outros 10 corpos foram copiados do arquivo anterior sem mudança.
4. **Pipeline só da combinação afetada:**
   - `compose_dotopia.py --combo v1_crown__frog`;
   - `export_avatar_glb.py -- --v1 --only acc_crown__frog --merge`;
   - render frente + 3/4 (384 px, 24 spp).
5. **Folha 01** recomposta com o novo 3/4 do sapo. Nenhum outro render.
6. **Release, QA e ZIP:**
   - `assemble_release_v1.py` (cópia e manifesto);
   - `qa_release_v1.py -- --only-body frog --only-acc acc_crown` (modo de reverificação direcionada, mesclada no relatório completo de QA);
   - ZIP regenerado e verificado.
7. **Catálogo:**
   - `acc_crown`, `acc_bow_tie` e `eyes_dot` → `approved`;
   - `release_v1.status` = aprovado.
8. **Documentação:** handoff r7.1 (§19.7, §19.10), roadmap, PROJECT_STATUS e CLAUDE.md (V1 encerrada).

## 3. Decisões arquiteturais
- O encaixe especial é um **override de dados por corpo** (`CROWN_BUMP`), não um desenho novo: o modelo da coroa é o mesmo nos 11 corpos.
- O lado escolhido foi o **olho esquerdo do personagem**. A escolha é arbitrária; a assimetria é intencional, a pedido do Breno.
- O contrato do runtime não muda: GLB `acc_crown__frog` filho de `head_anchor`, com a transformação já aplicada.

## 4. Arquivos
- **Alterados:**
  - `scripts/generate/acc_v1.py`, `scripts/validate/qa_release_v1.py`;
  - `source/accessories/acc_crown.blend` e `acc_crown.attachment.json` (só a entrada `frog`);
  - `source/composites/v1_crown__frog.blend`;
  - `exports/experimental/release-v1-rc/acc_crown__frog.experimental.glb`;
  - `exports/release-v1-rc/` (cópia e manifesto);
  - `previews/release-v1-rc/crown/v1_crown__frog_{front,three_quarter}.png`, `sheets/v1_01_crown_11_bodies.jpg`;
  - `catalog/catalog.json`;
  - docs: handoff, roadmap, PROJECT_STATUS, CLAUDE.md.
- **Novos:**
  - `previews/release-v1-rc/validation/qa_release_v1__frog_acc_crown.json`;
  - este relatório.

## 5. Especificações do modelo

| | Antes (r1) | Agora (r2) |
|---|---|---|
| Posição | entre as protuberâncias, quase escondida | sobre a protuberância do olho esquerdo do personagem |
| Inclinação | ~8° para trás | 18,5° para fora |
| Escala | 0,55 | 0,55 |
| Flutuação máxima do aro | 8,7 mm | 2,2 mm |
| Afundamento do aro | 6,4 mm | 5,6 mm (fonte) / 4,5 mm (runtime) |
| Altura acima do olho | — | 7,8 mm, em todos os estados |

A malha runtime continua com 1.100 tris. O pior avatar do sapo continua em 6.282 tris (com fones).

## 6. Evidência visual
- `previews/release-v1-rc/crown/v1_crown__frog_front.png`
- `previews/release-v1-rc/crown/v1_crown__frog_three_quarter.png`
- `previews/release-v1-rc/sheets/v1_01_crown_11_bodies.jpg`, atualizada sem novos renders.

O olho e a pálpebra continuam visíveis nas duas vistas.

## 7. Validação (executada)

| Check | Resultado |
|---|---|
| Gerador: assento, olho e rosto | PASS (flutuação 2,2 mm, acima do olho 7,8 mm, rosto 56,8 mm) |
| Gerador: runtime | PASS (−4,5 mm, dentro da regra de 8 mm) |
| QA direcionado: GLB `acc_crown__frog` | reimportado OK |
| QA direcionado: composição corpo + coroa | OK (assento −4,5 mm, rosto 59 mm, posição OK) |
| Catálogo | `validate_catalog.py` OK |
| Release | completa: 108 arquivos, nenhum faltando |
| ZIP | CRC e sha256 verificados (resultado no chat) |

**Não executado (fora do pedido):**
- composições com fones e gravata;
- as outras 10 coroas, que não mudaram;
- suítes completas;
- testes no Minecraft.

## 8. Autocrítica
- O olho fica 7,8 mm abaixo do aro. Em vista rasante de cima, a coroa pode encostar visualmente na pálpebra; geometricamente, não há contato.
- O sway e a animação não interagem com a coroa do sapo, porque o sapo não tem movimento secundário.
- As demais limitações do r1 continuam: coroa pequena no bunny e na roseta, inclinada em coração, borboleta e losango, e falhas numéricas antigas dos rostos.

## 9. Bloqueios / decisões pendentes
Nenhum bloqueio de assets: a V1 está encerrada. Para a integração seguem abertas as perguntas Q1–Q15 ao dev do mod, os fallbacks propostos e a prova de conceito.

## 10. Próximos passos
- Integração no mod pelo dev externo, seguindo o handoff §19.
- Retomar a Fase 4 · T02 e o backlog pós-V1 só com aprovação.

**Tempos medidos:**

| Etapa | Tempo |
|---|---|
| Encaixe do sapo (2 tentativas) | ~3,5 min de Blender |
| Composição, export e render | ~1 min |
| QA | ~1 min |
| Documentação e pacote | ~10 min |

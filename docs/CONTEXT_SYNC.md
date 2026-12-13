# DOTOPIA — Sincronização de contexto e preservação do workspace

**Leitura obrigatória** para qualquer agente (Claude Code, Codex, ChatGPT Work e outros) e para pessoas, antes de
qualquer tarefa neste repositório. Vale junto com [`../AGENTS.md`](../AGENTS.md); em caso de dúvida sobre o que
pode alterar o workspace, este arquivo prevalece.

## 1. Base oficial
- Repositório: `https://github.com/FelipeSGomes06/Dotopia`, branch `main`.
- A `main` é a **referência arquitetural oficial** da V1 consolidada. Ela não é autorização para descartar
  experimentos locais.
- Breno Redusino e Felipe Gomes são os desenvolvedores; nenhum módulo pertence só a um desenvolvedor ou agente.

## 2. Preservação absoluta do workspace local
O workspace pode ter trabalho que ainda não está na `main`: itens, minérios, mecânicas, assets, testes, alterações
não commitadas ou commits não publicados. Todo esse trabalho deve ser preservado. Diferença entre o local e o
GitHub **não** significa que o local esteja errado.

Sem pedido explícito do responsável pelo workspace, **não execute**:
- `git pull`, `merge`, `rebase`, `reset`, `clean`, `checkout`/`switch`, `stash`;
- commits ou pushes;
- exclusão, movimentação ou alteração de arquivos locais;
- reorganização automática do workspace.

Permitido sempre: `git fetch`, `git status`, `git log`, `git diff`, `git show origin/main:<arquivo>` e outras
leituras e comparações que não mudem a árvore de trabalho.

## 3. Tarefa de contextualização
Quando o pedido for só recuperar contexto:
1. `git fetch` e anote o commit de `origin/main`.
2. Leia as versões da `main` (não as cópias locais): `README.md`, `AGENTS.md`, `CLAUDE.md`, `CHANGELOG.md`,
   `docs/ARCHITECTURE.md`, `docs/CONTRIBUTING.md`, `docs/REPOSITORY_MIGRATION.md`, `docs/CORE_REFERENCE.md`,
   `docs/DOT_MINECRAFT.md`, `docs/guides/KNOWN_LIMITATIONS.md`. Quando relevante: `avatar-engine/CLAUDE.md`,
   `docs/dotium/`, `docs/guides/`, `docs/integration/integration-05-report.md`.
3. Entenda os procedimentos de `REPOSITORY_MIGRATION.md`, mas **não os execute**.
4. Entregue um relatório com:
   - confirmação de leitura da arquitetura e o commit remoto consultado;
   - diferenças entre a estrutura local e a `main`;
   - impactos possíveis sobre experimentos locais;
   - estratégia recomendada para integrações futuras;
   - confirmação de que nenhum arquivo, commit, asset ou experimento local foi alterado. Se algo foi alterado,
     diga o quê e como desfazer.
5. Não implemente nada; aguarde o próximo pedido.

## 4. Arquitetura de referência
| Pasta | Responsabilidade |
|---|---|
| `core/` | Companion Core: API, ações, percepção, sessões, voz, TTS e ponte |
| `network/` | Sincronização multiplayer |
| `gameplay/` | Conteúdo e mecânicas de jogo |
| `gameplay/dotium/` | Registros e lógica do Dotium |
| `gameplay/dotium/client/` | Renderização e efeitos do Dotium |
| `avatar/` | Avatar Runtime, customização, animações e companions remotos |
| `mixin/` | Integrações específicas com o Minecraft |
| `avatar-engine/` | Pipeline de produção e validação dos assets 3D |
| `docs/` | Documentação compartilhada |
| `tools/` | Ferramentas de desenvolvimento e testes |

Detalhes, fronteiras e regras de dependência: [`ARCHITECTURE.md`](ARCHITECTURE.md) e
[`REPOSITORY_MIGRATION.md`](REPOSITORY_MIGRATION.md) §1–§2.

## 5. Integrar funcionalidades e experimentos
Só quando o desenvolvedor pedir. Então:
- use a arquitetura vigente da `main` como referência;
- preserve a lógica, o comportamento, os assets e os testes da implementação local;
- adapte packages, imports, registros, entrypoints e pontos de integração quando necessário
  (passo a passo em `REPOSITORY_MIGRATION.md` §5);
- não recrie estruturas antigas, não duplique módulos e não crie abstrações desnecessárias;
- preserve os IDs `dotopia:*` existentes;
- mantenha lógica de gameplay separada de renderização.

Exemplo: um minério novo feito na estrutura antiga continua válido. Na integração, ele vai para os pacotes e
contratos atuais com a mesma implementação e identidade visual.

## 6. Documentação colaborativa
Se uma implementação mudar significativamente a arquitetura, a organização de arquivos, os contratos entre módulos
ou os procedimentos de desenvolvimento, atualize a documentação correspondente no mesmo conjunto de commits. O
objetivo é que Breno, Felipe e seus agentes trabalhem no mesmo projeto sem depender do histórico de conversas.

## 7. Direção de produto
DOTOPIA é um sistema universal de companions inteligentes e personalizáveis para Minecraft. Pixie e Red são
exemplos criados pelos desenvolvedores, não mascotes obrigatórios. Preserve a personalização, a modularidade e a
identidade individual de cada companion. A V1 está consolidada; funcionalidades novas são evolução do produto e
só entram a pedido dos desenvolvedores.

*DOTOPIA — Every companion is unique.*

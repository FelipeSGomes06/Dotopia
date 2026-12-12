# 22 — Relatório final do handoff

> Data: 2026-12-10 · Commit analisado: `f0c7447235e3f7e09898547c2f5ebdcd6bbe16e1` (`main`, repositório `Dotopia`) · Repositório secundário: `Dot_No_Android` `4623409e3794e77c0f8a6d4e27feaf6e25def3e5` (`main`).

## 1. O que foi feito

- Leitura integral dos 12 arquivos Java do mod, do teste, dos recursos (`fabric.mod.json`, `speak.ps1`, arquivos de idioma), do build (`build.gradle`, `gradle.properties`, wrapper), do README, de `docs/DOT_MINECRAFT.md` e de `tools/dot-test.ps1`.
- Leitura dos trechos do servidor Red ligados à ponte (`ponte.rs`, `main.rs`, `contas.rs`, `0003_ponte.sql`) e do protótipo visual `arte/dot3d/index.html`.
- Inspeção **somente leitura** das assinaturas de render do Minecraft 26.4 e do `fabric-rendering-v1` com `javap` (jars do cache do Gradle) e leitura dos shaders `entity.vsh/fsh` do jar. Listagem em `evidence/mc-26.4-render-api-surface.md`.
- Produção de 23 documentos (00–22), 7 diagramas `.mmd`, 2 OpenAPI, 3 JSON Schemas, exemplo de config, 9 payloads de exemplo e 3 arquivos de evidência.

## 2. O que **não** foi feito (e por quê)

| Item | Motivo |
|---|---|
| Qualquer alteração de código, config, dependência, branch, banco ou infraestrutura | Fora do escopo autorizado |
| Commit / push | Proibido pelo briefing |
| Abrir `run/config/dotopia.json` | Contém o token real da API e a credencial da ponte |
| Requisições ao Red de produção ou a qualquer serviço externo | Proibido; lacunas ficaram marcadas UNKNOWN |
| Rodar o jogo, mexer em mundos, chamar a API local | Poderia modificar mundo de jogador / consumir créditos do agente |
| Reexecutar `gradlew test` com sucesso | Tentado (`gradlew test --offline`, JDK 25): falhou com `java.io.IOException: Unable to establish loopback connection` — limitação do ambiente desta sessão, não do projeto. Usado o XML da execução anterior (2026-12-09, 7/7) como evidência datada. |
| Benchmarks de FPS/frame time | Não existe renderer de avatar para medir; nenhum número de desempenho foi inventado. Os únicos números de tempo são 4 durações de TTS do log (não são benchmark). |
| Testes de compatibilidade com Iris/Sodium/OptiFine | Nenhum desses mods está no projeto; disponibilidade para 26.4 não verificada (UNKNOWN) |

## 3. Conclusões principais

1. O Companion Core é um **mod Fabric client-only para Minecraft Java 26.4** que expõe uma API REST local para um agente externo. **Não há IA no repositório.** (VERIFIED)
2. **O companion não tem corpo**: nenhuma entidade, renderer, modelo, shader ou animação. Toda a camada visual é nova. (VERIFIED)
3. O Minecraft 26.4 oferece o necessário para desenhar malhas arbitrárias por frame com shaders próprios, em **OpenGL e Vulkan**, mas **não** oferece glTF/GLB, morph targets, animação esquelética nem anti-aliasing. (VERIFIED por assinaturas; comportamento INFERRED até um PoC rodar)
4. Recomendação central: **avatar virtual client-side**, sem `EntityType`, lendo `DotopiaClient.session` e `EVENTS`, desenhado via `LevelRenderEvents.COLLECT_SUBMITS` + `submitCustomGeometry`. Preserva o recurso "visitante LAN sem mod". (PROPOSED)
5. Menor PoC: **esfera matcap que segue o host e reage a `action.result`**, sem tocar nas classes do núcleo. (PROPOSED — `16_INTEGRATION_ROADMAP.md` §4)

## 4. Problemas encontrados no código (documentados, não corrigidos)

| # | Local | Observação | Gravidade |
|---|---|---|---|
| P-1 | `Bridge.java:117` | `p.get("id").getAsLong()` fica fora do `try`; um pedido malformado do Red lança exceção no worker sem devolver resposta (o Dot remoto espera até o timeout `ponte_sem_resposta`). | Baixa (o Red sempre envia `id`) |
| P-2 | `WorldOps.java:203` | `inspect` lê `Minecraft.getInstance().isPaused()` a partir da thread do servidor integrado (leitura de estado do cliente fora da thread do cliente). | Baixa (só informativo) |
| P-3 | `Session.java:34` | `shortcut:` só os últimos 1024 `request_id` são deduplicados. | Conhecida / intencional |
| P-4 | `Speech` | Sem evento de fim de fala; a duração só aparece no log. Limita sincronização de boca/expressão. | Média para o avatar |

Busca `TODO|FIXME|XXX|HACK` nos arquivos versionados: nenhuma ocorrência (`git grep`, 2026-12-10).

## 5. Validações executadas sobre o pacote

| Validação | Resultado |
|---|---|
| Todos os `.json` do pacote fazem parse (Python `json`) | OK (15 arquivos) |
| Citações `Arquivo:linha` / `Arquivo:a-b` dentro do intervalo de linhas real | OK — 190 citações verificadas, 0 fora do intervalo |
| Caminhos internos citados (`evidence/`, `diagrams/`, `schemas/`, `contracts/`, `examples/`) existem | OK |
| Varredura de segredos: hex ≥ 32 (exceto SHAs de commit/arquivo), `redp_…`, `pon_…`, `Bearer <valor real>`, JWT (`eyJ…`), `sk-…`, `password=` | Nenhum valor real; só `EXAMPLE_TOKEN` / `REDACTED` |
| E-mails, IPs não locais, UUIDs reais, nome de usuário do Windows, hostname | Nenhum (UUIDs são `00000000-…` fictícios; o hostname do XML JUnit foi trocado por `REDACTED`) |
| URLs | Só `127.0.0.1`, `json-schema.org`, `red.example.invalid` e a URL pública do repositório Git (`origin`, sem credenciais) |
| Integridade do ZIP (CRC, SHA-256 por membro, contagem, UTF-8, varredura repetida no conteúdo extraído) | Ver `SHA256SUMS.txt` e o arquivo `DOTOPIA-CompanionCore-Technical-Handoff.zip.sha256` ao lado do ZIP; resultado também relatado na entrega |

## 6. Estado do Git

| Momento | `git status --porcelain` (Dotopia) |
|---|---|
| Início | vazio (working tree limpo), `main` @ `f0c7447` |
| Fim | somente caminhos não rastreados do handoff: `dotopia-integration-handoff/`, `DOTOPIA-CompanionCore-Technical-Handoff.zip`, `DOTOPIA-CompanionCore-Technical-Handoff.zip.sha256` |

`Dot_No_Android`: somente leitura; o `red-ponte.tgz` não rastreado já existia e não foi tocado. Nenhum branch criado, nenhum commit, nenhum push, nenhum arquivo versionado alterado em nenhum dos dois repositórios.

## 7. Próximos passos sugeridos (aguardando revisão)

1. Felipe, Breno e ChatGPT revisam `00`, `09`, `10`, `15`, `16`, `17`.
2. Felipe decide D-1 a D-6 e D-10 (`17_RISKS_AND_OPEN_DECISIONS.md` §4), em especial **avatar virtual vs entidade** e **quem vê o avatar**.
3. Reexecutar `gradlew test` numa máquina com loopback liberado, para ter uma linha de base no HEAD.
4. Só então: PoC da esfera matcap (`16` §4), em branch próprio.

**Nenhuma implementação foi iniciada.**

DOTOPIA — Every companion is unique.

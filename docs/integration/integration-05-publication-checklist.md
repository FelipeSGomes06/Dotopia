# Checklist de publicação — DOTOPIA V1

Para Breno e Felipe. Os itens marcados foram verificados na Integration 05 (2026-12-12). Os outros são
decisões ou ações dos desenvolvedores.

## Verificado
- [x] Branch `feature/avatar-runtime-integration` atualizada por fast-forward; `main` intocada.
- [x] `gradlew clean build`: 108/108 testes.
- [x] JAR verificado: os 95 recursos presentes, assets do avatar idênticos à release, sem instrumentação de teste.
- [x] Auditoria do histórico novo: sem credenciais, tokens, e-mails pessoais, caminhos pessoais, mundos ou logs.
- [x] Texturas do Dotium sem correspondência com assets vanilla; sons sintetizados por script do repositório.
- [x] Dot Ore (geração, drops, Toque Suave, fundição, sons) e LAN com dois clientes: testes de cliente aprovados.
- [x] OpenGL com Core, avatar, lampião e espada; troca de dimensão.
- [x] Documentação: arquitetura, contribuição, migração, guias, changelog, limitações.

## Decidir
- [ ] Versão pública: `0.1.0` (atual) ou `1.0.0` (proposta). Se mudar, alterar `version` em `gradle.properties` e
      gerar o JAR de novo.
- [ ] Licença (`All-Rights-Reserved` hoje).
- [ ] Texto final do README e dos guias, e identidade visual (Breno e ChatGPT).
- [ ] Plataformas de distribuição (Modrinth, CurseForge, GitHub Releases).

## Fazer antes de publicar
- [ ] Revisar e aprovar o PR/merge para a `main`.
- [ ] Opcional: teste manual de combate da espada (carga e Pulso em mobs) e de Fortuna.
- [ ] Gerar o JAR final a partir do commit aprovado (`gradlew clean build`) e registrar o SHA-256.
- [ ] Criar a tag e a release.
- [ ] Na página do mod, declarar:
  - Minecraft 26.4 + Fabric Loader ≥ 0.20.1 + Fabric API 0.169.2+26.4, Java 25;
  - todos os jogadores da LAN precisam do mod;
  - sem servidor dedicado;
  - Whisper.cpp à parte;
  - TTS só no Windows;
  - backup antes de remover o mod.
- [ ] Não publicar `config/dotopia.json`, mundos, logs nem backups locais.

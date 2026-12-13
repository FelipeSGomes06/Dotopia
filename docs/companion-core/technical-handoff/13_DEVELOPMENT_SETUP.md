# 13 — Ambiente de desenvolvimento

Comandos retirados do README e dos scripts do projeto. Nada aqui faz deploy. O único comando com efeito externo potencial é a **primeira** execução do Gradle (download de dependências do Fabric Maven/Maven Central) e o `runClient` (o Minecraft faz login/telemetria próprios; veja "Execução sem credenciais").

## 1. Pré-requisitos

| Ferramenta | Versão | Observação |
|---|---|---|
| Windows 10/11 | — | Única plataforma onde TTS e voz funcionam |
| **JDK 25** | testado Temurin 25.0.5.1+2 | **Atenção:** nesta máquina o `java` do PATH é **Java 8** e `JAVA_HOME` está vazio; o JDK 25 está em `%USERPROFILE%\.jdks\jdk-25.0.5.1+2`. Sem `JAVA_HOME` correto o build falha |
| Gradle | wrapper 9.8.2 (baixado automaticamente) | |
| Git | qualquer | |
| IDE | IntelliJ IDEA (recomendado para Loom) ou VS Code com Java | Loom gera configurações de run |
| Opcional: whisper.cpp | build Windows x64 CPU + `ggml-base-q5_1.bin` | em `.minecraft\dotopia\whisper\` (ou `run\dotopia\whisper\` no dev) |
| Opcional: voz pt-BR do Windows | ex.: Microsoft Maria Desktop | Configurações → Hora e idioma → Fala |
| Opcional: Docker | — | só para subir o Red local (repositório `Dot_No_Android`) |

## 2. Clonar e configurar

```powershell
git clone https://github.com/FelipeSGomes06/Dotopia.git
```

```powershell
$env:JAVA_HOME = "$env:USERPROFILE\.jdks\jdk-25.0.5.1+2"
```

Alternativa permanente: descomentar `org.gradle.java.home` em `gradle.properties:5` **na sua cópia local** (não versionar caminho pessoal).

## 3. Build, testes e execução

```powershell
.\gradlew.bat build
```
Gera `build\libs\dotopia-0.1.0.jar` e roda os testes JUnit.

```powershell
.\gradlew.bat test
```

```powershell
.\gradlew.bat runClient
```
Abre o Minecraft de desenvolvimento com o mod; diretório de jogo = `run\`; config em `run\config\dotopia.json` (criada no primeiro início).

Offline (após o primeiro download): acrescente `--offline`.

## 4. Variáveis de ambiente

O mod **não lê variáveis de ambiente**. Tudo vem de `config/dotopia.json`. Variáveis úteis apenas para ferramentas:

| Variável | Uso | Exemplo fictício |
|---|---|---|
| `JAVA_HOME` | Gradle | `C:\Users\EXAMPLE\.jdks\jdk-25.0.5.1+2` |
| `RED_TOKEN` | Token de editor usado pelo agente/`dot-test.ps1 -Token` ao testar pela ponte (sugestão do guia) | `EXAMPLE_TOKEN` |

## 5. Configuração de exemplo (sanitizada)

Ver `examples/dotopia.example.json`. Para desenvolvimento **sem credenciais reais**: deixe `ponte.url` e `ponte.token` vazios (ponte desligada) e use apenas a API local com o token gerado automaticamente; `voice.enabled=false` e/ou `tts.enabled=false` se não quiser processos externos.

## 6. Debug e logs

- Logger SLF4J `"dotopia"`; saída em `run\logs\latest.log` (dev) ou `.minecraft\logs\latest.log`.
- Linhas úteis: `Dotopia API em http://127.0.0.1:<port>`, `Dotopia API desligada: ...`, `Ponte conectada a ...`, `Ponte: ...`, `TTS: ...`, `Transcricao: N ms de audio em M ms`, `Falha ao executar acao ...`.
- Backend gráfico em uso: linha `Using graphics backend <Vulkan|OpenGL>` do Minecraft.
- Depuração remota: as run configs do Loom suportam debug na IDE.
- Hot reload: **não há** suporte próprio; HotSwap da JVM via IDE para mudanças de corpo de método (INFERRED, comportamento padrão).

## 7. Testes manuais da API

Com o `runClient` aberto e um mundo single-player:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\dot-test.ps1 smoke
```
```powershell
powershell -ExecutionPolicy Bypass -File .\tools\dot-test.ps1 echo
```
```powershell
powershell -ExecutionPolicy Bypass -File .\tools\dot-test.ps1 watch
```

> `smoke` **coloca e remove um bloco de ouro** perto do jogador e envia `say` — use mundo descartável.

## 8. Instalação no jogo real

1. Fabric Loader 0.20.1 para 26.4 (instalador oficial).
2. Copiar `dotopia-0.1.0.jar` e `fabric-api-0.169.2+26.4.jar` para `%APPDATA%\.minecraft\mods\`.
3. Abrir o perfil Fabric; configurar `%APPDATA%\.minecraft\config\dotopia.json`.

## 9. Ambiente isolado recomendado para a integração visual

- Trabalhar numa branch própria; usar só `runClient` com mundo descartável (`run\saves\`).
- Ponte desligada; `commands_enabled=false` se quiser garantir que nenhum agente altere o mundo.
- Testar nos dois backends gráficos (Opções → Vídeo → Graphics API; exige reinício).

## 10. Troubleshooting

| Sintoma | Causa provável | Solução |
|---|---|---|
| `Unsupported class file major version` / erro de toolchain | Gradle rodando com Java 8 | Definir `JAVA_HOME` para o JDK 25 |
| `java.io.IOException: Unable to establish loopback connection` ao iniciar o Gradle | Ambiente que bloqueia sockets loopback da JVM (observado no sandbox desta análise) | Rodar num terminal normal do Windows |
| Aviso "API desligada: porta 8765 indisponível" | Outro processo na porta | Trocar `port` na config |
| Aviso de ponte amarelo | URL/token errados, Red offline ou `http://` não local | Ver log `Ponte:` |
| "voz indisponível" | `whisper-cli`/modelo ausentes ou `voice.enabled=false` | Instalar whisper ou usar `/dotopia` |
| "narração indisponível" | Sem voz pt-BR no Windows | Instalar voz ou ignorar (chat continua) |
| `410 cursor_out_of_window` | Cursor antigo/outra instância | Recomeçar de `resume_after` |

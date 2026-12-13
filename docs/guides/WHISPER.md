# Voz: instalação do Whisper.cpp

O DOTOPIA transcreve a fala localmente com o `whisper-cli` do projeto whisper.cpp. Binários e modelo **não vêm no
JAR**: o jogador instala. Sem eles, o mod avisa no chat; texto, API e avatar continuam funcionando.

## Instalação (Windows x64)
1. Em https://github.com/ggml-org/whisper.cpp/releases baixe o build de CPU para Windows x64
   (`whisper-bin-x64.zip`).
2. Extraia **todo o conteúdo** (o `whisper-cli.exe` e as DLLs) em `%APPDATA%\.minecraft\dotopia\whisper\`.
3. Baixe o modelo multilíngue `ggml-base-q5_1.bin` (cerca de 60 MB) do [repositório de modelos do whisper.cpp](https://huggingface.co/ggerganov/whisper.cpp) para a mesma pasta. Use o modelo multilíngue, não a variante `.en`.
4. Confira em `config/dotopia.json`:
   - `voice.enabled: true`;
   - `voice.whisper_cli` e `voice.model` apontando para esses arquivos (caminhos relativos partem da pasta do
     jogo);
   - `voice.language: "pt"`.
   - Outros modelos funcionam ajustando `voice.model`: maiores transcrevem melhor e demoram mais.

O caminho padrão deve conter `whisper-cli.exe`, suas DLLs e `ggml-base-q5_1.bin` diretamente em `dotopia/whisper/`, sem uma pasta intermediária do ZIP. A transcrição não é um agente: conecte também uma IA externa conforme [DOT_MINECRAFT.md](../DOT_MINECRAFT.md).

## Uso (push-to-talk)
- Segure **V** (Opções → Controles → Dotopia) para gravar; solte para enviar. A barra de ação mostra
  "● Gravando para o Dot".
- Uma gravação por vez, com limite de `max_record_seconds` (padrão 15 s) e timeout `timeout_seconds` (60 s).
- Só quem hospeda o mundo transcreve e envia a fala.

## Microfone
- O mod usa o dispositivo de gravação **padrão do sistema** (Java Sound). Para trocar, mude o microfone padrão nas
  configurações de som do Windows e reinicie o jogo.
- O Windows precisa permitir o acesso ao microfone por aplicativos da área de trabalho: Privacidade →
  Microfone.
- O áudio vai para um WAV temporário 16 kHz mono, apagado depois da transcrição, mesmo em caso de falha. Áudio e
  transcrições não vão para o log.

## Síntese de voz (respostas narradas)
Usa o `System.Speech` do Windows com a primeira voz pt-BR instalada, como a Microsoft Maria. Para instalar:
Configurações → Hora e idioma → Fala → Adicionar vozes → Português (Brasil). Fora do Windows a narração fica
desligada e as respostas aparecem só no chat.

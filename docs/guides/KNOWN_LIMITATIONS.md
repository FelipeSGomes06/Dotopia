# Limitações conhecidas (V1)

Estado da V1 consolidada na `main`, após o PR #1. Itens marcados como **não verificado**
não foram testados; não são defeitos confirmados.

## Plataforma
- Só Minecraft Java **26.4** com Fabric. Sem Forge/NeoForge.
- **Servidor dedicado não é suportado.** O mod roda no cliente e no servidor integrado (single-player e LAN).
- Testado no Windows 11 com GPU NVIDIA, em Vulkan e OpenGL. Outros sistemas e GPUs: **não verificado**. A narração
  (TTS) exige Windows.
- **Shaderpacks e mods de renderização** (Iris, Sodium e similares): **não verificado** e não suportado. A luz do
  lampião modifica o shader de terreno do jogo; o avatar usa um pipeline próprio.
- Compatibilidade com outros mods: **não verificada**.

## Inteligência e referências externas
- O mod não inclui um LLM. Respostas inteligentes, planejamento, interpretação de links, imagens e vídeos dependem das ferramentas e permissões do agente conectado.
- Exemplos de gameplay não garantem que qualquer agente reproduzirá uma construção ou tarefa; ver [SHOWCASE.md](SHOWCASE.md).

## Multiplayer
- Todos os participantes da LAN precisam do mod. A entrada sem o mod não foi verificada.
- Aparência, escala, fome e reanimação são sincronizadas. Fala, ações, reações e expressões dos Dots remotos não aparecem para
  os outros jogadores.
- O servidor não limita a frequência de mudanças de aparência de um cliente. Cada cliente limita o próprio cache de
  modelos. Risco aceitável em LAN entre conhecidos.

## Avatar
- Em primeira pessoa, um item grande na mão principal (por exemplo o lampião) pode cobrir parte do companion.
  A posição pode ser ajustada em `placement`.
- Escuro em cavernas e à noite, como as entidades.
- Ao olhar um bloco atrás de si, o corpo gira até 55° (3/4 de perfil).
- Primeiro carregamento: um pico isolado de ~70 ms enquanto os shaders compilam.
- Um engasgo de 4,48 s registrado em OpenGL numa sessão longa da Integration 05 anterior **não teve a causa
  confirmada** e não foi reproduzido nesta etapa. Não está declarado como corrigido.

## Voz
- O Whisper.cpp e o modelo são instalados à parte. O microfone é o padrão do sistema.
- Fala por voz só de quem hospeda o mundo.

## Dotium
- O minério só aparece em chunks novos.
- O Totem de Dotium reanima apenas o Dot do dono e precisa de espaço à frente. Veja [Fome e reanimação](DOTIUM.md#fome-e-reanimação).
- A luz do lampião é visual: não muda o nível de luz nem o surgimento de criaturas.
- **Remover o mod apaga o baú do Dot**, incluindo os itens vanilla e as pilhas em reserva. Recupere tudo e faça backup antes de abrir o mundo sem o mod. Blocos e itens `dotopia:*` também somem.
- Desativar o avatar desativa o menu B. Reative-o para acessar o baú. A fome continua contando.

## Licença
`fabric.mod.json` declara `All-Rights-Reserved`. A decisão sobre a licença pública é dos desenvolvedores.

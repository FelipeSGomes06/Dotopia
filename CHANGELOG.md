# Changelog

## Em desenvolvimento

- Fome por jogador e mundo, alimentação com minério ou Dotium bruto e ritual do Totem de Dotium.
- A API informa o tempo sem comer e o estado do companion em `hunger`.

## [0.1.0] — Release Candidate da V1 (2026-12-12, não publicado)

Primeira versão do DOTOPIA: um companion inteligente e único para cada jogador de Minecraft Java 26.4 (Fabric).
Versão do projeto: `0.1.0` (`gradle.properties`). A adoção de `1.0.0` como versão pública está proposta e aguarda
aprovação dos desenvolvedores.

### Companion inteligente
- API REST local (`127.0.0.1`) com token `Bearer`:
  - sessões por mundo e eventos com long poll;
  - ações com fila limitada e idempotência por `request_id`;
  - percepção do entorno;
  - ações no mundo e comandos do Minecraft (`commands_enabled`).
- Ponte HTTPS de saída com o serviço Red, para agentes fora do PC.
- Conversa por texto (`/dotopia`) e por voz: push-to-talk **V** com Whisper.cpp local.
- Narração das respostas pela síntese de voz do Windows (pt-BR).

### Experiências relatadas no gameplay
- Entrega de itens, comandos, casas, mansões, farms e redstone, planejamento de soluções e construções inspiradas em vídeos ou imagens externas. Essas experiências dependem do agente conectado e de suas ferramentas; não representam novas funções nativas do mod. Veja [SHOWCASE](docs/guides/SHOWCASE.md).

### Avatar e customização
- Avatar 3D modular, a partir da release V1 do Avatar Engine:
  - 11 corpos, 10 cores, olhos Oval e Dot, materiais Smooth e Fuzzy;
  - acessórios nenhum, fones, coroa e gravata borboleta: 1.760 combinações compostas em runtime.
- Animações orgânicas: flutuar, piscar, relaxar.
- Estados ligados ao Core (escuta, espera, fala, execução) e reações de sucesso e erro.
- Olhar dirigido ao jogador e aos blocos em que o agente age; movimento suave com desvio de blocos.
- Editor de aparência (tecla **B**) com preview 3D interativo; aparência salva em `config/dotopia-avatar.json`.
- Funciona em Vulkan e OpenGL. Falhas do avatar desligam só o avatar.

### Multiplayer em LAN
- Cada jogador vê o próprio Dot e os Dots dos outros participantes.
- Aparência e escala são sincronizadas pelo servidor do mundo (`DotSync`) e atualizadas ao salvar no editor.
- Os Dots remotos seguem o dono em repouso. Fala, ações e expressões continuam só no Dot local.

### Conteúdo de Dotium
- **Minério de Dotium:**
  - luminoso (nível 9), gerado em chunks novos do Overworld (Y 8–48);
  - sons próprios e faíscas;
  - picareta de ferro ou superior, Fortuna e Toque Suave.
- **Dotium bruto e Barra de Dotium:** fundição em fornalha e alto-forno; animações e brilho na mão, inclusive nas
  duas mãos.
- **Espada de Dotium:** espada de ferro com até 3 cargas por golpes carregados em mobs e o **Pulso de Dotium**
  (agachar + botão direito), que empurra mobs sem dano, com recarga de 10 s. Partículas e sons próprios.
- **Lampião de Dotium:** liga e desliga com botão direito; feixe de luz visual no terreno até ~96 blocos, com
  obstrução, em primeira e terceira pessoa.
- **Totem de Dotium:** item épico animado (decorativo na V1; ressurreição de companions permanece como intenção futura).

### Correções relevantes antes do RC
- Liberação completa do avatar ao sair do mundo e proteção contra corrida de fim de sessão.
- Validação estrita do catálogo V1 e fallback seguro para IDs inválidos.
- Logs sem caminhos locais.
- Profundidade correta do Dotium diante de água e nuvens.
- Cache de modelos dos Dots remotos limitado e liberado ao sair do mundo (Integration 05).

### Consolidação da V1
- Reorganização de pacotes, ferramentas e documentação sem mudar os IDs do jogo ou o escopo funcional.
- Merge da integração na main (PR #1).
- Referência: [relatório Integration 05, revisão 2](docs/integration/integration-05-report.md), com 108 testes JUnit aprovados reportados.

### Limitações conhecidas
Ver [`docs/guides/KNOWN_LIMITATIONS.md`](docs/guides/KNOWN_LIMITATIONS.md):
- servidor dedicado não suportado;
- todos na LAN precisam do mod;
- shaderpacks e mods de renderização não verificados;
- TTS só no Windows;
- Whisper.cpp instalado à parte;
- remover o mod apaga blocos e itens `dotopia:*` dos mundos.

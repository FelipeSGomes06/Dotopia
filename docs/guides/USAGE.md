# Utilização

## Companion
- O Dot aparece perto do jogador assim que o mundo carrega, à direita e um pouco acima da mira em primeira
  pessoa. Ele flutua, pisca, olha para você e para os blocos em que age, relaxa quando você fica parado e desvia
  de blocos.
- O avatar reage à conversa e às ações do agente: escuta, aguarda, fala, executa, e mostra sucesso ou erro.
  Isso exige um agente externo conectado ([`../DOT_MINECRAFT.md`](../DOT_MINECRAFT.md)).

- Alimente o Dot no ar com Minério de Dotium ou Dotium bruto antes de completar 40 minutos. Se ele morrer, use o [Totem de Dotium](DOTIUM.md#fome-e-reanimação).

## Customização (tecla B)
1. Pressione **B** no mundo. O editor abre com o mundo ao fundo e um preview 3D. Arraste para girar.
2. Escolha **Corpo**, **Olhos**, **Cor**, **Material** e **Acessórios**. São 11 corpos, 2 olhos, 10 cores,
   2 materiais e 4 opções de acessório: 1.760 combinações.
3. **Salvar** grava em `config/dotopia-avatar.json` e troca o companion na hora. **Cancelar** descarta;
   **Restaurar padrão** seleciona a composição padrão do catálogo (salve para aplicar).
4. Na LAN, a nova aparência é enviada aos outros jogadores ([LAN.md](LAN.md)).

## Baú e evolução

Abra **B → Baú** para guardar itens ou abastecer construções. Use **Shift + botão direito no ar** com 4, 8 e 16 barras de Dotium, em etapas, e depois com uma cabeça de esqueleto Wither. O baú cresce de 9 a 54 espaços. Se o Dot morrer de fome, ele retorna ao nível 1. Após o ritual, libere espaço no inventário e reabra o baú para recuperar o excedente. Consulte [níveis e baú](DOTIUM.md#níveis-e-baú-do-dot).

## Conversa
- `/dotopia <mensagem>` envia texto ao Dot.
- Segure **V** para falar ([WHISPER.md](WHISPER.md)). Solte para enviar.
- As respostas aparecem no chat como `[Dot] ...` e são narradas no PC de quem hospeda, se houver voz pt-BR no
  Windows.

## Pedidos e ações no mundo

Com um agente externo conectado, experimente pedidos simples como conversar, inspecionar o entorno ou construir uma pequena estrutura. Os criadores também relatam construções maiores, farms de redstone, comandos e construções baseadas em referências externas. Leia [SHOWCASE.md](SHOWCASE.md) para entender a diferença entre as capacidades do mod e as do agente.

O agente não está embutido no JAR. O avatar pode funcionar sem conexão, mas conversar e planejar tarefas requerem um agente. Comandos podem modificar o mundo e, no nível 5 com cheats, conceder itens. Use um mundo de teste, um agente de confiança e [configure os limites](CONFIGURATION.md) conforme necessário.

## Itens de Dotium
Ver [DOTIUM.md](DOTIUM.md).

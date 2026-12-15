# DOTOPIA — Experiências de gameplay

O objetivo do DOTOPIA é criar uma experiência em que um companion de IA possa participar do mundo do jogador, e não apenas conversar.

## O que demonstramos durante o desenvolvimento

Os exemplos abaixo foram relatados pelos criadores em sessões reais de jogo. Não são resultados de testes automatizados nem garantias de que qualquer agente reproduzirá o mesmo comportamento. O vídeo de demonstração ainda não foi publicado.

| Experiência | O que aconteceu | Capacidade envolvida |
| --- | --- | --- |
| Itens e comandos | O Dot entregou itens e executou comandos solicitados. | Ação command do Core, quando habilitada |
| Construções | Casas e mansões construídas com auxílio do agente. | Planejamento externo e ações no mundo |
| Redstone | Farms construídas com mecanismos de redstone. | Interpretação, planejamento e comandos/ações |
| Referência em vídeo | Farms reproduzidas a partir de links de vídeos do YouTube. | Ferramentas externas de acesso e interpretação de mídia, quando disponíveis |
| Solução de problemas | O agente tomou decisões e procurou formas de resolver pedidos no contexto do mundo. | Raciocínio do agente e feedback das ações |
| Pixel art | Um PNG compartilhado pelo GitHub serviu como referência para uma pixel art. | Acesso e interpretação da imagem pelo agente |
| Construção em escala | Um personagem gigante foi construído a partir de uma captura do Lightshot. | Interpretação da referência e planejamento espacial pelo agente |

## O que faz parte do mod

- Comunicação por texto e, opcionalmente, voz; narração no Windows.
- Percepção do entorno, inspeção, cursor lógico, colocação e remoção de blocos, fala e comandos.
- Avatar 3D customizável com animações e reações às ações.
- Aparência e escala sincronizadas em LAN.
- Conteúdo próprio de Dotium.

## O que depende do agente

A leitura de links, compreensão de imagens ou vídeos, tomada de decisões, geração de planos e execução de tarefas longas dependem do agente externo, de suas ferramentas e permissões. O mod não incorpora um LLM, um navegador ou um sistema autônomo de interpretação de mídia. O cursor da API é lógico, não um personagem que caminha fisicamente para executar cada ação.

Não há garantia de fidelidade a uma referência, de que uma farm funcionará corretamente ou de que uma construção será concluída. Confira os resultados no jogo.

## Experimente com segurança

Use um mundo separado ou backup, conecte um agente de confiança e teste pedidos simples antes de tarefas grandes. Os comandos disponíveis dependem do nível. Conceder itens exige nível 5 e cheats ativados. Desative comandos em config/dotopia.json quando não precisar deles. Não compartilhe credenciais da API ou da ponte com terceiros.

Leia [Utilização](USAGE.md), [Configuração](CONFIGURATION.md), [Integração](../DOT_MINECRAFT.md) e [Limitações](KNOWN_LIMITATIONS.md).

## Evidências técnicas existentes

As imagens de [Integration 05](../integration/integration-05-report.md) demonstram o avatar, a customização, a LAN e o Dotium. Não são evidências independentes de todos os exemplos de gameplay descritos acima.

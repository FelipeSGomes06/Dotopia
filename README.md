<div align="center">

# DOTOPIA

### Every companion is unique.

**Seu mundo. Seu companion. Infinitas possibilidades de criar juntos.**

Minecraft Java · Fabric · 3D modular · Agentes de IA · Multiplayer LAN

[Começar a jogar](docs/guides/INSTALL.md) · [Conhecer o Dot](#um-companion-que-participa-do-seu-mundo) · [Conectar um agente](docs/DOT_MINECRAFT.md) · [Desenvolvimento](docs/CONTRIBUTING.md)

</div>

---

DOTOPIA é um mod para Minecraft Java que transforma um agente de inteligência artificial conectado ao jogo em um companion que você pode personalizar, ver, ouvir e convidar para participar das suas aventuras.

O Dot não precisa se limitar a responder mensagens. Com um agente conectado, ele pode perceber o entorno, interpretar pedidos, planejar soluções e interagir com o mundo por meio das ações disponíveis no mod. O jogador continua no controle da experiência.

Criado por **Breno Redusino** e **Felipe Gomes**, o projeto nasce da ideia de que cada jogador merece um companion com identidade própria.

> **Estado do projeto:** V1 funcional consolidada na main; versão técnica atual 0.1.0, candidata à primeira publicação. A release pública e a licença definitiva ainda dependem de decisão dos desenvolvedores.

## Um companion que participa do seu mundo

Converse por texto ou voz, peça ajuda, dê uma ideia de construção ou explore diferentes maneiras de resolver um problema no jogo. O agente conectado recebe o contexto do mundo e pode executar ações, verificar resultados e continuar trabalhando conforme suas próprias capacidades.

Durante nossas sessões de desenvolvimento e gameplay, experimentamos:

- entrega de itens e execução de comandos do Minecraft;
- construção de casas e mansões;
- construção de farms com mecanismos de redstone;
- reprodução de farms a partir de referências em vídeos do YouTube;
- resolução de problemas com planejamento e decisões do agente;
- pixel art a partir de uma imagem PNG hospedada no GitHub;
- construção de um personagem gigante a partir de uma captura compartilhada pelo Lightshot.

Esses são exemplos relatados pelos desenvolvedores durante o gameplay, não uma lista de habilidades nativas garantidas para qualquer agente. A demonstração em vídeo ainda não foi publicada. Veja [experiências e capacidades](docs/guides/SHOWCASE.md).

**Como funciona:** o mod fornece percepção, comunicação, ações e presença visual. A inteligência, o planejamento e a interpretação de referências externas dependem do agente conectado e das ferramentas a que ele tem acesso. O DOTOPIA não inclui um modelo de IA, leitor de vídeos do YouTube ou navegador próprio.

## Crie o seu Dot

<div align="center">
<img src="docs/integration/evidence/reorg-editor.jpg" alt="Editor de aparência com preview 3D do companion" width="820">
</div>

Cada companion é composto por modelos 3D modulares, não por sprites ou avatares fixos.

| Personalização | Opções na V1 |
| --- | ---: |
| Corpos | 11 |
| Cores | 10 |
| Estilos de olhos | 2 |
| Materiais (Smooth e Fuzzy) | 2 |
| Acessórios (incluindo nenhum) | 4 |
| **Combinações possíveis** | **1.760** |

Pressione **B** para abrir o editor, explorar o catálogo com preview 3D interativo e salvar sua aparência. O Dot flutua, pisca, acompanha o jogador, desvia de obstáculos e reage à conversa e às ações do agente, com animações e expressões contextuais.

Pixie e Red são exemplos de companions criados pelos desenvolvedores. Nenhum avatar é a identidade obrigatória do DOTOPIA.

## Jogue junto

<div align="center">
<img src="docs/integration/evidence/int05-lan-anfitriao.png" alt="Dois companions em um mundo aberto para LAN" width="820">
</div>

Em single-player e em mundos abertos para LAN, o companion acompanha a experiência do jogador. Na LAN, cada participante pode ver seu próprio Dot e os Dots dos outros jogadores, com aparência e escala sincronizadas.

A V1 não sincroniza todas as expressões, falas e ações dos avatares remotos e não oferece suporte a servidores dedicados. Todos os participantes da LAN precisam instalar o mod. Consulte o [guia de multiplayer](docs/guides/LAN.md).

## Descubra o Dotium

<div align="center">
<img src="docs/dotium/media/Dotium.png" alt="Dotium bruto e barra nas mãos do jogador" width="700">
</div>

Uma nova linha de materiais e equipamentos com cristais luminosos, sons, partículas e animações próprias.

| Recurso | O que faz |
| --- | --- |
| **Dotium Ore** | Minério luminoso encontrado em novos chunks do Overworld. |
| **Raw Dotium** | Material bruto obtido por mineração com a ferramenta adequada. |
| **Dotium Ingot** | Barra obtida por fundição do material bruto. |
| **Dotium Sword** | Acumula cargas em combate; o Pulso de Dotium repele mobs próximos sem causar dano. |
| **Dotium Lantern** | Projeta um feixe visual na direção da mira, iluminando o terreno à frente. |
| **Dotium Totem** | Totem animado e colecionável. A futura ressurreição de companions é uma intenção de produto, ainda não implementada. |

<div align="center">
<img src="docs/dotium/media/Espada-Dotium.png" alt="Espada de Dotium" width="46%">
<img src="docs/dotium/media/Lampiao.png" alt="Feixe de luz do lampião de Dotium" width="46%">
</div>

Aprenda a encontrar, fabricar e utilizar cada recurso no [guia de Dotium](docs/guides/DOTIUM.md).

## Começar a jogar

| Requisito | Versão validada |
| --- | --- |
| Minecraft Java | 26.4 |
| Fabric Loader | 0.20.1 |
| Fabric API | 0.169.2+26.4 |
| Java | 25 |
| Plataforma testada | Windows 11 |

1. Instale o [Fabric Loader](https://fabricmc.net/use/installer/) para Minecraft 26.4.
2. Coloque o JAR do DOTOPIA e o Fabric API na pasta `mods` do seu perfil. Enquanto a release pública não estiver disponível, o JAR pode ser gerado a partir do código conforme o guia de contribuição.
3. Inicie o perfil Fabric e entre em um mundo de teste.
4. Pressione **B** para personalizar. Para conversar e agir com inteligência, [conecte um agente externo](docs/DOT_MINECRAFT.md).
5. Opcionalmente, instale o [Whisper.cpp](docs/guides/WHISPER.md) para falar segurando **V**. Texto: `/dotopia <mensagem>`.

Use um mundo descartável ou faça backup antes de instalar ou remover o mod. Os blocos e itens de Dotium têm registros próprios.

[Instalação completa](docs/guides/INSTALL.md) · [Configuração](docs/guides/CONFIGURATION.md) · [Solução de problemas](docs/guides/TROUBLESHOOTING.md)

## API local

O Companion Core conecta o Minecraft a agentes externos por uma API REST autenticada, com sessões, eventos e ações. Também oferece uma ponte HTTPS de saída para agentes que usam o serviço Red.

```text
Agente externo → Companion Core → mundo do Minecraft
                       ↓
                 Avatar Runtime
```

A API escuta em loopback por padrão. Nunca publique tokens. Comandos podem modificar o mundo e conceder itens: use apenas agentes de confiança e desative `commands_enabled` se não quiser permitir esse recurso.

[Integração de agentes](docs/DOT_MINECRAFT.md) · [Referência HTTP e ponte](docs/CORE_REFERENCE.md) · [Arquitetura](docs/ARCHITECTURE.md)

## Documentação e desenvolvimento

| Quero… | Documento |
| --- | --- |
| Jogar e configurar meu companion | [Guias de jogador](docs/guides/README.md) |
| Conhecer as experiências de gameplay | [Showcase](docs/guides/SHOWCASE.md) |
| Integrar um agente | [Guia de integração](docs/DOT_MINECRAFT.md) |
| Entender os contratos e a API | [Referência do Core](docs/CORE_REFERENCE.md) |
| Entender o código e os módulos | [Arquitetura](docs/ARCHITECTURE.md) |
| Contribuir e testar | [Contribuição](docs/CONTRIBUTING.md) |
| Trazer código de uma estrutura antiga | [Migração do repositório](docs/REPOSITORY_MIGRATION.md) |
| Conhecer as instruções para IA | [AGENTS.md](AGENTS.md) · [CLAUDE.md](CLAUDE.md) |
| Conferir mudanças e QA | [Changelog](CHANGELOG.md) · [Integration 05](docs/integration/integration-05-report.md) |
| Conhecer os limites da V1 | [Limitações](docs/guides/KNOWN_LIMITATIONS.md) |

Para desenvolver, use JDK 25 e o Gradle Wrapper incluído:

```powershell
.\gradlew.bat clean build
.\gradlew.bat runClient
```

A última validação técnica da V1 registrou 108 testes JUnit aprovados, além de testes de cliente, LAN, avatar e Dotium. Isso não garante compatibilidade com todos os ambientes. Os relatórios documentam o que foi testado e o que permanece pendente.

## Criadores

**Breno Redusino** · [GitHub](https://github.com/yBreno)  
**Felipe Gomes** · [GitHub](https://github.com/FelipeSGomes06)

Desenvolvimento colaborativo: os dois criadores contribuem para todos os módulos.

O projeto declara atualmente `All-Rights-Reserved` nos metadados do mod. A licença pública definitiva ainda não foi definida; acesso ao código não implica autorização de redistribuição.

---

<div align="center">

**DOTOPIA — Every companion is unique.**

</div>

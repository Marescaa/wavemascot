<div align="center">

<img src="docs/logo.png" alt="Wave, o mascote do WaveMascot" width="104">

# WaveMascot

**A Dynamic Island para o Claude Code, o Codex e o Cursor.**<br>
Todas as suas sessões numa pílula de vidro no topo da tela: quanto falta, Permitir ou Negar, e o aviso de que
terminou. Nada sai do seu computador.

[![Latest release](https://img.shields.io/github/v/release/Marescaa/wavemascot?style=flat-square&label=release&color=d97757)](../../releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Marescaa/wavemascot/total?style=flat-square&color=4c8bf5)](../../releases)
![Windows | macOS | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-5b6470?style=flat-square)
[![License: MIT](https://img.shields.io/github/license/Marescaa/wavemascot?style=flat-square&color=5b6470)](LICENSE)

<a href="../../releases/latest/download/WaveMascot-Setup.exe"><img src="https://img.shields.io/badge/Baixar-Windows-0a66c2?style=for-the-badge" alt="Baixar para Windows"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg"><img src="https://img.shields.io/badge/Baixar-Mac%20(chip%20Apple)-1f1f1f?style=for-the-badge" alt="Baixar para Mac com chip Apple"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-Intel.dmg"><img src="https://img.shields.io/badge/Baixar-Mac%20(Intel)-1f1f1f?style=for-the-badge" alt="Baixar para Mac com Intel"></a>
<a href="../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz"><img src="https://img.shields.io/badge/Baixar-Linux-e95420?style=for-the-badge" alt="Baixar para Linux"></a>

<sub>Grátis e open source · Windows 10/11, macOS 13+ e Linux · [English](README.md) · [Español](README.es.md) · **Português**</sub>

<br><br>

<img src="docs/capturas/pt/isla.gif" alt="A Dynamic Island: ela se estica com sessões do Claude Code, do Codex e do Cursor, pede permissão, recebe o clique em Permitir e avisa que terminou" width="800">

<br>

[Dynamic Island](#dynamic-island) · [Permissões](#permitir-ou-negar-pela-ilha) · [Avisos](#ela-avisa-quando-termina) ·
[Funciona com](#funciona-com) · [Sua semana](#sua-semana-com-o-claude) · [Instalação](#instalação) · [Configurações](#configurações) · [Privacidade](#privacidade) ·
[Galeria](docs/README.pt.md) · [Perguntas](#perguntas-frequentes) · [Mudanças](CHANGELOG.md)

</div>

> [!NOTE]
> **Novo na 1.5.1:** os limites do seu plano na ilha, um estilo liso com dez cores, você escolhe o que a pílula mostra
> enquanto o Claude trabalha, e no Mac os cliques passam ao redor da ilha.
> [Ver todas as mudanças →](CHANGELOG.md)

## Dynamic Island

Uma pequena pílula de vidro com **os olhos do Wave**: acordados enquanto há trabalho em andamento, tranquilos
enquanto ele espera. Ao lado, quanto falta e quantas sessões estão abertas. Passe o mouse e ela se estica, como um
líquido.

<p align="center">
  <img src="docs/capturas/pt/isla-chica.png" alt="A ilha fechada: os olhos, o tempo que falta, as sessões e os agentes" width="760"><br>
  <b>Num relance</b><br>
  <sub>Quanto falta para a próxima sessão terminar, quantas sessões e subagentes estão rodando.</sub>
</p>

<p align="center">
  <img src="docs/capturas/pt/isla-abierta.png" alt="A ilha aberta: quatro sessões, do Claude Code, do Codex e do Cursor, com barras de progresso e os limites do plano" width="760"><br>
  <b>Cada sessão</b><br>
  <sub>Título, projeto, tokens, andamento da lista de tarefas, a ferramenta em uso e uma barra de progresso. Com um clique você vai para esse chat.</sub>
</p>

**Embaixo ficam os limites do seu plano**: quanto você usou da sessão e da semana, e quando se renovam. São os números
oficiais, do Claude ou do Codex, lidos no seu computador. Se não houver limites para mostrar, aparecem seus tokens das últimas
5 horas e 7 dias. A engrenagem abre as configurações.

## Permitir ou negar pela ilha

Quando o Claude Code ou o Codex pedem permissão, a pílula se estica em **Permitir** e **Negar**. Sem procurar o terminal.
A setinha mostra antes o comando inteiro, um passo por linha, para você ler o que está aprovando.

<p align="center">
  <img src="docs/capturas/pt/isla-permiso.png" alt="A ilha pedindo permissão para npm install, com os botões Negar e Permitir" width="760">
</p>

<p align="center">
  <img src="docs/capturas/pt/isla-comando.png" alt="O pedido aberto: a ferramenta, o projeto, o chat e o comando completo" width="760">
</p>

Se ninguém responder a tempo, o terminal pergunta, como sempre.

## Ela avisa quando termina

Terminou, precisa de você, erro ou limite de uso: a ilha cresce para duas linhas com o nome do chat, e um clique leva
ao terminal dele. Cada evento tem seu interruptor e seu som em **Configurações → Avisos**.

<p align="center">
  <img src="docs/capturas/pt/isla-aviso.png" alt="A ilha avisando que um chat terminou, com quanto demorou e o projeto" width="760">
</p>

## Está lá quando você precisa

- **Arraste para onde quiser**: qualquer borda de qualquer monitor. Ela gruda nos cantos e no meio, e lembra o lugar.
- **Risquinho**: se quiser, ela vira uma linha fina quando não há nada para ver (abaixo).
- **Se esconde sozinha** quando há algo em tela cheia, ou quando faz tempo que nenhum chat se mexe.
- **Lista limpa**: tire com o × as sessões em espera.

<p align="center">
  <img src="docs/capturas/pt/isla-raya.png" alt="A ilha reduzida a um risquinho no topo da tela" width="760">
</p>

## Deixe com a sua cara

- **De vidro ou lisa**: um vidro que no Windows desfoca de verdade o que está atrás, ou uma cor uniforme, sem brilhos. São cinco
  cores escuras, e cinco claras para o tema claro.
- **O que a pílula mostra enquanto o Claude trabalha**: quanto falta, o tempo decorrido, as tarefas feitas, a ferramenta em uso ou
  os tokens. Ou nada, só os olhos.

<p align="center">
  <img src="docs/capturas/pt/isla-lisa.png" alt="A ilha lisa em suas dez cores: cinco para o tema escuro e cinco para o claro" width="640">
</p>

Tudo se escolhe em **Configurações → Dynamic Island**, com uma pré-visualização que muda na hora.

## Sua semana com o Claude

Toda segunda-feira, oito histórias em tela cheia sobre a semana que passou: horas, tokens, hora de pico, modelo, projetos e o
seu pedido mais longo. Quem conta é a Dynamic Island. Abra quando quiser em **Configurações → Uso → Ver sua semana**.

<p align="center">
  <img src="docs/capturas/pt/semana.gif" alt="Sua semana com o Claude: a ilha conta as horas, os tokens, a hora de pico, o modelo, os projetos e o pedido mais longo, e termina com uma imagem para compartilhar" width="640">
</p>

A última traz uma imagem para compartilhar no **X, LinkedIn ou WhatsApp**. Ela não diz no que você trabalhou, a menos que você
ative, e quem publica é você.

<p align="center">
  <img src="docs/capturas/pt/semana-imagen.png" alt="A imagem para compartilhar: minha semana com o Claude, com as horas, os tokens, os pedidos, os chats, a hora de pico e o pedido mais longo" width="300">
</p>

<sub>No Windows a imagem é colada sozinha na publicação: por até 90 segundos o WaveMascot verifica se o campo em que você está é
essa publicação, sem guardar o que lê. No Mac e no Linux ela fica copiada e você cola.</sub>

## Funciona com

| | Sessões na ilha | Aviso de que terminou | Permitir / Negar | Tokens e quanto falta | Limites do plano | Avisos de erro e limite |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Claude Code** | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| **Codex** | ✓ | ✓ | ✓ | ✓ | ✓ | – |
| **Cursor** | ✓ | ✓ | no Cursor | – | – | só erros |
| **Antigravity CLI** (`agy`) | ✓ | ✓ | avisa você; responda no terminal | ✓ | ✓ | só erros |

O que falta é o que esses programas não contam a outros apps. O Codex pede para aprovar o WaveMascot uma vez, com
`/hooks`; o Cursor roda sozinho os hooks do Claude Code, então não há nada para configurar. Do Antigravity
funciona o CLI (`agy`), não o IDE, e os avisos de permissão dele precisam da Dynamic Island ligada. Em Uso, os tokens são só os
do Claude Code.

## Instalação

Precisa do [Claude Code](https://docs.claude.com/en/docs/claude-code) (a CLI, a extensão do editor ou o app de
desktop), do Codex ou do Cursor: o que você usar.

**Windows 10 / 11**

1. Baixe o [`WaveMascot-Setup.exe`](../../releases/latest/download/WaveMascot-Setup.exe).
2. Abra e clique em **Sim**. Não precisa de administrador nem de Python.

Se aparecer o SmartScreen, escolha **Mais informações → Executar assim mesmo**.

**macOS 13 ou mais recente**

1. Baixe o `.dmg` do seu Mac: [chip Apple](../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg) ·
   [Intel](../../releases/latest/download/WaveMascot-Mac-Intel.dmg).
2. Arraste o WaveMascot para Aplicativos e abra.

Na primeira vez o macOS pede confirmação porque o app não é notarizado: [veja como](docs/install.pt.md#mac).

**Linux**

1. Baixe o `.tar.gz`: [Intel ou AMD](../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz) · [ARM](../../releases/latest/download/WaveMascot-Linux-arm64.tar.gz).
2. Nessa pasta, descompacte e instale. Não precisa de `sudo` nem de Python:

   ```bash
   tar xzf WaveMascot-Linux-*.tar.gz && ./WaveMascot/WaveMascot instalar
   ```

Precisa de uma distribuição de 2022 ou mais recente (Ubuntu 22.04, Debian 12, Fedora 36…; em ARM, de 2024). Funciona no X11 e
no Wayland, com GNOME, KDE Plasma, Sway e Hyprland. No GNOME ele instala uma extensão pequena: saia da sessão e entre de novo uma
vez para carregá-la. [O que dá para fazer em cada ambiente](docs/install.pt.md#x11-e-wayland).

**Se você usa o Codex**, falta um passo: abra-o, digite `/hooks` e aprove os do WaveMascot.

Pronto: na próxima vez que um chat terminar, a ilha avisa. Não precisa reiniciar nada. O
[guia de instalação](docs/install.pt.md) explica como instalar pelo código-fonte, o que o instalador muda, como
desinstalar e os problemas frequentes.

## Configurações

Clique no **ícone do Wave** (ao lado do relógio no Windows e no Linux, na barra de menus no Mac), na engrenagem
da ilha, ou digite **`/wavemascot`** no Claude Code. Tudo é salvo sozinho.

<p align="center">
  <img src="docs/capturas/pt/ajustes-isla.png" alt="Configurações da Dynamic Island, com a pré-visualização e três abas: Aparência, O que mostra e Comportamento" width="820"><br>
  <b>Dynamic Island</b>
</p>

<p align="center">
  <img src="docs/capturas/pt/ajustes-uso.png" alt="Seção Uso: os limites do plano, curva de tokens, modelos, sessões, tempo trabalhado, cache e projetos" width="820"><br>
  <b>Uso</b>
</p>

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/capturas/pt/ajustes-avisos.png" alt="Seção Avisos: a tabela de eventos com tela e som por evento"><br><b>Avisos</b></td>
    <td width="50%" align="center"><img src="docs/capturas/pt/ajustes-proyectos.png" alt="Seção Projetos: os repositórios com suas branches, worktrees e o que falta enviar"><br><b>Projetos</b></td>
  </tr>
</table>

<details>
<summary><b>O que tem em cada seção</b></summary>

<br>

| Seção | O que você muda |
|---|---|
| **Não perturbe** | Silencia todos os avisos até você desligar |
| Avisos | Quem avisa (mascote, ilha ou os dois), volume e, por evento: tela e som. Em Avançado, quanto espera uma permissão |
| Dynamic Island | Mostrar e, em três abas, a aparência (vidro ou lisa, com cinco cores por tema), o que mostra e como se comporta |
| Uso | Os limites de sessão e de semana dos seus planos do Claude, do Codex e do Antigravity. Tokens de 5 horas a 6 meses: curva, modelos, projetos, tempo trabalhado e cache |
| Projetos | Seus repositórios: branches, worktrees e o que falta enviar. Dá para desligar |
| Mascote | Mostrar ou não, o estilo, a cor e o canto |
| Geral | Idioma, tema, abrir ao iniciar, a que está conectado, atualizações, desinstalar |

Tudo fica em `~/.wavemascot/config.json`. Há mais telas na [galeria](docs/README.pt.md#configurações).

</details>

### O mascote

O **Wave**, dono desses olhos, também pode aparecer pela borda da tela a cada aviso. É opcional e vem desligado:
**Configurações → Mascote**. [Veja →](docs/README.pt.md#o-mascote)

<p align="center"><img src="docs/estilos.gif" alt="Os cinco estilos do Wave: Clássico, Sakura, Ninja, Robô e Hambúrguer" width="360"></p>

## Privacidade

**O WaveMascot não envia nada seu a lugar nenhum.** Não há conta, nem servidor, nem telemetria. A ilha, os resumos e o
Uso são lidos no seu computador dos arquivos que o Claude Code, o Codex e o Cursor já guardam no seu disco. Os tokens são
contas feitas com esses arquivos. Os limites do seu plano são os oficiais, como o Claude Code e o Codex os receberam pela
última vez: os do Claude Code são anotados por um pequeno complemento que o instalador adiciona
(`~/.claude/skills/wavemascot-limits`), sem pedidos e sem gastar tokens. Precisa de um Claude Code recente; o Cursor não
deixa os limites dele no seu computador.

Ele usa a internet só para estas coisas:

- **Perguntar ao GitHub qual é a última versão**, mais ou menos uma vez por dia. Dá para desligar em **Configurações → Geral**.
- **Um `git fetch` dos seus próprios repositórios**, com o seu git, só enquanto a seção **Projetos** está aberta. Desliga ali mesmo.
- **Seus limites do Antigravity**, só se você ligar em **Configurações → Geral** e enquanto usa o CLI: o WaveMascot roda
  `agy usage`, e o `agy` pergunta ao Google.

O código está todo aqui, se quiser conferir.

## Perguntas frequentes

<details>
<summary><b>Como ele sabe o que meus agentes estão fazendo?</b></summary>

<br>

Pelos [hooks](https://docs.claude.com/en/docs/claude-code/hooks) deles. O instalador acrescenta algumas linhas ao
`~/.claude/settings.json` e, se você usa o Codex, ao `~/.codex/hooks.json` (com um backup antes, e sem mexer nas suas),
e eles chamam o WaveMascot quando um chat termina, precisa de algo, um subagente termina ou chega a um limite. Ao
desinstalar, só essas linhas e o complemento que anota os limites do seu plano são removidos. A Dynamic Island também lê os arquivos das sessões em `~/.claude/projects`
e `~/.codex/sessions`. Se você usa o CLI do Antigravity, o aviso é adicionado a `~/.gemini/config/hooks.json` e as sessões são
lidas de `~/.gemini/antigravity-cli`.

</details>

<details>
<summary><b>Como ele sabe quanto falta?</b></summary>

<br>

Não dá para saber com certeza, então ele estima: olha seus turnos anteriores parecidos com o atual (mesmo projeto e
sessão, ferramentas usadas até agora, o tamanho da sua mensagem, o andamento da lista de tarefas do Claude) e usa o
que faltava para eles. Quanto mais você usa, melhor fica.

</details>

<details>
<summary><b>Recebo dois avisos toda vez</b></summary>

<br>

Desligue as notificações do próprio Claude Code (ou as do seu terminal; no Mac, em **Ajustes do Sistema →
Notificações**), assim só o Wave avisa.

</details>

<details>
<summary><b>Funciona com a extensão do VS Code ou com o app de desktop?</b></summary>

<br>

Sim: os hooks são os mesmos na CLI, nas extensões dos editores e no app de desktop. No app de desktop o diálogo de
permissão dele continua aparecendo; vale a primeira resposta.

A exceção é quando o Claude Code roda em um sistema diferente do WaveMascot: Remote-SSH, Dev Containers, Codespaces ou
WSL. Lá os hooks e as sessões ficam desse lado, e o Wave não fica sabendo. Estamos trabalhando nisso
([#47](../../issues/47)); enquanto isso, você pode [mandar os avisos por conta própria](docs/install.pt.md#avisos-de-outro-programa).

</details>

<details>
<summary><b>O Wave não apareceu</b></summary>

<br>

Veja `~/.wavemascot/mascota.log`: cada evento diz se avisou ou por que não (tela cheia, não perturbe, terminal em
foco, evento desligado…). Ícone do Wave → **Testar aviso** força um. Mais em
[problemas frequentes](docs/install.pt.md#problemas-frequentes).

</details>

<details>
<summary><b>Não vejo os limites do meu plano</b></summary>

<br>

Eles aparecem depois da primeira resposta do Claude em um chat **novo**: os que já estavam abertos ao instalar ou atualizar não
contam. Também é preciso um Claude Code recente. Os do Codex vêm dos seus chats da última semana. Os do Antigravity vêm
desligados: ligue em **Configurações → Geral**, com a ilha ligada. O Cursor não os guarda no seu computador.

</details>

<details>
<summary><b>Como desinstalo?</b></summary>

<br>

**Configurações → Geral → Desinstalar**, no final. Remove o app e só os hooks dele, deixa os seus como estavam e pergunta se você
também quer apagar suas configurações e estatísticas. [Outras formas →](docs/install.pt.md#desinstalação)

</details>

## Contribuir

**Tem uma ideia?** Conte em [What should WaveMascot do next?](../../discussions/40) (pode escrever em português) e vote
nas que você gostar. **Encontrou um erro?** [Abra uma issue](../../issues/new/choose). Nas configurações há um atalho para cada coisa, acima de Geral. As perguntas vão para as
[Discussions](../../discussions).
Pull requests são bem-vindos, em português, inglês ou espanhol: veja o [CONTRIBUTING.md](CONTRIBUTING.md). As imagens
do README são desenhadas pelo próprio app com [`tools/capturas.py`](tools/capturas.py), com sessões inventadas no
lugar das suas.

## Obrigado a

Quem ajudou até agora:

- [@superrob](https://github.com/superrob): o funcionamento no Wayland, com GNOME, KDE Plasma, Sway e Hyprland, e os testes em sete ambientes ([#33](https://github.com/Marescaa/wavemascot/pull/33)).
- [@rantagada](https://github.com/rantagada): no Mac, os cliques ao redor da ilha, arrastá-la e o ícone da barra de menus; escolher o que a pílula mostra; e a primeira versão dos limites do plano ([#35](https://github.com/Marescaa/wavemascot/pull/35), [#36](https://github.com/Marescaa/wavemascot/pull/36), [#37](https://github.com/Marescaa/wavemascot/pull/37), [#39](https://github.com/Marescaa/wavemascot/pull/39)).
- [@Tharkis](https://github.com/Tharkis): a ideia da ilha lisa ([#44](https://github.com/Marescaa/wavemascot/issues/44)).

## Licença

[MIT](LICENSE). Os instaladores incluem o PyQt6 (GPL v3) e outras bibliotecas; veja [THIRD_PARTY.md](THIRD_PARTY.md).

<sub>O WaveMascot é um projeto não oficial: não é feito, endossado nem mantido pela Anthropic. O mascote, o ícone e os
sons são originais e gerados por código.</sub>

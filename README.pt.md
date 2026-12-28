<div align="center">

<img src="docs/logo.png" alt="Wave, o mascote do WaveMascot" width="104">

# WaveMascot

**A Dynamic Island para o Claude Code.**<br>
Todas as suas sessões numa pílula de vidro no topo da tela: quanto falta, Permitir ou Negar, e o aviso de que
terminou. Com um mascote em pixel art que vai atrás de você.

[![Latest release](https://img.shields.io/github/v/release/Marescaa/wavemascot?style=flat-square&label=release&color=d97757)](../../releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Marescaa/wavemascot/total?style=flat-square&color=4c8bf5)](../../releases)
![Windows | macOS | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-5b6470?style=flat-square)
[![License: MIT](https://img.shields.io/github/license/Marescaa/wavemascot?style=flat-square&color=5b6470)](LICENSE)

<a href="../../releases/latest/download/WaveMascot-Setup.exe"><img src="https://img.shields.io/badge/Baixar-Windows-0a66c2?style=for-the-badge" alt="Baixar para Windows"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg"><img src="https://img.shields.io/badge/Baixar-Mac%20(chip%20Apple)-1f1f1f?style=for-the-badge" alt="Baixar para Mac com chip Apple"></a>
<a href="../../releases/latest/download/WaveMascot-Mac-Intel.dmg"><img src="https://img.shields.io/badge/Baixar-Mac%20(Intel)-1f1f1f?style=for-the-badge" alt="Baixar para Mac com Intel"></a>

<sub>Grátis e open source · Windows 10/11, macOS 13+ e Linux · [English](README.md) · [Español](README.es.md) · **Português**</sub>

<br><br>

<img src="docs/capturas/pt/isla.gif" alt="A Dynamic Island: ela se estica com três sessões do Claude Code, pede permissão, recebe o clique em Permitir e avisa que terminou" width="800">

<br>

[Dynamic Island](#dynamic-island) · [Permissões](#permitir-ou-negar-pela-ilha) · [Avisos](#ela-avisa-quando-termina) ·
[O mascote](#o-mascote) · [Instalação](#instalação) · [Configurações](#configurações) · [Celular](#no-seu-celular) ·
[Galeria](docs/README.pt.md) · [Perguntas](#perguntas-frequentes) · [Mudanças](CHANGELOG.md)

</div>

> [!NOTE]
> **Novo:** responda permissões pela ilha, receba os avisos ali e arraste-a para qualquer borda de qualquer monitor.
> [Ver todas as mudanças →](CHANGELOG.md)

## Dynamic Island

Uma pequena pílula de vidro com **os olhos do seu mascote**: acordados enquanto o Claude trabalha, tranquilos
enquanto ele espera. Ao lado, quanto falta e quantas sessões estão abertas. Passe o mouse e ela se estica, como um
líquido.

<p align="center">
  <img src="docs/capturas/pt/isla-chica.png" alt="A ilha fechada: os olhos, o tempo que falta, as sessões e os agentes" width="760"><br>
  <b>Num relance</b><br>
  <sub>Quanto falta para a próxima sessão terminar, quantas sessões e subagentes estão rodando.</sub>
</p>

<p align="center">
  <img src="docs/capturas/pt/isla-abierta.png" alt="A ilha aberta: três sessões com barras de progresso e o uso" width="760"><br>
  <b>Cada sessão</b><br>
  <sub>Título, projeto, tokens, andamento da lista de tarefas, a ferramenta em uso e uma barra de progresso. Com um clique você vai para a janela dela.</sub>
</p>

Embaixo, seus tokens das últimas 5 horas e 7 dias. A engrenagem abre as configurações. No Windows o vidro desfoca de
verdade o que está atrás.

## Permitir ou negar pela ilha

Quando o Claude Code pede permissão, a pílula se estica em **Permitir** e **Negar**. Sem procurar o terminal.
A setinha mostra antes o comando inteiro, um passo por linha, para você ler o que está aprovando.

<p align="center">
  <img src="docs/capturas/pt/isla-permiso.png" alt="A ilha pedindo permissão para npm install, com os botões Negar e Permitir" width="760">
</p>

<p align="center">
  <img src="docs/capturas/pt/isla-comando.png" alt="O pedido aberto: a ferramenta, o projeto, o chat e o comando completo" width="760">
</p>

Você também pode responder pelo cartão do mascote ou [pelo celular](#no-seu-celular). Se a ilha não estiver na tela, o pedido vai para o mascote.

## Ela avisa quando termina

Terminou, precisa de você, erro ou limite de uso: a ilha cresce para duas linhas com o nome do chat, e um clique leva
ao terminal dele. Vem desligado: escolha **Dynamic Island** ou **Os dois** em **Configurações → Avisos**.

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

## O mascote

Este é o **Wave**. Quando o Claude termina, pede permissão ou fica sem uso, ele aparece pela borda da tela, diz de
qual chat e projeto se trata e vai embora sozinho. Divide o trabalho com a ilha ou faz sozinho: você escolhe.

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/capturas/pt/aviso-listo.gif" alt="Aviso de pronto" height="200"><br>
      <sub>Pronto, com um resumo de uma linha</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/capturas/pt/aviso-permiso.gif" alt="Aviso de permissão" height="200"><br>
      <sub>Permitir ou Negar no cartão</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/capturas/pt/aviso-limite.gif" alt="Aviso de limite de uso" height="200"><br>
      <sub>Limite de uso e erros da API</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/estilos.gif" alt="Cinco estilos (Clássico, Sakura, Ninja, Robô e Hambúrguer), cores, roupas ou sua própria imagem, e um modo companheira que mora na barra de tarefas ou no Dock." width="720">
  <br>
  <sub>Cinco estilos (Clássico, Sakura, Ninja, Robô e Hambúrguer), cores, roupas ou sua própria imagem, e um modo companheira que mora na barra de tarefas ou no Dock. <a href="docs/README.pt.md#estilos">Veja em movimento →</a></sub>
</p>

Além disso: avisos de várias sessões entram na fila, nada aparece sobre tela cheia nem se você está olhando o terminal,
o **Não perturbe** pode ter horário, há tema claro e escuro e sons próprios, e no Windows a atualização é com um clique.
Vale a primeira resposta (ilha, cartão ou celular).

## Instalação

Precisa do [Claude Code](https://docs.claude.com/en/docs/claude-code): a CLI, a extensão do editor ou o app de
desktop.

**Windows 10 / 11**

1. Baixe o [`WaveMascot-Setup.exe`](../../releases/latest/download/WaveMascot-Setup.exe).
2. Abra e clique em **Sim**. Não precisa de administrador nem de Python.

Se aparecer o SmartScreen, escolha **Mais informações → Executar assim mesmo**.

**macOS 13 ou mais recente**

1. Baixe o `.dmg` do seu Mac: [chip Apple](../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg) ·
   [Intel](../../releases/latest/download/WaveMascot-Mac-Intel.dmg).
2. Arraste o WaveMascot para Aplicativos e abra.

Na primeira vez o macOS pede confirmação porque o app não é notarizado: [veja como](docs/install.pt.md#mac).

**Linux (Wayland)**

Você precisa do Python 3.10 ou mais recente e do XWayland.

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

Funciona no GNOME, KDE Plasma, Sway, Hyprland e mais: [detalhes e limites](docs/install.pt.md#linux).

Pronto: na próxima vez que o Claude Code terminar, o Wave aparece. Não precisa reiniciar nada. O
[guia de instalação](docs/install.pt.md) explica como instalar pelo código-fonte, o que o instalador muda, como
desinstalar e os problemas frequentes.

## Configurações

Clique no **ícone do Wave** (ao lado do relógio no Windows, na barra de menus no Mac), na engrenagem da ilha, ou
digite **`/wavemascot`** no Claude Code. Tudo é salvo sozinho.

<p align="center">
  <img src="docs/capturas/pt/ajustes-4-isla.png" alt="Configurações da Dynamic Island com suas opções" width="820"><br>
  <b>Dynamic Island</b>
</p>

<p align="center">
  <img src="docs/capturas/pt/ajustes-5-uso.png" alt="Seção Uso: curva de tokens, modelos, sessões, tempo trabalhado, cache e projetos" width="820"><br>
  <b>Uso</b>
</p>

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/capturas/pt/ajustes-1-avisos.png" alt="Seção Avisos: a tabela de eventos com som e celular por evento"><br><b>Avisos</b></td>
    <td width="50%" align="center"><img src="docs/capturas/pt/ajustes-7-mascota.png" alt="Seção Aparência com os cinco estilos"><br><b>Aparência</b></td>
  </tr>
</table>

<details>
<summary><b>O que tem em cada seção</b></summary>

<br>

| Seção | O que você muda |
|---|---|
| **Não perturbe** | Silencia todos os avisos até você desligar |
| Avisos | Quem avisa (mascote, ilha ou os dois), volume, e por evento: tela, som e celular |
| Permissões | Aprovar pela ilha, pelo cartão do mascote ou pelo Telegram |
| Celular | Conectar o Telegram e quando mandar |
| Dynamic Island | Mostrar, risquinho, abrir com o mouse ou clique, olhos, tempo, sessões, uso e o vidro |
| Uso | Tokens de 5 horas a 6 meses: curva, modelos, projetos, tempo trabalhado e cache |
| Projetos | Seus repositórios: branches, worktrees e o que falta enviar |
| Aparência · Como aparece | Estilo, cor, roupas, tamanho, modo, canto e tempo na tela |
| Geral | Idioma, tema, abrir ao iniciar, atualizações |

Tudo fica em `~/.wavemascot/config.json`. Há mais telas na [galeria](docs/README.pt.md#configurações).

</details>

## No seu celular

Quando você não está no computador, o Wave escreve pelo Telegram a partir do
[@WaveNotificationBot](https://t.me/WaveNotificationBot), e os pedidos de permissão vêm com os botões **Permitir** e
**Negar**, que respondem ao Claude Code na hora. É grátis, como todo o WaveMascot.

<p align="center">
  <img src="docs/capturas/pt/portada.gif" alt="Wave pedindo permissão no computador, e o mesmo pedido aprovado pelo Telegram" width="720">
</p>

Abra **Celular** nas configurações, toque em **Conectar com o Telegram** e depois em **Iniciar** no bot. Não há nada
para criar nem colar. Por padrão ele só escreve se você não mexeu no mouse nem no teclado por alguns minutos.

## Privacidade

Tudo roda no seu computador. O resumo, a Dynamic Island e o Uso são lidos localmente dos transcripts que
o Claude Code já guarda no seu disco; são contas feitas com esses arquivos, não os limites oficiais da sua conta. O
WaveMascot só se conecta à internet para procurar no GitHub uma versão nova (no máximo uma vez por dia) e, se você
conectar, para mandar avisos ao Telegram. Dá para desligar as duas coisas.

<details>
<summary><b>Como funciona o Telegram</b></summary>

<br>

A chave do bot fica só num pequeno [Worker da Cloudflare](servidor/) que repassa cada mensagem sem guardá-la, e cada
instalação tem sua própria chave, que só pode escrever para o chat que vinculou. É enviado o que o aviso mostra
(mensagem, resumo, projeto, título do chat, comando a aprovar). Mande `/stop` ao bot ou toque em **Desconectar** para
parar.

</details>

## Perguntas frequentes

<details>
<summary><b>Como ele sabe o que o Claude Code está fazendo?</b></summary>

<br>

Pelos [hooks](https://docs.claude.com/en/docs/claude-code/hooks) do Claude Code. O instalador acrescenta algumas
linhas ao `~/.claude/settings.json` (com um backup antes, e sem mexer nas suas), e o Claude Code chama o Wave quando
termina, precisa de algo, um subagente termina ou chega a um limite. Ao desinstalar, só essas linhas são removidas. A
Dynamic Island também lê os transcripts das sessões em `~/.claude/projects`.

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

</details>

<details>
<summary><b>O Wave não apareceu</b></summary>

<br>

Veja `~/.wavemascot/mascota.log`: cada evento diz se avisou ou por que não (tela cheia, não perturbe, terminal em
foco, evento desligado…). Ícone do Wave → **Testar aviso** força um. Mais em
[problemas frequentes](docs/install.pt.md#problemas-frequentes).

</details>

## Contribuir

Perguntas e ideias vão para as [Discussions](../../discussions) e erros para as [Issues](../../issues/new/choose).
Pull requests são bem-vindos, em português, inglês ou espanhol: veja o [CONTRIBUTING.md](CONTRIBUTING.md). As imagens
do README são desenhadas pelo próprio app com [`tools/capturas.py`](tools/capturas.py), com sessões inventadas no
lugar das suas.

## Licença

[MIT](LICENSE). Os instaladores incluem o PyQt6 (GPL v3) e outras bibliotecas; veja [THIRD_PARTY.md](THIRD_PARTY.md).

<sub>O WaveMascot é um projeto não oficial: não é feito, endossado nem mantido pela Anthropic. O mascote, o ícone e os
sons são originais e gerados por código.</sub>

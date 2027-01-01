# Guia de instalação

[← Voltar ao README](../README.pt.md) · [English](install.md) · [Español](install.es.md) · **Português**

Você precisa do [Claude Code](https://docs.claude.com/en/docs/claude-code) (CLI, extensão ou app de desktop), do Codex ou
do Cursor, e do Windows 10 ou 11, do macOS 13 (Ventura) ou mais recente, ou do [Linux](#linux).

**Com o Codex** há mais um passo depois de instalar: abra o Codex, digite `/hooks` e aprove os do WaveMascot. Se você
instalar o Codex depois, clique em **Conectar** em **Configurações → Geral**.

**Com o CLI do Antigravity** (`agy`, não o IDE) não é preciso fazer mais nada: o instalador adiciona uma entrada a
`~/.gemini/config/hooks.json`. Se você o instalar depois, clique em **Conectar** no mesmo lugar. Deixe a Dynamic Island
ligada: é ela que percebe quando o `agy` espera a sua permissão. Os limites do seu plano vêm desligados, porque o
`agy` pergunta ao Google: ligue logo abaixo.

## Windows

### Opção A: instalador (recomendada, não precisa de Python)

1. **[Baixe o `WaveMascot-Setup.exe`](../../../releases/latest/download/WaveMascot-Setup.exe)** (sempre a última
   versão; também está em [Releases](../../../releases/latest)).
2. Abra e clique em **Sim**. Ele é instalado em `%LOCALAPPDATA%\Programs\WaveMascot`, sem permissões de
   administrador.
3. Pronto: na próxima vez que um chat terminar, a ilha avisa. Se o Claude Code já estava aberto, não precisa
   reiniciá-lo. Para usar em português, abra as configurações e escolha a bandeirinha.

> O Windows SmartScreen pode mostrar "O Windows protegeu o computador". Escolha **Mais informações → Executar assim
> mesmo**, ou use a opção B se preferir instalar pelo código-fonte. Você pode verificar o arquivo com o
> `SHA256SUMS.txt` do release.

### Opção B: pelo código-fonte (Python 3.10 ou mais recente)

1. Baixe o código: [ZIP](../../../archive/refs/heads/main.zip) (descompacte) ou
   `git clone https://github.com/Marescaa/wavemascot.git`.
2. Abra o PowerShell nessa pasta e execute:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\install.ps1
   ```

O `install.ps1` instala PyQt6 e Pillow só se estiverem faltando. Opções: `-Python <caminho do python.exe>`,
`-Destination <pasta>`, `-NoStartup` (sem ícone ao iniciar o Windows).

## Mac

### Opção A: o app (recomendada, não precisa de Python)

Você precisa do macOS 13 (Ventura) ou mais recente, em qualquer Mac.

1. **Baixe o arquivo do seu Mac.** Para saber qual: menu Apple → **Sobre Este Mac**.
   - Diz **Chip: Apple M1, M2, M3, M4…** → **[`WaveMascot-Mac-AppleSilicon.dmg`](../../../releases/latest/download/WaveMascot-Mac-AppleSilicon.dmg)**
   - Diz **Processador: Intel** → **[`WaveMascot-Mac-Intel.dmg`](../../../releases/latest/download/WaveMascot-Mac-Intel.dmg)**
2. **Abra o `.dmg`** (clique duas vezes em Downloads). Abre uma janela com o WaveMascot e a pasta Aplicativos:
   **arraste o WaveMascot para Aplicativos**. Depois você pode ejetar o disco WaveMascot na barra lateral do Finder.
3. **Abra o WaveMascot** em Aplicativos (ou pelo Spotlight: <kbd>⌘</kbd> <kbd>Espaço</kbd> e digite *WaveMascot*).
   Na primeira vez o macOS o bloqueia porque o app não é notarizado pela Apple (isso exige uma conta paga de
   desenvolvedor):
   - **macOS 15 (Sequoia) ou mais recente**: aparece *"A Apple não pôde verificar se o 'WaveMascot' está livre de
     malware…"*. Clique em **OK**, abra **Ajustes do Sistema → Privacidade e Segurança**, role até **Segurança** e
     clique em **Abrir Mesmo Assim** ao lado de *"O 'WaveMascot' foi bloqueado…"*. Confirme com **Abrir Mesmo Assim**
     e sua senha ou Touch ID.
   - **macOS 13 ou 14**: clique com o botão direito (ou <kbd>Control</kbd> + clique) no WaveMascot em Aplicativos →
     **Abrir**, e **Abrir** de novo.

   Só é preciso uma vez; as atualizações e os hooks não pedem de novo.
4. O WaveMascot pergunta **"Instalar o WaveMascot?"**: clique em **Sim**. Ele se conecta ao Claude Code e conta
   o que fez.
5. Pronto: o ícone do Wave aparece na **barra de menus** (no canto superior direito). Clique nele → **Testar aviso**
   para vê-lo. A partir de agora ele aparece sempre que o Claude Code termina ou precisa de algo, no terminal, no
   VS Code ou no app do Claude. Se o Claude Code já estava aberto, não precisa reiniciá-lo. Para usar em português,
   abra as configurações e escolha a bandeirinha.

Bom saber:

- **Não pede nenhuma permissão** (nem Acessibilidade, nem Gravação de Tela, nem notificações).
- Se você abri-lo direto do `.dmg` sem arrastar, ele se copia sozinho para Aplicativos.
- **Configurações**: ícone da barra de menus → **Abrir configurações**, `/wavemascot` no Claude Code, ou abrindo o
  WaveMascot de novo em Aplicativos.
- **Atualizar**: baixe o `.dmg` novo, arraste o WaveMascot para Aplicativos (**Substituir**) e abra-o uma vez.
- Na primeira vez o macOS mostra *"Itens em Segundo Plano Adicionados"*: é o ícone da barra de menus que abre ao
  iniciar a sessão. Dá para desligar nas configurações do WaveMascot ou em **Ajustes do Sistema → Geral → Itens de
  Início**.
- Para verificar o download: `shasum -a 256 ~/Downloads/WaveMascot-Mac-*.dmg` deve coincidir com o
  `SHA256SUMS.txt` do release.

### Opção B: pelo código-fonte (Python 3.10 ou mais recente)

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

O `install.sh` cria um ambiente Python próprio com PyQt6 e Pillow (o seu Python não é alterado). Opções:
`--python <caminho do python3>`, `--destination <pasta>`, `--no-startup` (sem ícone na barra de menus ao iniciar a
sessão).

## Linux

Em Intel e AMD funciona em distribuições de 64 bits de 2022 em diante (glibc 2.35: Ubuntu 22.04, Debian 12, Fedora 36,
Arch…). Em ARM, de 2024 em diante (glibc 2.39: Ubuntu 24.04, Debian 13, Fedora 40…).

### Opção A: o pacote (recomendada, não precisa de Python)

1. Baixe o arquivo do seu computador: **[`WaveMascot-Linux-x86_64.tar.gz`](../../../releases/latest/download/WaveMascot-Linux-x86_64.tar.gz)** (Intel ou
   AMD, quase todos os PCs) ou **[`WaveMascot-Linux-arm64.tar.gz`](../../../releases/latest/download/WaveMascot-Linux-arm64.tar.gz)** (ARM).
2. Na pasta onde você baixou:

   ```bash
   tar xzf WaveMascot-Linux-*.tar.gz
   ./WaveMascot/WaveMascot instalar
   ```

   Ele é instalado em `~/.local/share/WaveMascot`, sem `sudo`, e o que você descompactou pode ser apagado. Também dá para
   abrir o `WaveMascot` com dois cliques: ele pergunta antes de instalar.
3. Pronto: a ilha abre quando há um chat ativo. As configurações ficam no menu de aplicativos, em **WaveMascot**.

Para atualizar, faça o mesmo com o arquivo novo.

### Opção B: pelo código-fonte (Python 3.10 ou mais recente)

```bash
git clone https://github.com/Marescaa/wavemascot.git
cd wavemascot
./install.sh
```

Precisa do módulo `venv` do Python (no Debian e no Ubuntu, `sudo apt install python3-venv`) e das bibliotecas do Qt para
X11 (no Debian e no Ubuntu, `sudo apt install libxcb-cursor0`; o pacote da opção A já as traz).

### X11 e Wayland

A ilha precisa escolher seu lugar na tela e o Wayland não deixa as janelas fazerem isso, então ali ela roda pelo XWayland, que
quase todos os ambientes trazem. O Wayland também não deixa um app saber qual janela está em foco, nem trazer uma para a frente.
O WaveMascot resolve isso de um jeito em cada ambiente:

| Ambiente no Wayland | Como | Foco, tela cheia e "ir para esse chat" |
|---|---|:---:|
| **GNOME** 45 ou mais recente | uma extensão pequena que o instalador adiciona | ✓ |
| **KDE Plasma** | um script do KWin, carregado enquanto o ícone roda | ✓ |
| **Sway**, **Hyprland** | o próprio socket deles | ✓ |
| Outros (labwc, GNOME mais antigo…) | – | só com janelas do X11 |

No X11 (Xfce, por exemplo) tudo funciona, sem nada extra.

**No GNOME, saia da sessão e entre de novo depois de instalar**, para carregar a extensão. Ela só conta ao WaveMascot quais janelas
existem, qual está em foco e se está em tela cheia, e traz uma para a frente quando você clica num chat; nada sai do seu computador.
Para instalar sem ela: `./install.sh --no-extension`, ou `./WaveMascot/WaveMascot instalar --sin-extension`. Dá para desligá-la no
app Extensões, e ao desinstalar ela é apagada. As atualizações lembram que você não a quis: para adicioná-la
depois, desinstale e instale de novo.

O GNOME não mostra ícones ao lado do relógio sem outra extensão (AppIndicator, que o Ubuntu já traz): abra as configurações pelo
menu de aplicativos, pela engrenagem da ilha ou com `/wavemascot`.

## O que o instalador faz no seu computador

- **Copia o programa** para `%LOCALAPPDATA%\Programs\WaveMascot` (Windows) ou deixa o app em **Aplicativos** (Mac;
  se você abri-lo direto do `.dmg`, ele se copia para lá sozinho). No Linux, `~/.local/share/WaveMascot`.
- **Conecta o Wave ao Claude Code**: adiciona algumas linhas (os *hooks*) em `~/.claude/settings.json` para que o
  Claude Code o chame quando termina ou precisa de algo. Se você tem o Codex, faz o mesmo em
  `~/.codex/hooks.json`. O que você já tinha nesses arquivos não é alterado, e antes de mudá-los é salva uma cópia de
  segurança.
- **Cria o comando `/wavemascot`**, que abre as configurações pelo Claude Code.
- **Adiciona um pequeno complemento do Claude Code** em `~/.claude/skills/wavemascot-limits`: ele anota os limites do seu
  plano, que o Claude Code já tem, para a ilha mostrar. Não faz pedidos nem gasta tokens.
- **Coloca o ícone do Wave ao lado do relógio** (Windows, Linux) ou **na barra de menus** (Mac, como item de início)
  toda vez que você liga o computador.

Não pede permissões de administrador e, se você desinstalar, tudo volta a ficar como estava.

## Avisos de outro programa

Qualquer programa do seu computador pode fazer o Wave mostrar um aviso: rode o WaveMascot com `--estado` e passe um JSON
pelo stdin, em UTF-8. No Windows:

```powershell
'{"hook_event_name":"Stop","last_assistant_message":"Build finished","cwd":"/home/me/shop"}' |
  & "$env:LOCALAPPDATA\Programs\WaveMascot\WaveMascot.exe" --estado listo
```

| `--estado` | `hook_event_name` | O texto vai em |
|---|---|---|
| `listo` (pronto) | `Stop` | `last_assistant_message` |
| `permiso` (precisa de você) | `Notification` | `message` |
| `error` (erro) | `StopFailure` | `last_assistant_message`, e o tipo de erro em `error` |

Dois dados opcionais servem com os três: `session_title` (o nome do chat) e `cwd` (a pasta do projeto; só o nome dela
aparece). Suas configurações continuam valendo, como o Não perturbe. O que não está aqui pode mudar sem aviso.

## Desinstalação

- **Em qualquer sistema**: Configurações → Geral → **Desinstalar**, no final. Lá você também pode apagar suas configurações.
- **Windows, instalado com o `.exe`**: menu Iniciar → *WaveMascot* → **Desinstalar WaveMascot**.
- **Windows, instalado com o `install.ps1`** (ou de qualquer forma):

  ```powershell
  powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
  ```

- **Mac**: ícone do Wave na barra de menus → **Desinstalar WaveMascot…** (ou `./uninstall.sh`, de qualquer forma). Se
  você só arrastar o app para o Lixo, o Claude Code continua funcionando normalmente: os hooks não fazem nada enquanto
  o app não estiver lá.

- **Linux**: menu de aplicativos → botão direito em *WaveMascot* → **Desinstalar WaveMascot**, ou
  `~/.local/share/WaveMascot/WaveMascot desinstalar`. Pelo código-fonte: `./uninstall.sh`.

A desinstalação fecha o mascote, remove **só os hooks dele** de `~/.claude/settings.json` e `~/.codex/hooks.json` (com
backup antes; os seus ficam exatamente como estavam) e apaga o `/wavemascot`, o complemento dos limites, os atalhos e o programa. Suas configurações em
`~/.wavemascot` são mantidas; para apagá-las também: `uninstall.ps1 -DeleteSettings` ou
`uninstall.sh --delete-settings`.

## Problemas frequentes

- **Não aparece**: veja `~/.wavemascot/mascota.log`; cada evento diz se avisou ou por que não (tela cheia, não
  perturbe, terminal em foco, evento desligado...). Ícone do Wave → *Testar aviso* força um.
- **Os hooks não rodam**: confira no Claude Code com `/hooks` se os do mascote estão lá.
- **Permitir/Negar**: no app de desktop o diálogo próprio continua aparecendo; vale a primeira resposta.
- **Mac: "Não é possível abrir o WaveMascot" ou "A Apple não pôde verificar…"**: veja o passo 3 de
  [Instalação → Mac](#mac).
- **Mac: não vejo o ícone na barra de menus**: nos Macs com notch, os ícones que não cabem ficam escondidos; feche
  algum outro app da barra ou abra as configurações com `/wavemascot`. Se você o fechou, abra o WaveMascot em
  Aplicativos.
- **Mac: recebo dois avisos**: desligue as notificações do seu terminal ou do app do Claude em **Ajustes do Sistema →
  Notificações**, assim só o Wave avisa.
- **Codex: não chega nada**: abra o Codex, digite `/hooks` e aprove os do WaveMascot. **Configurações → Geral** diz se está
  conectado. O Codex não conta a outros apps os erros nem os limites de uso, então não há avisos disso.
- **Cursor: não chega nada**: ele só roda os hooks do Claude Code se **Include Third-Party Plugins, Skills, and Other Configs**
  estiver ligado nas configurações dele, em Agents (vem ligado).
- **Cursor: não pede permissão na ilha**: o Cursor não deixa outro app responder; permita ou negue nele.
- **Cursor no Windows, com um espaço no seu nome de usuário**: nesse caso o Cursor não consegue rodar os hooks do Claude Code,
  então os chats dele não aparecem.
- **Linux: a ilha não abre**: rode `~/.local/share/WaveMascot/WaveMascot bandeja` num terminal para ver o erro. No Wayland,
  veja se o XWayland está instalado (`echo $DISPLAY` precisa mostrar algo).
- **Linux: bordas serrilhadas**: seu ambiente não tem compositor, e sem ele não há transparência. Funciona igual.

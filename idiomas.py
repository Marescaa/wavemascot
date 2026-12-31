"""Textos de WaveMascot en inglés, español y portugués.

Las claves son los textos en español tal como están en el código: t("Abrir ajustes") devuelve la
traducción al idioma elegido con la banderita de los ajustes (por defecto, inglés). Los campos entre
llaves se completan con t("Hola {nombre}", nombre="Wave"). Agregar un idioma: sumarlo a IDIOMAS y una
traducción por texto (tests/test_idiomas.py avisa si falta alguna).
"""

from __future__ import annotations

IDIOMAS = {"en": "English", "es": "Español", "pt": "Português"}
POR_DEFECTO = "en"
_actual = POR_DEFECTO

def usar(idioma: str | None) -> None:
    global _actual
    _actual = idioma if idioma in IDIOMAS else POR_DEFECTO

def actual() -> str:
    return _actual

def t(texto: str, **datos) -> str:
    if _actual != "es":
        texto = TEXTOS.get(texto, {}).get(_actual, texto)
    return texto.format(**datos) if datos else texto

TEXTOS: dict[str, dict[str, str]] = {
    # --- ajustes por módulo (núcleo, Herramienta, Mascota) ---------------------------------
    "Avanzado": {"en": "Advanced", "pt": "Avançado"},
    "Dónde llegan": {"en": "Where they arrive", "pt": "Onde chegam"},
    "Las dos": {"en": "Both", "pt": "Os dois"},
    "En 0 no suena ningún aviso.": {"en": "At 0 no alert makes a sound.", "pt": "Em 0 nenhum aviso toca som."},
    "Permitir o denegar desde la isla": {"en": "Allow or deny from the island", "pt": "Permitir ou negar pela ilha"},
    "Seguir mis proyectos": {"en": "Follow my projects", "pt": "Acompanhar meus projetos"},
    "Mientras mirás esta sección, lee tus repos con tu git y cada cinco minutos les hace un git fetch para saber qué hay en GitHub. Apagado no hace ninguna de las dos cosas.": {"en": "While you're looking at this section, it reads your repos with your git and runs a git fetch on them every five minutes to see what's on GitHub. When off, it does neither.", "pt": "Enquanto você olha esta seção, ela lê seus repositórios com o seu git e faz um git fetch neles a cada cinco minutos para saber o que há no GitHub. Desligado, não faz nenhuma das duas coisas."},
    "Está apagado: no se leen tus repos ni se les hace git fetch.": {"en": "It's off: your repos aren't read and no git fetch is run on them.", "pt": "Está desligado: seus repositórios não são lidos nem recebem git fetch."},
    "Permitir o denegar desde su cartel": {"en": "Allow or deny from its card", "pt": "Permitir ou negar pelo cartão dele"},
    "Si la isla también aprueba permisos y está a la vista, el pedido va a la isla.": {"en": "If the island also approves permissions and is on screen, the request goes to the island.", "pt": "Se a ilha também aprova permissões e está à vista, o pedido vai para a ilha."},
    "En toda la app": {"en": "Across the app", "pt": "Em todo o app"},
    "Silencio en pantalla completa": {"en": "Quiet in full screen", "pt": "Silêncio em tela cheia"},
    "Juegos, videos y presentaciones: no salen avisos y la Dynamic Island se esconde. Una ventana maximizada no cuenta.": {"en": "Games, videos and presentations: no alerts show up and the Dynamic Island hides. A maximized window does not count.", "pt": "Jogos, vídeos e apresentações: não aparecem avisos e a Dynamic Island se esconde. Uma janela maximizada não conta."},
    "Cuántos minutos espera desde que se movió el último chat. Vuelve sola apenas uno se mueve. Con la barra hasta el final, no se esconde nunca.": {"en": "How many minutes it waits after the last chat activity. It comes back as soon as a chat moves. With the slider all the way, it never hides.", "pt": "Quantos minutos espera desde a última atividade de um chat. Volta sozinha assim que um se mexe. Com a barra até o fim, nunca se esconde."},
    "Nunca": {"en": "Never", "pt": "Nunca"},
    # --- ajustes: barra lateral, tabla de eventos, probador y sonidos nuevos -----------
    "Apariencia": {"en": "Appearance", "pt": "Aparência"},
    "Avisos": {"en": "Alerts", "pt": "Avisos"},
    "Cuenco": {"en": "Singing bowl", "pt": "Taça tibetana"},
    "Eventos": {"en": "Events", "pt": "Eventos"},
    "General": {"en": "General", "pt": "Geral"},
    "Reportar un bug": {"en": "Report a bug", "pt": "Reportar um bug"},
    "Tengo una idea": {"en": "I have an idea", "pt": "Tenho uma ideia"},
    "Abre un issue nuevo en GitHub": {"en": "Opens a new issue on GitHub", "pt": "Abre uma issue nova no GitHub"},
    "Abre la discusión de ideas en GitHub": {"en": "Opens the ideas discussion on GitHub", "pt": "Abre a discussão de ideias no GitHub"},
    "Idioma": {"en": "Language", "pt": "Idioma"},
    "Límite y Error se prenden y se apagan juntos en la pantalla.": {"en": "Limit and Error turn on and off together on screen.", "pt": "Limite e Erro ligam e desligam juntos na tela."},
    "Pantalla": {"en": "Screen", "pt": "Tela"},
    "Tocá un evento para verlo en la vista previa.": {"en": "Click an event to see it in the preview.", "pt": "Clique em um evento para vê-lo na pré-visualização."},
    # --- avisos de la mascota --------------------------------------------------------
    "¡Listo!": {"en": "Done!", "pt": "Pronto!"},
    "¡Listo! Terminé": {"en": "Done! All finished", "pt": "Pronto! Terminei"},
    "Necesito tu permiso": {"en": "I need your permission", "pt": "Preciso da sua permissão"},
    "Necesito permiso para usar {herramienta}": {"en": "I need permission to use {herramienta}",
                                                 "pt": "Preciso de permissão para usar {herramienta}"},
    "Tengo una pregunta para vos": {"en": "I have a question for you", "pt": "Tenho uma pergunta para você"},
    "Te estoy esperando": {"en": "I'm waiting for you", "pt": "Estou esperando você"},
    "Algo salió mal": {"en": "Something went wrong", "pt": "Algo deu errado"},
    "Pensando…": {"en": "Thinking…", "pt": "Pensando…"},
    "Terminó un subagente": {"en": "A subagent finished", "pt": "Um subagente terminou"},
    "Terminó el subagente {nombre}": {"en": "Subagent {nombre} finished", "pt": "O subagente {nombre} terminou"},
    "Llegué al límite de uso": {"en": "I hit the usage limit", "pt": "Cheguei ao limite de uso"},
    "Error de la API ({error})": {"en": "API error ({error})", "pt": "Erro da API ({error})"},
    "desconocido": {"en": "unknown", "pt": "desconhecido"},
    "¿Permitir {herramienta}?": {"en": "Allow {herramienta}?", "pt": "Permitir {herramienta}?"},
    "esta acción": {"en": "this action", "pt": "esta ação"},
    "Permitir": {"en": "Allow", "pt": "Permitir"},
    "Denegar": {"en": "Deny", "pt": "Negar"},
    "Ir a la terminal": {"en": "Go to terminal", "pt": "Ir ao terminal"},
    "Denegado": {"en": "Denied", "pt": "Negado"},
    "Zzz… se terminó el límite de uso": {"en": "Zzz… out of usage for now", "pt": "Zzz… o limite de uso acabou"},
    "¡Se renovaron tus tokens!": {"en": "Your tokens are back!", "pt": "Seus tokens voltaram!"},
    "Me despierto a las {hora}": {"en": "I'll wake up at {hora}", "pt": "Acordo às {hora}"},
    "Me despierto cuando me vuelvas a escribir": {"en": "I'll wake up when you write to me again",
                                                  "pt": "Acordo quando você me escrever de novo"},
    # menú de la compañera y del ícono junto al reloj
    "Abrir ajustes": {"en": "Open settings", "pt": "Abrir configurações"},
    "Volver a la esquina": {"en": "Back to the corner", "pt": "Voltar para o canto"},
    "Pasar a modo aviso": {"en": "Switch to notice mode", "pt": "Mudar para o modo aviso"},
    "Ocultar hasta el próximo aviso": {"en": "Hide until the next notice", "pt": "Ocultar até o próximo aviso"},
    "Probar aviso": {"en": "Test notice", "pt": "Testar aviso"},
    "Silenciar por 1 hora": {"en": "Mute for 1 hour", "pt": "Silenciar por 1 hora"},
    "Reactivar avisos ({estado})": {"en": "Turn notices back on ({estado})", "pt": "Reativar avisos ({estado})"},
    "Abrir al iniciar Windows": {"en": "Open when Windows starts", "pt": "Abrir ao iniciar o Windows"},
    "Abrir al iniciar sesión": {"en": "Open at login", "pt": "Abrir ao iniciar a sessão"},  # macOS
    "Desinstalar {nombre}…": {"en": "Uninstall {nombre}…", "pt": "Desinstalar {nombre}…"},
    "Salir": {"en": "Quit", "pt": "Sair"},
    "avisos activos": {"en": "notices on", "pt": "avisos ativos"},
    "silenciada hasta las {hora}": {"en": "muted until {hora}", "pt": "silenciada até as {hora}"},
    "Prueba desde el ícono": {"en": "Test from the tray icon", "pt": "Teste pelo ícone"},
    "Prueba desde ajustes": {"en": "Test from settings", "pt": "Teste pelas configurações"},

    # --- ventana de ajustes ----------------------------------------------------------
    "Ajustes de WaveMascot": {"en": "WaveMascot settings", "pt": "Configurações do WaveMascot"},
    "Minimizar": {"en": "Minimize", "pt": "Minimizar"},  # botones de la ventana (Windows)
    "Maximizar": {"en": "Maximize", "pt": "Maximizar"},
    "Restaurar": {"en": "Restore down", "pt": "Restaurar"},
    "Mascota": {"en": "Mascot", "pt": "Mascote"},
    "Vista previa": {"en": "Preview", "pt": "Pré-visualização"},
    "Los cambios se guardan solos": {"en": "Changes are saved automatically", "pt": "As alterações são salvas sozinhas"},
    "Guardando…": {"en": "Saving…", "pt": "Salvando…"},
    "✓ Guardado en {archivo}": {"en": "✓ Saved to {archivo}", "pt": "✓ Salvo em {archivo}"},
    "No se pudo guardar: {error}": {"en": "Couldn't save: {error}", "pt": "Não foi possível salvar: {error}"},
    "Restablecer valores": {"en": "Reset to defaults", "pt": "Restaurar padrões"},
    "Cerrar": {"en": "Close", "pt": "Fechar"},
    "Desinstalar": {"en": "Uninstall", "pt": "Desinstalar"},
    "Cancelar": {"en": "Cancel", "pt": "Cancelar"},
    "Sacar WaveMascot de esta computadora": {"en": "Remove WaveMascot from this computer",
                                             "pt": "Remover o WaveMascot deste computador"},
    "Borra la app, sus accesos y solo sus hooks. Los tuyos quedan como estaban.": {
        "en": "Deletes the app, its shortcuts and only its own hooks. Yours stay as they were.",
        "pt": "Apaga o app, os atalhos e só os hooks dele. Os seus ficam como estavam."},
    "¿Desinstalar WaveMascot?": {"en": "Uninstall WaveMascot?", "pt": "Desinstalar o WaveMascot?"},
    "Se borran la app, sus accesos, /wavemascot y solo sus hooks de Claude Code, Codex y Antigravity. Antes de tocar esos "
    "archivos se guarda una copia al lado (.bak).": {
        "en": "This deletes the app, its shortcuts, /wavemascot and only its own hooks from Claude Code, Codex and Antigravity. "
              "Before changing those files, a copy is saved next to them (.bak).",
        "pt": "Isso apaga o app, os atalhos, /wavemascot e só os hooks dele no Claude Code, no Codex e no Antigravity. Antes de "
              "mexer nesses arquivos, uma cópia é salva ao lado (.bak)."},
    "Borrar también mis ajustes y estadísticas (~/.wavemascot)": {
        "en": "Also delete my settings and stats (~/.wavemascot)",
        "pt": "Apagar também minhas configurações e estatísticas (~/.wavemascot)"},
    "Restablecer": {"en": "Reset", "pt": "Restaurar"},
    # estados (vista previa y sonidos)
    "Listo": {"en": "Done", "pt": "Pronto"},
    "Permiso": {"en": "Permission", "pt": "Permissão"},
    "Pensando": {"en": "Thinking", "pt": "Pensando"},
    "Subagente": {"en": "Subagent", "pt": "Subagente"},
    "Límite": {"en": "Limit", "pt": "Limite"},
    "Renovado": {"en": "Renewed", "pt": "Renovado"},
    "Error": {"en": "Error", "pt": "Erro"},
    # pestaña Notificación
    "Esquina de la pantalla": {"en": "Screen corner", "pt": "Canto da tela"},
    "Arriba a la derecha": {"en": "Top right", "pt": "Superior direito"},
    "Arriba a la izquierda": {"en": "Top left", "pt": "Superior esquerdo"},
    "Abajo a la derecha": {"en": "Bottom right", "pt": "Inferior direito"},
    "Abajo a la izquierda": {"en": "Bottom left", "pt": "Inferior esquerdo"},
    "Duración en pantalla": {"en": "Time on screen", "pt": "Tempo na tela"},
    "Título del chat": {"en": "Chat title", "pt": "Título do chat"},
    "Probar aviso «{estado}»": {"en": "Test “{estado}” notice", "pt": "Testar aviso “{estado}”"},
    "Muestra el aviso real en tu pantalla, con lo guardado.": {
        "en": "Shows the real notice on your screen, with what's saved.",
        "pt": "Mostra o aviso real na sua tela, com o que está salvo."},
    # textos de ejemplo de la vista previa
    "Necesito permiso para usar Bash": {"en": "I need permission to use Bash", "pt": "Preciso de permissão para usar Bash"},
    "Error de la API": {"en": "API error", "pt": "Erro da API"},
    "Terminó el subagente Explore": {"en": "Subagent Explore finished", "pt": "O subagente Explore terminou"},
    "mi-proyecto": {"en": "my-project", "pt": "meu-projeto"},
    "Agregué la validación y los tests pasan.": {"en": "I added the validation and the tests pass.",
                                                 "pt": "Adicionei a validação e os testes passam."},
    "npm install --save-dev vitest": {"en": "npm install --save-dev vitest", "pt": "npm install --save-dev vitest"},
    "Arreglá el bug del login": {"en": "Fix the login bug", "pt": "Corrija o bug do login"},
    "Encontré 3 archivos que usan el hook.": {"en": "I found 3 files that use the hook.",
                                              "pt": "Encontrei 3 arquivos que usam o hook."},
    "Claude usage limit reached. Your limit will reset at 3pm.": {
        "en": "Claude usage limit reached. Your limit will reset at 3pm.",
        "pt": "Claude usage limit reached. Your limit will reset at 3pm."},
    "API Error: 500 Internal server error": {"en": "API Error: 500 Internal server error",
                                             "pt": "API Error: 500 Internal server error"},
    # pestaña Comportamiento
    "Modo": {"en": "Mode", "pt": "Modo"},
    "Aviso": {"en": "Notice", "pt": "Aviso"},
    "Compañera": {"en": "Companion", "pt": "Companheira"},
    "Quién avisa": {"en": "Who alerts you", "pt": "Quem avisa"},
    "Aviso: aparece desde el borde y se va sola. Compañera: vive sobre la barra de tareas (arrastrala a donde "
    "quieras), crece para avisarte y se duerme si se termina el límite de uso.": {
        "en": "Notice: slides in from the edge and leaves on its own. Companion: lives on the taskbar (drag it "
              "wherever you like), grows to let you know and falls asleep when you run out of usage.",
        "pt": "Aviso: aparece pela borda e vai embora sozinha. Companheira: vive sobre a barra de tarefas (arraste "
              "para onde quiser), cresce para avisar e dorme quando o limite de uso acaba."},
    "Aviso: aparece desde el borde y se va sola. Compañera: vive sobre el Dock (arrastrala a donde quieras), "
    "crece para avisarte y se duerme si se termina el límite de uso.": {
        "en": "Notice: slides in from the edge and leaves on its own. Companion: lives on the Dock (drag it "
              "wherever you like), grows to let you know and falls asleep when you run out of usage.",
        "pt": "Aviso: aparece pela borda e vai embora sozinha. Companheira: vive sobre o Dock (arraste para onde "
              "quiser), cresce para avisar e dorme quando o limite de uso acaba."},
    "No molestar": {"en": "Do not disturb", "pt": "Não perturbe"},
    "Silenciar entre": {"en": "Mute between", "pt": "Silenciar entre"},
    "y": {"en": "and", "pt": "e"},
    "Escribí la hora o cambiala con la ruedita del mouse o las flechas": {
        "en": "Type the time or change it with the mouse wheel or the arrow keys",
        "pt": "Digite a hora ou mude com a rodinha do mouse ou as setas"},
    "No avisar si la terminal o el editor de Claude ya tiene el foco": {
        "en": "Don't notify if Claude's terminal or editor already has focus",
        "pt": "Não avisar se o terminal ou o editor do Claude já estiver em foco"},
    "Avisar «terminó» solo si la tarea duró más de": {"en": "Only notify “done” if the task took longer than",
                                                      "pt": "Só avisar “terminou” se a tarefa durou mais de"},
    "Siempre": {"en": "Always", "pt": "Sempre"},
    # pestaña Sonido y estilo
    "Sonido": {"en": "Sound", "pt": "Som"},
    "Volumen": {"en": "Volume", "pt": "Volume"},
    "Sin sonido": {"en": "No sound", "pt": "Sem som"},
    "Escuchar": {"en": "Listen", "pt": "Ouvir"},
    "Brillo": {"en": "Shine", "pt": "Brilho"},
    "Llamado": {"en": "Call", "pt": "Chamado"},
    "Toque": {"en": "Tap", "pt": "Toque"},
    "Pausa": {"en": "Pause", "pt": "Pausa"},
    "Descenso": {"en": "Descent", "pt": "Descida"},
    "Amanecer": {"en": "Sunrise", "pt": "Amanhecer"},
    "Madera": {"en": "Wood", "pt": "Madeira"},
    "Acorde abierto": {"en": "Open chord", "pt": "Acorde aberto"},
    "Destello": {"en": "Glint", "pt": "Lampejo"},
    "Burbuja": {"en": "Bubble", "pt": "Bolha"},
    "Blip": {"en": "Blip", "pt": "Blip"},
    "Eco": {"en": "Echo", "pt": "Eco"},
    "Campanita": {"en": "Little bell", "pt": "Sininho"},
    "Tema": {"en": "Theme", "pt": "Tema"},
    "Oscuro": {"en": "Dark", "pt": "Escuro"},
    "Claro": {"en": "Light", "pt": "Claro"},
    "Acento": {"en": "Accent", "pt": "Destaque"},
    "El cartel del aviso y esta ventana. Acento pinta el cartel con el color de cada estado.": {
        "en": "The notice and this window. Accent paints the notice with each state's color.",
        "pt": "O aviso e esta janela. Destaque pinta o aviso com a cor de cada estado."},
    "Ícono junto al reloj": {"en": "Tray icon", "pt": "Ícone ao lado do relógio"},
    "Ícono en la barra de menús": {"en": "Menu bar icon", "pt": "Ícone na barra de menus"},
    "No se pudo crear el acceso directo de inicio": {"en": "Couldn't create the startup shortcut",
                                                     "pt": "Não foi possível criar o atalho de inicialização"},
    # pestaña Mascota
    "Color": {"en": "Color", "pt": "Cor"},
    "Terracota": {"en": "Terracotta", "pt": "Terracota"},
    "Menta": {"en": "Mint", "pt": "Menta"},
    "Lavanda": {"en": "Lavender", "pt": "Lavanda"},
    "Naranja": {"en": "Orange", "pt": "Laranja"},
    "Rosa": {"en": "Pink", "pt": "Rosa"},
    "Celeste": {"en": "Sky blue", "pt": "Azul-celeste"},
    "Amarillo": {"en": "Yellow", "pt": "Amarelo"},
    "Grafito": {"en": "Graphite", "pt": "Grafite"},
    "Sombra": {"en": "Shadow", "pt": "Sombra"},
    "Acero": {"en": "Steel", "pt": "Aço"},
    "Carmesí": {"en": "Crimson", "pt": "Carmesim"},
    "Bosque": {"en": "Forest", "pt": "Floresta"},
    "Noche": {"en": "Night", "pt": "Noite"},
    "Clásico": {"en": "Classic", "pt": "Clássico"},
    "Sakura": {"en": "Sakura", "pt": "Sakura"},
    "Ninja": {"en": "Ninja", "pt": "Ninja"},
    "Robot": {"en": "Robot", "pt": "Robô"},
    "Hamburguesa": {"en": "Burger", "pt": "Hambúrguer"},
    "Piel": {"en": "Skin", "pt": "Pele"},
    "Clara": {"en": "Light", "pt": "Clara"},
    "Trigueña": {"en": "Tan", "pt": "Morena clara"},
    "Morena": {"en": "Brown", "pt": "Morena"},
    "Oscura": {"en": "Dark", "pt": "Escura"},
    "Tamaño": {"en": "Size", "pt": "Tamanho"},
    "Chica": {"en": "Small", "pt": "Pequena"},
    "Mediana": {"en": "Medium", "pt": "Média"},
    "Grande": {"en": "Large", "pt": "Grande"},
    "Enorme": {"en": "Huge", "pt": "Enorme"},
    # pestaña Vestuario
    "Cabeza": {"en": "Head", "pt": "Cabeça"},
    "Ropa": {"en": "Clothes", "pt": "Roupa"},
    "Accesorio": {"en": "Accessory", "pt": "Acessório"},
    "Chispa": {"en": "Sparkle", "pt": "Brilho"},
    "Brote": {"en": "Sprout", "pt": "Broto"},
    "Luna": {"en": "Moon", "pt": "Lua"},
    "Orejas": {"en": "Ears", "pt": "Orelhas"},
    "Gorro": {"en": "Beanie", "pt": "Gorro"},
    "Galera": {"en": "Top hat", "pt": "Cartola"},
    "Corona": {"en": "Crown", "pt": "Coroa"},
    "Gorra": {"en": "Cap", "pt": "Boné"},
    "Nada": {"en": "None", "pt": "Nada"},
    "Remera": {"en": "T-shirt", "pt": "Camiseta"},
    "Bufanda": {"en": "Scarf", "pt": "Cachecol"},
    "Moño": {"en": "Bow tie", "pt": "Gravata-borboleta"},
    "Corbata": {"en": "Tie", "pt": "Gravata"},
    "Capa": {"en": "Cape", "pt": "Capa"},
    "Anteojos": {"en": "Glasses", "pt": "Óculos"},
    "Lentes de sol": {"en": "Sunglasses", "pt": "Óculos de sol"},
    "Auriculares": {"en": "Headphones", "pt": "Fones"},
    "Flor": {"en": "Flower", "pt": "Flor"},

    # --- instalador ------------------------------------------------------------------
    "Abre los ajustes de {nombre}": {"en": "Opens the {nombre} settings", "pt": "Abre as configurações do {nombre}"},
    "Ajustes de {nombre}": {"en": "{nombre} settings", "pt": "Configurações do {nombre}"},
    "Desinstalar {nombre}": {"en": "Uninstall {nombre}", "pt": "Desinstalar {nombre}"},
    "{nombre} (ícono junto al reloj)": {"en": "{nombre} (tray icon)", "pt": "{nombre} (ícone ao lado do relógio)"},
    "{nombre} {version} ({tipo}) en {destino}": {"en": "{nombre} {version} ({tipo}) in {destino}",
                                                 "pt": "{nombre} {version} ({tipo}) em {destino}"},
    "ejecutable": {"en": "executable", "pt": "executável"},
    "código fuente": {"en": "source code", "pt": "código-fonte"},
    "hooks agregados a {ruta} (backup: {copia})": {"en": "hooks added to {ruta} (backup: {copia})",
                                                   "pt": "hooks adicionados a {ruta} (backup: {copia})"},
    "hooks agregados a {ruta} (archivo nuevo)": {"en": "hooks added to {ruta} (new file)",
                                                 "pt": "hooks adicionados a {ruta} (arquivo novo)"},
    "reemplazados los hooks de una versión anterior de la mascota ({eventos}); vuelven a su lugar si "
    "desinstalás": {
        "en": "replaced the hooks from an earlier version of the mascot ({eventos}); they come back if you uninstall",
        "pt": "substituídos os hooks de uma versão anterior do mascote ({eventos}); eles voltam se você desinstalar"},
    "comando /wavemascot: {ruta}": {"en": "/wavemascot command: {ruta}", "pt": "comando /wavemascot: {ruta}"},
    "ya existe un /wavemascot tuyo en {ruta}: no lo toco": {
        "en": "you already have your own /wavemascot in {ruta}: leaving it alone",
        "pt": "você já tem um /wavemascot seu em {ruta}: não vou mexer nele"},
    "ícono en la barra de menús al iniciar sesión": {"en": "menu bar icon at login",
                                                     "pt": "ícone na barra de menus ao iniciar a sessão"},
    "ícono junto al reloj al iniciar Windows": {"en": "tray icon when Windows starts",
                                                "pt": "ícone ao lado do relógio ao iniciar o Windows"},
    "accesos en el menú Inicio: {carpeta}": {"en": "Start menu shortcuts: {carpeta}",
                                             "pt": "atalhos no menu Iniciar: {carpeta}"},
    "acceso directo en el escritorio: {ruta}": {"en": "desktop shortcut: {ruta}",
                                                "pt": "atalho na área de trabalho: {ruta}"},
    "desinstalando {nombre} de {destino}": {"en": "uninstalling {nombre} from {destino}",
                                            "pt": "desinstalando {nombre} de {destino}"},
    "{ruta} borrado (lo había creado el instalador; backup: {copia})": {
        "en": "{ruta} deleted (the installer had created it; backup: {copia})",
        "pt": "{ruta} apagado (o instalador o tinha criado; backup: {copia})"},
    "hooks de la mascota quitados de {ruta} (backup: {copia})": {
        "en": "mascot hooks removed from {ruta} (backup: {copia})",
        "pt": "hooks do mascote removidos de {ruta} (backup: {copia})"},
    "ya existe una carpeta tuya en {ruta}: no la toco": {
        "en": "you already have your own folder in {ruta}: leaving it alone",
        "pt": "você já tem uma pasta sua em {ruta}: não vou mexer nela"},
    "límites del plan de Claude en la isla (desde la próxima sesión)": {
        "en": "your Claude plan's limits on the island (from the next session)",
        "pt": "limites do plano do Claude na ilha (a partir da próxima sessão)"},
    "no se pudieron conectar los límites del plan: {error}": {
        "en": "couldn't connect your plan's limits: {error}", "pt": "não foi possível conectar os limites do plano: {error}"},
    "no se pudo quitar el complemento de los límites: {error}": {
        "en": "couldn't remove the limits plugin: {error}", "pt": "não foi possível remover o complemento dos limites: {error}"},
    "comando /wavemascot borrado": {"en": "/wavemascot command deleted", "pt": "comando /wavemascot apagado"},
    "repuesto el acceso directo que había antes: {nombre}": {"en": "restored the shortcut that was there before: {nombre}",
                                                             "pt": "restaurado o atalho que existia antes: {nombre}"},
    "accesos directos borrados": {"en": "shortcuts deleted", "pt": "atalhos apagados"},
    "acceso de inicio borrado": {"en": "login item removed", "pt": "item de início removido"},
    "configuración borrada (~/.wavemascot)": {"en": "settings deleted (~/.wavemascot)",
                                              "pt": "configurações apagadas (~/.wavemascot)"},
    "tu configuración queda en ~/.wavemascot (borrala a mano si no la querés)": {
        "en": "your settings stay in ~/.wavemascot (delete it by hand if you don't want them)",
        "pt": "suas configurações ficam em ~/.wavemascot (apague manualmente se não quiser)"},
    "la carpeta {destino} no la creó el instalador: no la borro": {
        "en": "the installer didn't create {destino}: not deleting it",
        "pt": "a pasta {destino} não foi criada pelo instalador: não vou apagá-la"},
    "la carpeta {destino} se borra en unos segundos": {"en": "{destino} will be deleted in a few seconds",
                                                       "pt": "a pasta {destino} será apagada em alguns segundos"},
    "carpeta {destino} borrada": {"en": "{destino} deleted", "pt": "pasta {destino} apagada"},
    "No pude reemplazar {destino} ({error}). Arrastrá {nombre} a Aplicaciones desde el Finder y abrila desde "
    "ahí.": {
        "en": "Couldn't replace {destino} ({error}). Drag {nombre} to Applications in the Finder and open it from "
              "there.",
        "pt": "Não foi possível substituir {destino} ({error}). Arraste o {nombre} para Aplicativos no Finder e "
              "abra-o de lá."},
    "desde el código fuente se instala con install.sh": {"en": "from source, install it with install.sh",
                                                         "pt": "a partir do código-fonte, instale com install.sh"},
    "Sí": {"en": "Yes", "pt": "Sim"},
    "No": {"en": "No", "pt": "Não"},
    "al instalador le falta app.zip (se arma con build.ps1)": {
        "en": "the installer is missing app.zip (it's built with build.ps1)",
        "pt": "falta o app.zip no instalador (ele é gerado com build.ps1)"},
    "{ruta} no es JSON válido ({error}); no lo modifico. Arreglalo y volvé a probar.": {
        "en": "{ruta} is not valid JSON ({error}); not changing it. Fix it and try again.",
        "pt": "{ruta} não é um JSON válido ({error}); não vou alterá-lo. Corrija e tente de novo."},
    "{ruta} no tiene el formato esperado (un objeto JSON); no lo modifico.": {
        "en": "{ruta} doesn't have the expected format (a JSON object); not changing it.",
        "pt": "{ruta} não tem o formato esperado (um objeto JSON); não vou alterá-lo."},
    "¿Desinstalar {nombre}?\n\nSe quitan solo sus hooks de ~/.claude/settings.json (con backup); los tuyos "
    "quedan como estaban.": {
        "en": "Uninstall {nombre}?\n\nOnly its hooks are removed from ~/.claude/settings.json (with a backup); "
              "yours stay as they were.",
        "pt": "Desinstalar o {nombre}?\n\nSó os hooks dele são removidos de ~/.claude/settings.json (com backup); "
              "os seus ficam como estavam."},
    "¿Instalar {nombre} {version}?\n\nSe instala en {destino} y se agregan sus hooks a ~/.claude/settings.json "
    "sin tocar los que ya tengas (antes se guarda un backup).": {
        "en": "Install {nombre} {version}?\n\nIt goes into {destino} and its hooks are added to "
              "~/.claude/settings.json without touching the ones you already have (a backup is saved first).",
        "pt": "Instalar o {nombre} {version}?\n\nEle é instalado em {destino} e os hooks dele são adicionados a "
              "~/.claude/settings.json sem mexer nos que você já tem (antes é salvo um backup)."},
    "No se pudo completar:\n\n{error}": {"en": "Couldn't finish:\n\n{error}", "pt": "Não foi possível concluir:\n\n{error}"},
    "Listo.": {"en": "Done.", "pt": "Pronto."},
    # --- versiones nuevas (actualizacion.py) -----------------------------------------------
    "¡Hay una versión nueva de WaveMascot!": {"en": "There's a new version of WaveMascot!",
                                              "pt": "Tem uma versão nova do WaveMascot!"},
    "Versión {version}": {"en": "Version {version}", "pt": "Versão {version}"},
    "Tenés la {version}": {"en": "You have {version}", "pt": "Você tem a {version}"},
    "Actualizar": {"en": "Update", "pt": "Atualizar"},
    "Ahora no": {"en": "Not now", "pt": "Agora não"},
    "Hay una versión nueva": {"en": "A new version is available", "pt": "Tem uma versão nova"},
    "⬆ Actualizar a la versión {version}…": {"en": "⬆ Update to version {version}…",
                                             "pt": "⬆ Atualizar para a versão {version}…"},
    "Actualizar ahora": {"en": "Update now", "pt": "Atualizar agora"},
    "Descargar": {"en": "Download", "pt": "Baixar"},
    "Ver novedades": {"en": "What's new", "pt": "Ver novidades"},
    "Hay una versión nueva: {version}": {"en": "A new version is out: {version}", "pt": "Tem uma versão nova: {version}"},
    "Tenés la {version}. Mirá qué trae en «Ver novedades».": {
        "en": "You have {version}. See what's in it under \u201cWhat's new\u201d.",
        "pt": "Você tem a {version}. Veja o que ela traz em \u201cVer novidades\u201d."},
    "Buscando la versión nueva…": {"en": "Looking for the new version…", "pt": "Procurando a versão nova…"},
    "Bajando la versión {version}…": {"en": "Downloading version {version}…", "pt": "Baixando a versão {version}…"},
    "{porcentaje} % · cuando termine, WaveMascot se cierra y vuelve a abrir sola.": {
        "en": "{porcentaje} % · when it's done, WaveMascot closes and reopens on its own.",
        "pt": "{porcentaje} % · quando terminar, o WaveMascot fecha e abre de novo sozinho."},
    "Instalando la versión {version}…": {"en": "Installing version {version}…", "pt": "Instalando a versão {version}…"},
    "WaveMascot se cierra y vuelve a abrir sola en unos segundos.": {
        "en": "WaveMascot will close and reopen on its own in a few seconds.",
        "pt": "O WaveMascot vai fechar e abrir de novo sozinho em alguns segundos."},
    "No se pudo actualizar": {"en": "Couldn't update", "pt": "Não foi possível atualizar"},
    "{error}. Probá de nuevo o bajala desde «Ver novedades».": {
        "en": "{error}. Try again or download it from \u201cWhat's new\u201d.",
        "pt": "{error}. Tente de novo ou baixe em \u201cVer novidades\u201d."},
    "Actualizaciones": {"en": "Updates", "pt": "Atualizações"},
    "Avisarme cuando haya una versión nueva": {"en": "Tell me when there's a new version",
                                               "pt": "Me avisar quando houver uma versão nova"},
    "Buscar ahora": {"en": "Check now", "pt": "Procurar agora"},
    "Buscando…": {"en": "Checking…", "pt": "Procurando…"},
    "Tenés la versión {version}.": {"en": "You have version {version}.", "pt": "Você tem a versão {version}."},
    "Tenés la versión {version}: es la última.": {"en": "You have version {version}: it's the latest.",
                                                   "pt": "Você tem a versão {version}: é a mais recente."},
    "Tenés la {actual}; hay una nueva: {version}.": {"en": "You have {actual}; a new one is out: {version}.",
                                                     "pt": "Você tem a {actual}; tem uma nova: {version}."},
    "Tenés la versión {version}. No pude buscar si hay una nueva ({error}).": {
        "en": "You have version {version}. Couldn't check for a new one ({error}).",
        "pt": "Você tem a versão {version}. Não consegui procurar uma nova ({error})."},
    # --- permisos -----------------------------------------------------------------------------
    # Uso (paneles.py)
    "Analizando…": {
        "en": "Analyzing…",
        "pt": "Analisando…"},
    "Hoy": {
        "en": "Today",
        "pt": "Hoje"},
    "Todavía no hay datos": {
        "en": "No data yet",
        "pt": "Ainda não há dados"},
    "Uso": {
        "en": "Usage",
        "pt": "Uso"},
    "ahora": {
        "en": "now",
        "pt": "agora"},
    "Últimas 5 horas": {
        "en": "Last 5 hours",
        "pt": "Últimas 5 horas"},
    "Últimos 7 días": {
        "en": "Last 7 days",
        "pt": "Últimos 7 dias"},
    "1 mes": {"en": "1 month", "pt": "1 mês"},
    "5 h": {"en": "5 h", "pt": "5 h"},
    "Sesión": {"en": "Session", "pt": "Sessão"},
    "Semana": {"en": "Week", "pt": "Semana"},
    "Sesión actual": {"en": "Current session", "pt": "Sessão atual"},
    "Límite semanal": {"en": "Weekly limit", "pt": "Limite semanal"},
    "Se renueva en {falta}": {"en": "Resets in {falta}", "pt": "Renova em {falta}"},
    "6 meses": {"en": "6 months", "pt": "6 meses"},
    "7 días": {"en": "7 days", "pt": "7 dias"},
    "Claude trabajando": {"en": "Claude working", "pt": "Claude trabalhando"},
    "Desde la caché": {"en": "From cache", "pt": "Do cache"},
    "En vivo": {"en": "Live", "pt": "Ao vivo"},
    "Modelos": {"en": "Models", "pt": "Modelos"},
    "Proyectos": {"en": "Projects", "pt": "Projetos"},
    "Sesiones": {"en": "Sessions", "pt": "Sessões"},
    "contra ayer a esta hora": {"en": "vs yesterday at this time", "pt": "contra ontem a esta hora"},
    "{entrada} de entrada · {salida} de salida": {"en": "{entrada} input · {salida} output",
                                                  "pt": "{entrada} de entrada · {salida} de saída"},
    "Otros": {"en": "Other", "pt": "Outros"},
    "contra el lapso anterior": {"en": "vs the previous period", "pt": "contra o período anterior"},
    "Últimos 30 días": {"en": "Last 30 days", "pt": "Últimos 30 dias"},
    "Últimos 6 meses": {"en": "Last 6 months", "pt": "Últimos 6 meses"},
    # Dynamic Island (ajustes)
    'Al hacer clic': {
        "en": 'On click',
        "pt": 'Ao clicar'},
    'Al pasar el mouse': {
        "en": 'On hover',
        "pt": 'Ao passar o mouse'},
    'Cantidad de sesiones': {
        "en": 'Number of sessions',
        "pt": 'Quantidade de sessões'},
    'Cuánto tapa el vidrio': {
        "en": 'How much the glass covers',
        "pt": 'Quanto o vidro cobre'},
    'Desenfocar lo de atrás': {
        "en": 'Blur what is behind',
        "pt": 'Desfocar o que está atrás'},
    'Despiertos si Claude trabaja, tranquilos si espera y cerrados si no hay sesiones. Apagado, queda un punto de color.': {
        "en": 'Awake while Claude works, calm while it waits and closed when there are no sessions. Off, a colored dot is shown instead.',
        "pt": 'Acordados quando o Claude trabalha, tranquilos quando espera e fechados se não há sessões. Desligado, fica um ponto colorido.'},
    'Dynamic Island': {
        "en": 'Dynamic Island',
        "pt": 'Dynamic Island'},
    'En Windows. Apagado, el vidrio es casi opaco para que el texto de atrás no se mezcle.': {
        "en": 'On Windows. Off, the glass is almost opaque so the text behind does not blend in.',
        "pt": 'No Windows. Desligado, o vidro fica quase opaco para o texto de trás não se misturar.'},
    'Esconderla si no hay ningún chat activo': {
        "en": 'Hide it when no chat is active',
        "pt": 'Escondê-la se nenhum chat estiver ativo'},
    'Achicarla a una rayita si no hay nada que mirar': {
        "en": 'Shrink it to a thin line when there is nothing to see',
        "pt": 'Encolhê-la a um risquinho quando não há nada para ver'},
    'Se despliega al pasarle el mouse o cuando Claude pide permiso o termina, y vuelve a ser rayita sola.': {
        "en": 'It unfolds when you hover over it or when Claude asks for permission or finishes, and shrinks back on its own.',
        "pt": 'Abre ao passar o mouse ou quando o Claude pede permissão ou termina, e volta a ser risquinho sozinha.'},
    'Los ojos de tu mascota': {
        "en": "Your mascot's eyes",
        "pt": 'Os olhos do seu mascote'},
    'Mostrar la Dynamic Island': {
        "en": 'Show the Dynamic Island',
        "pt": 'Mostrar a Dynamic Island'},
    'Se estira': {
        "en": 'Expands',
        "pt": 'Se estica'},
    'Mientras trabaja': {
        "en": 'While working',
        "pt": 'Enquanto trabalha'},
    'Cuánto le falta para terminar, más o menos.': {
        "en": 'Roughly how long until it finishes.',
        "pt": 'Quanto falta para terminar, mais ou menos.'},
    'Hace cuánto que está con tu pedido.': {
        "en": 'How long it has been on your request.',
        "pt": 'Há quanto tempo está no seu pedido.'},
    'Cuántas terminó de su lista. Si no armó una, el tiempo que lleva.': {
        "en": 'How many it finished from its list. If it has no list, the time so far.',
        "pt": 'Quantas terminou da lista. Se não fez uma, o tempo até agora.'},
    'Qué está usando en ese momento, como Edit o Bash.': {
        "en": 'What it is using right now, like Edit or Bash.',
        "pt": 'O que está usando no momento, como Edit ou Bash.'},
    'Cuántos gastó en tu pedido.': {
        "en": 'How many it spent on your request.',
        "pt": 'Quantos gastou no seu pedido.'},
    'Falta': {
        "en": 'Time left',
        "pt": 'Falta'},
    'Lleva': {
        "en": 'Time so far',
        "pt": 'Tempo'},
    'Tareas': {
        "en": 'Tasks',
        "pt": 'Tarefas'},
    'Herramienta': {
        "en": 'Tool',
        "pt": 'Ferramenta'},
    'Tokens': {
        "en": 'Tokens',
        "pt": 'Tokens'},
    'tareas': {
        "en": 'tasks',
        "pt": 'tarefas'},
    'Uso de 5 horas y 7 días': {
        "en": 'Usage for 5 hours and 7 days',
        "pt": 'Uso de 5 horas e 7 dias'},
    # --- Dynamic Island, Uso y No molestar ---------------------------------
    '1 agente': {
        "en": '1 agent',
        "pt": '1 agente'},
    '1 sesión': {
        "en": '1 session',
        "pt": '1 sessão'},
    'Dynamic Island (barra de sesiones)': {
        "en": 'Dynamic Island (sessions bar)',
        "pt": 'Dynamic Island (barra de sessões)'},
    'No tenés ningún chat activo y está activado "{opcion}", así que la Dynamic Island no va a aparecer aunque '
    'la prendas. Vuelve sola apenas un chat se mueve.': {
        "en": 'You have no active chat and "{opcion}" is on, so the Dynamic Island won\'t show up even though you '
              'turned it on. It comes back on its own as soon as a chat moves.',
        "pt": 'Você não tem nenhum chat ativo e "{opcion}" está ativado, então a Dynamic Island não vai aparecer '
              'mesmo que você a ligue. Ela volta sozinha assim que um chat se mexer.'},
    'En espera': {
        "en": 'Waiting',
        "pt": 'Em espera'},
    'Quitaste las sesiones en espera: vuelven solas si se mueven': {
        "en": 'You removed the waiting sessions: they come back on their own if they move',
        "pt": 'Você tirou as sessões em espera: elas voltam sozinhas se se mexerem'},
    'Pensando {tiempo}': {
        "en": 'Thinking {tiempo}',
        "pt": 'Pensando {tiempo}'},
    'Sin sesiones activas': {
        "en": 'No active sessions',
        "pt": 'Sem sessões ativas'},
    'aprendiendo tus tiempos': {
        "en": 'learning your timings',
        "pt": 'aprendendo seus tempos'},
    'en espera': {
        "en": 'waiting',
        "pt": 'em espera'},
    'faltan': {
        "en": 'left',
        "pt": 'faltam'},
    'hace {tiempo}': {
        "en": '{tiempo} ago',
        "pt": 'há {tiempo}'},
    'más de lo normal': {
        "en": 'longer than usual',
        "pt": 'mais que o normal'},
    'sesión {tiempo}': {
        "en": 'session {tiempo}',
        "pt": 'sessão {tiempo}'},
    'y {n} más': {
        "en": 'and {n} more',
        "pt": 'e mais {n}'},
    '{n} agentes': {
        "en": '{n} agents',
        "pt": '{n} agentes'},
    '{n} sesiones': {
        "en": '{n} sessions',
        "pt": '{n} sessões'},
    '{tokens} tokens': {
        "en": '{tokens} tokens',
        "pt": '{tokens} tokens'},
    # Permisos desde la Dynamic Island (barra.py, pedidos.py)
    "Editar {archivo}": {"en": "Edit {archivo}", "pt": "Editar {archivo}"},
    "Escribir {archivo}": {"en": "Write {archivo}", "pt": "Escrever {archivo}"},
    "Leer {archivo}": {"en": "Read {archivo}", "pt": "Ler {archivo}"},
    "Buscar en la web": {"en": "Web search", "pt": "Buscar na web"},
    "Un agente": {"en": "An agent", "pt": "Um agente"},
    "Un permiso": {"en": "A permission", "pt": "Uma permissão"},
    "Permitido": {"en": "Allowed", "pt": "Permitido"},
    # --- ajustes: Proyectos (ramas, carpetas y qué está subido) ---------------------------
    '1 carpeta': {
        "en": '1 folder',
        "pt": '1 pasta'},
    '{n} carpetas': {
        "en": '{n} folders',
        "pt": '{n} pastas'},
    '1 rama': {
        "en": '1 branch',
        "pt": '1 branch'},
    '{n} ramas': {
        "en": '{n} branches',
        "pt": '{n} branches'},
    '1 commit en GitHub que no tenés': {
        "en": "1 commit on GitHub you don't have",
        "pt": '1 commit no GitHub que você não tem'},
    '{n} commits en GitHub que no tenés': {
        "en": "{n} commits on GitHub you don't have",
        "pt": '{n} commits no GitHub que você não tem'},
    '1 commit sin subir a GitHub': {
        "en": '1 commit not pushed to GitHub',
        "pt": '1 commit sem enviar ao GitHub'},
    '{n} commits sin subir a GitHub': {
        "en": '{n} commits not pushed to GitHub',
        "pt": '{n} commits sem enviar ao GitHub'},
    '1 rama más ya está en {base}': {
        "en": '1 more branch is already in {base}',
        "pt": 'Mais 1 branch já está em {base}'},
    '{n} ramas más ya están en {base}': {
        "en": '{n} more branches are already in {base}',
        "pt": 'Mais {n} branches já estão em {base}'},
    'Esconder las ramas que ya están en {base}': {
        "en": 'Hide the branches already in {base}',
        "pt": 'Esconder as branches que já estão em {base}'},
    'Abrir en GitHub': {
        "en": 'Open on GitHub',
        "pt": 'Abrir no GitHub'},
    'Abrir la carpeta {ruta}': {
        "en": 'Open the folder {ruta}',
        "pt": 'Abrir a pasta {ruta}'},
    'Al día': {
        "en": 'Up to date',
        "pt": 'Em dia'},
    'Archivos sin commitear': {
        "en": 'Uncommitted files',
        "pt": 'Arquivos sem commit'},
    'Commits sin subir': {
        "en": 'Unpushed commits',
        "pt": 'Commits sem enviar'},
    'Ramas para limpiar': {
        "en": 'Branches to clean up',
        "pt": 'Branches para limpar'},
    'Ramas que ya están enteras en la principal y no tienen carpeta: se pueden borrar': {
        "en": 'Branches fully merged into the main one with no folder: safe to delete',
        "pt": 'Branches que já estão inteiras na principal e não têm pasta: dá para apagar'},
    'Borrada en GitHub': {
        "en": 'Deleted on GitHub',
        "pt": 'Apagada no GitHub'},
    'Buscando tus proyectos…': {
        "en": 'Looking for your projects…',
        "pt": 'Procurando seus projetos…'},
    'Esta carpeta está en un commit suelto, sin rama': {
        "en": 'This folder is on a detached commit, with no branch',
        "pt": 'Esta pasta está num commit solto, sem branch'},
    'GitHub revisado {cuando}': {
        "en": 'GitHub checked {cuando}',
        "pt": 'GitHub verificado {cuando}'},
    'Revisando GitHub…': {
        "en": 'Checking GitHub…',
        "pt": 'Verificando o GitHub…'},
    'Sin revisar en GitHub': {
        "en": 'Not checked on GitHub yet',
        "pt": 'Ainda não verificado no GitHub'},
    'Preguntar a GitHub ahora': {
        "en": 'Check GitHub now',
        "pt": 'Verificar o GitHub agora'},
    'Igual que {base}': {
        "en": 'Same as {base}',
        "pt": 'Igual a {base}'},
    'Ya está en {base}': {
        "en": 'Already in {base}',
        "pt": 'Já está em {base}'},
    'No se pudieron leer los proyectos. Probá de nuevo en un rato.': {
        "en": "Couldn't read your projects. Try again in a bit.",
        "pt": 'Não deu para ler os projetos. Tente de novo daqui a pouco.'},
    'No se pudo leer': {
        "en": "Couldn't read",
        "pt": 'Não deu para ler'},
    'No se pudo leer este repo: {error}': {
        "en": "Couldn't read this repo: {error}",
        "pt": 'Não deu para ler este repo: {error}'},
    'Para ver tus proyectos hace falta tener git instalado.': {
        "en": 'Git needs to be installed to show your projects.',
        "pt": 'Para ver seus projetos é preciso ter o git instalado.'},
    'Sin GitHub': {
        "en": 'No GitHub',
        "pt": 'Sem GitHub'},
    'Solo en tu compu': {
        "en": 'Only on this computer',
        "pt": 'Só no seu computador'},
    'Subida': {
        "en": 'Pushed',
        "pt": 'Enviada'},
    'Tocá para verla en GitHub': {
        "en": 'Click to see it on GitHub',
        "pt": 'Clique para vê-la no GitHub'},
    'Todavía no hay proyectos: aparecen acá cuando usás Claude Code en una carpeta con git.': {
        "en": 'No projects yet: they show up here when you use Claude Code in a folder with git.',
        "pt": 'Ainda não há projetos: eles aparecem aqui quando você usa o Claude Code numa pasta com git.'},
    'WSL apagado': {
        "en": 'WSL is off',
        "pt": 'WSL desligado'},
    'WSL está apagado: este proyecto aparece cuando lo prendas.': {
        "en": 'WSL is off: this project shows up when you start it.',
        "pt": 'O WSL está desligado: este projeto aparece quando você ligá-lo.'},
    'commit suelto': {
        "en": 'detached commit',
        "pt": 'commit solto'},
    'recién': {
        "en": 'just now',
        "pt": 'agora mesmo'},
    '{a} adelante y {b} atrás de {base}': {
        "en": '{a} ahead and {b} behind {base}',
        "pt": '{a} à frente e {b} atrás de {base}'},
    '{n} d': {
        "en": '{n} d',
        "pt": '{n} d'},
    '{n} meses': {
        "en": '{n} months',
        "pt": '{n} meses'},
    '↑ {n} sin subir': {
        "en": '↑ {n} to push',
        "pt": '↑ {n} para enviar'},
    '↓ {n} para bajar': {
        "en": '↓ {n} to pull',
        "pt": '↓ {n} para baixar'},
    '1 archivo sin commitear': {
        "en": '1 uncommitted file',
        "pt": '1 arquivo sem commit'},
    '{n} archivos sin commitear': {
        "en": '{n} uncommitted files',
        "pt": '{n} arquivos sem commit'},
    'Esta rama todavía no tiene commits': {
        "en": 'This branch has no commits yet',
        "pt": 'Esta branch ainda não tem commits'},
    'git no pudo comparar esta rama con {base} (puede que haya tardado demasiado)': {
        "en": "git couldn't compare this branch with {base} (it may have taken too long)",
        "pt": 'O git não conseguiu comparar esta branch com {base} (pode ter demorado demais)'},
    'no se pudo revisar GitHub': {
        "en": "couldn't check GitHub",
        "pt": 'não deu para verificar o GitHub'},
    'Sin comparar': {
        "en": 'Not compared',
        "pt": 'Sem comparar'},
    '{n} propios': {
        "en": '{n} of its own',
        "pt": '{n} próprios'},
    '1 propio': {
        "en": '1 of its own',
        "pt": '1 próprio'},
    "Esperar mi respuesta a un permiso": {"en": "Wait for my answer to a permission", "pt": "Esperar minha resposta a uma permissão"},
    "Silencia todos los avisos (pantalla y sonido) hasta que lo apagues": {"en": "Mutes every notification (screen and sound) until you turn it off", "pt": "Silencia todos os avisos (tela e som) até você desligar"},
    "Así no te va a llegar ningún aviso: la Dynamic Island y la mascota están apagadas.": {"en": "You won't get any notifications like this: both the Dynamic Island and the mascot are off.", "pt": "Assim nenhum aviso vai chegar: a Dynamic Island e a mascote estão desligadas."},
    "Cada estilo guarda su propio color. También son los de los ojos de la Dynamic Island y los de esta ventana.": {"en": "Each style keeps its own color. They're also used for the Dynamic Island's eyes and for this window.", "pt": "Cada estilo guarda a sua própria cor. Também valem para os olhos da Dynamic Island e para esta janela."},
    "Click en el ícono de la mascota (en la barra de menús) para volver a estos ajustes o silenciar los avisos.": {"en": "Click the mascot icon (in the menu bar) to get back to these settings or to mute notifications.", "pt": "Clique no ícone da mascote (na barra de menus) para voltar a estes ajustes ou silenciar os avisos."},
    "Click en el ícono de la mascota (junto al reloj) para volver a estos ajustes; click derecho para silenciar los avisos.": {"en": "Click the mascot icon (next to the clock) to get back to these settings; right-click to mute notifications.", "pt": "Clique no ícone da mascote (ao lado do relógio) para voltar a estes ajustes; clique com o botão direito para silenciar os avisos."},
    "Dynamic Island: la isla se estira con el aviso y la mascota queda apagada. Mascota o Las dos: la mascota se prende.": {"en": "Dynamic Island: the island stretches to show the notification and the mascot is turned off. Mascot or Both: the mascot turns on.", "pt": "Dynamic Island: a ilha se estica com o aviso e o mascote fica desligado. Mascote ou Os dois: o mascote é ligado."},
    "Océano": {"en": "Ocean", "pt": "Oceano"},
    "Ciruela": {"en": "Plum", "pt": "Ameixa"},
    "Blanco": {"en": "White", "pt": "Branco"},
    "Arena": {"en": "Sand", "pt": "Areia"},
    "Cielo": {"en": "Sky", "pt": "Céu"},
    "Vidrio": {"en": "Glass", "pt": "Vidro"},
    "Liso": {"en": "Flat", "pt": "Liso"},
    "Aspecto": {"en": "Look", "pt": "Aparência"},
    "Qué muestra": {"en": "What it shows", "pt": "O que mostra"},
    "Comportamiento": {"en": "Behavior", "pt": "Comportamento"},
    "Sesiones a la vista al estirarla": {"en": "Sessions shown when expanded", "pt": "Sessões à vista ao esticar"},
    "Solo los ojos y las sesiones.": {"en": "Just the eyes and the sessions.", "pt": "Só os olhos e as sessões."},
    "Estilo y color": {"en": "Style and color", "pt": "Estilo e cor"},
    "Mostrar el último mensaje de Claude": {"en": "Show Claude's last message", "pt": "Mostrar a última mensagem do Claude"},
    "Mostrar la mascota": {"en": "Show the mascot", "pt": "Mostrar a mascote"},
    "Prendé la Dynamic Island o la mascota para ver el aviso": {"en": "Turn on the Dynamic Island or the mascot to see it", "pt": "Ligue a Dynamic Island ou a mascote para ver o aviso"},
    "Un personaje que aparece en una esquina con cada aviso. Apagada no sale nunca: los avisos y los permisos quedan en la Dynamic Island.": {"en": "A character that pops up in a corner with each notification. When off it never shows: notifications and permissions stay in the Dynamic Island.", "pt": "Um personagem que aparece em um canto a cada aviso. Desligada, nunca aparece: os avisos e as permissões ficam na Dynamic Island."},
    "¿Volver a los valores por defecto?": {"en": "Go back to the default settings?", "pt": "Voltar aos valores padrão?"},
    "Anda solo: usa los hooks de Claude Code": {"en": "Works on its own: it uses Claude Code's hooks", "pt": "Funciona sozinho: usa os hooks do Claude Code"},
    "Claude Code": {"en": "Claude Code", "pt": "Claude Code"},
    "Codex": {"en": "Codex", "pt": "Codex"},
    "Antigravity CLI": {"en": "Antigravity CLI", "pt": "Antigravity CLI"},
    "Antigravity conectado ({ruta})": {"en": "Antigravity connected ({ruta})", "pt": "Antigravity conectado ({ruta})"},
    "Antigravity ya estaba conectado": {"en": "Antigravity was already connected", "pt": "O Antigravity já estava conectado"},
    "no se pudo conectar con Antigravity: {error}": {"en": "couldn't connect to Antigravity: {error}", "pt": "não foi possível conectar com o Antigravity: {error}"},
    "no se pudieron quitar los hooks de Antigravity: {error}": {"en": "couldn't remove Antigravity's hooks: {error}", "pt": "não foi possível remover os hooks do Antigravity: {error}"},
    "Conectado. Los permisos se contestan en la terminal.": {"en": "Connected. Permissions are answered in the terminal.", "pt": "Conectado. As permissões são respondidas no terminal."},
    "Cursor": {"en": "Cursor", "pt": "Cursor"},
    "Codex conectado ({ruta}): la próxima vez que lo abras escribí /hooks y aprobá los de WaveMascot": {"en": "Codex connected ({ruta}): next time you open it, type /hooks and approve WaveMascot's", "pt": "Codex conectado ({ruta}): na próxima vez que abrir, digite /hooks e aprove os do WaveMascot"},
    "Codex ya estaba conectado": {"en": "Codex was already connected", "pt": "O Codex já estava conectado"},
    "Con qué anda": {"en": "Works with", "pt": "Funciona com"},
    "Conectado": {"en": "Connected", "pt": "Conectado"},
    "Conectado. Los permisos se contestan en Cursor.": {"en": "Connected. Permissions are answered in Cursor.", "pt": "Conectado. As permissões são respondidas no Cursor."},
    "Conectar": {"en": "Connect", "pt": "Conectar"},
    "Cuando Claude Code o Codex piden permiso para usar una herramienta, podés contestar sin ir a la terminal. Si no elegís a tiempo, decide la terminal. Las preguntas se contestan en la terminal. Cursor no deja contestar sus permisos desde afuera.": {"en": "When Claude Code or Codex ask for permission to use a tool, you can answer without going to the terminal. If you don't choose in time, the terminal decides. Questions are answered in the terminal. Cursor doesn't let other apps answer its permissions.", "pt": "Quando o Claude Code ou o Codex pedem permissão para usar uma ferramenta, você pode responder sem ir ao terminal. Se não escolher a tempo, o terminal decide. As perguntas são respondidas no terminal. O Cursor não deixa responder as permissões dele de fora."},
    "El de Claude Code, al pie: con un clic se abre la sección Uso.": {"en": "Claude Code's, at the bottom: click it to open the Usage section.", "pt": "O do Claude Code, no rodapé: com um clique abre a seção Uso."},
    "WaveMascot no manda nada tuyo a ningún lado. Usa internet solo para dos cosas: preguntarle a GitHub cuál es la última versión (se apaga acá) y, mientras mirás Proyectos, hacer un git fetch de tus repos (se apaga ahí). Si usás Antigravity, cada tanto le pide sus límites a agy, que se los pregunta a Google.": {"en": "WaveMascot never sends your data anywhere. It uses the internet for just two things: asking GitHub which version is the latest (turn it off here) and, while you're looking at Projects, running git fetch on your repos (turn it off there). If you use Antigravity, now and then it asks agy for your limits, and agy asks Google.", "pt": "O WaveMascot não envia nada seu para lugar nenhum. Usa a internet só para duas coisas: perguntar ao GitHub qual é a última versão (desligue aqui) e, enquanto você olha Projetos, fazer um git fetch dos seus repositórios (desligue lá). Se você usa o Antigravity, de vez em quando pede os limites ao agy, que pergunta ao Google."},
    "Falta un paso: abrí Codex, escribí /hooks y aprobá los de WaveMascot": {"en": "One step left: open Codex, type /hooks and approve WaveMascot's", "pt": "Falta um passo: abra o Codex, digite /hooks e aprove os do WaveMascot"},
    "No está instalado en esta computadora": {"en": "Not installed on this computer", "pt": "Não está instalado neste computador"},
    "No hay sesiones en la última media hora": {"en": "No sessions in the last half hour", "pt": "Nenhuma sessão na última meia hora"},
    "Sin conectar": {"en": "Not connected", "pt": "Não conectado"},
    "Sin conectar: volvé a instalar WaveMascot": {"en": "Not connected: reinstall WaveMascot", "pt": "Não conectado: reinstale o WaveMascot"},
    "no se pudieron quitar los hooks de Codex: {error}": {"en": "couldn't remove Codex's hooks: {error}", "pt": "não foi possível remover os hooks do Codex: {error}"},
    "no se pudo conectar con Codex: {error}": {"en": "couldn't connect to Codex: {error}", "pt": "não foi possível conectar com o Codex: {error}"},
    "Borrar {archivo}": {"en": "Delete {archivo}", "pt": "Apagar {archivo}"},
    "extensión de GNOME instalada: cerrá la sesión y volvé a entrar para que se cargue": {
        "en": "GNOME extension installed: log out and back in to load it",
        "pt": "extensão do GNOME instalada: saia da sessão e entre de novo para carregá-la"},
    "no se pudo prender la extensión de GNOME: prendela desde la app Extensiones": {
        "en": "could not turn on the GNOME extension: turn it on in the Extensions app",
        "pt": "não foi possível ativar a extensão do GNOME: ative-a no app Extensões"},
    "no se pudo instalar la extensión de GNOME: {error}": {
        "en": "could not install the GNOME extension: {error}",
        "pt": "não foi possível instalar a extensão do GNOME: {error}"},
    "extensión de GNOME borrada": {"en": "GNOME extension deleted", "pt": "extensão do GNOME apagada"},
    "\"{nombre}\" en el menú de aplicaciones": {"en": "\"{nombre}\" in the applications menu", "pt": "\"{nombre}\" no menu de aplicativos"},
    "[S/n] ": {"en": "[Y/n] ", "pt": "[S/n] "},
    "arranca al iniciar sesión": {"en": "starts at login", "pt": "inicia com a sessão"},
    # Tu semana con Claude (wrapped.py)
    "Ver tu semana": {"en": "See your week", "pt": "Ver sua semana"},
    "Avisarme los lunes cuando mi semana está lista": {"en": "Tell me on Mondays when my week is ready", "pt": "Me avisar às segundas quando minha semana estiver pronta"},
    "Tu semana con Claude": {"en": "Your week with Claude", "pt": "Sua semana com o Claude"},
    "Mi semana con Claude": {"en": "My week with Claude", "pt": "Minha semana com o Claude"},
    "Tocá para verla": {"en": "Click to see it", "pt": "Toque para ver"},
    "enero": {"en": "January", "pt": "janeiro"},
    "febrero": {"en": "February", "pt": "fevereiro"},
    "marzo": {"en": "March", "pt": "março"},
    "abril": {"en": "April", "pt": "abril"},
    "mayo": {"en": "May", "pt": "maio"},
    "junio": {"en": "June", "pt": "junho"},
    "julio": {"en": "July", "pt": "julho"},
    "agosto": {"en": "August", "pt": "agosto"},
    "septiembre": {"en": "September", "pt": "setembro"},
    "octubre": {"en": "October", "pt": "outubro"},
    "noviembre": {"en": "November", "pt": "novembro"},
    "diciembre": {"en": "December", "pt": "dezembro"},
    "Trasnochás: a esta hora solo quedan vos y Claude.": {"en": "Burning the midnight oil: just you and Claude at this hour.", "pt": "Virando a noite: a esta hora só restam você e o Claude."},
    "Arrancás temprano: antes del primer café ya hay algo andando.": {"en": "Early start: something's already running before the first coffee.", "pt": "Você começa cedo: antes do primeiro café já tem algo rodando."},
    "Sos del turno mañana: lo importante sale antes de almorzar.": {"en": "You're on the morning shift: the big things ship before lunch.", "pt": "Você é do turno da manhã: o importante sai antes do almoço."},
    "Sos de la siesta corta: después de almorzar, a full.": {"en": "No time for naps: right after lunch, full speed.", "pt": "Nada de soneca: depois do almoço, a todo vapor."},
    "Sos del turno tarde: cuando otros cierran la compu, vos seguís.": {"en": "You're on the late shift: others close their laptops, you keep going.", "pt": "Você é do turno da tarde: quando os outros fecham o notebook, você continua."},
    "Sos del turno noche: de noche se programa mejor.": {"en": "You're on the night shift: code comes out better after dark.", "pt": "Você é do turno da noite: à noite se programa melhor."},
    "{a} – {b} {mes}": {"en": "{mes} {a} – {b}", "pt": "{a} – {b} {mes}"},
    "{a} {mes} – {b} {mes2}": {"en": "{mes} {a} – {mes2} {b}", "pt": "{a} {mes} – {b} {mes2}"},
    "Del {a} al {b} de {mes}": {"en": "{mes} {a} to {b}", "pt": "De {a} a {b} de {mes}"},
    "Del {a} de {mes} al {b} de {mes2}": {"en": "{mes} {a} to {mes2} {b}", "pt": "De {a} de {mes} a {b} de {mes2}"},
    "de tokens.": {"en": "tokens.", "pt": "de tokens."},
    "de tokens: {n} veces los de la semana anterior.": {"en": "tokens: {n} times the week before.", "pt": "de tokens: {n} vezes os da semana anterior."},
    "de tokens, casi igual que la semana anterior.": {"en": "tokens, about the same as the week before.", "pt": "de tokens, quase igual à semana anterior."},
    "de tokens: un {p} % más que la semana anterior.": {"en": "tokens: {p}% more than the week before.", "pt": "de tokens: {p}% a mais que na semana anterior."},
    "de tokens: un {p} % menos que la semana anterior.": {"en": "tokens: {p}% less than the week before.", "pt": "de tokens: {p}% a menos que na semana anterior."},
    "Claude trabajó para vos": {"en": "Claude worked for you", "pt": "O Claude trabalhou para você"},
    "hora": {"en": "hour", "pt": "hora"},
    "horas": {"en": "hours", "pt": "horas"},
    "minuto": {"en": "minute", "pt": "minuto"},
    "minutos": {"en": "minutes", "pt": "minutos"},
    "y 1 minuto, en {n} pedidos.": {"en": "and 1 minute, over {n} requests.", "pt": "e 1 minuto, em {n} pedidos."},
    "y {m} minutos, en {n} pedidos.": {"en": "and {m} minutes, over {n} requests.", "pt": "e {m} minutos, em {n} pedidos."},
    "en {n} pedidos.": {"en": "over {n} requests.", "pt": "em {n} pedidos."},
    "LMMJVSD": {"en": "MTWTFSS", "pt": "STQQSSD"},
    "Gastaste": {"en": "You used", "pt": "Você gastou"},
    "millón": {"en": "million", "pt": "milhão"},
    "millones": {"en": "million", "pt": "milhões"},
    "mil": {"en": "thousand", "pt": "mil"},
    "esta": {"en": "this one", "pt": "esta"},
    "la anterior": {"en": "the one before", "pt": "a anterior"},
    "Tu hora pico": {"en": "Your peak hour", "pt": "Sua hora de pico"},
    "Tu compañero de la semana": {"en": "Your partner this week", "pt": "Seu parceiro da semana"},
    "Se llevó el {p} % de tus tokens.": {"en": "It took {p}% of your tokens.", "pt": "Ficou com {p}% dos seus tokens."},
    "Tu proyecto de la semana": {"en": "Your project of the week", "pt": "Seu projeto da semana"},
    "{tiempo}: {p} de cada 100 minutos fueron para él.": {"en": "{tiempo}: {p} out of every 100 minutes went to it.", "pt": "{tiempo}: {p} de cada 100 minutos foram para ele."},
    "Tu pedido más largo": {"en": "Your longest request", "pt": "Seu pedido mais longo"},
    "en un solo pedido, en el chat": {"en": "on a single request, in the chat", "pt": "em um só pedido, no chat"},
    "en un solo pedido.": {"en": "on a single request.", "pt": "em um só pedido."},
    "Guardar imagen": {"en": "Save image", "pt": "Salvar imagem"},
    "de trabajo": {"en": "of work", "pt": "de trabalho"},
    "tokens": {"en": "tokens", "pt": "tokens"},
    "pedidos": {"en": "requests", "pt": "pedidos"},
    "chat": {"en": "chat", "pt": "chat"},
    "chats": {"en": "chats", "pt": "chats"},
    "hora pico": {"en": "peak hour", "pt": "hora de pico"},
    "por día": {"en": "per day", "pt": "por dia"},
    "a esa hora": {"en": "at that hour", "pt": "nessa hora"},
    "en total": {"en": "in total", "pt": "no total"},
    "Compartí tu semana": {"en": "Share your week", "pt": "Compartilhe sua semana"},
    "{red}: la imagen se pega sola. Si no, Ctrl + V.": {"en": "{red}: the image is pasted for you. If not, Ctrl + V.", "pt": "{red}: a imagem é colada sozinha. Se não, Ctrl + V."},
    "{red}: pegá la imagen con {teclas}.": {"en": "{red}: paste the image with {teclas}.", "pt": "{red}: cole a imagem com {teclas}."},
    "Guardada. Tocá para abrir la carpeta": {"en": "Saved. Click to open the folder", "pt": "Salva. Clique para abrir a pasta"},
    "Copiar imagen": {"en": "Copy image", "pt": "Copiar imagem"},
    "Imagen copiada": {"en": "Image copied", "pt": "Imagem copiada"},
    "Mostrar mi proyecto": {"en": "Show my project", "pt": "Mostrar meu projeto"},
    "Mi semana con Claude, contada por WaveMascot:": {"en": "My week with Claude, told by WaveMascot:", "pt": "Minha semana com o Claude, contada pelo WaveMascot:"},
    "días activos": {"en": "active days", "pt": "dias ativos"},
    "el más largo": {"en": "the longest", "pt": "o mais longo"},
    "Con {modelo}": {"en": "With {modelo}", "pt": "Com {modelo}"},
    "Hecho con WaveMascot": {"en": "Made with WaveMascot", "pt": "Feito com WaveMascot"},
    "Todavía no hay una semana para contar": {"en": "There isn't a week to tell yet", "pt": "Ainda não há uma semana para contar"},
    "Usá Claude Code esta semana y el lunes la tenés lista.": {"en": "Use Claude Code this week and it will be ready on Monday.", "pt": "Use o Claude Code esta semana e na segunda ela estará pronta."},
    "Juntando tu semana…": {"en": "Putting your week together…", "pt": "Juntando sua semana…"},
    "Clic o flechas para pasar · Esc para cerrar": {"en": "Click or arrow keys to move · Esc to close", "pt": "Clique ou setas para passar · Esc para fechar"},
    "semana": {"en": "week", "pt": "semana"},
}

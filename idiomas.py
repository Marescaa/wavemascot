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
    "Herramienta": {"en": "Tool", "pt": "Ferramenta"},
    "Avanzado": {"en": "Advanced", "pt": "Avançado"},
    "Dónde llegan": {"en": "Where they arrive", "pt": "Onde chegam"},
    "Las dos": {"en": "Both", "pt": "Os dois"},
    "Mascota: el cartel de siempre. Dynamic Island: la isla se estira con el aviso (si está apagada, avisa la mascota). Los permisos se eligen en su propia sección.": {"en": "Mascot: the usual card. Dynamic Island: the island stretches with the alert (if it's off, the mascot alerts you). Permissions are chosen in their own section.", "pt": "Mascote: o cartão de sempre. Dynamic Island: a ilha se estica com o aviso (se estiver desligada, o mascote avisa). As permissões são escolhidas na seção delas."},
    "En 0 no suena ningún aviso.": {"en": "At 0 no alert makes a sound.", "pt": "Em 0 nenhum aviso toca som."},
    "Cuando Claude pide permiso para usar una herramienta, podés contestarle sin ir a la terminal. Si no elegís a tiempo, decide la terminal. Las preguntas de Claude se contestan en la terminal.": {"en": "When Claude asks for permission to use a tool, you can answer without going to the terminal. If you don't choose in time, the terminal decides. Claude's questions are answered in the terminal.", "pt": "Quando o Claude pede permissão para usar uma ferramenta, você pode responder sem ir ao terminal. Se você não escolher a tempo, o terminal decide. As perguntas do Claude são respondidas no terminal."},
    "Aprobar desde": {"en": "Approve from", "pt": "Aprovar de"},
    "La Dynamic Island": {"en": "The Dynamic Island", "pt": "A Dynamic Island"},
    "La pastilla se alarga con Permitir y Denegar en lugar del cartel de la mascota.": {"en": "The pill stretches with Allow and Deny instead of the mascot's card.", "pt": "A pílula se alonga com Permitir e Negar no lugar do cartão do mascote."},
    "El cartel de la mascota": {"en": "The mascot's card", "pt": "O cartão do mascote"},
    "Si la isla también aprueba permisos y está a la vista, el pedido va a la isla.": {"en": "If the island also approves permissions and is on screen, the request goes to the island.", "pt": "Se a ilha também aprova permissões e está à vista, o pedido vai para a ilha."},
    "Te llega el comando completo con los botones Permitir y Denegar. Hace falta conectar Telegram en la sección Celular.": {"en": "You get the full command with Allow and Deny buttons. Telegram must be connected in the Phone section.", "pt": "Chega o comando completo com os botões Permitir e Negar. É preciso conectar o Telegram na seção Celular."},
    "Podés prender más de uno: vale la primera respuesta.": {"en": "You can turn on more than one: the first answer wins.", "pt": "Você pode ligar mais de um: vale a primeira resposta."},
    "Esperar mi respuesta en la compu": {"en": "Wait for my answer on the computer", "pt": "Esperar minha resposta no computador"},
    "Esperar mi respuesta en Telegram": {"en": "Wait for my answer on Telegram", "pt": "Esperar minha resposta no Telegram"},
    "Vida propia": {"en": "A life of its own", "pt": "Vida própria"},
    "Animaciones de reposo, una caminatita de vez en cuando y esperar chiquita, parada sobre el Dock.": {"en": "Idle animations, a little walk now and then, and waiting small, standing on the Dock.", "pt": "Animações em repouso, uma voltinha de vez em quando e esperar pequena, em pé sobre o Dock."},
    "Animaciones de reposo, una caminatita de vez en cuando y esperar chiquita, parada sobre la barra de tareas.": {"en": "Idle animations, a little walk now and then, and waiting small, standing on the taskbar.", "pt": "Animações em repouso, uma voltinha de vez em quando e esperar pequena, em pé sobre a barra de tarefas."},
    "Qué muestra el cartel": {"en": "What the card shows", "pt": "O que o cartão mostra"},
    "Aprobar permisos desde Telegram": {"en": "Approve permissions from Telegram", "pt": "Aprovar permissões pelo Telegram"},
    "Elegir en Permisos": {"en": "Choose in Permissions", "pt": "Escolher em Permissões"},
    "En toda la app": {"en": "Across the app", "pt": "Em todo o app"},
    "Silencio en pantalla completa": {"en": "Quiet in full screen", "pt": "Silêncio em tela cheia"},
    "Juegos, videos y presentaciones: no salen avisos y la Dynamic Island se esconde. Una ventana maximizada no cuenta.": {"en": "Games, videos and presentations: no alerts show up and the Dynamic Island hides. A maximized window does not count.", "pt": "Jogos, vídeos e apresentações: não aparecem avisos e a Dynamic Island se esconde. Uma janela maximizada não conta."},
    "Los de la mascota y los de la Dynamic Island.": {"en": "The mascot's and the Dynamic Island's.", "pt": "Os do mascote e os da Dynamic Island."},
    "Esconderla sin chats activos por": {"en": "Hide it with no active chats for", "pt": "Escondê-la sem chats ativos por"},
    # --- ajustes: barra lateral, tabla de eventos, probador y sonidos nuevos -----------
    "Anterior": {"en": "Previous", "pt": "Anterior"},
    "Apariencia": {"en": "Appearance", "pt": "Aparência"},
    "Avisos": {"en": "Alerts", "pt": "Avisos"},
    "Cristal": {"en": "Crystal", "pt": "Cristal"},
    "Cuenco": {"en": "Singing bowl", "pt": "Taça tibetana"},
    "Cómo aparece": {"en": "How it appears", "pt": "Como aparece"},
    "Ding dong": {"en": "Ding dong", "pt": "Ding dong"},
    "Elegir en Avisos": {"en": "Choose in Alerts", "pt": "Escolher em Avisos"},
    "Eventos": {"en": "Events", "pt": "Eventos"},
    "Fanfarria": {"en": "Fanfare", "pt": "Fanfarra"},
    "General": {"en": "General", "pt": "Geral"},
    "Gota": {"en": "Drop", "pt": "Gota"},
    "Idioma": {"en": "Language", "pt": "Idioma"},
    "Imagen": {"en": "Image", "pt": "Imagem"},
    "La mascota de siempre, dibujada a tu gusto: estilo, color, vestuario o una imagen propia.": {"en": "The usual mascot, drawn your way: style, color, outfits or your own image.", "pt": "O mascote de sempre, desenhado do seu jeito: estilo, cor, roupas ou uma imagem própria."},
    "Límite y Error se prenden y se apagan juntos en la pantalla.": {"en": "Limit and Error turn on and off together on screen.", "pt": "Limite e Erro ligam e desligam juntos na tela."},
    "Marimba": {"en": "Marimba", "pt": "Marimba"},
    "Pajarito": {"en": "Birdie", "pt": "Passarinho"},
    "Pantalla": {"en": "Screen", "pt": "Tela"},
    "Para recibir avisos en el celular, conectá Telegram.": {"en": "To get alerts on your phone, connect Telegram.", "pt": "Para receber avisos no celular, conecte o Telegram."},
    "Qué avisos te llegan": {"en": "Which alerts you get", "pt": "Quais avisos chegam"},
    "Retro": {"en": "Retro", "pt": "Retrô"},
    "Siguiente": {"en": "Next", "pt": "Próximo"},
    "Toc toc": {"en": "Knock knock", "pt": "Toc toc"},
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
    "Modo compañera (fija en pantalla)": {"en": "Companion mode (stays on screen)",
                                          "pt": "Modo companheira (fica na tela)"},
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
    "Restablecer": {"en": "Reset", "pt": "Restaurar"},
    "¿Volver a los valores por defecto? Las imágenes propias quedan guardadas.": {
        "en": "Go back to the default settings? Your own images stay saved.",
        "pt": "Voltar às configurações padrão? Suas imagens continuam salvas."},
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
    "Resumen del último mensaje": {"en": "Summary of the last message", "pt": "Resumo da última mensagem"},
    "Duración de la tarea": {"en": "Task duration", "pt": "Duração da tarefa"},
    "Proyecto o carpeta": {"en": "Project or folder", "pt": "Projeto ou pasta"},
    "Título del chat": {"en": "Chat title", "pt": "Título do chat"},
    "Cuando termina (Stop)": {"en": "When it finishes (Stop)", "pt": "Quando termina (Stop)"},
    "Cuando necesita algo (Notification)": {"en": "When it needs something (Notification)",
                                            "pt": "Quando precisa de algo (Notification)"},
    "Vacío = texto automático": {"en": "Empty = automatic text", "pt": "Vazio = texto automático"},
    "Podés usar {mensaje} (el texto original del aviso, por ejemplo «Necesito permiso para usar Bash»), "
    "{proyecto} y {chat}.": {
        "en": "You can use {mensaje} (the original notice text, for example “I need permission to use Bash”), "
              "{proyecto} and {chat}.",
        "pt": "Você pode usar {mensaje} (o texto original do aviso, por exemplo “Preciso de permissão para usar "
              "Bash”), {proyecto} e {chat}."},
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
    "Silencia todos los avisos (pantalla, sonido y Telegram) hasta que lo apagues": {
        "en": "Mutes every notification (screen, sound and Telegram) until you turn it off",
        "pt": "Silencia todos os avisos (tela, som e Telegram) até você desligar"},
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
    "Botón «Ir a la terminal» en el cartel": {"en": "“Go to terminal” button in the notice",
                                              "pt": "Botão “Ir ao terminal” no aviso"},
    # pestaña Sonido y estilo
    "Sonido": {"en": "Sound", "pt": "Som"},
    "Volumen": {"en": "Volume", "pt": "Volume"},
    "Sin sonido": {"en": "No sound", "pt": "Sem som"},
    "Escuchar": {"en": "Listen", "pt": "Ouvir"},
    "Arpegio": {"en": "Arpeggio", "pt": "Arpejo"},
    "Doble tono": {"en": "Double tone", "pt": "Tom duplo"},
    "Pop": {"en": "Pop", "pt": "Pop"},
    "Campanita": {"en": "Little bell", "pt": "Sininho"},
    "Burbujas": {"en": "Bubbles", "pt": "Bolhas"},
    "Suave": {"en": "Soft", "pt": "Suave"},
    "Triste": {"en": "Sad", "pt": "Triste"},
    "Grave": {"en": "Low", "pt": "Grave"},
    "Tema": {"en": "Theme", "pt": "Tema"},
    "Oscuro": {"en": "Dark", "pt": "Escuro"},
    "Claro": {"en": "Light", "pt": "Claro"},
    "Acento": {"en": "Accent", "pt": "Destaque"},
    "El cartel del aviso y esta ventana. Acento pinta el cartel con el color de cada estado.": {
        "en": "The notice and this window. Accent paints the notice with each state's color.",
        "pt": "O aviso e esta janela. Destaque pinta o aviso com a cor de cada estado."},
    "Ícono junto al reloj": {"en": "Tray icon", "pt": "Ícone ao lado do relógio"},
    "Ícono en la barra de menús": {"en": "Menu bar icon", "pt": "Ícone na barra de menus"},
    "Click en el ícono de la mascota (en la barra de menús) para volver a estos ajustes, silenciar los avisos o "
    "cambiar de modo.": {
        "en": "Click the mascot icon (in the menu bar) to come back to these settings, mute notices or switch "
              "modes.",
        "pt": "Clique no ícone do mascote (na barra de menus) para voltar a estas configurações, silenciar os "
              "avisos ou mudar de modo."},
    "Click en el ícono de la mascota (junto al reloj) para volver a estos ajustes; click derecho para silenciar "
    "o cambiar de modo.": {
        "en": "Click the mascot icon (next to the clock) to come back to these settings; right-click to mute or "
              "switch modes.",
        "pt": "Clique no ícone do mascote (ao lado do relógio) para voltar a estas configurações; clique com o botão "
              "direito para silenciar ou mudar de modo."},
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
    "de {estilo}": {"en": "for {estilo}", "pt": "do {estilo}"},
    "Cada estilo guarda su propio color: cambiar este no cambia el de los otros.": {
        "en": "Each style keeps its own color: changing this one doesn't change the others.",
        "pt": "Cada estilo guarda a própria cor: mudar esta não muda a dos outros."},
    "Estilo": {"en": "Style", "pt": "Estilo"},
    "BETA": {"en": "BETA", "pt": "BETA"},
    "Clásico": {"en": "Classic", "pt": "Clássico"},
    "Sakura": {"en": "Sakura", "pt": "Sakura"},
    "Ninja": {"en": "Ninja", "pt": "Ninja"},
    "Robot": {"en": "Robot", "pt": "Robô"},
    "Hamburguesa": {"en": "Burger", "pt": "Hambúrguer"},
    "Cambia la cara de la mascota y cómo aparece, festeja y se va. El vestuario se mantiene.": {
        "en": "Changes the mascot's face and how it shows up, celebrates and leaves. The outfit stays.",
        "pt": "Muda o rosto do mascote e como ele aparece, comemora e vai embora. A roupa continua."},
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
    "Mascota dibujada": {"en": "Drawn mascot", "pt": "Mascote desenhado"},
    "Agregar PNG/GIF…": {"en": "Add PNG/GIF…", "pt": "Adicionar PNG/GIF…"},
    "Quitar": {"en": "Remove", "pt": "Remover"},
    "Una imagen propia reemplaza a la mascota dibujada en los tres estados (los GIF animados también andan). "
    "Se guarda una copia en ~/.wavemascot/imagenes.": {
        "en": "Your own image replaces the drawn mascot in every state (animated GIFs work too). A copy is saved in "
              "~/.wavemascot/imagenes.",
        "pt": "Uma imagem própria substitui o mascote desenhado em todos os estados (GIFs animados também "
              "funcionam). Uma cópia é salva em ~/.wavemascot/imagenes."},
    "Elegí una imagen para la mascota": {"en": "Choose an image for the mascot", "pt": "Escolha uma imagem para o mascote"},
    "Imágenes": {"en": "Images", "pt": "Imagens"},
    "Imagen no válida": {"en": "Invalid image", "pt": "Imagem inválida"},
    "No pude leer esa imagen. Probá con un PNG o GIF de menos de 20 MB.": {
        "en": "I couldn't read that image. Try a PNG or GIF under 20 MB.",
        "pt": "Não consegui ler essa imagem. Tente um PNG ou GIF com menos de 20 MB."},
    "Quitar imagen": {"en": "Remove image", "pt": "Remover imagem"},
    "¿Quitar «{nombre}»? Tu archivo original no se toca.": {
        "en": "Remove “{nombre}”? Your original file is not touched.",
        "pt": "Remover “{nombre}”? Seu arquivo original não é alterado."},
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
    "Estás usando una imagen propia: elegí cualquier prenda o color para volver a la mascota dibujada.": {
        "en": "You're using your own image: pick any outfit or color to go back to the drawn mascot.",
        "pt": "Você está usando uma imagem própria: escolha qualquer roupa ou cor para voltar ao mascote desenhado."},
    "Al azar": {"en": "Random", "pt": "Aleatório"},
    "Sacar todo": {"en": "Remove all", "pt": "Tirar tudo"},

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
    "desinstalando {nombre} de {destino}": {"en": "uninstalling {nombre} from {destino}",
                                            "pt": "desinstalando {nombre} de {destino}"},
    "{ruta} borrado (lo había creado el instalador; backup: {copia})": {
        "en": "{ruta} deleted (the installer had created it; backup: {copia})",
        "pt": "{ruta} apagado (o instalador o tinha criado; backup: {copia})"},
    "hooks de la mascota quitados de {ruta} (backup: {copia})": {
        "en": "mascot hooks removed from {ruta} (backup: {copia})",
        "pt": "hooks do mascote removidos de {ruta} (backup: {copia})"},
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
    # --- avisos al celular (Telegram) ----------------------------------------------------
    "Te manda los avisos a Telegram, con Wave animada: te enterás aunque no estés en la compu. Te escribe el bot "
    "oficial, @WaveNotificationBot.": {
        "en": "Sends your notifications to Telegram, with Wave animated: you'll know even when you're away from the "
              "computer. They come from the official bot, @WaveNotificationBot.",
        "pt": "Manda os avisos para o Telegram, com o Wave animado: você fica sabendo mesmo longe do computador. "
              "Quem escreve é o bot oficial, @WaveNotificationBot."},
    "Conectar con Telegram": {"en": "Connect Telegram", "pt": "Conectar com o Telegram"},
    "Tu código:": {"en": "Your code:", "pt": "Seu código:"},
    "Abrir @WaveNotificationBot": {"en": "Open @WaveNotificationBot", "pt": "Abrir @WaveNotificationBot"},
    "Copiar código": {"en": "Copy code", "pt": "Copiar código"},
    "Cancelar": {"en": "Cancel", "pt": "Cancelar"},
    "Se abre Telegram con el código listo: tocá «Iniciar» y listo. También podés escribirle el código al bot. "
    "Vence en 15 minutos.": {
        "en": "Telegram opens with the code ready: tap \u201cStart\u201d and you're done. You can also type the "
              "code to the bot. It expires in 15 minutes.",
        "pt": "O Telegram abre com o código pronto: toque em \u201cIniciar\u201d e pronto. Você também pode "
              "escrever o código para o bot. Ele vence em 15 minutos."},
    "Los avisos pasan por el servidor de WaveMascot para llegar a Telegram; no se guardan. Para dejar de "
    "recibirlos: Desconectar, o mandale /stop al bot.": {
        "en": "Notifications go through the WaveMascot server to reach Telegram; they aren't stored. To stop "
              "them: Disconnect, or send /stop to the bot.",
        "pt": "Os avisos passam pelo servidor do WaveMascot para chegar ao Telegram; não são guardados. Para "
              "parar: Desconectar, ou mande /stop para o bot."},
    "✓ Conectado al Telegram de {nombre}": {"en": "✓ Connected to {nombre}'s Telegram",
                                            "pt": "✓ Conectado ao Telegram de {nombre}"},
    "✓ Conectado a Telegram": {"en": "✓ Connected to Telegram", "pt": "✓ Conectado ao Telegram"},
    "Sin conectar: tocá el botón, se abre Telegram y tocás «Iniciar».": {
        "en": "Not connected: tap the button, Telegram opens and you tap \u201cStart\u201d.",
        "pt": "Não conectado: toque no botão, o Telegram abre e você toca em \u201cIniciar\u201d."},
    "Preparando tu código…": {"en": "Getting your code…", "pt": "Preparando seu código…"},
    "El código venció. Tocá «Conectar con Telegram» para sacar otro.": {
        "en": "The code expired. Tap \u201cConnect Telegram\u201d to get a new one.",
        "pt": "O código venceu. Toque em \u201cConectar com o Telegram\u201d para gerar outro."},
    "Esperando que le mandes el código al bot…": {"en": "Waiting for you to send the code to the bot…",
                                                  "pt": "Esperando você mandar o código para o bot…"},
    "No pude conectarme con el servidor de WaveMascot ({error}). Probá de nuevo en un rato.": {
        "en": "Couldn't reach the WaveMascot server ({error}). Try again in a while.",
        "pt": "Não consegui falar com o servidor do WaveMascot ({error}). Tente de novo daqui a pouco."},
    "Telegram se desconectó (¿le mandaste /stop al bot?). Conectalo de nuevo cuando quieras.": {
        "en": "Telegram got disconnected (did you send /stop to the bot?). Connect it again whenever you want.",
        "pt": "O Telegram foi desconectado (você mandou /stop para o bot?). Conecte de novo quando quiser."},
    "¿Dejar de mandar avisos a Telegram? Podés volver a conectarlo cuando quieras.": {
        "en": "Stop sending notifications to Telegram? You can connect it again anytime.",
        "pt": "Parar de mandar avisos para o Telegram? Você pode conectar de novo quando quiser."},
    "Celular": {"en": "Phone", "pt": "Celular"},
    "Telegram": {"en": "Telegram", "pt": "Telegram"},
    "Mandarme los avisos a Telegram": {"en": "Send my notifications to Telegram", "pt": "Mandar os avisos para o Telegram"},
    "Mandar un aviso de prueba": {"en": "Send a test notification", "pt": "Mandar um aviso de teste"},
    "Desconectar": {"en": "Disconnect", "pt": "Desconectar"},
    "Solo si no estoy usando la compu": {"en": "Only when I'm not using the computer",
                                         "pt": "Só quando eu não estiver usando o computador"},
    "Sin tocar el mouse ni el teclado por": {"en": "No mouse or keyboard for", "pt": "Sem mexer no mouse nem no teclado por"},
    "Si estás en la compu te avisa solo la mascota, así no te llega todo dos veces. El silencio y el «no molestar» "
    "también valen para Telegram.": {
        "en": "When you're at the computer only the mascot lets you know, so you don't get everything twice. "
              "Mute and Do Not Disturb apply to Telegram too.",
        "pt": "Se você estiver no computador, só o mascote avisa, assim nada chega duas vezes. O silêncio e o "
              "\u201cnão perturbe\u201d também valem para o Telegram."},
    "Con stickers de Wave": {"en": "With Wave stickers", "pt": "Com figurinhas do Wave"},
    "Wave festeja cuando algo termina y se pone triste si falla. Si elegiste una imagen propia en Mascota, va esa.": {"en": "Wave celebrates when something finishes and gets sad if it fails. If you picked your own image in Mascot, that one goes instead.", "pt": "O Wave comemora quando algo termina e fica triste se falha. Se você escolheu uma imagem própria em Mascote, vai essa."},
    "Mensaje en vivo": {"en": "Live message", "pt": "Mensagem ao vivo"},
    "Un mensaje fijado arriba del chat que se va actualizando, sin sonar, con cómo va cada sesión: qué hace, cuántas tareas terminó y cuánto le falta. Lo que suena son los avisos cortos de abajo, cuando algo termina o necesita tu permiso.": {"en": "A message pinned at the top of the chat that keeps updating, silently, with how each session is going: what it's doing, how many tasks it finished and how long is left. The short alerts below are the ones that make a sound, when something finishes or needs your permission.", "pt": "Uma mensagem fixada no topo do chat que vai se atualizando, sem tocar, com como vai cada sessão: o que está fazendo, quantas tarefas terminou e quanto falta. O que toca são os avisos curtos de baixo, quando algo termina ou precisa da sua permissão."},
    # --- el mensaje en vivo de Telegram (envivo.py) ---
    "Tus sesiones": {"en": "Your sessions", "pt": "Suas sessões"},
    "esperando tu permiso": {"en": "waiting for your permission", "pt": "esperando sua permissão"},
    "{hechas} de {total}": {"en": "{hechas} of {total}", "pt": "{hechas} de {total}"},
    "{n} min": {"en": "{n} min", "pt": "{n} min"},
    "faltan ~{n} min": {"en": "~{n} min left", "pt": "faltam ~{n} min"},
    "1 agente": {"en": "1 agent", "pt": "1 agente"},
    "{n} agentes": {"en": "{n} agents", "pt": "{n} agentes"},
    "trabajando": {"en": "working", "pt": "trabalhando"},
    "terminó recién": {"en": "just finished", "pt": "acabou de terminar"},
    "terminó hace {n} min": {"en": "finished {n} min ago", "pt": "terminou há {n} min"},
    "y {n} más": {"en": "and {n} more", "pt": "e mais {n}"},
    "Volviste a la compu": {"en": "You're back at the computer", "pt": "Você voltou ao computador"},
    "En pausa": {"en": "Paused", "pt": "Em pausa"},
    "✓ Mensaje enviado: mirá tu Telegram.": {"en": "✓ Message sent: check your Telegram.",
                                            "pt": "✓ Mensagem enviada: olhe o seu Telegram."},
    "No se pudo mandar ({error}).": {"en": "Couldn't send it ({error}).", "pt": "Não foi possível mandar ({error})."},
    "Mandando…": {"en": "Sending…", "pt": "Mandando…"},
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
    # --- permisos desde Telegram --------------------------------------------------------------
    "Permisos": {"en": "Permissions", "pt": "Permissões"},
    "Permitido desde Telegram ✓": {"en": "Allowed from Telegram ✓", "pt": "Permitido pelo Telegram ✓"},
    "Denegado desde Telegram": {"en": "Denied from Telegram", "pt": "Negado pelo Telegram"},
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
    'Al estirarla': {
        "en": 'When expanded',
        "pt": 'Ao esticar'},
    'Al hacer clic': {
        "en": 'On click',
        "pt": 'Ao clicar'},
    'Al pasar el mouse': {
        "en": 'On hover',
        "pt": 'Ao passar o mouse'},
    'Al pie, con un clic se abre la sección Uso.': {
        "en": 'At the bottom; one click opens the Usage section.',
        "pt": 'No rodapé; um clique abre a seção Uso.'},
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
    'En la pastilla': {
        "en": 'In the pill',
        "pt": 'Na pílula'},
    'Esconderla si no hay ningún chat activo': {
        "en": 'Hide it when no chat is active',
        "pt": 'Escondê-la se nenhum chat estiver ativo'},
    'También si Claude está cerrado. Vuelve sola apenas un chat se mueve.': {
        "en": 'Also when Claude is closed. It comes back on its own as soon as a chat moves.',
        "pt": 'Também se o Claude estiver fechado. Volta sozinha assim que um chat se mexer.'},
    'La pastilla de vidrio con tus sesiones de Claude Code: se estira para ver el detalle y se puede arrastrar a cualquier borde de la pantalla. Los cambios se ven al instante.': {
        "en": 'The glass pill with your Claude Code sessions: it expands to show the details and you can drag it to any edge of the screen. Changes apply instantly.',
        "pt": 'A pílula de vidro com suas sessões do Claude Code: se estica para ver os detalhes e dá para arrastá-la para qualquer borda da tela. As mudanças aparecem na hora.'},
    'Achicarla a una rayita si no hay nada que mirar': {
        "en": 'Shrink it to a thin line when there is nothing to see',
        "pt": 'Encolhê-la a um risquinho quando não há nada para ver'},
    'Se despliega al pasarle el mouse o cuando Claude pide permiso o termina, y vuelve a ser rayita sola.': {
        "en": 'It unfolds when you hover over it or when Claude asks for permission or finishes, and shrinks back on its own.',
        "pt": 'Abre ao passar o mouse ou quando o Claude pede permissão ou termina, e volta a ser risquinho sozinha.'},
    'Los ojos de tu mascota': {
        "en": "Your mascot's eyes",
        "pt": 'Os olhos do seu mascote'},
    'Los ojos siguen al mouse': {
        "en": 'The eyes follow the mouse',
        "pt": 'Os olhos seguem o mouse'},
    'Mostrar la Dynamic Island': {
        "en": 'Show the Dynamic Island',
        "pt": 'Mostrar a Dynamic Island'},
    'Se estira': {
        "en": 'Expands',
        "pt": 'Se estica'},
    'Sesiones a la vista': {
        "en": 'Sessions shown',
        "pt": 'Sessões à vista'},
    'Tiempo que falta': {
        "en": 'Time left',
        "pt": 'Tempo que falta'},
    'Trabajando': {
        "en": 'Working',
        "pt": 'Trabalhando'},
    'Una estimación con tus turnos anteriores; se corrige sola mientras Claude trabaja.': {
        "en": 'An estimate from your previous turns; it corrects itself while Claude works.',
        "pt": 'Uma estimativa com seus turnos anteriores; ela se corrige sozinha enquanto o Claude trabalha.'},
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
    'No hay sesiones de Claude Code en la última media hora': {
        "en": 'No Claude Code sessions in the last half hour',
        "pt": 'Nenhuma sessão do Claude Code na última meia hora'},
    'Pensando {tiempo}': {
        "en": 'Thinking {tiempo}',
        "pt": 'Pensando {tiempo}'},
    'Sesiones de Claude Code': {
        "en": 'Claude Code sessions',
        "pt": 'Sessões do Claude Code'},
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
}

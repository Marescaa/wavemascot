"""Transcripts de Claude Code inventados, para las capturas del README.

La isla y Uso leen los transcripts de ~/.claude/projects. Para las capturas no se leen los tuyos:
se escribe medio año de sesiones de mentira (proyectos, turnos, tokens, herramientas y listas de tareas) en la
carpeta de usuario temporal, más las sesiones "de ahora" para la isla: dos de Claude Code trabajando, y una de Codex
y otra de Cursor en espera (otros_agentes).
Todo sale de una semilla fija: las capturas no cambian entre una corrida y otra salvo por la hora.
"""

from __future__ import annotations

import json
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path

DIAS = 182
# (nombre del proyecto, peso: cuánto se usa)
PROYECTOS = [("shop-frontend", 5), ("payments-api", 4), ("recipes-app", 3), ("data-pipeline", 2), ("blog", 1)]
MODELOS = [("claude-opus-5-5", 6), ("claude-sonnet-5-5", 3), ("claude-haiku-5-5", 1)]
HERRAMIENTAS = [("Read", 8), ("Edit", 6), ("Bash", 5), ("Grep", 4), ("Write", 2), ("Glob", 2), ("WebSearch", 1)]

# Las sesiones de ahora, por idioma: (proyecto, título, estado)
AHORA = {
    "en": [("shop-frontend", "Add checkout with saved cards"), ("payments-api", "Fix the flaky webhook tests"),
           ("recipes-app", "Translate onboarding to Portuguese"), ("blog", "New post about caching")],
    "es": [("shop-frontend", "Agregar el pago con tarjetas guardadas"),
           ("payments-api", "Arreglar los tests del webhook que fallan"),
           ("recipes-app", "Traducir el onboarding al portugués"), ("blog", "Nota nueva sobre la caché")],
    "pt": [("shop-frontend", "Adicionar pagamento com cartões salvos"),
           ("payments-api", "Corrigir os testes instáveis do webhook"),
           ("recipes-app", "Traduzir o onboarding para português"), ("blog", "Post novo sobre cache")],
}


def iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def elegir(azar: random.Random, opciones):
    return azar.choices([o for o, _ in opciones], weights=[p for _, p in opciones])[0]


class Escritor:
    """Arma las líneas de un transcript con el formato de Claude Code (lo justo que leen seguimiento y
    estadisticas)."""

    def __init__(self, azar: random.Random, sesion: str, proyecto: str):
        self.azar, self.sesion, self.proyecto = azar, sesion, proyecto
        self.cwd = f"/home/dev/code/{proyecto}"
        self.lineas: list[dict] = []
        self.n = 0
        self.contexto = azar.randint(12_000, 20_000)
        self.modelo = elegir(azar, MODELOS)

    def ident(self, prefijo: str) -> str:
        self.n += 1
        return f"{prefijo}_{self.sesion[:8]}{self.n:05d}"

    def base(self, tipo: str, t: float) -> dict:
        return {"type": tipo, "sessionId": self.sesion, "cwd": self.cwd, "timestamp": iso(t)}

    def titulo(self, texto: str) -> None:
        self.lineas.append({"type": "ai-title", "sessionId": self.sesion, "aiTitle": texto})

    def pedido(self, t: float, texto: str) -> None:
        d = self.base("user", t)
        d["message"] = {"role": "user", "content": texto}
        self.lineas.append(d)

    def respuesta(self, t: float, herramienta: str | None = None, entrada: dict | None = None,
                  fin: bool = False) -> str | None:
        az = self.azar
        nuevo = az.randint(800, 6_000)
        salida = az.randint(150, 1_400) if not fin else az.randint(300, 900)
        uso = {"input_tokens": az.randint(3, 40), "cache_creation_input_tokens": nuevo,
               "cache_read_input_tokens": self.contexto, "output_tokens": salida}
        self.contexto = min(180_000, self.contexto + nuevo + salida)
        contenido: list[dict] = [{"type": "text", "text": "…"}]
        uso_id = None
        if herramienta:
            uso_id = self.ident("toolu")
            contenido.append({"type": "tool_use", "id": uso_id, "name": herramienta, "input": entrada or {}})
        d = self.base("assistant", t)
        d["message"] = {"id": self.ident("msg"), "model": self.modelo, "role": "assistant", "content": contenido,
                        "usage": uso, "stop_reason": "end_turn" if fin else "tool_use"}
        self.lineas.append(d)
        return uso_id

    def resultado(self, t: float, uso_id: str) -> None:
        d = self.base("user", t)
        d["message"] = {"role": "user", "content": [{"type": "tool_result", "tool_use_id": uso_id, "content": "ok"}]}
        self.lineas.append(d)

    def turno(self, t: float, duracion: float, con_lista: bool = False, cortar_en: float | None = None) -> float:
        """Un turno entero (o cortado a los cortar_en segundos, para una sesión que sigue trabajando).
        Devuelve la hora de la última línea."""
        az = self.azar
        self.pedido(t, "x" * az.randint(40, 600))
        pasos = max(2, int(duracion / az.uniform(12, 30)))
        tareas = az.randint(4, 6) if con_lista else 0
        hechas = 0
        ultima = t
        for i in range(pasos):
            momento = t + duracion * (i + 1) / (pasos + 1)
            if cortar_en is not None and momento - t > cortar_en:
                return ultima
            if tareas and (i == 0 or (i % max(1, pasos // tareas) == 0 and hechas < tareas)):
                if i:
                    hechas += 1
                lista = [{"content": f"paso {k}", "status": "completed" if k < hechas else
                          "in_progress" if k == hechas else "pending"} for k in range(tareas)]
                uso_id = self.respuesta(momento, "TodoWrite", {"todos": lista})
            else:
                uso_id = self.respuesta(momento, elegir(az, HERRAMIENTAS))
            ultima = momento
            if cortar_en is not None and momento + 2 - t > cortar_en:
                return ultima  # la herramienta todavía está corriendo
            self.resultado(momento + az.uniform(0.5, 4), uso_id)
            ultima = momento + 2
        if cortar_en is not None:
            return ultima
        self.respuesta(t + duracion, fin=True)
        return t + duracion

    def guardar(self, carpeta: Path, mtime: float) -> Path:
        carpeta.mkdir(parents=True, exist_ok=True)
        ruta = carpeta / f"{self.sesion}.jsonl"
        with open(ruta, "w", encoding="utf-8") as f:
            for d in self.lineas:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
        os.utime(ruta, (mtime, mtime))
        return ruta


def carpeta_de(raiz: Path, proyecto: str) -> Path:
    return raiz / f"-home-dev-code-{proyecto}"


def duracion_turno(azar: random.Random) -> float:
    return max(8.0, min(1500.0, azar.lognormvariate(4.4, 0.85)))  # mediana ~80 s, algunos de 10+ minutos


def historia(raiz: Path, ahora: float, semilla: int = 7) -> None:
    """Medio año de sesiones terminadas: más los días de semana, con rachas de proyectos."""
    az = random.Random(semilla)
    hoy = datetime.fromtimestamp(ahora).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    for dia in range(DIAS, -1, -1):
        inicio_dia = hoy - dia * 86400
        semana = datetime.fromtimestamp(inicio_dia).weekday()
        if az.random() > (0.82 if semana < 5 else 0.35) and dia:
            continue
        # el uso va creciendo de a poco con los meses
        sesiones = az.randint(1, 3) + (1 if dia < 60 else 0) + (1 if dia < 14 and az.random() < 0.5 else 0)
        if dia == 0:
            # Hoy no se deja al azar: Uso abre en "Hoy" y la captura saldría casi vacía según la hora. Tres
            # sesiones repartidas en hasta 6 h antes de un rato antes de ahora, sin empezar antes de las 8:30 si
            # hay lugar. (Antes de las 2:30 no entra ninguna: a esa hora "Hoy" sale vacío.)
            hasta = ahora - 2.5 * 3600
            desde = max(inicio_dia, min(inicio_dia + 8.5 * 3600, hasta - 6 * 3600))
            sesiones = 3 if hasta > desde else 0
        for k in range(sesiones):
            t = inicio_dia + az.uniform(9, 20) * 3600
            if dia == 0:
                t = desde + (hasta - desde) * (k + az.uniform(0.05, 0.6)) / sesiones
            if t > ahora - 1.5 * 3600:  # lo último lo ponen las sesiones de ahora
                continue
            proyecto = elegir(az, PROYECTOS)
            e = Escritor(az, f"{az.getrandbits(64):016x}{az.getrandbits(64):016x}", proyecto)
            for _ in range(az.randint(3, 10)):
                # que ninguna quede "activa" (seguimiento.ACTIVA = 30 min, y un turno dura hasta 25 min):
                # en la isla van solo las tres de ahora
                if t > ahora - 60 * 60:
                    break
                fin = e.turno(t, duracion_turno(az), con_lista=az.random() < 0.4)
                t = fin + az.uniform(30, 900)
            if e.lineas:
                e.guardar(carpeta_de(raiz, proyecto), fin)


def sesiones_de_ahora(raiz: Path, ahora: float, idioma: str, semilla: int = 11) -> None:
    """Dos sesiones trabajando: una con lista de tareas, otra con un subagente."""
    az = random.Random(semilla)
    (p1, t1), (p2, t2), *_ = AHORA[idioma]

    # 1) Trabajando hace 2 min 40 s, con la lista de tareas por la mitad
    e = Escritor(az, "a1" * 16, p1)
    e.titulo(t1)
    t = ahora - 55 * 60
    for _ in range(4):
        t = e.turno(t, duracion_turno(az)) + az.uniform(60, 300)
    e.turno(ahora - 160, 230, cortar_en=150)
    for cuando, hechas in ((150, 0), (110, 1), (70, 2), (25, 3)):  # la lista de tareas: va por la 4 de 5
        lista = [{"content": f"paso {k}", "status": "completed" if k < hechas else
                  "in_progress" if k == hechas else "pending"} for k in range(5)]
        e.respuesta(ahora - cuando + 1, "TodoWrite", {"todos": lista})
    e.lineas.sort(key=lambda d: d.get("timestamp", ""))
    e.respuesta(ahora - 4, "Edit")  # lo que está haciendo justo ahora
    e.guardar(carpeta_de(raiz, p1), ahora - 3)

    # 2) Trabajando hace 48 s, con un subagente corriendo
    e = Escritor(az, "b2" * 16, p2)
    e.titulo(t2)
    t = ahora - 25 * 60
    for _ in range(3):
        t = e.turno(t, duracion_turno(az)) + az.uniform(60, 200)
    e.turno(ahora - 48, 300, cortar_en=40)
    e.respuesta(ahora - 3, "Bash")
    ruta = e.guardar(carpeta_de(raiz, p2), ahora - 2)
    agentes = ruta.with_suffix("") / "subagents"
    agentes.mkdir(parents=True, exist_ok=True)
    sub = Escritor(az, "c3" * 16, p2)
    for i in range(4):
        sub.respuesta(ahora - 40 + i * 9, "Grep")
    for d in sub.lineas:
        d["isSidechain"] = True
    sub.sesion = "agent-explore"
    sub.guardar(agentes, ahora - 4)
    (agentes / "agent-explore.meta.json").write_text(json.dumps({"finished": False}))


def otros_agentes(casa: Path, ahora: float, idioma: str) -> None:
    """Una sesión de Codex y otra de Cursor, en espera, en la carpeta de usuario temporal."""
    (p1, t1), (p2, t2) = AHORA[idioma][2:]
    ident = "019a0000-0000-7000-8000-000000000001"
    fin = ahora - 6 * 60
    uso = {"input_tokens": 212_000, "cached_input_tokens": 168_000, "output_tokens": 9_400}
    lineas = [(fin - 900, "session_meta", {"id": ident, "session_id": ident, "cwd": f"/home/dev/code/{p1}", "source": "cli"}),
              (fin - 240, "event_msg", {"type": "task_started"}),
              (fin - 240, "event_msg", {"type": "user_message", "message": t1}),
              (fin, "event_msg", {"type": "token_count", "info": {"total_token_usage": uso, "last_token_usage": uso}}),
              (fin, "event_msg", {"type": "task_complete"})]
    ruta = casa / ".codex" / "sessions" / f"{datetime.fromtimestamp(ahora):%Y/%m/%d}" / f"rollout-{ident}.jsonl"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("".join(json.dumps({"timestamp": iso(t), "type": tipo, "payload": datos}) + "\n"
                            for t, tipo, datos in lineas), encoding="utf-8")
    os.utime(ruta, (fin, fin))
    ruta = casa / ".wavemascot" / "cursor" / "demo.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"titulo": t2, "cwd": f"/home/dev/code/{p2}", "inicio": ahora - 1500,
                                "prompt": ahora - 700, "fin": ahora - 11 * 60}, ensure_ascii=False), encoding="utf-8")


def limites(casa: Path, ahora: float) -> None:
    """Los límites del plan de Claude, como los anota el complemento de Claude Code (limites.py)."""
    ruta = casa / ".wavemascot" / "cache" / "limites-claude.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"hora": ahora * 1000, "limites": [
        {"kind": "five_hour", "percentUsed": 42, "resetsAt": iso(ahora + 4 * 3600 + 36 * 60)},
        {"kind": "seven_day", "percentUsed": 13, "resetsAt": iso(ahora + 94 * 3600)}]}), encoding="utf-8")


def semana(idioma: str) -> dict:
    """Una semana redonda para "Tu semana con Claude" (lo que devuelve wrapped.resumir)."""
    import wrapped

    dias = [h * 3600 for h in (4.2, 5.6, 3.1, 6.4, 4.9, 1.2, 0.6)]
    peso = [0, 0, 0, 0, 0, 0, 0, 0, 1, 4, 7, 6, 3, 2, 5, 8, 11, 7, 4, 2, 1, 1, 0, 0]
    horas = [sum(dias) * x / sum(peso) for x in peso]
    return {"lunes": wrapped.ultima_semana(), "tokens": 18_100_000, "anterior": 14_300_000, "trabajo": sum(dias),
            "dias": dias, "horas": horas, "pico": peso.index(max(peso)), "pedidos": 212, "sesiones": 34,
            "modelos": [("Opus 5.5", 11_900_000), ("Sonnet 5.5", 4_800_000), ("Haiku 5.5", 1_400_000)],
            "de_modelos": 18_100_000,
            "proyectos": [("shop-frontend", 11.4 * 3600), ("payments-api", 8.2 * 3600), ("recipes-app", 3.9 * 3600)],
            "largo": {"segundos": 47 * 60, "titulo": AHORA[idioma][0][1]}}


def proyectos(ahora: float) -> dict:
    """Tres repositorios inventados para la sección Proyectos (lo que devuelve proyectos.Revisor.leer)."""
    from repos import Carpeta, Rama, Repo

    dia, casa = 86400, "/home/dev/code/"
    tienda = [Carpeta(casa + "shop-frontend", "main", principal=True), Carpeta(casa + "shop-checkout", "saved-cards", 3)]
    pagos = [Carpeta(casa + "payments-api", "webhook-retries", 1, principal=True)]
    recetas = [Carpeta(casa + "recipes-app", "main", principal=True)]
    comun = {"arriba": "origin/x", "en_remoto": True}
    return {"error": "", "repos": [
        Repo("a", "shop-frontend", "acme/shop-frontend", "https://github.com/acme/shop-frontend", "origin/main", "main", [
            Rama("main", ahora - 5 * 3600, base=True, carpeta=tienda[0], **comun),
            Rama("saved-cards", ahora - 1500, sin_subir=2, adelante=5, carpeta=tienda[1], **comun),
            Rama("faster-search", ahora - 2 * dia, adelante=3, atras=1, **comun),
            Rama("new-footer", ahora - 9 * dia, atras=12, **comun)], tienda, ahora - 90, ahora - 60),
        Repo("b", "payments-api", "acme/payments-api", "https://github.com/acme/payments-api", "origin/main", "main", [
            Rama("main", ahora - dia, base=True, sin_bajar=2, **comun),
            Rama("webhook-retries", ahora - 4000, adelante=4, carpeta=pagos[0])], pagos, ahora - 90, ahora - 4000),
        Repo("c", "recipes-app", "acme/recipes-app", "https://github.com/acme/recipes-app", "origin/main", "main", [
            Rama("main", ahora - 3 * dia, base=True, carpeta=recetas[0], **comun)], recetas, ahora - 90, ahora - 3 * dia)]}


def escribir(raiz: Path, idioma: str = "en", ahora: float | None = None) -> None:
    ahora = ahora or time.time()
    historia(raiz, ahora)
    sesiones_de_ahora(raiz, ahora, idioma)


if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        sys.exit("uso: python tools/datos_ejemplo.py <carpeta de destino>")
    destino = Path(sys.argv[1])
    escribir(destino)
    archivos = list(destino.rglob("*.jsonl"))
    print(len(archivos), "transcripts,", sum(f.stat().st_size for f in archivos) // 1024, "KB")

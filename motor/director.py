"""El director: la IA local propone el plan y lo ajusta por chat.

Con un modelo pequeño el problema no es que no entienda, es que cambia de más: se le pide otro color y de paso reescribe
el gancho. Por eso cada respuesta pasa por `proteger` y lo que se le contesta al usuario sale de comparar los dos
planes, no de lo que el modelo dice que hizo.
"""
import json
from collections import Counter

from motor import llm
from motor.plan import ACENTO, ESQUEMA, validar
from motor.texto import norm

SISTEMA = """Eres el director de edición de videos verticales. Decides QUÉ pasa y CUÁNDO; el motor dibuja.
Respondes SOLO con el JSON pedido, en el idioma en que se habla en el video.
- "frase": 1 a 4 palabras EXACTAS del guion. "seg": el segundo en que se dicen.
- gancho: título de dos líneas para los primeros 3 segundos.
- claves: de 2 a 6 palabras que van con el color de acento.
- golpes: de 2 a 5 momentos fuertes donde la cámara hace zoom.
- elementos: de 4 a 8 emojis de la lista, cada uno en la frase que nombra esa cosa (pago→credit card, mensaje→speech
  balloon, ventas→chart increasing, hora→alarm clock).
- titulos: hasta 3, para preguntas o ideas centrales.
- cta: el llamado a la acción del final.
- transiciones: números de toma donde cambiar con barrido."""

CHAT = """
Ahora conversas con el editor. Aplica SOLO lo que pide y devuelve el plan completo.
"preferencia": si pide algo para siempre, escríbelo como regla corta. Si no, cadena vacía."""

ESQUEMA_CHAT = {"type": "object", "required": ["preferencia", "plan"],
                "properties": {"preferencia": {"type": "string"}, "plan": ESQUEMA}}

# cada parte del plan solo se puede tocar si el mensaje la nombra
NOMBRAN = {
    "gancho": ("gancho", "inicio", "comienzo", "empieza", "hook", "primer", "apertura"),
    "cta": ("cta", "final", "llamado", "cierre", "termina"),
    "acento": ("color", "verde", "azul", "amarillo", "rojo", "dorado", "blanco"),
    "transiciones": ("transicion", "barrido", "cambio de toma"),
    "titulos": ("titulo", "pregunta"),
}
PIDE_TODO = ("todo", "rehaz", "otra vez", "de nuevo")
PIDE_QUITAR = ("quita", "elimina", "borra", "saca", "sin ", "menos", "reemplaza", "cambia")
PIDE_SIEMPRE = ("siempre", "nunca", "todos los videos", "en adelante", "cada video")

COLORES = {"azul": "#1E64C8", "verde": "#18B850", "amarillo": "#F2E21A", "rojo": "#E53935", "naranja": "#E8A040",
           "blanco": "#FFFFFF"}

EMOJI_DE = {"ventas": "chart increasing", "clientes": "busts in silhouette", "mensaje": "speech balloon",
            "tiempo": "stopwatch", "pago": "credit card", "gratis": "wrapped gift", "idea": "light bulb",
            "problema": "warning", "bot": "robot", "celular": "mobile phone", "meta": "bullseye"}


def _nombra(mensaje, opciones):
    return any(x in mensaje for x in opciones)


def _contexto(dicho, preferencias):
    texto = "\n".join(f"{t:5.1f}s  {frase}" for t, frase in dicho.frases())
    contexto = f"GUION (segundo · frase), {len(dicho.cortes)} tomas:\n{texto}"
    if preferencias:
        contexto += "\n\nPREFERENCIAS DEL USUARIO:\n- " + "\n- ".join(preferencias)
    return contexto


def plan_sin_ia(dicho):
    """Plan básico para cuando Ollama no está: palabras repetidas y emojis por diccionario."""
    largas = Counter(w for w in dicho.normales if len(w) > 4)
    claves = [w for w, _ in largas.most_common(4)]
    frases = dicho.frases()
    cierre = frases[-1][1].split()
    elementos = [dict(emoji=EMOJI_DE[n], frase=w["p"], seg=w["t"]) for w, n in zip(dicho.palabras, dicho.normales)
                 if n in EMOJI_DE]
    return dict(acento=ACENTO, claves=claves, gancho=None, titulos=[], elementos=elementos,
                golpes=[dict(frase=w["p"], seg=w["t"]) for w, n in zip(dicho.palabras, dicho.normales) if n in claves],
                cta=dict(l1=" ".join(cierre[:3]), l2=" ".join(cierre[3:5]), frase=" ".join(cierre[:2]), seg=frases[-1][0]),
                transiciones=list(range(1, len(dicho.cortes))))


def proponer(dicho, preferencias=()):
    if not llm.disponible():
        return validar(plan_sin_ia(dicho), dicho)
    mensajes = [{"role": "system", "content": SISTEMA},
                {"role": "user", "content": _contexto(dicho, preferencias) + "\n\nPropón el plan completo."}]
    return validar(llm.chat(mensajes, ESQUEMA), dicho)


def proteger(antes, propuesto, mensaje):
    """Devuelve a su sitio lo que el modelo cambió sin que nadie lo pidiera."""
    mensaje = norm(mensaje)
    if _nombra(mensaje, PIDE_TODO):
        return []
    devueltos = []
    for campo, nombres in NOMBRAN.items():
        if not _nombra(mensaje, nombres) and propuesto.get(campo) != antes.get(campo):
            propuesto[campo] = antes.get(campo)
            devueltos.append(campo)
    if not _nombra(mensaje, PIDE_QUITAR):
        quedan = {(e["emoji"], round(e["seg"])) for e in propuesto["elementos"]}
        perdidos = [e for e in antes["elementos"] if (e["emoji"], round(e["seg"])) not in quedan]
        if perdidos:
            propuesto["elementos"] = perdidos + propuesto["elementos"]
            devueltos.append("emojis")
    return devueltos


def color_pedido(mensaje):
    """El último color que se nombra: «cambia el color verde por azul» → azul. None si no habla de color."""
    dichas = norm(mensaje).split()
    nombrados = [COLORES[p] for p in dichas if p in COLORES]
    return nombrados[-1] if nombrados and "color" in dichas else None


def cambios(antes, despues):
    """Lo que cambió de verdad entre dos planes, para contárselo al usuario."""
    tenia, tiene = (Counter(e["emoji"] for e in p["elementos"]) for p in (antes, despues))
    lista = [f"+ {e}" for e in tiene - tenia] + [f"− {e}" for e in tenia - tiene]
    for campo in ("gancho", "cta"):
        if antes[campo] != despues[campo] and despues[campo]:
            lista.append(f"{campo}: «{despues[campo]['l1']} / {despues[campo]['l2']}»")
    if antes["acento"] != despues["acento"]:
        lista.append(f"color {despues['acento']}")
    for campo in ("golpes", "titulos", "claves", "transiciones"):
        if antes[campo] != despues[campo]:
            lista.append(f"{campo}: {len(antes[campo])} → {len(despues[campo])}")
    return lista


def conversar(plan, dicho, mensaje, historial=(), preferencias=()):
    """Aplica un pedido del chat. Devuelve (plan nuevo, respuesta, regla permanente o None)."""
    estado = _contexto(dicho, preferencias) + "\n\nPLAN ACTUAL:\n" + json.dumps(plan, ensure_ascii=False)
    mensajes = [{"role": "system", "content": SISTEMA + CHAT}, {"role": "user", "content": estado},
                {"role": "assistant", "content": "Entendido. ¿Qué ajusto?"},
                *list(historial)[-6:], {"role": "user", "content": mensaje}]
    salida = llm.chat(mensajes, ESQUEMA_CHAT, temperatura=0.2)

    proteger(plan, salida["plan"], mensaje)
    color = color_pedido(mensaje)
    if color:       # con «pon el color azul» el modelo a veces devolvía el mismo plan
        salida["plan"]["acento"] = color
    nuevo, avisos = validar(salida["plan"], dicho)
    hechos = cambios(plan, nuevo)
    respuesta = "Listo: " + " · ".join(hechos) if hechos else "No cambié nada en el plan."
    if avisos:
        respuesta += "\nNo pude: " + "; ".join(avisos)
    regla = salida["preferencia"].strip() if _nombra(norm(mensaje), PIDE_SIEMPRE) else ""
    return nuevo, respuesta, regla or None

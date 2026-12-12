"""El plan de edición: lo único que la IA puede escribir.

El modelo no dibuja ni genera código. Llena este JSON, con forma fija, y `validar` lo revisa antes de que el motor lo
use. Un modelo de 7B se equivoca seguido (frases que nadie dijo, emojis que no existen, dos títulos encima), así que
las reglas viven aquí y no en el prompt.
"""
import copy
import difflib
import re
import textwrap

from motor.texto import norm

ENTRADAS = ["pop", "gira", "cae", "sube"]
SONIDOS = ["pop", "whoosh", "coins", "correcto", "clic", "sparkle", "ui"]
EMOJIS = ["money bag", "credit card", "chart increasing", "chart decreasing", "bar chart", "rocket", "fire",
          "light bulb", "trophy", "check mark button", "cross mark", "warning", "stopwatch", "alarm clock", "calendar",
          "mobile phone", "laptop", "robot", "speech balloon", "envelope", "bell", "megaphone", "link", "gear", "key",
          "shopping cart", "package", "wrapped gift", "eyes", "brain", "star", "busts in silhouette", "bullseye"]
ACENTO = "#F2E21A"

MAXIMO = dict(claves=6, golpes=5, elementos=8, titulos=3)
FIN_GANCHO = 3.0         # segundos
DURA_TITULO = 2.2
ENTRE_GOLPES = 1.5
JUNTOS = 2               # elementos vivos a la vez
REPITE_SONIDO = 0.4


def _objeto(**campos):
    return {"type": "object", "properties": campos, "required": list(campos)}


def _lista(de):
    return {"type": "array", "items": de}


_texto, _numero = {"type": "string"}, {"type": "number"}
_titulo = _objeto(l1=_texto, l2=_texto, frase=_texto, seg=_numero)
ESQUEMA = _objeto(
    acento=_texto,
    claves=_lista(_texto),
    gancho=_titulo,
    golpes=_lista(_objeto(frase=_texto, seg=_numero)),
    elementos=_lista(_objeto(emoji={"type": "string", "enum": EMOJIS}, frase=_texto, seg=_numero, dur=_numero,
                             entra={"type": "string", "enum": ENTRADAS}, sonido={"type": "string", "enum": SONIDOS})),
    titulos=_lista(_titulo),
    cta=_titulo,
    transiciones=_lista({"type": "integer"}),
)


class Dicho:
    """Lo que se dice en el video, con tiempos, y en qué segundo empieza cada toma."""

    def __init__(self, palabras, cortes=(0.0,)):
        self.palabras = palabras        # [{p, t, f}]
        self.normales = [norm(w["p"]) for w in palabras]
        self.cortes = list(cortes)

    def frases(self):
        """Corta en pausas, puntos o cada 12 palabras. Es la columna de texto que lee el modelo."""
        salida, actual = [], []
        for w, sigue in zip(self.palabras, self.palabras[1:] + [None]):
            actual.append(w)
            pausa = sigue is None or sigue["t"] - w["f"] > 0.35
            if pausa or w["p"].endswith((".", "?", "!")) or len(actual) >= 12:
                salida.append((actual[0]["t"], " ".join(x["p"] for x in actual)))
                actual = []
        return salida

    def buscar(self, frase, seg=None):
        """(segundo, palabras exactas) de una frase, aunque el modelo la haya escrito un poco distinta.

        Si se dice varias veces, gana la más cercana a `seg`.
        """
        buscada = norm(frase).split()
        n = len(buscada)
        if not n:
            return None
        minimo = 0.8 if n == 1 else 0.6     # con una palabra suelta, «rápido» se parecía a «privado»
        mejor, donde = 0.0, None
        for i in range(len(self.normales) - n + 1):
            igual = difflib.SequenceMatcher(None, " ".join(self.normales[i:i + n]), " ".join(buscada)).ratio()
            if igual < minimo:
                continue
            if seg is not None:
                igual -= 0.01 * abs(self.palabras[i]["t"] - float(seg))
            if igual > mejor:
                mejor, donde = igual, i
        if donde is None:
            return None
        return self.palabras[donde]["t"], " ".join(w["p"] for w in self.palabras[donde:donde + n])


class Revision:
    """Pasa un plan por las reglas. Lo que no cumple se corrige o se quita, y queda dicho en `avisos`."""

    def __init__(self, plan, dicho):
        self.plan = copy.deepcopy(plan)
        self.dicho = dicho
        self.avisos = []
        for campo in (*MAXIMO, "transiciones"):
            self.plan[campo] = self.plan.get(campo) or []

    def correr(self):
        self._color()
        self._claves()
        self._golpes()
        self._gancho_y_cta()
        self._titulos()
        self._elementos()
        tomas = len(self.dicho.cortes)
        self.plan["transiciones"] = sorted({i for i in self.plan["transiciones"] if 0 < i < tomas})
        return self.plan, self.avisos

    def _ubicar(self, cosa, que):
        """Ancla algo del plan al segundo en que de verdad se dice. False si nadie lo dice."""
        frase = cosa.get("frase", "")
        if len(frase.split()) > 4:      # mandó la oración entera: basta con su inicio
            frase = " ".join(frase.split()[:3])
        hallada = self.dicho.buscar(frase, cosa.get("seg"))
        if hallada is None:
            self.avisos.append(f"quité {que} «{frase}»: no se dice en el video")
            return False
        cosa["seg"], cosa["frase"] = hallada
        return True

    def _color(self):
        color = str(self.plan.get("acento", "")).upper()
        if not re.fullmatch(r"#[0-9A-F]{6}", color):
            self.avisos.append(f"color «{self.plan.get('acento')}» no válido")
            color = ACENTO
        self.plan["acento"] = color

    def _claves(self):
        dichas = [c for c in dict.fromkeys(map(norm, self.plan["claves"])) if c in self.dicho.normales]
        self.plan["claves"] = dichas[:MAXIMO["claves"]]

    def _golpes(self):
        ubicados = sorted((g for g in self.plan["golpes"] if self._ubicar(g, "golpe")), key=lambda g: g["seg"])
        separados = []
        for g in ubicados:
            if not separados or g["seg"] - separados[-1]["seg"] > ENTRE_GOLPES:
                separados.append(g)
        self.plan["golpes"] = separados[:MAXIMO["golpes"]]

    def _gancho_y_cta(self):
        for campo in ("gancho", "cta"):
            titulo = self.plan.get(campo)
            if titulo and titulo.get("l1") and self._ubicar(titulo, campo):
                titulo["l1"], titulo["l2"] = _recortar(titulo["l1"], 28), _recortar(titulo["l2"], 22)
            else:
                self.plan[campo] = None
        if self.plan["gancho"] is None and self.dicho.palabras:     # nunca se abre con la cara sola
            primera = self.dicho.frases()[0][1].split()
            self.plan["gancho"] = dict(l1=" ".join(primera[:3]), l2=" ".join(primera[3:6]) or primera[-1],
                                       frase=" ".join(primera[:2]))
            self.avisos.append("puse de gancho la primera frase")
        if self.plan["gancho"]:
            self.plan["gancho"]["seg"] = 0.0

    def _titulos(self):
        gancho, cta = self.plan["gancho"], self.plan["cta"]
        libres = []
        for t in self.plan["titulos"]:
            if not t.get("l1") or not self._ubicar(t, "título"):
                continue
            repite = gancho and (t["seg"] <= FIN_GANCHO or norm(t["l2"]) == norm(gancho["l2"]))
            choca = cta and t["seg"] + DURA_TITULO >= cta["seg"]
            if repite or choca:
                otro = "gancho" if repite else "CTA"
                self.avisos.append(f"quité el título «{t['l1']} {t['l2']}»: se cruza con el {otro}")
            else:
                libres.append(t)
        self.plan["titulos"] = libres[:MAXIMO["titulos"]]

    def _elementos(self):
        validos = []
        for e in self.plan["elementos"]:
            emoji = resolver_emoji(e.get("emoji", ""))
            if emoji is None:
                self.avisos.append(f"no tengo el emoji «{e.get('emoji')}»")
            elif self._ubicar(e, f"el emoji {emoji} en"):
                e["emoji"] = emoji
                e["dur"] = min(max(float(e.get("dur") or 1.5), 0.8), 3.0)
                e["entra"] = e.get("entra") if e.get("entra") in ENTRADAS else "pop"
                e["sonido"] = e.get("sonido") if e.get("sonido") in SONIDOS else "pop"
                validos.append(e)

        puestos = []
        for e in sorted(validos, key=lambda e: e["seg"]):
            if sum(o["seg"] + o["dur"] > e["seg"] for o in puestos) >= JUNTOS:
                self.avisos.append(f"quité «{e['emoji']}»: ya había {JUNTOS} en pantalla")
                continue
            if any(o["sonido"] == e["sonido"] and e["seg"] - o["seg"] < REPITE_SONIDO for o in puestos):
                e["sonido"] = "pop" if e["sonido"] != "pop" else "sparkle"
            puestos.append(e)
        self.plan["elementos"] = puestos[:MAXIMO["elementos"]]


def _recortar(texto, largo):
    """Hasta la última palabra completa que cabe."""
    return textwrap.shorten(texto, largo, placeholder="") or texto[:largo]


def resolver_emoji(nombre):
    cercanos = difflib.get_close_matches(nombre.lower().replace("_", " ").strip(), EMOJIS, 1, 0.75)
    return cercanos[0] if cercanos else None


def validar(plan, dicho):
    return Revision(plan, dicho).correr()

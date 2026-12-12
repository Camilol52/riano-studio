"""Revisar la edición antes de renderizar.

Cada vez que un video salía con algo mal, la corrección se volvía una regla y la regla una revisión de este archivo.
Un error frena la entrega; un aviso es para mirarlo.

Las posiciones van en fracción de pantalla: (0, 0) arriba a la izquierda, (1, 1) abajo a la derecha.
"""
from dataclasses import dataclass, field
from itertools import combinations

from motor.texto import norm

# lo que Instagram deja libre: abajo van la cuenta y el texto del post, a la derecha los botones
ZONA = (0.06, 0.10, 0.86, 0.80)
SUBTITULO_Y = (0.70, 0.78)
APOYOS_MINIMOS = 0.45
HOLGURA = 0.01


@dataclass
class Capa:
    tipo: str                    # texto, subtitulo, grafico o escena
    nombre: str
    desde: float
    hasta: float
    caja: tuple = (0, 0, 1, 1)   # x0, y0, x1, y1

    def a_la_vez(self, otra):
        return min(self.hasta, otra.hasta) - max(self.desde, otra.desde) > 0.05


@dataclass
class Edicion:
    dura: float
    capas: list
    caras: list = field(default_factory=list)      # (desde, hasta, caja) por plano
    cortes: list = field(default_factory=list)     # segundos donde cambia la toma
    sonidos: list = field(default_factory=list)    # (segundo, tipo)


def _solape(a, b):
    ancho = min(a[2], b[2]) - max(a[0], b[0])
    alto = min(a[3], b[3]) - max(a[1], b[1])
    return max(0, ancho) * max(0, alto)


def rostro_libre(ed):
    for capa in _sueltas(ed):
        for desde, hasta, cara in ed.caras:
            if capa.desde < hasta and desde < capa.hasta and _solape(capa.caja, cara) > 0:
                yield f"«{capa.nombre}» tapa el rostro en {max(desde, capa.desde):.1f} s"
                break


def zona_segura(ed):
    for capa in _sueltas(ed):
        x0, y0, x1, y1 = capa.caja
        lados = [(x0 < ZONA[0] - HOLGURA, "izquierda"), (y0 < ZONA[1] - HOLGURA, "arriba"),
                 (x1 > ZONA[2] + HOLGURA, "derecha"), (y1 > ZONA[3] + HOLGURA, "abajo")]
        fuera = [lado for se_sale, lado in lados if se_sale]
        if fuera:
            yield f"«{capa.nombre}» queda fuera de la zona visible ({', '.join(fuera)})"


def nada_cruza_un_corte(ed):
    for capa in ed.capas:
        if capa.tipo == "grafico" and any(capa.desde + 0.05 < c < capa.hasta - 0.05 for c in ed.cortes):
            yield f"«{capa.nombre}» sigue en pantalla después de un cambio de toma"


def subtitulos_en_su_franja(ed):
    for capa in ed.capas:
        centro = (capa.caja[1] + capa.caja[3]) / 2
        if capa.tipo == "subtitulo" and not SUBTITULO_Y[0] <= centro <= SUBTITULO_Y[1]:
            yield f"el subtítulo «{capa.nombre}» está en y {centro:.2f}"


def sin_textos_repetidos(ed):
    titulos = [c for c in ed.capas if c.tipo == "texto"]
    for titulo in titulos:
        largas = {p for p in norm(titulo.nombre).split() if len(p) > 3}
        for sub in ed.capas:
            if sub.tipo == "subtitulo" and titulo.a_la_vez(sub) and largas & set(norm(sub.nombre).split()):
                yield f"el título «{titulo.nombre}» y el subtítulo «{sub.nombre}» dicen lo mismo"
                break


def preguntas_completas(ed):
    for capa in ed.capas:
        if "?" in capa.nombre and "¿" not in capa.nombre and capa.tipo == "texto":
            yield f"a «{capa.nombre}» le falta el signo de apertura"


def gancho_con_titulo(ed):
    if ed.dura > 8 and not any(c.tipo == "texto" and c.desde < 1 and c.hasta > 1.5 and c.caja[1] > 0.55 for c in ed.capas):
        yield "el gancho no tiene título debajo del rostro"


def suficientes_apoyos(ed):
    decimas = [False] * max(1, round(ed.dura * 10))
    for capa in ed.capas:
        if capa.tipo in ("grafico", "escena"):
            for i in range(round(capa.desde * 10), min(len(decimas), round(capa.hasta * 10))):
                decimas[i] = True
    parte = sum(decimas) / len(decimas)
    if parte < APOYOS_MINIMOS:
        yield f"solo {parte:.0%} del video tiene apoyo visual (mínimo {APOYOS_MINIMOS:.0%})"


def todo_entra_con_sonido(ed):
    for capa in _sueltas(ed):
        if not any(capa.desde - 0.2 <= t <= capa.desde + 0.35 for t, _ in ed.sonidos):
            yield f"«{capa.nombre}» entra sin sonido"


def sonidos_sin_eco(ed):
    for (t1, uno), (t2, otro) in combinations(sorted(ed.sonidos), 2):
        if uno == otro and 0 < t2 - t1 < 0.4:
            yield f"«{uno}» suena dos veces seguidas en {t1:.1f} s"


ERRORES = (rostro_libre, zona_segura, nada_cruza_un_corte, subtitulos_en_su_franja, sin_textos_repetidos,
           preguntas_completas, gancho_con_titulo, suficientes_apoyos)
AVISOS = (todo_entra_con_sonido, sonidos_sin_eco)


def _sueltas(ed):
    """Títulos y gráficos sobre la persona. Lo que va dentro de una escena a pantalla completa no cuenta."""
    escenas = [c for c in ed.capas if c.tipo == "escena"]
    return [c for c in ed.capas if c.tipo in ("texto", "grafico")
            and not any(e.desde - 0.05 <= c.desde and c.hasta <= e.hasta + 0.05 for e in escenas)]


def revisar(ed):
    return ([e for regla in ERRORES for e in regla(ed)], [a for regla in AVISOS for a in regla(ed)])

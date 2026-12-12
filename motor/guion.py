"""El guion escrito como guía del corte.

Sin guion hay que adivinar qué es contenido y qué es charla de rodaje, y a veces sale mal: en un reel la charla
terminó de gancho. Con guion se compara palabra por palabra. Aquí no hay IA, así que siempre da lo mismo.
"""
import re
from difflib import SequenceMatcher

from motor.texto import palabras

MINIMO = 0.5     # parte de la frase dicha que tiene que estar en la línea del guion
EMPATE = 0.08    # dos tomas que cubren casi lo mismo se deciden por puntaje


def lineas(guion):
    partes = re.split(r"[\n.!?¡¿]+", guion or "")
    return [p for p in map(palabras, partes) if len(p) >= 2]


def _bloques(frase, linea):
    return SequenceMatcher(None, frase, linea, autojunk=False).get_matching_blocks()


def cobertura(frase, linea):
    """(parte de la frase que está en la línea, parte de la línea que cubre la frase), en orden."""
    if not frase or not linea:
        return 0.0, 0.0
    iguales = sum(b.size for b in _bloques(frase, linea))
    return iguales / len(frase), iguales / len(linea)


def _inicio(frase, linea):
    return next((b.b for b in _bloques(frase, linea) if b.size >= 2), len(linea))


def _fin(frase, linea):
    largos = [b for b in _bloques(frase, linea) if b.size >= 2]
    return largos[-1].b + largos[-1].size if largos else 0


def _sirve(frase):
    # lo que perdió contra otra toma vuelve a competir; la voz de quien guía y la charla, nunca
    return frase.get("estado") == "QUEDA" or frase.get("motivo", "").startswith(("otra toma", "ensayo suelto"))


def alinear(clips, guion):
    """clips = por cada clip, sus frases [{n, texto, estado, motivo, puntaje}], en el orden que puso el usuario.

    Devuelve los números de frase que quedan en cada clip y un informe corto.
    """
    guia = lineas(guion)
    if not guia:
        return None, ["sin guion"]

    tomas, fuera = {}, 0     # línea del guion → tomas que la dicen
    for c, frases in enumerate(clips):
        abierta = None
        for frase in filter(_sirve, frases):
            dichas = palabras(frase["texto"])
            notas = [cobertura(dichas, linea) for linea in guia]
            li = max(range(len(guia)), key=notas.__getitem__)
            if notas[li][0] < MINIMO:
                fuera += 1
                abierta = None
                continue
            # la línea se dijo en dos partes si esta frase sigue donde quedó la anterior; si arranca de cero es otra toma
            desde = _inicio(dichas, guia[li])
            if abierta and abierta["linea"] == li and desde > max(1, abierta["fin"] - 2):
                abierta["n"].append(frase["n"])
                abierta["dichas"] += dichas
                abierta["puntaje"] = max(abierta["puntaje"], frase.get("puntaje", 0))
            else:
                abierta = dict(linea=li, clip=c, n=[frase["n"]], dichas=dichas, puntaje=frase.get("puntaje", 0))
                tomas.setdefault(li, []).append(abierta)
            abierta["fin"] = _fin(abierta["dichas"], guia[li])

    quedan = [[] for _ in clips]
    for li, opciones in tomas.items():
        for t in opciones:
            t["cubre"] = cobertura(t["dichas"], guia[li])[1]
        mejor = max(t["cubre"] for t in opciones)
        gana = max((t for t in opciones if t["cubre"] >= mejor - EMPATE),
                   key=lambda t: (t["puntaje"], t["clip"], t["n"][0]))
        quedan[gana["clip"]] += gana["n"]

    informe = [f"guion: {len(guia)} líneas, {len(tomas)} encontradas",
               f"{fuera} frases fuera por no estar en el guion",
               f"{sum(len(t) - 1 for t in tomas.values())} tomas repetidas descartadas"]
    faltan = [str(i + 1) for i in range(len(guia)) if i not in tomas]
    if faltan:
        informe.append("líneas que no se dijeron: " + ", ".join(faltan))
    return [sorted(q) for q in quedan], informe

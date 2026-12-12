"""Corregir la transcripción: nombres propios y tildes.

Whisper no conoce la marca del cliente y escribe lo más parecido que sí conoce. Antes de transcribir se le pasan los
nombres como `hotwords`; esto arregla lo que igual se escapa, porque un nombre mal escrito en pantalla se nota.
"""
import re
from difflib import SequenceMatcher

from motor.texto import norm

PREGUNTAN = {"cuantas": "cuántas", "cuantos": "cuántos", "cuanto": "cuánto", "cuanta": "cuánta", "cual": "cuál",
             "cuales": "cuáles", "donde": "dónde", "cuando": "cuándo", "quien": "quién"}
ANTES_DE_PREGUNTA = {"sabes", "saber", "sabe", "imagina", "imaginate", "pregunta", "preguntan", "dime", "mira", "ves"}


def _poner(original, nuevo):
    """Cambia la palabra y conserva su puntuación: «¿cuantas?» → «¿cuántas?»"""
    antes, _, despues = re.fullmatch(r"([¿¡\"'(]*)(.*?)([.,;:!?\"')…]*)", original).groups()
    return antes + nuevo + despues


def _parecida(a, b):
    return SequenceMatcher(None, a, b).ratio()


def corregir(palabras, nombres, aprendidas=None):
    """`aprendidas` = errores ya vistos, {"traventas": "trae ventas"}. Devuelve (palabras, lista de cambios)."""
    nombres = {norm(n).replace(" ", ""): n for n in nombres}
    aprendidas = aprendidas or {}
    salida, hechos = [], []
    pendientes = [dict(w) for w in palabras]
    while pendientes:
        w = pendientes.pop(0)
        oida = norm(w["p"])
        unida = oida + norm(pendientes[0]["p"]) if pendientes else ""
        partido = next((n for k, n in nombres.items() if len(k) >= 5 and len(oida) >= 3 and oida not in nombres
                        and norm(pendientes[0]["p"] if pendientes else "") not in nombres
                        and _parecida(unida, k) >= 0.85 > _parecida(oida, k)), None)
        if partido:     # «Cafe Aurora» oído como dos palabras, o «auro ra»
            segunda = pendientes.pop(0)
            hechos.append(f"{w['p']} {segunda['p']} → {partido}")
            w["p"], w["f"] = _poner(segunda["p"], partido), segunda["f"]
        elif oida in aprendidas:
            hechos.append(f"{w['p']} → {aprendidas[oida]}")
            w["p"] = _poner(w["p"], aprendidas[oida])
        else:
            nombre = next((n for k, n in nombres.items() if oida == k or len(k) >= 4 and _parecida(oida, k) >= 0.75), None)
            if nombre and _poner(w["p"], nombre) != w["p"]:
                hechos.append(f"{w['p']} → {nombre}")
                w["p"] = _poner(w["p"], nombre)
        salida.append(w)
    return salida, hechos + _tildes(salida)


def _tildes(ws):
    """Solo donde el contexto no deja duda: «estas pagando» es verbo, «estas ventas» no."""
    hechos = []
    for anterior, w, sigue in zip([None, *ws], ws, [*ws[1:], None]):
        oida = norm(w["p"])
        nueva = None
        if oida in ("esta", "estas") and sigue and re.search(r"(ando|endo)$", norm(sigue["p"])):
            nueva = {"esta": "está", "estas": "estás"}[oida]
        elif oida in PREGUNTAN and (w["p"].startswith("¿") or anterior and norm(anterior["p"]) in ANTES_DE_PREGUNTA):
            nueva = PREGUNTAN[oida]
        if nueva and nueva not in w["p"].lower():
            hechos.append(f"{w['p']} → {nueva}")
            w["p"] = _poner(w["p"], nueva)
    return hechos

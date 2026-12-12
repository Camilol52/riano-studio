"""Elegir la mejor toma de cada línea de un video sin cortar.

Quien graba repite cada línea varias veces, ensaya en voz baja y a veces alguien se la dicta detrás de la cámara.
Quedarse con la última toma no basta: muchas veces la buena es la del medio.

Entra la transcripción palabra por palabra, donde cada palabra trae:
  p, t, f   texto, inicio y fin (faster-whisper)
  isla      tramo de voz entre dos silencios
  pr, db    confianza de Whisper y volumen
  camara    si la boca se movía al decirla (MediaPipe); None cuando no se ve la cara
"""
from difflib import SequenceMatcher

import numpy as np

from motor.texto import CHARLA_BORDE, CHARLA_FRASE, MULETILLAS, palabras

PESOS = dict(completa=0.40, camara=0.25, confianza=0.20, firme=0.15)
EMPATE = 0.05            # casi empate: gana la más tardía, que suele ser la más segura
CONFIANZA_MINIMA = 0.55
SEGUNDOS_ENTRE_TOMAS = 90

# lo que Whisper escribe cuando solo hay ruido
INVENTADO = ("subtitulos", "amaraorg", "suscribete", "graciasporver")

VACIAS = set("""a al algo como con cual cuando de del donde el ella ellos en entonces era eres es esa ese eso esta este
esto estas estos fue ha hay la las le les lo los mas me mi mis muy no nos o para pero por porque que se si sin sino so
solo son su sus te ti tu tus un una uno unos unas va vas ya yo y e""".split())


def _dichas(frase):
    return palabras(" ".join(w["p"] for w in frase))


def _cierra(palabra):
    return palabra["p"].endswith((".", "?", "!"))


def quien_habla(ws):
    """Por palabra: True si es la persona en cámara, False si es quien guía. Suma dos pistas, boca y volumen."""
    db = np.array([w.get("db", -30) for w in ws])
    en_camara = np.array([w["camara"] is True for w in ws])
    fuera = np.array([w["camara"] is False for w in ws])
    voz = np.median(db[en_camara]) if en_camara.any() else -18
    guia = np.median(db[fuera]) if fuera.any() else -32
    umbral = (voz + guia) / 2

    votos = []
    for w, nivel in zip(ws, db):
        fuerte = nivel > umbral
        votos.append(2.0 * fuerte if w["camara"] is None else float(w["camara"]) + fuerte)
    # promedio de 3 palabras, para que una suelta no cambie de hablante
    suaves = np.convolve(np.pad(votos, 1, mode="edge"), np.ones(3) / 3, mode="valid")
    return [bool(v >= 1) for v in suaves], umbral


def separar_frases(ws, en_camara):
    frases, actual = [], []
    for i, w in enumerate(ws):
        if actual and (w["isla"] != actual[-1]["isla"] or en_camara[i] != actual[-1]["en_camara"]):
            frases.append(actual)
            actual = []
        actual.append({**w, "en_camara": en_camara[i]})
        if _cierra(w) and i + 1 < len(ws) and ws[i + 1]["t"] - w["f"] > 0.25:
            frases.append(actual)
            actual = []
    if actual:
        frases.append(actual)
    frases = _corregir_hablante([parte for f in frases for parte in _soltar_cola(f)])
    return [f for f in map(_quitar_charla_del_borde, _unir(frases)) if f]


def _soltar_cola(frase):
    """«…por privado. Y si» → dos partes: la cola es el arranque de la toma siguiente."""
    punto = max((i for i, w in enumerate(frase[:-1]) if _cierra(w)), default=0)
    if punto >= 2 and len(frase) - punto - 1 <= 2:
        return [frase[:punto + 1], frase[punto + 1:]]
    return [frase]


def _corregir_hablante(frases):
    """Dentro de un mismo tramo de voz, las palabras sueltas son de quien dice lo de al lado."""
    def misma_isla(a, b):
        return a[-1]["isla"] == b[0]["isla"]

    def cambiar(frase, en_camara):
        for w in frase:
            w["en_camara"] = en_camara

    for a, b in zip(frases, frases[1:]):      # «Si» + «no compran, el seguimiento…»
        if not a[0]["en_camara"] and b[0]["en_camara"] and len(a) <= 2 and misma_isla(a, b) and b[0]["t"] - a[-1]["f"] < 0.3:
            cambiar(a, True)
    for i, f in enumerate(frases):            # un pedazo corto en medio de quien guía
        if f[0]["en_camara"] and len(f) < 6:
            vecinas = [v for v in frases[max(0, i - 1):i] + frases[i + 1:i + 2] if v[0]["isla"] == f[0]["isla"]]
            if vecinas and not any(v[0]["en_camara"] for v in vecinas) and sum(map(len, vecinas)) > len(f):
                cambiar(f, False)
    return frases


def _unir(frases):
    unidas = []
    for f in frases:
        previa = unidas[-1][-1] if unidas else None
        if previa and not _cierra(previa) and (previa["isla"], previa["en_camara"]) == (f[0]["isla"], f[0]["en_camara"]):
            unidas[-1] += f
        else:
            unidas.append(f)
    return unidas


def _quitar_charla_del_borde(frase):
    """«Listo, ¿cuánto vendiste? Ok» → «¿cuánto vendiste?»"""
    while frase and (palabras(frase[0]["p"]) or [""])[0] in CHARLA_BORDE:
        frase = frase[1:]
    while frase and (palabras(frase[-1]["p"]) or [""])[-1] in CHARLA_BORDE:
        frase = frase[:-1]
    return frase


def motivo_de_descarte(frase):
    """Por qué una frase no compite, o None si sí."""
    dichas = _dichas(frase)
    texto = " ".join(dichas)
    if not frase[0]["en_camara"]:
        return "voz de quien guía"
    if any(x in texto.replace(" ", "") for x in INVENTADO):
        return "Whisper inventó texto"
    if any(f" {x} " in f" {texto} " for x in CHARLA_FRASE):
        return "charla de rodaje"
    if all(x in MULETILLAS for x in dichas):
        return "muletilla"
    return None


def _ideas(dichas):
    """Palabras con contenido, por raíz: «proyecto» y «proyectos» cuentan como la misma."""
    return {x[:5] for x in dichas if len(x) >= 3 and x not in VACIAS}


def misma_linea(a, b):
    """¿Dos frases son tomas de la misma línea?

    Empezar igual no alcanza: «Si eres una persona desorganizada» y «Si eres una persona pesimista» son dos ideas.
    Son la misma cuando la más corta casi no aporta nada que no esté en la otra.
    """
    da, db = _dichas(a), _dichas(b)
    ia, ib = _ideas(da), _ideas(db)
    if not ia or not ib:
        return SequenceMatcher(None, " ".join(da), " ".join(db)).ratio() > 0.75
    corta, larga = sorted((ia, ib), key=len)

    def esta(idea):  # Whisper a veces oye mal: «pasalera» por «pasarela»
        return idea in larga or any(idea[0] == x[0] and SequenceMatcher(None, idea, x).ratio() >= 0.75 for x in larga)

    propias = sum(not esta(x) for x in corta)
    if propias == 0:
        return True
    en_comun = len(corta) - propias
    return da[:3] == db[:3] and en_comun >= 2 and propias <= max(1, round(0.3 * len(corta)))


def agrupar(frases, candidatas):
    grupos = []
    for i in candidatas:
        for grupo in reversed(grupos):
            lejos = frases[i][0]["t"] - frases[grupo[-1]][-1]["f"] > SEGUNDOS_ENTRE_TOMAS
            # se compara con la toma más completa; contra «cualquiera» las parecidas se encadenaban entre sí
            if not lejos and misma_linea(max((frases[j] for j in grupo), key=len), frases[i]):
                grupo.append(i)
                break
        else:
            grupos.append([i])
    return grupos


def puntaje(frase, referencia, umbral_db):
    dichas = _dichas(frase)
    completa = SequenceMatcher(None, " ".join(referencia), " ".join(dichas)).ratio()
    if len(dichas) < len(referencia):
        completa *= (len(dichas) / len(referencia)) ** 0.5
    vistas = [w["camara"] for w in frase if w["camara"] is not None]
    partes = dict(completa=completa,
                  camara=np.mean(vistas) if vistas else 1.0,
                  confianza=np.mean([w.get("pr", 0.8) for w in frase]),
                  firme=np.clip((np.median([w.get("db", -20) for w in frase]) - umbral_db) / 10, 0, 1))
    return float(sum(PESOS[k] * v for k, v in partes.items())), float(partes["confianza"])


def elegir(ws):
    """Transcripción → frases con su decisión: [{n, t, f, texto, estado, motivo, grupo, puntaje}]"""
    if not ws:
        return []      # clip sin voz: sirve como toma de apoyo
    en_camara, umbral = quien_habla(ws)
    frases = separar_frases(ws, en_camara)
    salida = []
    for i, f in enumerate(frases):
        motivo = motivo_de_descarte(f)
        salida.append(dict(n=i + 1, t=f[0]["t"], f=f[-1]["f"], texto=" ".join(w["p"] for w in f),
                           estado="QUITA" if motivo else "QUEDA", motivo=motivo or "", grupo=None, puntaje=0.0))

    candidatas = [i for i, s in enumerate(salida) if s["estado"] == "QUEDA"]
    for g, grupo in enumerate(agrupar(frases, candidatas)):
        referencia = max((_dichas(frases[i]) for i in grupo), key=len)
        notas = {i: puntaje(frases[i], referencia, umbral) for i in grupo}
        mejor = max(nota for nota, _ in notas.values())
        gana = max(i for i in grupo if notas[i][0] >= mejor - EMPATE)
        for i in grupo:
            salida[i].update(grupo=g, puntaje=round(notas[i][0], 2))
            if i != gana:
                salida[i].update(estado="QUITA", motivo=f"otra toma es mejor ({notas[i][0]:.2f} < {notas[gana][0]:.2f})")
        if notas[gana][1] < CONFIANZA_MINIMA or len(_dichas(frases[gana])) < 4:
            salida[gana].update(estado="QUITA", motivo="ensayo suelto (corto o poco claro)")
    return salida
